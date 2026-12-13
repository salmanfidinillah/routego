"""Manual Dijkstra shortest-path implementation using an adjacency list and priority queue."""

from __future__ import annotations

from dataclasses import dataclass
import heapq
import math

from core.graph import RoadGraph


@dataclass(frozen=True)
class RouteStep:
    """Describes one edge traversal along a computed route."""

    edge_id: str
    from_id: str
    from_name: str
    to_id: str
    to_name: str
    road_name: str
    weight: float
    unit: str
    corridors: tuple[str, ...] = ()


@dataclass(frozen=True)
class RouteResult:
    """Structured output from Dijkstra shortest-path execution."""

    source_id: str
    target_id: str
    path: list[str]
    edge_ids: list[str]
    total_weight: float | None
    unit: str
    status: str  # "FOUND", "SAME_ORIGIN", "NOT_FOUND", "INVALID"
    message: str
    steps: list[RouteStep]


def _validate_inputs(
    graph: RoadGraph,
    source_id: str,
    target_id: str,
) -> str | None:
    if not source_id or not source_id.strip():
        return "Lokasi asal wajib dipilih."
    if not target_id or not target_id.strip():
        return "Lokasi tujuan wajib dipilih."
    if source_id not in graph.locations:
        return f"Lokasi asal '{source_id}' tidak dikenali dalam graf."
    if target_id not in graph.locations:
        return f"Lokasi tujuan '{target_id}' tidak dikenali dalam graf."
    if graph.has_negative_weights():
        return "Graf mengandung bobot negatif; Dijkstra tidak dapat dijalankan."
    return None


def dijkstra_shortest_path(
    graph: RoadGraph,
    source_id: str,
    target_id: str,
    closed_edge_ids: set[str] | None = None,
) -> RouteResult:
    """Computes the minimum-weight path from source_id to target_id via manual Dijkstra.

    Time complexity with adjacency list and binary heap: O((V + E) log V).
    """
    error = _validate_inputs(graph, source_id, target_id)
    if error:
        return RouteResult(
            source_id=source_id,
            target_id=target_id,
            path=[],
            edge_ids=[],
            total_weight=None,
            unit=graph.weight_unit,
            status="INVALID",
            message=error,
            steps=[],
        )

    if source_id == target_id:
        loc_name = graph.locations[source_id].name
        return RouteResult(
            source_id=source_id,
            target_id=target_id,
            path=[source_id],
            edge_ids=[],
            total_weight=0.0,
            unit=graph.weight_unit,
            status="SAME_ORIGIN",
            message=f"Lokasi asal dan tujuan sama ({loc_name}): rute 0 langkah (0 {graph.weight_unit}).",
            steps=[],
        )

    adj = graph.build_adjacency_list(closed_edge_ids=closed_edge_ids)

    distances: dict[str, float] = {loc_id: math.inf for loc_id in graph.locations}
    predecessors: dict[str, tuple[str, str] | None] = {loc_id: None for loc_id in graph.locations}
    distances[source_id] = 0.0

    priority_queue: list[tuple[float, str]] = [(0.0, source_id)]
    visited: set[str] = set()

    while priority_queue:
        current_dist, current_node = heapq.heappop(priority_queue)
        if current_node in visited:
            continue
        visited.add(current_node)

        if current_node == target_id:
            break

        if current_dist > distances[current_node]:
            continue

        for neighbor_id, edge_weight, edge_id in adj[current_node]:
            if edge_weight < 0:
                raise ValueError(
                    f"Bobot negatif ditemukan pada sisi '{edge_id}' ({edge_weight})."
                )
            if neighbor_id in visited:
                continue

            candidate_dist = current_dist + edge_weight
            if candidate_dist < distances[neighbor_id]:
                distances[neighbor_id] = candidate_dist
                predecessors[neighbor_id] = (current_node, edge_id)
                heapq.heappush(priority_queue, (candidate_dist, neighbor_id))

    if math.isinf(distances[target_id]):
        return RouteResult(
            source_id=source_id,
            target_id=target_id,
            path=[],
            edge_ids=[],
            total_weight=None,
            unit=graph.weight_unit,
            status="NOT_FOUND",
            message=(
                f"Rute dari '{graph.locations[source_id].name}' ke "
                f"'{graph.locations[target_id].name}' tidak ditemukan dengan jalur aktif saat ini."
            ),
            steps=[],
        )

    path: list[str] = []
    edge_ids: list[str] = []
    cursor: str | None = target_id
    while cursor is not None:
        path.append(cursor)
        prev = predecessors[cursor]
        if prev is not None:
            prev_node, prev_edge = prev
            edge_ids.append(prev_edge)
            cursor = prev_node
        else:
            cursor = None

    path.reverse()
    edge_ids.reverse()

    steps: list[RouteStep] = []
    for idx, edge_id in enumerate(edge_ids):
        u = path[idx]
        v = path[idx + 1]
        edge = graph.edges[edge_id]
        steps.append(
            RouteStep(
                edge_id=edge_id,
                from_id=u,
                from_name=graph.locations[u].name,
                to_id=v,
                to_name=graph.locations[v].name,
                road_name=edge.road_name or edge.id,
                weight=round(float(edge.weight), 3),
                unit=edge.unit,
                corridors=edge.corridors,
            )
        )

    total_weight = round(sum(step.weight for step in steps), 3)
    return RouteResult(
        source_id=source_id,
        target_id=target_id,
        path=path,
        edge_ids=edge_ids,
        total_weight=total_weight,
        unit=graph.weight_unit,
        status="FOUND",
        message=(
            f"Rute terpendek ditemukan melalui {len(steps)} segmen jalan "
            f"dengan total {total_weight:.2f} {graph.weight_unit}."
        ),
        steps=steps,
    )
