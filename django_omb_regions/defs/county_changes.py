from dataclasses import dataclass
from datetime import date

COUNTY_CHANGES_1990_URL = (
  "https://www.census.gov/programs-surveys/geography/technical-documentation/"
  "county-changes.1990.html"
)
COUNTY_CHANGES_2000_URL = (
  "https://www.census.gov/programs-surveys/geography/technical-documentation/"
  "county-changes.2000.html"
)
COUNTY_CHANGES_2010_URL = (
  "https://www.census.gov/programs-surveys/geography/technical-documentation/"
  "county-changes.2010.html"
)
COUNTY_CHANGES_2020_URL = (
  "https://www.census.gov/programs-surveys/geography/technical-documentation/"
  "county-changes.January_2020.html"
)
CONNECTICUT_CROSSWALK_URL = (
  "https://www2.census.gov/geo/docs/reference/ct_change/ct_cou_to_cousub_crosswalk.xlsx"
)


@dataclass(frozen=True)
class CountyChangeDefinition:
  effective_date: date
  kind: str
  from_code: str
  to_code: str
  description: str
  source_url: str
  population: int | None = None
  to_code_created: bool = False


def _edge(
  effective_date: date,
  kind: str,
  from_code: str,
  to_code: str,
  description: str,
  source_url: str,
  population: int | None = None,
  to_code_created: bool = False,
) -> CountyChangeDefinition:
  return CountyChangeDefinition(
    effective_date=effective_date,
    kind=kind,
    from_code=from_code,
    to_code=to_code,
    description=description,
    source_url=source_url,
    population=population,
    to_code_created=to_code_created,
  )


