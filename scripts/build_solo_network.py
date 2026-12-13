"""Build the Batik Solo Trans (BST) Halte & Koridor network JSON from OpenStreetMap via OSMnx."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
import osmnx as ox
import requests

# 22 main Batik Solo Trans (BST) bus stops & transit hubs across Solo Raya
BST_HALTE_LOCATIONS: list[dict[str, Any]] = [
    {
        "id": "H01",
        "name": "Halte Terminal Kartasura",
        "description": "Hub ujung barat BST (Koridor 1, 3, 4, 5)",
        "lat": -7.5559,
        "lon": 110.7426,
        "corridors": ["K1", "K3", "K4", "K5"],
    },
    {
        "id": "H02",
        "name": "Halte UMS / Pabelan",
        "description": "Kampus UMS & gerbang barat Solo (Koridor 1, 3, 4, 5)",
        "lat": -7.5549,
        "lon": 110.7711,
        "corridors": ["K1", "K3", "K4", "K5"],
    },
    {
        "id": "H03",
        "name": "Halte Kleco",
        "description": "Simpang Kleco Jl. Slamet Riyadi (Koridor 1, 3)",
        "lat": -7.5579,
        "lon": 110.7859,
        "corridors": ["K1", "K3"],
    },
    {
        "id": "H04",
        "name": "Halte Sub Terminal Kerten",
        "description": "Titik awal/transit K2 & lintasan K1",
        "lat": -7.5604,
        "lon": 110.7938,
        "corridors": ["K1", "K2"],
    },
    {
        "id": "H05",
        "name": "Halte Stasiun Purwosari",
        "description": "Integrasi Stasiun Purwosari (Koridor 1, 5)",
        "lat": -7.5634,
        "lon": 110.7995,
        "corridors": ["K1", "K5"],
    },
    {
        "id": "H06",
        "name": "Halte Stadion Manahan",
        "description": "Kawasan Stadion Manahan & Jl. Adi Sucipto (Koridor 2, 4, 5)",
        "lat": -7.5576,
        "lon": 110.8058,
        "corridors": ["K2", "K4", "K5"],
    },
    {
        "id": "H07",
        "name": "Halte Gendengan",
        "description": "Halte transit Jl. Slamet Riyadi - Dr. Moewardi (K1, K2, K5)",
        "lat": -7.5651,
        "lon": 110.8099,
        "corridors": ["K1", "K2", "K5"],
    },
    {
        "id": "H08",
        "name": "Halte Solo Paragon",
        "description": "Kawasan Solo Paragon Mall & Mangkubumen (Koridor 2)",
        "lat": -7.5595,
        "lon": 110.8157,
        "corridors": ["K2"],
    },
    {
        "id": "H09",
        "name": "Halte Sriwedari",
        "description": "Taman Sriwedari / Solo Grand Mall (Koridor 1, 5)",
        "lat": -7.5681,
        "lon": 110.8151,
        "corridors": ["K1", "K5"],
    },
    {
        "id": "H10",
        "name": "Halte Pasar Jongke / Laweyan",
        "description": "Koridor selatan Laweyan Jl. Dr. Radjiman (Koridor 3)",
        "lat": -7.5738,
        "lon": 110.7958,
        "corridors": ["K3"],
    },
    {
        "id": "H11",
        "name": "Halte Terminal Tirtonadi",
        "description": "Hub utara Terminal Bus Tirtonadi (Koridor 4, 6)",
        "lat": -7.5508,
        "lon": 110.8183,
        "corridors": ["K4", "K6"],
    },
    {
        "id": "H12",
        "name": "Halte Stasiun Solo Balapan",
        "description": "Integrasi Stasiun Solo Balapan (Koridor 2, 6)",
        "lat": -7.5574,
        "lon": 110.8219,
        "corridors": ["K2", "K6"],
    },
    {
        "id": "H13",
        "name": "Halte Ngarsopuro / Mangkunegaran",
        "description": "Kawasan Pura Mangkunegaran & Jl. Gajahmada (Koridor 6)",
        "lat": -7.5661,
        "lon": 110.8215,
        "corridors": ["K6"],
    },
    {
        "id": "H14",
        "name": "Halte Nonongan / Coyudan",
        "description": "Hub transit pusat kota Jl. Slamet Riyadi - Yos Sudarso (K1, K3, K5)",
        "lat": -7.5729,
        "lon": 110.8236,
        "corridors": ["K1", "K3", "K5"],
    },
    {
        "id": "H15",
        "name": "Halte Pasar Klewer",
        "description": "Kawasan Pasar Klewer & Keraton Kasunanan (Koridor 3, 6)",
        "lat": -7.5754,
        "lon": 110.8276,
        "corridors": ["K3", "K6"],
    },
    {
        "id": "H16",
        "name": "Halte Bundaran Gladag",
        "description": "Hub utama pusat Kota Solo (Koridor 1, 3, 5, 6)",
        "lat": -7.5707,
        "lon": 110.8299,
        "corridors": ["K1", "K3", "K5", "K6"],
    },
    {
        "id": "H17",
        "name": "Halte Pasar Gede / Balai Kota",
        "description": "Pasar Gede & Balai Kota Surakarta (Koridor 1, 3, 5)",
        "lat": -7.5693,
        "lon": 110.8313,
        "corridors": ["K1", "K3", "K5"],
    },
    {
        "id": "H18",
        "name": "Halte Gemblegan / Veteran",
        "description": "Simpang Gemblegan koridor selatan (Koridor 3, 5, 6)",
        "lat": -7.5837,
        "lon": 110.8200,
        "corridors": ["K3", "K5", "K6"],
    },
    {
        "id": "H19",
        "name": "Halte Solo Baru (The Park)",
        "description": "Hub ujung selatan Solo Baru Sukoharjo (Koridor 6)",
        "lat": -7.6001,
        "lon": 110.8165,
        "corridors": ["K6"],
    },
    {
        "id": "H20",
        "name": "Halte Panggung / RS Moewardi",
        "description": "Hub timur Jebres & RS Dr. Moewardi (Koridor 1, 2, 3, 4)",
        "lat": -7.5597,
        "lon": 110.8414,
        "corridors": ["K1", "K2", "K3", "K4"],
    },
    {
        "id": "H21",
        "name": "Halte Kampus UNS / Jurug",
        "description": "Gerbang timur Kampus UNS & Taman Jurug (Koridor 1, 2, 4)",
        "lat": -7.5558,
        "lon": 110.8547,
        "corridors": ["K1", "K2", "K4"],
    },
    {
        "id": "H22",
        "name": "Halte Terminal Palur",
        "description": "Hub ujung timur Terminal Palur (Koridor 1, 2, 4)",
        "lat": -7.5646,
        "lon": 110.8730,
        "corridors": ["K1", "K2", "K4"],
    },
]

# 36 BST corridor segments connecting consecutive/transit halte along Solo Raya roads
BST_SEGMENTS: list[tuple[str, str, str, list[str], str]] = [
    ("E01", "H01", "H02", ["K1", "K3", "K5"], "Jl. Ahmad Yani (Kartasura - UMS)"),
    ("E02", "H01", "H06", ["K4"], "Jl. Adi Soemarmo - Colomadu - Manahan"),
    ("E03", "H02", "H03", ["K1", "K3"], "Jl. Slamet Riyadi (Pabelan - Kleco)"),
    ("E04", "H02", "H06", ["K4", "K5"], "Jl. Adi Sucipto (Pabelan - Manahan)"),
    ("E05", "H03", "H04", ["K1"], "Jl. Slamet Riyadi (Kleco - Kerten)"),
    ("E06", "H03", "H10", ["K3"], "Jl. Agus Salim - Jl. Dr. Radjiman (Laweyan)"),
    ("E07", "H04", "H05", ["K1"], "Jl. Slamet Riyadi (Kerten - Purwosari)"),
    ("E08", "H04", "H06", ["K2"], "Jl. Prof. Dr. Soeharso (Kerten - Manahan)"),
    ("E09", "H04", "H07", ["K2"], "Jl. Dr. Moewardi (Kerten - Gendengan)"),
    ("E10", "H05", "H07", ["K1", "K5"], "Jl. Slamet Riyadi (Purwosari - Gendengan)"),
    ("E11", "H05", "H10", ["K3"], "Jl. Perintis Kemerdekaan - Jongke"),
    ("E12", "H06", "H07", ["K5"], "Jl. Dr. Moewardi (Manahan - Gendengan)"),
    ("E13", "H06", "H08", ["K2"], "Jl. Adi Sucipto - Jl. MT Haryono"),
    ("E14", "H06", "H11", ["K4"], "Jl. Ahmad Yani (Manahan - Tirtonadi)"),
    ("E15", "H07", "H08", ["K2"], "Jl. Dr. Moewardi - Solo Paragon"),
    ("E16", "H07", "H09", ["K1", "K5"], "Jl. Slamet Riyadi (Gendengan - Sriwedari)"),
    ("E17", "H08", "H12", ["K2"], "Jl. Yosodipuro - Jl. Gajahmada (Balapan)"),
    ("E18", "H08", "H13", ["K2", "K6"], "Jl. Yosodipuro - Ngarsopuro"),
    ("E19", "H09", "H13", ["K1", "K6"], "Jl. Diponegoro - Ngarsopuro"),
    ("E20", "H09", "H14", ["K1", "K5"], "Jl. Slamet Riyadi (Sriwedari - Nonongan)"),
    ("E21", "H10", "H14", ["K3"], "Jl. Dr. Radjiman (Laweyan - Coyudan)"),
    ("E22", "H10", "H18", ["K3"], "Jl. Baron - Jl. Veteran (Laweyan - Gemblegan)"),
    ("E23", "H11", "H12", ["K4", "K6"], "Jl. Ahmad Yani - Jl. S. Parman (Tirtonadi - Balapan)"),
    ("E24", "H11", "H20", ["K4"], "Jl. Tentara Pelajar (Tirtonadi - Panggung)"),
    ("E25", "H12", "H13", ["K6"], "Jl. Gajahmada (Solo Balapan - Ngarsopuro)"),
    ("E26", "H12", "H20", ["K2"], "Jl. Monginsidi - Jl. Kolonel Sutarto (Panggung)"),
    ("E27", "H13", "H16", ["K6"], "Jl. Ronggowarsito - Gladag"),
    ("E28", "H14", "H15", ["K3"], "Jl. Yos Sudarso - Pasar Klewer"),
    ("E29", "H14", "H16", ["K1"], "Jl. Slamet Riyadi (Nonongan - Gladag)"),
    ("E30", "H14", "H18", ["K5"], "Jl. Yos Sudarso (Nonongan - Gemblegan)"),
    ("E31", "H15", "H16", ["K3", "K6"], "Jl. Pakoe Boewono - Alun-Alun Utara - Gladag"),
    ("E32", "H15", "H18", ["K3", "K6"], "Jl. Veteran (Klewer - Gemblegan)"),
    ("E33", "H16", "H17", ["K1", "K3", "K5"], "Jl. Jenderal Sudirman (Gladag - Pasar Gede)"),
    ("E34", "H17", "H20", ["K1", "K3"], "Jl. Urip Sumoharjo - Jl. Kolonel Sutarto (Jebres)"),
    ("E35", "H17", "H21", ["K1", "K3"], "Jl. Juanda - Pucangsawit - UNS"),
    ("E36", "H18", "H19", ["K6"], "Jl. Ir. Soekarno (Gemblegan - Solo Baru)"),
    ("E37", "H20", "H21", ["K1", "K2", "K4"], "Jl. Ir. Sutami (RS Moewardi - UNS / Jurug)"),
    ("E38", "H21", "H22", ["K1", "K2", "K4"], "Jl. Raya Palur (Jurug - Terminal Palur)"),
]

OVERPASS_QUERY = (
    '[out:xml][timeout:30];'
    '(way["highway"~"trunk|primary|secondary|tertiary|unclassified|'
    'trunk_link|primary_link|secondary_link|tertiary_link"]'
    '(-7.606,110.736,-7.542,110.879);>;);out meta;'
)
OVERPASS_MIRRORS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]


def _ensure_solo_osm_xml(osm_path: Path) -> Path:
    if osm_path.exists() and osm_path.stat().st_size > 50_000:
        return osm_path
    osm_path.parent.mkdir(parents=True, exist_ok=True)
    for url in OVERPASS_MIRRORS:
        try:
            print(f"Mengunduh data OSM Solo Raya dari {url}...", flush=True)
            resp = requests.post(url, data={"data": OVERPASS_QUERY}, timeout=35)
            if resp.status_code == 200 and len(resp.content) > 50_000:
                osm_path.write_bytes(resp.content)
                return osm_path
        except requests.RequestException:
            continue
    raise RuntimeError("Gagal mengunduh data OpenStreetMap Solo Raya dari mirror Overpass.")


def _find_nearest_node(graph: nx.MultiGraph, lat: float, lon: float) -> int:
    """Finds the nearest OSM node ID using great-circle distance."""
    best_node = -1
    best_dist = float("inf")
    for node_id, data in graph.nodes(data=True):
        dist = ox.distance.great_circle(lat, lon, float(data["y"]), float(data["x"]))
        if dist < best_dist:
            best_dist = dist
            best_node = int(node_id)
    return best_node


def _extract_segment_geometry_and_names(
    graph: nx.MultiGraph,
    node_path: list[int],
) -> tuple[float, list[list[float]], list[str]]:
    total_meters = 0.0
    coords: list[list[float]] = []
    road_names: list[str] = []

    for idx in range(len(node_path) - 1):
        u = node_path[idx]
        v = node_path[idx + 1]
        edge_dict = graph.get_edge_data(u, v)
        best_key = min(edge_dict, key=lambda k: edge_dict[k].get("length", float("inf")))
        data = edge_dict[best_key]

        total_meters += float(data.get("length", 0.0))

        raw_name = data.get("name")
        if isinstance(raw_name, list):
            for n in raw_name:
                if n and n not in road_names:
                    road_names.append(str(n))
        elif raw_name and str(raw_name) not in road_names:
            road_names.append(str(raw_name))

        u_lat = float(graph.nodes[u]["y"])
        u_lon = float(graph.nodes[u]["x"])
        v_lat = float(graph.nodes[v]["y"])
        v_lon = float(graph.nodes[v]["x"])

        geom = data.get("geometry")
        if geom is not None:
            pts = [(float(y), float(x)) for x, y in geom.coords]
            dist_start_u = (pts[0][0] - u_lat) ** 2 + (pts[0][1] - u_lon) ** 2
            dist_end_u = (pts[-1][0] - u_lat) ** 2 + (pts[-1][1] - u_lon) ** 2
            if dist_end_u < dist_start_u:
                pts.reverse()
        else:
            pts = [(u_lat, u_lon), (v_lat, v_lon)]

        for pt in pts:
            rounded = [round(pt[0], 6), round(pt[1], 6)]
            if not coords or coords[-1] != rounded:
                coords.append(rounded)

    return total_meters, coords, road_names


def build_bst_network(output_path: Path) -> dict[str, Any]:
    """Loads Solo Raya OSM road graph via OSMnx and exports Batik Solo Trans network.json."""
    osm_xml_path = _ensure_solo_osm_xml(output_path.parent / "solo_roads.osm")
    print(f"Memuat graf jalan asli Solo Raya dari {osm_xml_path} via OSMnx...", flush=True)
    G = ox.graph_from_xml(osm_xml_path, simplify=True)
    G_undir = G.to_undirected()

    largest_cc = max(nx.connected_components(G_undir), key=len)
    G_undir = G_undir.subgraph(largest_cc).copy()

    osm_node_map: dict[str, int] = {}
    locations_out: list[dict[str, Any]] = []

    for loc in BST_HALTE_LOCATIONS:
        nearest_osm_node = _find_nearest_node(G_undir, loc["lat"], loc["lon"])
        osm_node_map[loc["id"]] = nearest_osm_node
        snapped_lat = round(float(G_undir.nodes[nearest_osm_node]["y"]), 6)
        snapped_lon = round(float(G_undir.nodes[nearest_osm_node]["x"]), 6)
        locations_out.append(
            {
                "id": loc["id"],
                "name": loc["name"],
                "description": loc["description"],
                "lat": snapped_lat,
                "lon": snapped_lon,
                "corridors": loc["corridors"],
                "osm_node_id": nearest_osm_node,
            }
        )

    edges_out: list[dict[str, Any]] = []
    for edge_id, src, dst, corridors, fallback_name in BST_SEGMENTS:
        u_osm = osm_node_map[src]
        v_osm = osm_node_map[dst]
        node_path = nx.shortest_path(G_undir, u_osm, v_osm, weight="length")
        meters, coords, osm_names = _extract_segment_geometry_and_names(G_undir, node_path)
        weight_km = round(meters / 1000.0, 2)
        if weight_km <= 0:
            weight_km = 0.1

        display_road = ", ".join(osm_names[:2]) if osm_names else fallback_name
        edges_out.append(
            {
                "id": edge_id,
                "source": src,
                "target": dst,
                "weight": weight_km,
                "unit": "km",
                "is_active": True,
                "is_directed": False,
                "corridors": corridors,
                "road_name": f"{fallback_name} ({display_road})" if osm_names else fallback_name,
                "geometry": coords,
            }
        )

    dataset = {
        "study_area": "Jaringan Halte & Koridor Batik Solo Trans (BST) — Solo Raya",
        "data_source": (
            "Rute Koridor 1-6 Batik Solo Trans (Dishub Surakarta / Wikipedia) & "
            "Jarak Jalan Asli OpenStreetMap via OSMnx"
        ),
        "weight_unit": "km",
        "directed": False,
        "notes": (
            "22 simpul merupakan halte utama & halte transit Batik Solo Trans (BST). "
            "38 sisi merupakan segmen koridor BST K1-K6 dengan bobot jarak jalan nyata (km) "
            "dan geometri rute asli dari OpenStreetMap."
        ),
        "locations": locations_out,
        "edges": edges_out,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as fh:
        json.dump(dataset, fh, indent=2, ensure_ascii=False)

    print(
        f"Selesai! Dataset BST tersimpan di {output_path} "
        f"({len(locations_out)} halte, {len(edges_out)} segmen koridor)."
    )
    return dataset


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    build_bst_network(project_root / "data" / "network.json")
