# County lifecycle: proposed change

## 1. Problem

`County` is unversioned. `sync_tiger` loads the requested TIGER year and then
adds any codes missing from the 2014, 2013 and 2000 county files, so the table
is the union of every county-equivalent in those files. It cannot answer
"which county units existed on date D", although the README describes the app
as "versioned US states, counties, and OMB regions".

Downstream consumers therefore hand-code county transitions. TPG currently
has four separate copies:

| Location | What it encodes |
|---|---|
| `sys/impute/adapters/geography.py:38` `get_census_counties` | Census economic products (EC/NES/CBP): AK 2007/2008/2019 splits, AK/SD recodes, CT planning regions, VA Bedford city/Clifton Forge, CO Broomfield |
| `sys/impute/adapters/bea.py:69` `_county_codes` | BEA units: same AK/CT transitions with different years, recodes restated |
| `sys/impute/adapters/qcew.py:141` `get_qcew_counties` | QCEW: Clifton Forge and Bedford city end dates |
| `etl/industry/importers/uscb.py:240-242` | CBP publishes all of DC as `11999` before 2004 |

A code retired before 2000 is missing from `County` altogether. CBP 2001
publishes Miami-Dade under its pre-1997 code `12025` (67,703 establishments,
5,980 stored rows). No ingested TIGER file contains `12025`, so consumers see
Miami-Dade as a missing county.

## 2. What county versioning would and would not fix

Official effective dates alone do not describe what a publisher used. Census
applies boundaries as of January 1 of the reference year, and individual
publishers then adopt changes on their own schedule:

| Change | Official effective date | Census reference year | Observed adoption |
|---|---|---|---|
| Dade `12025` -> Miami-Dade `12086` (recode) | 1997-07-22 | 1998 | CBP still uses `12025` in 2001, `12086` from 2002 |
| Clifton Forge `51560` merged into Alleghany `51005` | 2001-07-01 | 2002 | Census economic 2002; QCEW 2001 Q3; BEA restates history |
| Broomfield `08014` created | 2001-11-15 | 2002 | Census economic 2002 |
| Skagway-Hoonah-Angoon `02232` split | 2007-06-20 | 2008 | Census economic 2012; BEA 2008 |
| `02201`, `02280` split/renamed | 2008-05-19, 2008-06-01 | 2009 | Census economic 2012; BEA 2009 |
| Bedford city `51515` merged into Bedford `51019` | 2013-07-01 | 2014 | QCEW 2014; Census economic 2017 |
| Shannon `46113` -> Oglala Lakota `46102` (recode) | 2015-05-01 | 2016 | Census economic 2017; BEA restates history |
| Wade Hampton `02270` -> Kusilvak `02158` (recode) | 2015-07-01 | 2016 | Census economic 2017; BEA restates history |
| Valdez-Cordova `02261` split | 2019-01-02 | 2020 | Census economic 2022; BEA 2020 |
| CT counties -> planning regions | Federal Register notice published 2022-06-06 | 2022 | Census economic 2022; BEA 2024 |

So a lifecycle model in this library fixes part of the problem:

| Issue | Fixed by county lifecycle? | Owner |
|---|---|---|
| Which official units exist at a date | Yes | This library |
| Pure recodes (same territory, new code) | Yes, as an explicit relation | This library; normalizing values is the consumer's choice |
| Publisher adoption lag | No | Consumer dataset metadata |
| Publisher-only codes (`xx999`, CBP DC `11999`, BEA `519xx`/`15901` combinations) | No | Consumer dataset metadata |
| Code reuse with changed territory (`02195` Petersburg Census Area 2008, Petersburg Borough 2013) | Validity by code stays correct; shapes stay current-only | Document only |
| Historical shapes (Bedford County before 2013) | No | Out of scope (already documented) |
| Partial-county metro members (Sullivan/Crawford, MO) | No | Already documented approximation |

The library should own official facts; each consumer applies its own
publisher adoption on top. This keeps the library change modest.

## 3. Proposed change

### 3.1 Models

Add a change log of directed edges plus two derived validity fields on
`County`.

```python
class CountyChange(models.Model):
  class Kind(models.TextChoices):
    RECODE = "RECODE", "Same territory, new code"
    MERGE = "MERGE", "Unit ceased; territory added to successor"
    SPLIT = "SPLIT", "Unit ceased; territory divided among successors"
    PART = "PART", "Continuing unit transferred part of its territory"
    REDEFINE = "REDEFINE", "State county-equivalent system replaced"

  effective_date = models.DateField()
  kind = models.CharField(max_length=10, choices=Kind.choices)
  from_code = models.CharField(max_length=5)
  to_code = models.CharField(max_length=5)
  population = models.IntegerField(null=True, blank=True)
  description = models.TextField()
  source_url = models.URLField()

  class Meta:
    constraints = [
      models.UniqueConstraint(
        name="django_omb_regions_countychange_unique_edge",
        fields=["effective_date", "kind", "from_code", "to_code"],
      ),
    ]
```