COUNTY_CHANGES = [
  _edge(
    date(1990, 12, 7),
    "PART",
    "02240",
    "02068",
    "Unpopulated territory was taken to create Denali Borough.",
    COUNTY_CHANGES_1990_URL,
    to_code_created=True,
  ),
  _edge(
    date(1990, 12, 7),
    "PART",
    "02290",
    "02068",
    "Part of Yukon-Koyukuk was taken to create Denali Borough.",
    COUNTY_CHANGES_1990_URL,
    population=1682,
  ),
  _edge(
    date(1992, 9, 22),
    "SPLIT",
    "02231",
    "02232",
    "Skagway-Yakutat-Angoon split; the remainder became Skagway-Hoonah-Angoon.",
    COUNTY_CHANGES_1990_URL,
    to_code_created=True,
  ),
  _edge(
    date(1992, 9, 22),
    "SPLIT",
    "02231",
    "02282",
    "Part of Skagway-Yakutat-Angoon became Yakutat City and Borough.",
    COUNTY_CHANGES_1990_URL,
    to_code_created=True,
  ),
  _edge(
    date(1997, 11, 7),
    "SPLIT",
    "30113",
    "30031",
    "Yellowstone National Park county-equivalent was annexed to Gallatin County.",
    COUNTY_CHANGES_1990_URL,
  ),
  _edge(
    date(1997, 11, 7),
    "SPLIT",
    "30113",
    "30067",
    "Yellowstone National Park county-equivalent was annexed to Park County.",
    COUNTY_CHANGES_1990_URL,
    population=52,
  ),
  _edge(
    date(1995, 6, 30),
    "MERGE",
    "51780",
    "51083",
    "South Boston city changed to town status and was added to Halifax County.",
    COUNTY_CHANGES_1990_URL,
  ),
  _edge(
    date(1997, 7, 22),
    "RECODE",
    "12025",
    "12086",
    "Dade County was renamed Miami-Dade County without a territory change.",
    COUNTY_CHANGES_1990_URL,
    to_code_created=True,
  ),
  _edge(
    date(1997, 7, 1),
    "PART",
    "24033",
    "24031",
    "Takoma Park territory transferred from Prince George's to Montgomery County.",
    COUNTY_CHANGES_1990_URL,
    population=5156,
  ),
  _edge(
    date(1990, 12, 31),
    "PART",
    "51153",
    "51685",
    "Part of Prince William County was annexed by Manassas Park city.",
    COUNTY_CHANGES_1990_URL,
  ),
  _edge(
    date(1991, 12, 31),
    "PART",
    "51059",
    "51600",
    "Part of Fairfax County was annexed by Fairfax city.",
    COUNTY_CHANGES_1990_URL,
  ),
  _edge(
    date(1993, 7, 1),
    "PART",
    "51019",
    "51515",
    "Part of Bedford County was annexed by Bedford city.",
    COUNTY_CHANGES_1990_URL,
    population=200,
  ),
  _edge(
    date(1994, 1, 1),
    "PART",
    "51059",
    "51600",
    "A further part of Fairfax County was annexed by Fairfax city.",
    COUNTY_CHANGES_1990_URL,
  ),
  _edge(
    date(1994, 7, 1),
    "PART",
    "51015",
    "51820",
    "Part of Augusta County was annexed by Waynesboro city.",
    COUNTY_CHANGES_1990_URL,
  ),
  _edge(
    date(1995, 12, 31),
    "PART",
    "51175",
    "51620",
    "Part of Southampton County was annexed by Franklin city.",
    COUNTY_CHANGES_1990_URL,
    population=400,
  ),
  _edge(
    date(1998, 2, 8),
    "PART",
    "72013",
    "72054",
    "Arecibo Municipio lost territory to Florida Municipio.",
    COUNTY_CHANGES_1990_URL,
    population=45,
  ),
  _edge(
    date(1998, 2, 8),
    "PART",
    "72017",
    "72054",
    "Barceloneta Municipio lost territory to Florida Municipio.",
    COUNTY_CHANGES_1990_URL,
    population=1860,
  ),
  _edge(
    date(1998, 2, 8),
    "PART",
    "72091",
    "72054",
    "Manatí Municipio lost territory to Florida Municipio.",
    COUNTY_CHANGES_1990_URL,
    population=0,
  ),
  _edge(
    date(2001, 11, 15),
    "PART",
    "08001",
    "08014",
    "Part of Adams County was used to create Broomfield County.",
    COUNTY_CHANGES_2000_URL,
    population=15870,
    to_code_created=True,
  ),
  _edge(
    date(2001, 11, 15),
    "PART",
    "08013",
    "08014",
    "Part of Boulder County was used to create Broomfield County.",
    COUNTY_CHANGES_2000_URL,
    population=21512,
  ),
  _edge(
    date(2001, 11, 15),
    "PART",
    "08059",
    "08014",
    "Part of Jefferson County was used to create Broomfield County.",
    COUNTY_CHANGES_2000_URL,
    population=1726,
  ),
  _edge(
    date(2001, 11, 15),
    "PART",
    "08123",
    "08014",
    "Part of Weld County was used to create Broomfield County.",
    COUNTY_CHANGES_2000_URL,
    population=69,
  ),
  _edge(
    date(2001, 7, 1),
    "MERGE",
    "51560",
    "51005",
    "Clifton Forge city changed to town status and was added to Alleghany County.",
    COUNTY_CHANGES_2000_URL,
    population=4289,
  ),
  _edge(
    date(2007, 6, 20),
    "SPLIT",
    "02232",
    "02230",
    "Skagway-Hoonah-Angoon split to create Skagway Municipality.",
    COUNTY_CHANGES_2000_URL,
    population=862,
    to_code_created=True,
  ),
  _edge(
    date(2007, 6, 20),
    "SPLIT",
    "02232",
    "02105",
    "The remainder of Skagway-Hoonah-Angoon became Hoonah-Angoon.",
    COUNTY_CHANGES_2000_URL,
    population=2574,
    to_code_created=True,
  ),
  _edge(
    date(2008, 5, 19),
    "PART",
    "02201",
    "02130",
    "Outer Ketchikan area was annexed by Ketchikan Gateway Borough.",
    COUNTY_CHANGES_2000_URL,
    population=7,
  ),
  _edge(
    date(2008, 5, 19),
    "SPLIT",
    "02201",
    "02198",
    "The remainder of Prince of Wales-Outer Ketchikan became Prince of Wales-Hyder.",
    COUNTY_CHANGES_2000_URL,
    population=6115,
    to_code_created=True,
  ),
  _edge(
    date(2008, 6, 1),
    "PART",
    "02201",
    "02275",
    "Meyers Chuck area became part of Wrangell City and Borough.",
    COUNTY_CHANGES_2000_URL,
  ),
  _edge(
    date(2008, 6, 1),
    "SPLIT",
    "02280",
    "02195",
    "The remainder of Wrangell-Petersburg became Petersburg Census Area.",
    COUNTY_CHANGES_2000_URL,
    population=4260,
    to_code_created=True,
  ),
  _edge(
    date(2008, 6, 1),
    "SPLIT",
    "02280",
    "02275",
    "Part of Wrangell-Petersburg became Wrangell City and Borough.",
    COUNTY_CHANGES_2000_URL,
    to_code_created=True,
  ),
  _edge(
    date(2008, 6, 1),
    "SPLIT",
    "02201",
    "02275",
    "Meyers Chuck area from Prince of Wales-Outer Ketchikan became Wrangell.",
    COUNTY_CHANGES_2000_URL,
  ),
  _edge(
    date(2007, 7, 1),
    "PART",
    "51199",
    "51700",
    "York County and Newport News city exchanged territory.",
    COUNTY_CHANGES_2000_URL,
    population=293,
  ),
  _edge(
    date(2007, 7, 1),
    "PART",
    "51700",
    "51199",
    "Newport News city and York County exchanged territory.",
    COUNTY_CHANGES_2000_URL,
    population=293,
  ),
  _edge(
    date(2013, 1, 3),
    "PART",
    "02105",
    "02195",
    "Part of Hoonah-Angoon became part of Petersburg Borough.",
    COUNTY_CHANGES_2010_URL,
    population=1,
  ),
  _edge(
    date(2013, 1, 3),
    "PART",
    "02198",
    "02195",
    "Part of Petersburg Census Area became part of Petersburg Borough.",
    COUNTY_CHANGES_2010_URL,
    population=613,
  ),
  _edge(
    date(2013, 7, 1),
    "MERGE",
    "51515",
    "51019",
    "Bedford city changed to town status and was added to Bedford County.",
    COUNTY_CHANGES_2010_URL,
    population=6222,
  ),
  _edge(
    date(2015, 5, 1),
    "RECODE",
    "46113",
    "46102",
    "Shannon County was renamed Oglala Lakota County without a territory change.",
    COUNTY_CHANGES_2010_URL,
    to_code_created=True,
  ),
  _edge(
    date(2015, 7, 1),
    "RECODE",
    "02270",
    "02158",
    "Wade Hampton Census Area was renamed Kusilvak without a territory change.",
    COUNTY_CHANGES_2010_URL,
    to_code_created=True,
  ),
  _edge(
    date(2019, 1, 2),
    "SPLIT",
    "02261",
    "02063",
    "Valdez-Cordova split to create Chugach Census Area.",
    COUNTY_CHANGES_2010_URL,
    to_code_created=True,
  ),
  _edge(
    date(2019, 1, 2),
    "SPLIT",
    "02261",
    "02066",
    "Valdez-Cordova split to create Copper River Census Area.",
    COUNTY_CHANGES_2010_URL,
    to_code_created=True,
  ),
]

