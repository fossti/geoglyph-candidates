import json
import rasterio
import numpy as np
from rasterio.transform import from_bounds
from rasterio.warp import transform_bounds
from src.data import make_tiles


def test_web_mercator_and_bbox(tmp_path):
    extent = (65.0,50.0,65.04,50.03)
    b = transform_bounds("EPSG:4326","EPSG:3857",*extent)
    img = tmp_path/"mercator.tif"
    with rasterio.open(img,"w",driver="GTiff",width=1900,height=1900,crs="EPSG:3857",
                       transform=from_bounds(*b,1900,1900),count=3,dtype="uint8") as dst:
        dst.write(np.full((3,1900,1900),135,dtype="uint8"))
    cat = tmp_path/"empty.json"
    cat.write_text(json.dumps({"features":[]}))
    box=(65.004,50.004,65.036,50.026)
    rows=make_tiles(img,"R","S",cat,tmp_path/"batches",box,17)
    assert rows and rows[0]["crs"]=="EPSG:32641"
    assert 0.76 < rows[0]["nominal_gsd_m"] < 0.78
    for r in rows:
        a,b,c,d=r["bounds_wgs84"]
        assert box[0]<=a<c<=box[2] and box[1]<=b<d<=box[3]
