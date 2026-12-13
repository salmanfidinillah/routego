"""Manual BFS and DFS reachability algorithms with a maximum step bound N."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from core.graph import RoadGraph


@dataclass(frozen=True)
class ReachableNode:
    """Represents a location reached within N edge hops."""

    location_id: str
    location_name: str
    steps: int
    via_edge_id: str | None = None
    parent_id: str | None = None


@dataclass(frozen=True)
class ReachabilityResult:
    """Result of a bounded BFS or DFS reachability query."""

    method: str  # "BFS" or "DFS"
    start_id: str
    max_steps: int
    reachable_nodes: list[ReachableNode]
    levels: dict[int, list[ReachableNode]]
    traversed_edge_ids: list[str]


def _validate_reachability_inputs(graph: RoadGraph, start_id: str, max_steps: int) -> None:
    if not start_id or not start_id.strip():
        raise ValueError("Titik awal wajib dipilih.")
    if start_id not in graph.locations:
        raise ValueError(f"Titik awal '{start_id}' tidak dikenali dalam graf.")
    if isinstance(max_steps, bool) or not isinstance(max_steps, int):
        raise ValueError("Batas langkah N harus berupa bilangan bulat (integer).")
    if max_steps < 0:
        raise ValueError("Batas langkah N harus >= 0.")


def _group_by_level(nodes: list[ReachableNode]) -> dict[int, list[ReachableNode]]:
    levels: dict[int, list[ReachableNode]] = {}
    for node in nodes:
        levels.setdefault(node.steps, []).append(node)
    return levels


def bfs_within_steps(
    graph: RoadGraph,
    start_id: str,
    max_steps: int,
    closed_edge_ids: set[str] | None = None,
) -> ReachabilityResult:
    """Finds all locations reachable within <= max_steps using Breadth-First Search.

    BFS guarantees each discovered node has the minimum hop count from start_id.
    """
    _validate_reachability_inputs(graph, start_id, max_steps)
    adj = graph.build_adjacency_list(closed_edge_ids=closed_edge_ids)

    visited: set[str] = {start_id}
    queue: deque[tuple[str, int, str | None, str | None]] = deque([(start_id, 0, None, None)])
    reachable: list[ReachableNode] = []
    traversed_edges: list[str] = []

    while queue:
        node_id, depth, parent_id, via_edge_id = queue.popleft()
        reachable.append(
            ReachableNode(
                location_id=node_id,
                location_name=graph.locations[node_id].name,
                steps=depth,
                via_edge_id=via_edge_id,
                parent_id=parent_id,
            )
        )
        if via_edge_id is not None:
            traversed_edges.append(via_edge_id)

        if depth >= max_steps:
            continue

        for neighbor_id, _, edge_id in adj[node_id]:
            if neighbor_id not in visited:
                visited.add(neighbor_id)
                queue.append((neighbor_id, depth + 1, node_id, edge_id))

    return ReachabilityResult(
        method="BFS",
        start_id=start_id,
        max_steps=max_steps,
        reachable_nodes=reachable,
        levels=_group_by_level(reachable),
        traversed_edge_ids=traversed_edges,
    )


def dfs_within_steps(
    graph: RoadGraph,
    start_id: str,
    max_steps: int,
    closed_edge_ids: set[str] | None = None,
) -> ReachabilityResult:
    """Finds locations reachable within <= max_steps using depth-limited DFS.

    Tracks the shallowest depth seen so a longer branch does not block a shorter
    branch from reaching remaining nodes within max_steps.
    """
    _validate_reachability_inputs(graph, start_id, max_steps)
    adj = graph.build_adjacency_list(closed_edge_ids=closed_edge_ids)

    best_depth: dict[str, int] = {}
    best_node: dict[str, ReachableNode] = {}
    discovery_order: list[str] = []
    traversed_edges: list[str] = []

    def _dfs(
        node_id: str,
        depth: int,
        parent_id: str | None,
        via_edge_id: str | None,
    ) -> None:
        if node_id not in best_depth:
            discovery_order.append(node_id)
        elif depth >= best_depth[node_id]:
            return

        best_depth[node_id] = depth
        best_node[node_id] = ReachableNode(
            location_id=node_id,
            location_name=graph.locations[node_id].name,
            steps=depth,
            via_edge_id=via_edge_id,
            parent_id=parent_id,
        )
        if via_edge_id is not None and via_edge_id not in traversed_edges:
            traversed_edges.append(via_edge_id)

        if depth >= max_steps:
            return

        for neighbor_id, _, edge_id in adj[node_id]:
            _dfs(neighbor_id, depth + 1, node_id, edge_id)

    _dfs(start_id, 0, None, None)

    reachable = [best_node[loc_id] for loc_id in discovery_order]
    return ReachabilityResult(
        method="DFS",
        start_id=start_id,
        max_steps=max_steps,
        reachable_nodes=reachable,
        levels=_group_by_level(reachable),
        traversed_edge_ids=traversed_edges,
    )
