from django.contrib.gis.db import models
from django.contrib.gis.db.models import Union
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.utils.translation import gettext_lazy as _

from .enums import DelineationBulletin, RegionCategory, region_category_choices
from .querysets import CountyChangeQuerySet, CountyQuerySet, RegionQuerySet

WGS_SRID = 4326  # World Geodetic System 1984
AREA_SRID = 2163  # US National Atlas Equal Area
SQ_M_TO_SQ_MI = 3.86102159e-7


class State(models.Model):
  fips2 = models.CharField(
    max_length=2,
    unique=True,
    verbose_name=_("FIPS State Code"),
  )
  code = models.CharField(
    max_length=5,
    unique=True,
    verbose_name=_("Region Code"),
  )
  name = models.CharField(
    max_length=255,
    unique=True,
    verbose_name=_("Name"),
  )
  postal_code = models.CharField(
    max_length=2,
    unique=True,
    verbose_name=_("Postal Code"),
  )
  shape = models.MultiPolygonField(
    srid=WGS_SRID,
    spatial_index=True,
    verbose_name=_("Border"),
  )
  sq_miles = models.FloatField(
    verbose_name=_("Square Miles"),
  )

  class Meta:
    ordering = ["code"]
    verbose_name = _("State")
    verbose_name_plural = _("States")

  def __str__(self) -> str:
    return f"[FIPS {self.fips2}] {self.name}"

  def set_sq_miles(self, save: bool = False) -> None:
    projected = self.shape.transform(AREA_SRID, clone=True)
    self.sq_miles = projected.area * SQ_M_TO_SQ_MI
    if save:
      self.save()


class County(models.Model):
  code = models.CharField(
    max_length=5,
    unique=True,
    verbose_name=_("Region Code"),
  )
  fips2 = models.CharField(
    max_length=2,
    verbose_name=_("FIPS State Code"),
  )
  fips3 = models.CharField(
    max_length=3,
    verbose_name=_("FIPS County Code"),
  )
  name = models.CharField(
    max_length=255,
    verbose_name=_("Name"),
  )
  postal_code = models.CharField(
    max_length=2,
    verbose_name=_("Postal Code"),
  )
  shape = models.MultiPolygonField(
    srid=WGS_SRID,
    spatial_index=True,
    verbose_name=_("Border"),
  )
  sq_miles = models.FloatField(
    verbose_name=_("Square Miles"),
  )
  state = models.ForeignKey(
    State,
    on_delete=models.CASCADE,
    related_name="counties",
    verbose_name=_("State"),
  )
  valid_from = models.DateField(
    null=True,
    blank=True,
    verbose_name=_("Valid From"),
    help_text=_("Inclusive effective date; blank means before tracked history."),
  )
  valid_to = models.DateField(
    null=True,
    blank=True,
    verbose_name=_("Valid To"),
    help_text=_("Exclusive effective date; blank means still current."),
  )

  objects = CountyQuerySet.as_manager()

  class Meta:
    ordering = ["code"]
    verbose_name = _("County")
    verbose_name_plural = _("Counties")

    constraints = [
      models.UniqueConstraint(
        name="django_omb_regions_county_unique_fips",
        fields=["fips2", "fips3"],
      ),
    ]

  def __str__(self) -> str:
    return f"[FIPS {self.code}] {self.name}"

  def set_sq_miles(self, save: bool = False) -> None:
    projected = self.shape.transform(AREA_SRID, clone=True)
    self.sq_miles = projected.area * SQ_M_TO_SQ_MI
    if save:
      self.save()


