import os
import tempfile
from datetime import date
from typing import TYPE_CHECKING

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from django_omb_regions.defs.county_changes import (
  COUNTY_CHANGES,
  PRE_TIGER_COUNTY_CODES,
  CountyChangeDefinition,
)
from django_omb_regions.management.commands.sync_tiger import (
  Command as SyncTigerCommand,
)
from django_omb_regions.models import County, CountyChange

if TYPE_CHECKING:
  from typing import Any


class Command(BaseCommand):
  help = "Sync county change history, derive county validity, and check TIGER years."

  def add_arguments(self, parser: Any) -> None:
    parser.add_argument(
      "--year",
      type=int,
      default=2023,
      help="Requested Census TIGER/Line year to validate.",
    )
    parser.add_argument(
      "--resolution",
      type=str,
      default="500k",
      choices=["500k", "20m", "5m"],
      help="Cartographic shape resolution for the requested TIGER year.",
    )

  def handle(self, *args: Any, **options: Any) -> None:
    year: int = options["year"]
    resolution: str = options["resolution"]
    expected_by_year = self._fetch_tiger_years(year, resolution)
    with transaction.atomic():
      self._sync_changes()
      self._set_county_validity()
      self._check_tiger_years(expected_by_year)
    self.stdout.write(self.style.SUCCESS("County changes synchronized and checked."))

  def _sync_changes(self) -> None:
    available_codes = set(County.objects.values_list("code", flat=True))
    referenced_codes = {
      code for change in COUNTY_CHANGES for code in (change.from_code, change.to_code)
    }
    missing_codes = referenced_codes - available_codes - PRE_TIGER_COUNTY_CODES
    if missing_codes:
      raise CommandError(
        "County changes reference codes missing from County: "
        + ", ".join(sorted(missing_codes))
      )

    for change in COUNTY_CHANGES:
      try:
        kind = CountyChange.Kind(change.kind)
      except ValueError as error:
        raise CommandError(f"Unknown county change kind: {change.kind}") from error

      definition = self._model_defaults(change)
      CountyChange.objects.update_or_create(
        effective_date=change.effective_date,
        kind=kind,
        from_code=change.from_code,
        to_code=change.to_code,
        defaults=definition,
      )

  def _model_defaults(
    self,
    change: CountyChangeDefinition,
  ) -> dict[str, date | int | str | bool | None]:
    return {
      "population": change.population,
      "description": change.description,
      "source_url": change.source_url,
      "to_code_created": change.to_code_created,
    }

  def _set_county_validity(self) -> None:
    starts: dict[str, date] = {}
    ends: dict[str, date] = {}
    ending_kinds = {
      CountyChange.Kind.RECODE,
      CountyChange.Kind.MERGE,
      CountyChange.Kind.SPLIT,
      CountyChange.Kind.REDEFINE,
    }

    for change in CountyChange.objects.all():
      if change.to_code_created:
        starts[change.to_code] = min(
          starts.get(change.to_code, change.effective_date),
          change.effective_date,
        )
      if change.kind in ending_kinds:
        ends[change.from_code] = min(
          ends.get(change.from_code, change.effective_date),
          change.effective_date,
        )

    counties = list(County.objects.only("id", "code"))
    for county in counties:
      county.valid_from = starts.get(county.code)
      county.valid_to = ends.get(county.code)
    County.objects.bulk_update(counties, ["valid_from", "valid_to"], batch_size=500)

  def _fetch_tiger_years(
    self, requested_year: int, resolution: str
  ) -> dict[int, set[str]]:
    tiger = SyncTigerCommand()
    years = dict.fromkeys((2000, 2013, 2014, requested_year))
    expected_by_year = {}

    with tempfile.TemporaryDirectory() as tmp_dir:
      for year in years:
        year_dir = os.path.join(tmp_dir, f"county-{year}")
        os.makedirs(year_dir)
        is_2000 = year == 2000
        url = (
          tiger.COUNTY_2000_URL
          if is_2000
          else tiger._build_tiger_url("county", year, resolution)
        )
        shape = tiger._download_and_extract(
          url,
          year_dir,
          "county",
          County,
          shp_name_contains="_county00" if is_2000 else None,
        )
        code_field = "CNTYIDFP00" if is_2000 else "GEOID"
        expected_by_year[year] = set(
          tiger._iter_county_codes(shape, code_field=code_field)
        )

    return expected_by_year

  def _check_tiger_years(self, expected_by_year: dict[int, set[str]]) -> None:
    for year, expected in expected_by_year.items():
      actual = set(
        County.objects.for_reference_year(year).values_list("code", flat=True)
      )
      if expected != actual:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        raise CommandError(
          f"County validity does not match TIGER {year}; "
          f"missing={missing}, unexpected={unexpected}."
        )
