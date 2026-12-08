"""Census geography for New York: tracts, school districts, point-in-polygon.

Sources (no API key needed):
  Census TIGER/Line 2023 shapefiles, www2.census.gov/geo/tiger/TIGER2023/
    TRACT/tl_2023_36_tract.zip   census tracts, New York State
    UNSD/tl_2023_36_unsd.zip     unified school districts (incl. New York City, GEOID 3620580)
    ELSD/tl_2023_36_elsd.zip     elementary school districts (a handful of NY districts)
  NYC community school districts, data.cityofnewyork.us dataset 8ugf-3d8u (map overlay only:
  for state aid, New York City is ONE district).

Downloads are cached in data/raw/ (gitignored). Processed, committed outputs are small:
simplified GeoJSON for the site, written by build_money.
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import requests
import shapefile  # pyshp
from shapely import STRtree
from shapely.geometry import MultiPolygon, Point, Polygon, mapping, shape
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

TIGER = "https://www2.census.gov/geo/tiger/TIGER2023/{layer}/tl_2023_36_{suffix}.zip"
LAYERS = {"tract": ("TRACT", "tract"), "unsd": ("UNSD", "unsd"), "elsd": ("ELSD", "elsd")}
NYC_CSD_URL = "https://data.cityofnewyork.us/api/geospatial/8ugf-3d8u?method=export&format=GeoJSON"

NY_STATE_FIPS = "36"
# Bronx, Kings (Brooklyn), New York (Manhattan), Queens, Richmond (Staten Island)
NYC_COUNTIES = {"005": "Bronx", "047": "Brooklyn", "061": "Manhattan", "081": "Queens", "085": "Staten Island"}
NYC_DISTRICT_GEOID = "3620580"


def download(url: str, name: str, refresh: bool = False) -> bytes:
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / name
    if path.exists() and not refresh:
        return path.read_bytes()
    r = requests.get(url, timeout=300)
    r.raise_for_status()
    path.write_bytes(r.content)
    return r.content


def read_shapefile_zip(data: bytes) -> list[tuple[dict, object]]:
    """[(attributes, shapely geometry)] from a zipped shapefile."""
    z = zipfile.ZipFile(io.BytesIO(data))
    base = next(n[:-4] for n in z.namelist() if n.endswith(".shp"))
    reader = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")),
                              dbf=io.BytesIO(z.read(base + ".dbf")),
                              shx=io.BytesIO(z.read(base + ".shx")))
    fields = [f[0] for f in reader.fields[1:]]
    out = []
    for sr in reader.iterShapeRecords():
        attrs = dict(zip(fields, sr.record))
        out.append((attrs, shape(sr.shape.__geo_interface__)))
    return out


def tiger(layer: str, refresh: bool = False) -> list[tuple[dict, object]]:
    folder, suffix = LAYERS[layer]
    data = download(TIGER.format(layer=folder, suffix=suffix), f"tl_2023_36_{suffix}.zip", refresh)
    return read_shapefile_zip(data)


def nyc_community_districts(refresh: bool = False) -> list[tuple[dict, object]]:
    gj = json.loads(download(NYC_CSD_URL, "nyc_school_districts.geojson", refresh))
    return [({"district": str(int(float(f["properties"]["schooldist"])))}, shape(f["geometry"]))
            for f in gj["features"]]


class PointIndex:
    """Assign points to the polygon containing them (first match; polygons should not overlap)."""

    def __init__(self, polygons: list[tuple[str, object]]):
        self.keys = [k for k, _ in polygons]
        self.geoms = [g for _, g in polygons]
        self.tree = STRtree(self.geoms)

    def lookup(self, lon: float, lat: float) -> str | None:
        if lon is None or lat is None or lon != lon or lat != lat:  # None or NaN
            return None
        p = Point(lon, lat)
        for i in self.tree.query(p, predicate="intersects"):
            return self.keys[int(i)]
        return None

    def lookup_many(self, lons, lats) -> list[str | None]:
        return [self.lookup(x, y) for x, y in zip(lons, lats)]


def _round_coords(obj, nd: int):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(obj[0], nd), round(obj[1], nd)]
        return [_round_coords(o, nd) for o in obj]
    return obj


def clockwise(g):
    """Exterior rings clockwise. D3's spherical geometry reads a counterclockwise ring
    (the GeoJSON RFC 7946 convention shapely writes) as 'the whole globe minus this shape'."""
    if isinstance(g, Polygon):
        return orient(g, sign=-1.0)
    if isinstance(g, MultiPolygon):
        return MultiPolygon([orient(p, sign=-1.0) for p in g.geoms])
    return g


def to_geojson(features: list[tuple[dict, object]], tolerance: float, nd: int = 5) -> dict:
    """Simplified, coordinate-rounded GeoJSON FeatureCollection (small enough for the site),
    exterior rings clockwise for D3."""
    out = []
    for props, geom in features:
        g = clockwise(geom.simplify(tolerance, preserve_topology=True))
        if g.is_empty:
            continue
        gm = mapping(g)
        out.append({"type": "Feature", "properties": props,
                    "geometry": {"type": gm["type"], "coordinates": _round_coords(gm["coordinates"], nd)}})
    return {"type": "FeatureCollection", "features": out}
