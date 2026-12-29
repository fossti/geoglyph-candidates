import json

import pytest

from src.review import LABELS, summarize


def generate(folder,n,near=False):
    data = [dict(tile_id=str(i),crs="EPSG:32641",bounds=[i,i,i+1,i+1],sha256=str(i),
                 nearby_ids=["SYN"] if near else [],geoglyph_ids=[]) for i in range(n)]
    (folder/"index.jsonl").write_text("".join(json.dumps(r)+"\n" for r in data))
    (folder/"review.csv").write_text("tile_id,category\n"+"".join(
        f"{i},{list(LABELS)[i%5]}\n" for i in range(n)))


def test_limits(tmp_path):
    generate(tmp_path,299)
    assert not summarize([tmp_path],tmp_path)
    generate(tmp_path,300)
    assert summarize([tmp_path],tmp_path)
    with pytest.raises(ValueError):
        summarize([tmp_path,tmp_path],tmp_path)
    marks=tmp_path/"review.csv"
    marks.write_text(marks.read_text().replace("road","steppe"))
    assert not summarize([tmp_path],tmp_path)


def test_nearby(tmp_path):
    generate(tmp_path,1,near=True)
    with pytest.raises(ValueError):
        summarize([tmp_path],tmp_path)

