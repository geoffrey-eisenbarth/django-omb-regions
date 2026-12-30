import pytest

from django_omb_regions.enums import DelineationBulletin
from django_omb_regions.management.commands.sync_omb_regions import (
  Command,
  OmbRegionRecord,
  OmbRegionSource,
)
from django_omb_regions.models import Region

pytestmark = pytest.mark.django_db

CURRENT = DelineationBulletin.get_current()


def _record(code, category, county_codes):
  return OmbRegionRecord(
    delineation_bulletin=CURRENT,
    code=code,
    name=f"Region {code}",
    postal_code="TX-NM",
    category=category,
    county_code=tuple(county_codes),
  )


def test_multistate_region_gets_one_state_portion_per_state(grid):
  record = _record("19100", Region.Category.MSA, ["48001", "48003", "35001"])

  Command()._upsert([record], missing_only=False)

  tx_portion = Region.objects.get(code="19100TX")
  nm_portion = Region.objects.get(code="19100NM")
  assert tx_portion.category == Region.Category.MSA_SP
  assert set(tx_portion.counties.values_list("code", flat=True)) == {
    "48001",
    "48003",
  }
  assert nm_portion.category == Region.Category.MSA_SP
  assert set(nm_portion.counties.values_list("code", flat=True)) == {"35001"}
  assert tx_portion.name == record.name
  assert tx_portion.postal_code == "TX"


def test_single_state_region_gets_no_state_portions(grid):
  record = _record("900", Region.Category.MSA, ["48001", "48003"])

  Command()._upsert([record], missing_only=False)

  assert not Region.objects.filter(code__startswith="900").exclude(code="900").exists()


def test_csa_derives_csa_sp_portions(grid):
  record = _record("206", Region.Category.CSA, ["48001", "35001"])

  Command()._upsert([record], missing_only=False)

  assert Region.objects.get(code="206TX").category == Region.Category.CSA_SP
  assert Region.objects.get(code="206NM").category == Region.Category.CSA_SP


def test_split_name_and_postal_code_standard_form():
  name, postal_code = Command()._split_name_and_postal_code("Texarkana, TX-AR")
  assert name == "Texarkana"
  assert postal_code == "TX-AR"


def test_split_name_and_postal_code_mayaguez_special_case():
  name, postal_code = Command()._split_name_and_postal_code(
    "Mayagüez-San Germán-Cabo Rojo"
  )
  assert name == "Mayagüez-San Germán-Cabo Rojo"
  assert postal_code == "PR"


def test_split_name_and_postal_code_legacy_texarkana_duplicate_name():
  # The 2003/2009 bulletins title this CBSA "Texarkana, TX-Texarkana, AR"
  # instead of the usual "Texarkana, TX-AR".
  name, postal_code = Command()._split_name_and_postal_code(
    "Texarkana, TX-Texarkana, AR"
  )
  assert name == "Texarkana"
  assert postal_code == "TX-AR"


def test_split_name_and_postal_code_raises_on_unexpected_multiple_commas():
  with pytest.raises(ValueError, match="Could not split"):
    Command()._split_name_and_postal_code("Springfield, MO-Chicago, IL")


def test_rerun_updates_existing_state_portions(grid):
  record = _record("19100", Region.Category.MSA, ["48001", "35001"])
  Command()._upsert([record], missing_only=False)

  grown = _record("19100", Region.Category.MSA, ["48001", "48003", "35001"])
  Command()._upsert([grown], missing_only=False)

  tx_portion = Region.objects.get(code="19100TX")
  assert set(tx_portion.counties.values_list("code", flat=True)) == {
    "48001",
    "48003",
  }


def _legacy_line(cbsa_code, county_code="", title=""):
  return f"{cbsa_code:<5}   {'':<5}   {county_code:<5}{title}"


def _b0701_source():
  components = "\n".join(
    [
      _legacy_line("31340", title="Lynchburg, VA Metropolitan Statistical Area"),
      _legacy_line("31340", "51515", "Bedford city, VA"),
      _legacy_line("31340", "51019", "Bedford County, VA"),
      _legacy_line("41180", title="St. Louis, MO-IL Metropolitan Statistical Area"),
      _legacy_line("41180", "29055", "Crawford County, MO (pt.)*"),
      _legacy_line("41180", "29099", "Jefferson County, MO"),
    ]
  )
  combined = "\n".join(
    [
      f"{'476':<3}  {'':<5}St. Louis-St. Charles-Farmington, MO-IL "
      "Combined Statistical Area",
      f"{'476':<3}  {'41180':<5}",
    ]
  )
  command = Command()
  frame = command._parse_legacy_components(components)
  csa_titles, cbsa_to_csa = command._parse_legacy_combined(combined)
  frame["CSA Code"] = frame["CBSA Code"].map(cbsa_to_csa)
  frame["CSA Title"] = frame["CSA Code"].map(
    lambda code: csa_titles.get(code) if code else None
  )
  return OmbRegionSource(DelineationBulletin.B0701, frame)


@pytest.mark.parametrize(
  "bulletin", [DelineationBulletin.B0701, DelineationBulletin.B1002]
)
def test_legacy_st_louis_omits_partial_crawford_with_warning(bulletin):
  source = _b0701_source()
  source = OmbRegionSource(bulletin, source.dataframe)

  with pytest.warns(UserWarning) as caught:
    records = Command()._build_records([source], category=None)

  messages = [str(warning.message) for warning in caught]
  assert any("Crawford County, MO" in message for message in messages)
  assert any("understates OMB" in message for message in messages)
  metro_records = {
    record.code: record for record in records if record.category == Region.Category.MSA
  }
  assert metro_records["31340"].county_code == ("51019", "51515")
  assert metro_records["41180"].county_code == ("29099",)
  csa = next(record for record in records if record.category == Region.Category.CSA)
  assert csa.code == "476"
  assert csa.county_code == ("29099",)
