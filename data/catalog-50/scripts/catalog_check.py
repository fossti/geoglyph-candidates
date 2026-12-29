"""Проверка каталога. Только стандартная библиотека Python."""
import argparse
import csv
import json
from pathlib import Path

CAT = Path("catalog/geoglyphs.geojson")
TYPES = {"квадрат", "кольцо", "крест", "линия", "иное"}


def validate(doc):
    if doc.get("type") != "FeatureCollection" or not doc.get("features"):
        raise ValueError("Ожидается непустая FeatureCollection")
    ids, points = set(), set()
    for f in doc["features"]:
        p, g = f["properties"], f["geometry"]
        uid = p["id"]
        if not all(isinstance(p[key], str) and p[key].strip()
                   for key in ("id", "name", "region", "source")):
            raise ValueError(f"{uid}: пустая строка")
        if f["type"] != "Feature" or g["type"] != "Point" or p["type"] not in TYPES:
            raise ValueError(f"{uid}: тип объекта или геометрии")
        x, y = g["coordinates"]
        if not (-180 <= x <= 180 and -90 <= y <= 90):
            raise ValueError(f"{uid}: проверь долготу и широту")
        if uid in ids or (x, y) in points:
            raise ValueError(f"{uid}: повтор точки или кода")
        if type(p["checked"]) is not bool or type(p["size_m"]) not in (int, float) or not 0 < p["size_m"] < 100000:
            raise ValueError(f"{uid}: размер или checked")
        ids.add(uid)
        points.add((x, y))
    return ids


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", type=Path, help="Сохранённый журнал CSV после просмотра")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    doc = json.loads(CAT.read_text(encoding="utf-8-sig"))
    ids = validate(doc)
    rows = {f["properties"]["id"]: f for f in doc["features"]}
    if args.apply:
        with args.apply.open(encoding="utf-8-sig", newline="") as file:
            table = list(csv.DictReader(file, delimiter=";"))
        if len(table) != len(ids) or {r["id"] for r in table} != ids:
            raise ValueError("Не совпадают ID в журнале и каталоге")
        for r in table:
            f = rows[r["id"]]
            p = f["properties"]
            state = r["result"].strip().lower()
            if state not in ("да", "нет", ""):
                raise ValueError("result допускает да, нет или пустую ячейку")
            if state and not r["note"].strip():
                raise ValueError(f"{p['id']}: укажите снимок и результат осмотра")
            if bool(r["new_lon"]) != bool(r["new_lat"]):
                raise ValueError("Задайте обе исправленные координаты")
            if r["new_lon"]:
                if not state:
                    raise ValueError("Укажите результат сверки исправленной точки")
                f["geometry"]["coordinates"] = [float(r[k].replace(",", ".")) for k in ("new_lon", "new_lat")]
            p["checked"] = state == "да"
            p["verification"] = r["note"].strip() or "требуется проверка в QGIS"
        validate(doc)
        out = Path("data/catalog_checked.geojson")
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Результат:", out)
    count = sum(f["properties"]["checked"] for f in rows.values())
    print(f"Точек: {len(ids)}, подтверждено визуально: {count}, осталось: {len(ids)-count}")
    if args.strict and (len(ids) < 50 or count != len(ids)):
        raise SystemExit("Проверка КТ: нужно минимум 50 записей и подтверждение каждой точки.")


if __name__ == "__main__":
    main()