- `from_code` and `to_code` are plain codes, not foreign keys, because a
  predecessor can predate every ingested TIGER file (`12025`, South Boston
  `51780`, Skagway-Yakutat-Angoon `02231`).
- One edge per predecessor/successor pair. Broomfield is four `PART` edges
  (`08001`, `08013`, `08059`, `08123` -> `08014`); `02232` is two `SPLIT`
  edges (-> `02230`, -> `02105`).
- `RECODE` is the only kind for which a consumer may safely relabel source
  values, because the territory is identical.
- Connecticut planning regions do not nest within the old counties, so it is a
  many-to-many `REDEFINE`, not a split.

Add to `County`:

```python
valid_from = models.DateField(null=True, blank=True)  # None: before tracked history
valid_to = models.DateField(null=True, blank=True)  # exclusive; None: current
```

Both are legal effective dates derived from `CountyChange` by the sync
command, not edited by hand.

### 3.2 Data source

Add a declarative module, `django_omb_regions/defs/county_changes.py`, in the
same style as `defs/census.py`. It is transcribed from Census's official
"Substantial Changes to Counties and County Equivalent Entities" pages, with
each entry citing its source URL:

- <https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.1990.html>
- <https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.2000.html>
- <https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.2010.html>
- <https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.January_2020.html>

Start at the 1990s, which covers `12025`. Leave out name-only corrections
(for example Doña Ana `35013`), because they change no code or territory.

### 3.3 Sync and self-check

Add a `sync_county_changes` command, run after `sync_tiger`, that:

1. Upserts `CountyChange` from the defs module.
2. Sets `County.valid_from`/`valid_to` from the edges that create, end or
   recode a unit.
3. Fails if an edge references a code that is missing from `County`, unless
   the code is declared as pre-TIGER (for example `12025`).
4. **Self-check:** for each TIGER county file the library ingests (2000, 2013,
   2014 and the requested year), the codes from
   `County.objects.for_reference_year(year)` must equal that file's GEOIDs
   exactly. Any mismatch raises `CommandError`. This checks both the
   transcription and the dates against Census's own files.

This command does not create `County` rows for codes retired before 2000.
If a consumer later needs one, a pure-recode predecessor can reuse its
successor's shape, since the territory is identical.

### 3.4 Query API

```python
County.objects.as_of(date)  # valid_from <= date < valid_to
County.objects.for_reference_year(year)  # as_of(January 1 of year), Census convention
CountyChange.objects.successors(code)  # outgoing edges
CountyChange.objects.predecessors(code)  # incoming edges
CountyChange.objects.recodes()  # {old_code: new_code} for RECODE
```

Existing `Region` APIs are unchanged.

### 3.5 Optional bulletin check

`sync_omb_regions` could warn when a bulletin's member county is not valid at
that bulletin's date. For example, it would flag a June 2003 membership that
references `02105`, which was created in 2007.

### 3.6 Migration

The migration is additive: two nullable `DateField`s on `County` and one new
table. It loses no data, and existing rows stay valid, with open-ended dates,
until `sync_county_changes` runs.

### 3.7 Out of scope

- Versioned county geometries.
- Publisher-specific codes and publisher adoption schedules.
- Changes before the 1990s. BEA restates history in current units, so the
  pre-2000 consumer need is limited to `12025` for now.

### 3.8 Suggested tests

- `as_of` and `for_reference_year` for Clifton Forge (present in 2001, absent in
  2002), Broomfield (absent in 2001, present in 2002), Bedford city (present in
  2013, absent in 2014) and the Connecticut transition.
- `recodes()` returns `12025 -> 12086`, `46113 -> 46102` and
  `02270 -> 02158`, and nothing for merges or splits.
- The TIGER self-check fails on a fixture with a deliberately wrong date.

## 4. Consumer follow-up (outside this library)

Once this ships, TPG can replace its hand-coded tables:

- **ETL dataset metadata:** a per-dataset county-unit method equal to
  `for_reference_year(...)`, plus that publisher's adoption offsets and
  publisher-only codes. Aliases such as CBP 2001 `12025 -> 12086` come from
  `RECODE` edges, together with the observed CBP lag.
- **`sys` adapters:** `get_census_counties`, `bea._county_codes` and
  `get_qcew_counties` become thin wrappers over that metadata.
- **ETL spiders and importers:** county watermark sets and state-filtered
  county selections, including the VA filters that currently drop `51515`,
  use the same source.

Until then, TPG handles the CBP 2001 Miami-Dade code as a CBP dataset alias
(alongside DC `11999`), with no dependency on this library.

## 5. Open questions

1. Should `valid_from`/`valid_to` be stored fields, as proposed, or computed
   from `CountyChange` at query time?
2. Which effective date should be recorded for Connecticut: the Federal
   Register notice date, or the first reference year Census applied it (2022)?
3. Should boundary-only changes between continuing units (for example York
   `51199` and Newport News `51700` in 2007) be recorded as `PART` edges,
   or only changes that create, end or recode a unit?
