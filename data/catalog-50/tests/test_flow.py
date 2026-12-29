import csv
import json
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from src.data import make_tiles
from src.review import gallery, summarize


@pytest.mark.parametrize("channels", [3, 4])
def test_export_and_review(tmp_path, channels):
    folder = tmp_path / "batches"
    path = tmp_path / "qgis.tif"
    image = np.random.default_rng(42).integers(1,255,(channels,640,1120),dtype="uint8")
    if channels == 4:
        image[3] = 255
        image[3,0,0] = 0
    with rasterio.open(path,"w",driver="GTiff",width=1120,height=640,crs="EPSG:32641",
                       transform=from_origin(520000,5650000,1,1),count=channels,dtype="uint8") as dst:
        dst.write(image)
    cat = tmp_path / "empty.json"
    cat.write_text('{"features":[]}')
    rows = make_tiles(path,"R01","sample",cat,folder)
    assert len(rows)==(2 if channels==3 else 1)
    batch = folder/"sample"
    gallery(batch)
    html = (batch/"review.html").read_text(encoding="utf-8")
    assert rows[0]["tile_id"] in html and "ROWS_JSON" not in html
    assert len(list((batch/"preview").glob("*.png"))) == len(rows)
    with (batch/"review.csv").open("w",newline="") as file:
        w = csv.writer(file)
        w.writerow(["tile_id","category"])
        for r in rows:
            w.writerow([r["tile_id"],"steppe"])
    assert not summarize([batch],tmp_path/"result")
    index = (tmp_path/"result"/"tiles.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(index)==len(rows)
    assert json.loads(index[0])["category"]=="steppe"

