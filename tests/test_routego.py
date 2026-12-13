"""Automated test suite covering ROUTEGO Test Plan cases TC-01 through TC-12."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.dijkstra import dijkstra_shortest_path
from core.graph import Location, RoadGraph, RouteEdge, load_network_from_json
from core.simulation import SimulationState, run_disruption_simulation
from core.traversal import bfs_within_steps, dfs_within_steps


def _build_sample_graph() -> RoadGraph:
    """Small deterministic graph for manual Dijkstra verification (TC-03)."""
    locations = [
        Location("A", "Titik A"),
        Location("B", "Titik B"),
        Location("C", "Titik C"),
        Location("D", "Titik D"),
        Location("E", "Titik E (Terisolasi)"),
    ]
    edges = [
        RouteEdge("E1", "A", "B", 2.0, "km"),
        RouteEdge("E2", "A", "C", 5.0, "km"),
        RouteEdge("E3", "B", "C", 1.0, "km"),
        RouteEdge("E4", "B", "D", 6.0, "km"),
        RouteEdge("E5", "C", "D", 2.0, "km"),
    ]
    return RoadGraph(locations=locations, edges=edges, weight_unit="km", directed=False)


def test_tc01_main_solo_dataset_meets_minimums() -> None:
    """TC-01: Main dataset loads cleanly with >= 15 nodes and >= 25 edges."""
    dataset_path = PROJECT_ROOT / "data" / "network.json"
    graph = load_network_from_json(dataset_path)
    violations = graph.validate_minimum_requirements(min_locations=15, min_edges=25)
    assert violations == []
    assert len(graph.locations) >= 15
    assert len(graph.edges) >= 25
    assert graph.weight_unit == "km"


def test_tc02_connected_solo_route_found() -> None:
    """TC-02: Connected origin and destination halte in Solo BST return valid route."""
    graph = load_network_from_json(PROJECT_ROOT / "data" / "network.json")
    result = dijkstra_shortest_path(graph, "H01", "H22")
    assert result.status == "FOUND"
    assert result.path[0] == "H01"
    assert result.path[-1] == "H22"
    assert result.total_weight is not None and result.total_weight > 0
    assert all(len(step.corridors) >= 1 for step in result.steps)
    expected_sum = round(sum(step.weight for step in result.steps), 3)
    assert result.total_weight == expected_sum


def test_tc03_dijkstra_matches_manual_calculation() -> None:
    """TC-03: A -> B (2) -> C (1) -> D (2) = 5.0 km beats A->B->D (8.0) and A->C->D (7.0)."""
    graph = _build_sample_graph()
    result = dijkstra_shortest_path(graph, "A", "D")
    assert result.status == "FOUND"
    assert result.path == ["A", "B", "C", "D"]
    assert result.edge_ids == ["E1", "E3", "E5"]
    assert result.total_weight == 5.0


def test_tc04_disconnected_destination_not_found() -> None:
    """TC-04: Unreachable node returns NOT_FOUND without crashing."""
    graph = _build_sample_graph()
    result = dijkstra_shortest_path(graph, "A", "E")
    assert result.status == "NOT_FOUND"
    assert result.path == []
    assert result.total_weight is None


def test_tc05_close_one_edge_recalculates_alternative() -> None:
    """TC-05: Closing E3 (B-C) forces alternative A->C->D (7.0 km) without E3."""
    graph = _build_sample_graph()
    sim = SimulationState()
    sim.close_edge("E3")
    comp = run_disruption_simulation(graph, "A", "D", sim.closed_edge_ids)
    assert comp.baseline_route.total_weight == 5.0
    assert comp.simulated_route.status == "FOUND"
    assert "E3" not in comp.simulated_route.edge_ids
    assert comp.simulated_route.path == ["A", "C", "D"]
    assert comp.simulated_route.total_weight == 7.0
    assert comp.weight_delta == 2.0


def test_tc06_close_multiple_edges_blocks_route() -> None:
    """TC-06: Closing all incoming edges to D results in NOT_FOUND."""
    graph = _build_sample_graph()
    sim = SimulationState()
    sim.close_edges(["E4", "E5"])
    comp = run_disruption_simulation(graph, "A", "D", sim.closed_edge_ids)
    assert comp.simulated_route.status == "NOT_FOUND"
    assert comp.simulated_route.path == []


def test_tc07_reset_simulation_restores_all_edges() -> None:
    """TC-07: Resetting simulation restores baseline optimal route."""
    graph = _build_sample_graph()
    sim = SimulationState()
    sim.close_edges(["E3", "E4"])
    sim.reset()
    assert sim.closed_edge_ids == set()
    restored = dijkstra_shortest_path(graph, "A", "D", closed_edge_ids=sim.closed_edge_ids)
    assert restored.path == ["A", "B", "C", "D"]
    assert restored.total_weight == 5.0


def test_tc08_bfs_zero_steps_returns_start_only() -> None:
    """TC-08: BFS with N=0 returns only the starting node."""
    graph = _build_sample_graph()
    res = bfs_within_steps(graph, "A", 0)
    assert [n.location_id for n in res.reachable_nodes] == ["A"]
    assert res.levels[0][0].steps == 0


def test_tc09_bfs_one_step_returns_start_and_direct_neighbors() -> None:
    """TC-09: BFS with N=1 returns start node and direct neighbors."""
    graph = _build_sample_graph()
    res = bfs_within_steps(graph, "A", 1)
    ids = {n.location_id for n in res.reachable_nodes}
    assert ids == {"A", "B", "C"}
    assert all(n.steps <= 1 for n in res.reachable_nodes)


def test_dfs_respects_max_steps() -> None:
    """DFS reachability never exceeds N steps and respects closed edges."""
    graph = _build_sample_graph()
    res = dfs_within_steps(graph, "A", 1, closed_edge_ids={"E2"})
    ids = {n.location_id for n in res.reachable_nodes}
    assert ids == {"A", "B"}


@pytest.mark.parametrize("bad_n", [-1, -5, 1.5, "2", True])
def test_tc10_invalid_n_rejected(bad_n: object) -> None:
    """TC-10: Negative or non-integer N raises ValueError."""
    graph = _build_sample_graph()
    with pytest.raises(ValueError):
        bfs_within_steps(graph, "A", bad_n)  # type: ignore[arg-type]


def test_tc11_negative_weight_rejected() -> None:
    """TC-11: Negative edge weight is rejected before Dijkstra runs."""
    with pytest.raises(ValueError, match="negatif"):
        RoadGraph(
            locations=[Location("A", "A"), Location("B", "B")],
            edges=[RouteEdge("E1", "A", "B", -3.5, "km")],
        )


def test_tc12_same_origin_and_destination() -> None:
    """TC-12: Origin equal to destination returns 0-step route cleanly."""
    graph = _build_sample_graph()
    result = dijkstra_shortest_path(graph, "A", "A")
    assert result.status == "SAME_ORIGIN"
    assert result.path == ["A"]
    assert result.total_weight == 0.0
