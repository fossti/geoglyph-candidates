import json
from pathlib import Path
from uuid import UUID

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform

from src.data import grid, nominal_gsd, utm, make_tiles
from scripts.catalog_check import validate


def test_catalog():
    fc = json.loads(Path("catalog/geoglyphs.geojson").read_text(encoding="utf-8-sig"))
    assert len(validate(fc)) >= 50


def test_grid():
    assert list(grid(1120,1120)) == [(0,0),(480,0),(0,480),(480,480)]
    assert not list(grid(639,700))
    assert nominal_gsd(50,17) == pytest.approx(.768, abs=.002)
    assert (utm(65,50),utm(66.2,50),utm(-75,-14)) == (32641,32642,32718)


def test_tiling(tmp_path):
    scene = tmp_path/"sample.tif"
    tf = from_origin(500000,5600000,1,1)
    with rasterio.open(scene, "w", driver="GTiff", width=1700, height=1700,
                       count=3, dtype="uint8", transform=tf, crs="EPSG:32641") as dst:
        dst.write(np.random.default_rng(42).integers(1,255,(3,1700,1700),dtype="uint8"))
    x,y = transform("EPSG:32641","EPSG:4326",[500850],[5599150])
    cat = tmp_path/"cat.geojson"
    cat.write_text(json.dumps({"features":[{"properties":{"id":"SYN","checked":True,"size_m":280},
        "geometry":{"coordinates":[x[0],y[0]]}}]}))
    rows = make_tiles(scene,"test","synthetic",cat,tmp_path/"batches")
    assert len(rows) >= 2
    assert len({r["tile_id"] for r in rows})==len(rows)
    positive = next(r for r in rows if r["mode"]=="center")
    assert positive["geoglyph_ids"] == ["SYN"]
    assert positive["category"] == "pending"
    UUID(positive["region_id"])
    UUID(positive["tile_id"])
    with rasterio.open(tmp_path/positive["path"]) as tile:
        assert tile.shape == (640,640) and tile.crs.to_epsg()==32641
        assert list(tile.bounds)==positive["bounds"]
        assert tile.transform*(320,320)==pytest.approx((500850,5599150),abs=1)
    with pytest.raises(FileExistsError):
        make_tiles(scene,"test","synthetic",cat,tmp_path/"batches")

