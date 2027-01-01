from datetime import date

import pytest
from django.core.management.base import CommandError

from django_omb_regions.management.commands.sync_county_changes import (
  Command as SyncCountyChangesCommand,
)
from django_omb_regions.models import County, CountyChange, State

pytestmark = pytest.mark.django_db


def _county(grid, code, *, valid_from=None, valid_to=None):
  state_fips = code[:2]
  postal_codes = {"08": "CO", "09": "CT", "51": "VA"}
  state, _ = State.objects.get_or_create(
    fips2=state_fips,
    defaults={
      "code": f"{state_fips}000",
      "name": f"Test State {state_fips}",
      "postal_code": postal_codes[state_fips],
      "shape": grid["tx"].shape,
      "sq_miles": 1.0,
    },
  )
  return County.objects.create(
    code=code,
    fips2=code[:2],
    fips3=code[2:],
    name=f"County {code}",
    postal_code=state.postal_code,
    shape=state.shape,
    sq_miles=1.0,
    state=state,
    valid_from=valid_from,
    valid_to=valid_to,
  )


def test_county_validity_uses_inclusive_start_and_exclusive_end(grid):
  clifton_forge = _county(grid, "51560", valid_to=date(2001, 7, 1))
  broomfield = _county(grid, "08014", valid_from=date(2001, 11, 15))
  bedford_city = _county(grid, "51515", valid_to=date(2013, 7, 1))
  old_connecticut = _county(grid, "09001", valid_to=date(2022, 1, 1))
  planning_region = _county(grid, "09120", valid_from=date(2022, 1, 1))
  codes = {
    clifton_forge.code,
    broomfield.code,
    bedford_city.code,
    old_connecticut.code,
    planning_region.code,
  }

  def valid_codes(year):
    return set(
      County.objects.for_reference_year(year)
      .filter(code__in=codes)
      .values_list("code", flat=True)
    )

  assert valid_codes(2001) == {
    clifton_forge.code,
    bedford_city.code,
    old_connecticut.code,
  }
  assert valid_codes(2002) == {
    broomfield.code,
    bedford_city.code,
    old_connecticut.code,
  }
  assert valid_codes(2013) == {
    broomfield.code,
    bedford_city.code,
    old_connecticut.code,
  }
  assert "51515" not in valid_codes(2014)
  before_ct_transition = set(
    County.objects.as_of(date(2021, 12, 31))
    .filter(code__in=codes)
    .values_list("code", flat=True)
  )
  at_ct_transition = set(
    County.objects.as_of(date(2022, 1, 1))
    .filter(code__in=codes)
    .values_list("code", flat=True)
  )
  assert old_connecticut.code in before_ct_transition
  assert planning_region.code not in before_ct_transition
  assert old_connecticut.code not in at_ct_transition
  assert planning_region.code in at_ct_transition
  assert valid_codes(2021) == {
    broomfield.code,
    old_connecticut.code,
  }
  assert valid_codes(2022) == {
    broomfield.code,
    planning_region.code,
  }


def test_county_change_query_methods_and_recodes():
  changes = [
    CountyChange(
      effective_date=date(1997, 7, 22),
      kind=CountyChange.Kind.RECODE,
      from_code="12025",
      to_code="12086",
      description="Dade County became Miami-Dade County.",
      source_url="https://example.com/1990",
    ),
    CountyChange(
      effective_date=date(2015, 5, 1),
      kind=CountyChange.Kind.RECODE,
      from_code="46113",
      to_code="46102",
      description="Shannon County became Oglala Lakota County.",
      source_url="https://example.com/2010",
    ),
    CountyChange(
      effective_date=date(2015, 7, 1),
      kind=CountyChange.Kind.RECODE,
      from_code="02270",
      to_code="02158",
      description="Wade Hampton became Kusilvak.",
      source_url="https://example.com/2010",
    ),
    CountyChange(
      effective_date=date(2001, 7, 1),
      kind=CountyChange.Kind.MERGE,
      from_code="51560",
      to_code="51005",
      description="Clifton Forge joined Alleghany County.",
      source_url="https://example.com/2000",
    ),
  ]
  CountyChange.objects.bulk_create(changes)

  assert CountyChange.objects.recodes() == {
    "12025": "12086",
    "46113": "46102",
    "02270": "02158",
  }
  assert CountyChange.objects.successors("51560").get().to_code == "51005"
  assert CountyChange.objects.predecessors("51005").get().from_code == "51560"


def test_tiger_self_check_fails_when_a_county_has_the_wrong_validity_date(grid):
  _county(grid, "51560", valid_to=date(2000, 12, 31))

  with pytest.raises(CommandError, match="County validity does not match TIGER 2001"):
    SyncCountyChangesCommand()._check_tiger_years({2001: {"51560"}})
