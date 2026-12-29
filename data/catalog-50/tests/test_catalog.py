from pathlib import Path
import json

import geopandas as gpd
import pytest

from scripts.catalog_check import validate


def test_read_catalog():
    fc = gpd.read_file("catalog/geoglyphs.geojson")
    assert fc.crs.to_epsg() == 4326
    assert len(fc) >= 50 and fc.id.is_unique
    assert fc.geometry.is_valid.all() and (fc.geom_type == "Point").all()
    assert fc.loc[fc.id=="TG001","geometry"].iloc[0].x > 60


def test_invalid_point():
    doc = json.loads(Path("catalog/geoglyphs.geojson").read_text(encoding="utf-8-sig"))
    doc["features"][0]["geometry"]["coordinates"] = [65,100]
    with pytest.raises(ValueError):
        validate(doc)