class CountyChange(models.Model):
  class Kind(models.TextChoices):
    RECODE = "RECODE", _("Same territory, new code")
    MERGE = "MERGE", _("Unit ceased; territory added to successor")
    SPLIT = "SPLIT", _("Unit ceased; territory divided among successors")
    PART = "PART", _("Continuing unit transferred part of its territory")
    REDEFINE = "REDEFINE", _("State county-equivalent system replaced")

  effective_date = models.DateField(verbose_name=_("Effective Date"))
  kind = models.CharField(
    max_length=10,
    choices=Kind.choices,
    verbose_name=_("Change Type"),
  )
  from_code = models.CharField(max_length=5, verbose_name=_("From County Code"))
  to_code = models.CharField(max_length=5, verbose_name=_("To County Code"))
  population = models.IntegerField(
    null=True,
    blank=True,
    verbose_name=_("Population Transferred"),
  )
  description = models.TextField(verbose_name=_("Description"))
  source_url = models.URLField(max_length=500, verbose_name=_("Source URL"))
  to_code_created = models.BooleanField(
    default=False,
    verbose_name=_("Creates Destination Unit"),
    help_text=_(
      "Marks an incoming edge that establishes a new county-equivalent code, "
      "including units created from multiple parts."
    ),
  )

  objects = CountyChangeQuerySet.as_manager()

  class Meta:
    ordering = ["effective_date", "from_code", "to_code"]
    verbose_name = _("County Change")
    verbose_name_plural = _("County Changes")

    constraints = [
      models.UniqueConstraint(
        name="django_omb_regions_countychange_unique_edge",
        fields=["effective_date", "kind", "from_code", "to_code"],
      ),
    ]

  def __str__(self) -> str:
    return f"[{self.kind} {self.effective_date}] {self.from_code} -> {self.to_code}"


class Region(models.Model):
  Category = RegionCategory
  DelineationBulletin = DelineationBulletin

  category = models.CharField(
    max_length=20,
    choices=region_category_choices,
    verbose_name=_("Category"),
  )
  name = models.CharField(
    max_length=255,
    verbose_name=_("Name"),
  )
  code = models.CharField(
    max_length=10,
    verbose_name=_("Reference Code"),
  )
  postal_code = models.CharField(
    max_length=20,
    verbose_name=_("Postal Code"),
  )
  delineation_bulletin = models.CharField(
    max_length=5,
    choices=DelineationBulletin.choices,
    db_index=True,
    verbose_name=_("Delineation Bulletin"),
  )
  counties = models.ManyToManyField(
    County,
    related_name="regions",
    verbose_name=_("Counties"),
  )
  shape = models.MultiPolygonField(
    srid=WGS_SRID,
    spatial_index=True,
    verbose_name=_("Border"),
  )
  sq_miles = models.FloatField(
    verbose_name=_("Square Miles"),
  )

  objects = RegionQuerySet.as_manager()

  class Meta:
    ordering = ["category", "code", "-delineation_bulletin"]
    verbose_name = _("Region")
    verbose_name_plural = _("Regions")

    constraints = [
      models.UniqueConstraint(
        name="django_omb_regions_region_unique_delineation",
        fields=["code", "delineation_bulletin"],
      ),
    ]

  def __str__(self) -> str:
    return f"[{self.category} {self.code}] {self.name}"

  def set_sq_miles(self, save: bool = False) -> None:
    if self.shape is None:
      raise ValueError(_("Cannot calculate sq_miles without a shape."))
    projected = self.shape.transform(AREA_SRID, clone=True)
    self.sq_miles = projected.area * SQ_M_TO_SQ_MI
    if save:
      self.save()

  def set_shape(
    self,
    counties: models.QuerySet[County] | None = None,
    save: bool = False,
  ) -> None:
    if counties is None:
      counties = self.counties.all()

    shape = counties.aggregate(shape=Union("shape"))["shape"]
    if shape is None:
      raise ValueError(_("Cannot set a shape without counties."))
    if isinstance(shape, Polygon):
      shape = MultiPolygon(shape, srid=shape.srid)
    elif not isinstance(shape, MultiPolygon):
      raise ValueError(
        _(f"Expected Polygon or MultiPolygon shape, got {shape.geom_type}.")
      )

    self.shape = shape
    if save:
      self.save()

  @property
  def is_metro(self) -> bool:
    return self.category in {
      self.Category.MSA,
      self.Category.MDIV,
      self.Category.MIC,
      self.Category.MSA_SP,
      self.Category.MDIV_SP,
      self.Category.MIC_SP,
    }
