"""Interactive routing, road-closure simulation, and BFS/DFS reachability pages."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from core.dijkstra import RouteResult
from core.graph import RoadGraph
from core.simulation import run_disruption_simulation
from core.traversal import bfs_within_steps, dfs_within_steps
from ui.graph_view import build_plotly_topology_figure, build_solo_folium_map


def _summarize_corridor_plan(result: RouteResult) -> str | None:
    if not result.steps:
        return None
    common = set(result.steps[0].corridors)
    for step in result.steps[1:]:
        common &= set(step.corridors)
    if common:
        return f"Tanpa transit — seluruh rute dilayani langsung oleh **{', '.join(sorted(common))}**."

    # Greedy corridor grouping to minimize transfers along the path
    legs: list[str] = []
    idx = 0
    while idx < len(result.steps):
        active_corridors = set(result.steps[idx].corridors)
        end_idx = idx
        while end_idx + 1 < len(result.steps):
            next_common = active_corridors & set(result.steps[end_idx + 1].corridors)
            if not next_common:
                break
            active_corridors = next_common
            end_idx += 1
        chosen = ", ".join(sorted(active_corridors)) if active_corridors else "-"
        legs.append(
            f"**{chosen}** ({result.steps[idx].from_name} → {result.steps[end_idx].to_name})"
        )
        idx = end_idx + 1
    return "Transit koridor BST: " + " ➔ ".join(legs)


def _render_route_details(graph: RoadGraph, result: RouteResult, title: str) -> None:
    st.markdown(f"#### {title}")
    if result.status == "FOUND":
        st.success(result.message)
        corridor_hint = _summarize_corridor_plan(result)
        if corridor_hint:
            st.info(f"🚌 **Panduan Koridor BST:** {corridor_hint}")
        route_labels = " → ".join(
            f"{loc_id} ({graph.locations[loc_id].name})" for loc_id in result.path
        )
        st.write(f"**Urutan Halte:** {route_labels}")
        st.metric(
            label=f"Total Jarak ({result.unit})",
            value=f"{result.total_weight:.2f} {result.unit}",
            delta=f"{len(result.steps)} segmen antar-halte",
        )
        step_df = pd.DataFrame(
            [
                {
                    "Segmen": step.edge_id,
                    "Dari Halte": f"{step.from_id} — {step.from_name}",
                    "Menuju Halte": f"{step.to_id} — {step.to_name}",
                    "Koridor BST": ", ".join(step.corridors) if step.corridors else "-",
                    "Koridor Jalan": step.road_name,
                    f"Jarak ({step.unit})": step.weight,
                }
                for step in result.steps
            ]
        )
        st.dataframe(step_df, width="stretch", hide_index=True)
    elif result.status == "SAME_ORIGIN":
        st.info(result.message)
    elif result.status == "NOT_FOUND":
        st.error(result.message)
    else:
        st.warning(result.message)


def render_route_and_simulation_tab(graph: RoadGraph) -> None:
    """Renders a map-first route planner with controls in the sidebar."""
    options = graph.get_location_options()
    option_ids = [item[0] for item in options]
    option_map = dict(options)
    edge_options = [
        (
            edge.id,
            f"{edge.id} [{'/'.join(edge.corridors)}]: {graph.locations[edge.source].name} \u2194 "
            f"{graph.locations[edge.target].name} ({edge.weight:.2f} {edge.unit})",
        )
        for edge in sorted(graph.edges.values(), key=lambda item: item.id)
    ]
    edge_ids = [item[0] for item in edge_options]
    edge_label_map = dict(edge_options)

    if "closed_edges" not in st.session_state:
        st.session_state["closed_edges"] = []

    default_src_idx = option_ids.index("H01") if "H01" in option_ids else 0
    default_dst_idx = option_ids.index("H21") if "H21" in option_ids else min(1, len(option_ids) - 1)
    with st.sidebar:
        st.markdown("### Rencanakan perjalanan")
        source_id = st.selectbox(
            "Halte asal", option_ids, index=default_src_idx,
            format_func=lambda item: option_map[item], key="route_source",
        )
        target_id = st.selectbox(
            "Halte tujuan", option_ids, index=default_dst_idx,
            format_func=lambda item: option_map[item], key="route_target",
        )
        selected_closed = st.multiselect(
            "Tutup segmen (opsional)", edge_ids, key="closed_edges",
            format_func=lambda edge_id: edge_label_map[edge_id],
            help="Pilih segmen yang ditutup sementara, misalnya karena CFD atau perbaikan jalan.",
        )
        if st.button("Reset simulasi", use_container_width=True):
            st.session_state["closed_edges"] = []
            st.rerun()
        view_mode = st.radio(
            "Tampilan peta",
            ["Peta jalan", "Graf topologi", "Keduanya"],
            key="route_view_mode",
        )

    closed_set = set(selected_closed)
    comparison = run_disruption_simulation(graph, source_id, target_id, closed_set)
    active_result = comparison.simulated_route if closed_set else comparison.baseline_route
    baseline_edge_ids = comparison.baseline_route.edge_ids if closed_set else []

    st.markdown("### Peta rute BST")
    if view_mode in ("Peta jalan", "Keduanya"):
        fmap = build_solo_folium_map(
            graph=graph,
            closed_edge_ids=closed_set,
            highlighted_edge_ids=active_result.edge_ids,
            highlighted_nodes=active_result.path,
            baseline_edge_ids=baseline_edge_ids,
            origin_id=source_id,
            target_id=target_id,
        )
        st_folium(
            fmap, use_container_width=True, height=590,
            returned_objects=[], key="solo_route_map",
        )
        st.caption(
            "Rute terpilih \u00b7 Jalur ditutup \u00b7 Rute normal sebelum penutupan \u00b7 Segmen lainnya"
        )

    if view_mode in ("Graf topologi", "Keduanya"):
        fig = build_plotly_topology_figure(
            graph=graph,
            closed_edge_ids=closed_set,
            highlighted_edge_ids=active_result.edge_ids,
            highlighted_nodes=active_result.path,
            origin_id=source_id,
            target_id=target_id,
        )
        st.plotly_chart(fig, width="stretch")

    if closed_set:
        if comparison.simulated_route.status == "NOT_FOUND":
            st.error(f"**Hasil simulasi:** {comparison.summary}")
        elif comparison.weight_delta and comparison.weight_delta > 0:
            st.warning(f"**Hasil simulasi:** {comparison.summary}")
        else:
            st.info(f"**Hasil simulasi:** {comparison.summary}")
        col_sim, col_base = st.columns(2)
        with col_sim:
            _render_route_details(graph, comparison.simulated_route, "Rute setelah penutupan")
        with col_base:
            _render_route_details(graph, comparison.baseline_route, "Rute normal")
    else:
        _render_route_details(graph, comparison.baseline_route, "Detail rute terpendek")

def render_reachability_tab(graph: RoadGraph) -> None:
    """Renders BFS/DFS reachability with its map as the main view."""
    options = graph.get_location_options()
    option_ids = [item[0] for item in options]
    option_map = dict(options)
    closed_set = set(st.session_state.get("closed_edges", []))

    with st.sidebar:
        st.markdown("### Jelajahi jangkauan")
        default_idx = option_ids.index("H16") if "H16" in option_ids else 0
        start_id = st.selectbox(
            "Halte awal", option_ids, index=default_idx,
            format_func=lambda item: option_map[item], key="reach_start",
        )
        method = st.radio(
            "Algoritma", ["BFS", "DFS"],
            help="BFS menjamin jumlah langkah minimum per simpul.",
        )
        max_steps = st.number_input(
            "Maksimal langkah (N)", min_value=0, max_value=20, value=2, step=1,
        )

    try:
        n_int = int(max_steps)
        if method == "BFS":
            res = bfs_within_steps(graph, start_id, n_int, closed_edge_ids=closed_set)
        else:
            res = dfs_within_steps(graph, start_id, n_int, closed_edge_ids=closed_set)
    except ValueError as exc:
        st.error(str(exc))
        return

    reach_map = {item.location_id: item.steps for item in res.reachable_nodes}
    st.markdown("### Peta jangkauan halte")
    fmap = build_solo_folium_map(
        graph=graph,
        closed_edge_ids=closed_set,
        reachable_steps=reach_map,
        traversed_edge_ids=res.traversed_edge_ids,
        origin_id=start_id,
    )
    st_folium(
        fmap, use_container_width=True, height=590,
        returned_objects=[], key="solo_reach_map",
    )

    st.success(
        f"Dengan metode **{res.method}** dari **{start_id} \u2014 {graph.locations[start_id].name}** "
        f"(maksimal **{res.max_steps} langkah**), ditemukan **{len(res.reachable_nodes)} lokasi** terjangkau."
    )
    if closed_set:
        st.caption(f"Simulasi penutupan aktif: {', '.join(sorted(closed_set))}.")

    rows = [
        {
            "Langkah": item.steps,
            "ID": item.location_id,
            "Lokasi": item.location_name,
            "Via Sisi": item.via_edge_id or "-",
        }
        for item in res.reachable_nodes
    ]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    with st.expander("Ringkasan per level langkah"):
        for lvl in sorted(res.levels):
            names = ", ".join(
                f"{node.location_id} ({node.location_name})" for node in res.levels[lvl]
            )
            st.write(f"- **Langkah {lvl}:** {names}")