# The Federal Register notice did not assign a calendar-day effective date.
# Census uses the new county-equivalents for data referenced to 2022 onward.
CONNECTICUT_REFERENCE_DATE = date(2022, 1, 1)

CONNECTICUT_REDEFINITIONS = [
  ("09001", "09120"),
  ("09001", "09140"),
  ("09001", "09190"),
  ("09003", "09110"),
  ("09003", "09140"),
  ("09003", "09160"),
  ("09005", "09140"),
  ("09005", "09160"),
  ("09005", "09190"),
  ("09007", "09130"),
  ("09009", "09140"),
  ("09009", "09170"),
  ("09011", "09130"),
  ("09011", "09150"),
  ("09011", "09180"),
  ("09013", "09110"),
  ("09013", "09150"),
  ("09015", "09150"),
  ("09015", "09180"),
]

CONNECTICUT_CREATION_SOURCES = {
  "09120": "09001",
  "09140": "09001",
  "09190": "09001",
  "09110": "09003",
  "09160": "09003",
  "09130": "09007",
  "09170": "09009",
  "09150": "09011",
  "09180": "09011",
}

COUNTY_CHANGES.extend(
  _edge(
    CONNECTICUT_REFERENCE_DATE,
    "REDEFINE",
    from_code,
    to_code,
    "Connecticut county-equivalent system replaced by planning regions.",
    CONNECTICUT_CROSSWALK_URL,
    to_code_created=CONNECTICUT_CREATION_SOURCES[to_code] == from_code,
  )
  for from_code, to_code in CONNECTICUT_REDEFINITIONS
)

PRE_TIGER_COUNTY_CODES = {
  "02231",  # Skagway-Yakutat-Angoon Census Area
  "12025",  # Dade County
  "30113",  # Yellowstone National Park
  "51780",  # South Boston city
}
