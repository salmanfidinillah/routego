"""Graph data structures, adjacency list builder, and validation for ROUTEGO."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Location:
    """Represents a node (BST bus stop / halte) in the Solo transit network."""

    id: str
    name: str
    description: str = ""
    lat: float | None = None
    lon: float | None = None
    corridors: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class RouteEdge:
    """Represents a BST corridor segment (edge) connecting two halte."""

    id: str
    source: str
    target: str
    weight: float
    unit: str = "km"
    is_active: bool = True
    is_directed: bool = False
    road_name: str = ""
    corridors: tuple[str, ...] = field(default_factory=tuple)
    geometry: tuple[tuple[float, float], ...] = field(default_factory=tuple)


class RoadGraph:
    """Weighted graph backed by an adjacency list representation."""

    def __init__(
        self,
        locations: list[Location],
        edges: list[RouteEdge],
        weight_unit: str = "km",
        directed: bool = False,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.weight_unit = weight_unit.strip()
        self.directed = bool(directed)
        self.metadata = metadata or {}
        self.locations: dict[str, Location] = {}
        self.edges: dict[str, RouteEdge] = {}
        self._load_and_validate(locations, edges)

    def _load_and_validate(
        self,
        locations: list[Location],
        edges: list[RouteEdge],
    ) -> None:
        if not self.weight_unit:
            raise ValueError("Satuan bobot (weight_unit) tidak boleh kosong.")

        for loc in locations:
            if not loc.id or not loc.id.strip():
                raise ValueError("ID lokasi tidak boleh kosong.")
            if not loc.name or not loc.name.strip():
                raise ValueError(f"Nama lokasi untuk '{loc.id}' tidak boleh kosong.")
            if loc.id in self.locations:
                raise ValueError(f"Duplikat ID lokasi ditemukan: '{loc.id}'.")
            self.locations[loc.id] = loc

        for edge in edges:
            if not edge.id or not edge.id.strip():
                raise ValueError("ID sisi tidak boleh kosong.")
            if edge.id in self.edges:
                raise ValueError(f"Duplikat ID sisi ditemukan: '{edge.id}'.")
            if edge.source not in self.locations:
                raise ValueError(
                    f"Sisi '{edge.id}' memiliki source '{edge.source}' yang tidak terdaftar."
                )
            if edge.target not in self.locations:
                raise ValueError(
                    f"Sisi '{edge.id}' memiliki target '{edge.target}' yang tidak terdaftar."
                )
            if isinstance(edge.weight, bool) or not isinstance(edge.weight, (int, float)):
                raise ValueError(f"Bobot sisi '{edge.id}' harus berupa angka.")
            if edge.weight < 0:
                raise ValueError(
                    f"Bobot sisi '{edge.id}' bernilai negatif ({edge.weight}). "
                    "Dijkstra membutuhkan bobot non-negatif."
                )
            if edge.unit != self.weight_unit:
                raise ValueError(
                    f"Satuan bobot sisi '{edge.id}' ('{edge.unit}') tidak konsisten "
                    f"dengan satuan graf ('{self.weight_unit}')."
                )
            self.edges[edge.id] = edge

    def build_adjacency_list(
        self,
        closed_edge_ids: set[str] | None = None,
        include_inactive: bool = False,
    ) -> dict[str, list[tuple[str, float, str]]]:
        """Builds an adjacency list mapping node_id -> [(neighbor_id, weight, edge_id)]."""
        closed = closed_edge_ids or set()
        adj: dict[str, list[tuple[str, float, str]]] = {loc_id: [] for loc_id in self.locations}

        for edge in self.edges.values():
            if not include_inactive and (not edge.is_active or edge.id in closed):
                continue
            adj[edge.source].append((edge.target, float(edge.weight), edge.id))
            if not edge.is_directed:
                adj[edge.target].append((edge.source, float(edge.weight), edge.id))

        for loc_id in adj:
            adj[loc_id].sort(key=lambda item: (item[0], item[1], item[2]))
        return adj

    def validate_minimum_requirements(
        self,
        min_locations: int = 15,
        min_edges: int = 25,
    ) -> list[str]:
        """Checks academic dataset constraints and returns a list of violation messages."""
        errors: list[str] = []
        if len(self.locations) < min_locations:
            errors.append(
                f"Jumlah simpul ({len(self.locations)}) kurang dari minimal {min_locations}."
            )
        if len(self.edges) < min_edges:
            errors.append(
                f"Jumlah sisi ({len(self.edges)}) kurang dari minimal {min_edges}."
            )
        return errors

    def has_negative_weights(self) -> bool:
        """Returns True if any edge has a negative weight."""
        return any(edge.weight < 0 for edge in self.edges.values())

    def get_location_options(self) -> list[tuple[str, str]]:
        """Returns sorted (id, display_label) pairs for UI selectors."""
        return [
            (loc.id, f"{loc.id} — {loc.name}")
            for loc in sorted(self.locations.values(), key=lambda item: item.id)
        ]


def load_network_from_json(json_path: str | Path) -> RoadGraph:
    """Loads and validates a RoadGraph from a JSON dataset file."""
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f"File dataset tidak ditemukan: {path}")

    with path.open("r", encoding="utf-8") as fh:
        raw: dict[str, Any] = json.load(fh)

    weight_unit = str(raw.get("weight_unit", "km"))
    directed = bool(raw.get("directed", False))

    locations: list[Location] = []
    for item in raw.get("locations", []):
        locations.append(
            Location(
                id=str(item["id"]),
                name=str(item["name"]),
                description=str(item.get("description", "")),
                lat=float(item["lat"]) if item.get("lat") is not None else None,
                lon=float(item["lon"]) if item.get("lon") is not None else None,
                corridors=tuple(str(c) for c in item.get("corridors", [])),
            )
        )

    edges: list[RouteEdge] = []
    for item in raw.get("edges", []):
        raw_geom = item.get("geometry") or []
        geometry = tuple((float(pt[0]), float(pt[1])) for pt in raw_geom)
        edges.append(
            RouteEdge(
                id=str(item["id"]),
                source=str(item["source"]),
                target=str(item["target"]),
                weight=float(item["weight"]),
                unit=str(item.get("unit", weight_unit)),
                is_active=bool(item.get("is_active", True)),
                is_directed=bool(item.get("is_directed", directed)),
                road_name=str(item.get("road_name", "")),
                corridors=tuple(str(c) for c in item.get("corridors", [])),
                geometry=geometry,
            )
        )

    metadata = {
        "study_area": raw.get("study_area", ""),
        "data_source": raw.get("data_source", ""),
        "notes": raw.get("notes", ""),
    }
    return RoadGraph(
        locations=locations,
        edges=edges,
        weight_unit=weight_unit,
        directed=directed,
        metadata=metadata,
    )
