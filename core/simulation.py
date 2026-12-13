"""Temporary road-closure simulation state and route comparison helpers."""

from __future__ import annotations

from dataclasses import dataclass, field

from core.dijkstra import RouteResult, dijkstra_shortest_path
from core.graph import RoadGraph


@dataclass
class SimulationState:
    """Maintains temporary closed edge IDs without mutating the base dataset."""

    closed_edge_ids: set[str] = field(default_factory=set)

    def close_edge(self, edge_id: str) -> None:
        self.closed_edge_ids.add(edge_id)

    def close_edges(self, edge_ids: list[str] | set[str]) -> None:
        self.closed_edge_ids.update(edge_ids)

    def open_edge(self, edge_id: str) -> None:
        self.closed_edge_ids.discard(edge_id)

    def set_closed_edges(self, edge_ids: list[str] | set[str]) -> None:
        self.closed_edge_ids = set(edge_ids)

    def reset(self) -> None:
        self.closed_edge_ids.clear()


@dataclass(frozen=True)
class SimulationComparison:
    """Compares baseline shortest path against alternative path after edge closures."""

    baseline_route: RouteResult
    simulated_route: RouteResult
    closed_edge_ids: set[str]
    affected_baseline_edges: list[str]
    weight_delta: float | None
    summary: str


def run_disruption_simulation(
    graph: RoadGraph,
    source_id: str,
    target_id: str,
    closed_edge_ids: set[str],
) -> SimulationComparison:
    """Computes baseline and post-disruption routes and summarizes the impact."""
    valid_closed = {eid for eid in closed_edge_ids if eid in graph.edges}
    baseline = dijkstra_shortest_path(graph, source_id, target_id, closed_edge_ids=set())
    simulated = dijkstra_shortest_path(graph, source_id, target_id, closed_edge_ids=valid_closed)

    affected = [eid for eid in baseline.edge_ids if eid in valid_closed]

    if not valid_closed:
        summary = "Belum ada jalur yang ditutup. Rute sama dengan kondisi normal."
        delta = 0.0 if baseline.total_weight is not None else None
    elif simulated.status == "NOT_FOUND":
        summary = (
            f"Penutupan {len(valid_closed)} jalur memutus akses dari "
            f"{graph.locations[source_id].name} ke {graph.locations[target_id].name}."
        )
        delta = None
    elif baseline.total_weight is not None and simulated.total_weight is not None:
        delta = round(simulated.total_weight - baseline.total_weight, 3)
        if not affected:
            summary = (
                "Jalur yang ditutup tidak dilewati rute utama, sehingga rute terpendek tetap sama."
            )
        else:
            summary = (
                f"Rute utama terdampak penutupan ({', '.join(affected)}). "
                f"Rute alternatif ditemukan dengan selisih +{delta:.2f} {graph.weight_unit}."
            )
    else:
        delta = None
        summary = simulated.message

    return SimulationComparison(
        baseline_route=baseline,
        simulated_route=simulated,
        closed_edge_ids=valid_closed,
        affected_baseline_edges=affected,
        weight_delta=delta,
        summary=summary,
    )
