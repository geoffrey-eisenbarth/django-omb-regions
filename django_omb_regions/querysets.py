from datetime import date
from typing import TYPE_CHECKING, Any

from django.db.models import Q, QuerySet

from .enums import DelineationBulletin

if TYPE_CHECKING:
  from .models import County, CountyChange, Region


class CountyQuerySet[R = "County"](QuerySet["County", R]):
  """County units filtered by their official validity interval."""

  def as_of(self, day: date) -> CountyQuerySet[R]:
    return self.filter(
      Q(valid_from__isnull=True) | Q(valid_from__lte=day),
      Q(valid_to__isnull=True) | Q(valid_to__gt=day),
    )

  def for_reference_year(self, year: int) -> CountyQuerySet[R]:
    return self.as_of(date(year, 1, 1))


class CountyChangeQuerySet[R = "CountyChange"](QuerySet["CountyChange", R]):
  """County change edges with predecessor, successor and recode lookups."""

  def successors(self, code: str) -> CountyChangeQuerySet[R]:
    return self.filter(from_code=code)

  def predecessors(self, code: str) -> CountyChangeQuerySet[R]:
    return self.filter(to_code=code)

  def recodes(self) -> dict[str, str]:
    return dict(self.filter(kind="RECODE").values_list("from_code", "to_code"))


class RegionQuerySet[R = "Region"](QuerySet["Region", R]):
  """Region queryset with explicit delineation-aware filters.

  ``current`` keeps rows on the active OMB delineation bulletin; ``static``
  keeps rows that carry no bulletin (the custom categories OMB does not
  delineate, stored as ``NA``), as opposed to the metro categories
  (CSA/MSA/MDIV/MIC) versioned per bulletin; ``current_or_static`` unions
  both. Each accepts extra ``filter`` kwargs so call sites stay terse.
  """

  def current(self, **kwargs: Any) -> RegionQuerySet[R]:
    return self.filter(delineation_bulletin=DelineationBulletin.get_current(), **kwargs)

  def static(self, **kwargs: Any) -> RegionQuerySet[R]:
    return self.filter(delineation_bulletin=DelineationBulletin.NA, **kwargs)

  def current_or_static(self, **kwargs: Any) -> RegionQuerySet[R]:
    bulletins = [DelineationBulletin.get_current(), DelineationBulletin.NA]
    return self.filter(delineation_bulletin__in=bulletins, **kwargs)
