"""Dashboard & network dataset inspection view for ROUTEGO."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.graph import RoadGraph


def render_dashboard_tab(graph: RoadGraph, closed_edge_ids: set[str]) -> None:
    """Renders KPI summary, BST halte/corridor tables, and adjacency list inspector."""
    st.subheader("Ringkasan Jaringan Halte & Koridor Batik Solo Trans (BST)")

    active_count = sum(
        1 for edge in graph.edges.values() if edge.is_active and edge.id not in closed_edge_ids
    )
    closed_count = len(graph.edges) - active_count

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Halte BST (Simpul)", len(graph.locations), "Min. 15")
    col2.metric("Total Segmen Koridor (Sisi)", len(graph.edges), "Min. 25")
    col3.metric("Segmen Aktif", active_count)
    col4.metric("Segmen Ditutup", closed_count)

    st.info(
        f"**Wilayah Studi:** {graph.metadata.get('study_area', 'Batik Solo Trans (BST)')} | "
        f"**Sumber Data:** {graph.metadata.get('data_source', 'OpenStreetMap')} | "
        f"**Satuan Bobot:** `{graph.weight_unit}` | "
        f"**Tipe Graf:** `{'Berarah' if graph.directed else 'Tidak Berarah (PP / 2 Arah)'}`"
    )

    tab_loc, tab_edge, tab_adj = st.tabs(
        ["Daftar Halte BST (Simpul)", "Daftar Segmen Koridor (Sisi & Bobot)", "Adjacency List"]
    )

    with tab_loc:
        loc_rows = [
            {
                "ID": loc.id,
                "Nama Halte BST": loc.name,
                "Koridor BST": ", ".join(loc.corridors) if loc.corridors else "-",
                "Keterangan": loc.description,
                "Latitude": loc.lat,
                "Longitude": loc.lon,
            }
            for loc in sorted(graph.locations.values(), key=lambda x: x.id)
        ]
        st.dataframe(pd.DataFrame(loc_rows), width="stretch", hide_index=True)

    with tab_edge:
        status_filter = st.radio(
            "Filter Status Segmen:",
            ["Semua", "Aktif Saja", "Ditutup Saja"],
            horizontal=True,
        )
        edge_rows = []
        for edge in sorted(graph.edges.values(), key=lambda x: x.id):
            is_closed = (not edge.is_active) or (edge.id in closed_edge_ids)
            if status_filter == "Aktif Saja" and is_closed:
                continue
            if status_filter == "Ditutup Saja" and not is_closed:
                continue
            edge_rows.append(
                {
                    "ID": edge.id,
                    "Halte Asal": f"{edge.source} ({graph.locations[edge.source].name})",
                    "Halte Tujuan": f"{edge.target} ({graph.locations[edge.target].name})",
                    "Koridor BST": ", ".join(edge.corridors) if edge.corridors else "-",
                    "Nama Jalan": edge.road_name,
                    f"Bobot ({edge.unit})": edge.weight,
                    "Status": "Ditutup" if is_closed else "Aktif",
                }
            )
        st.dataframe(pd.DataFrame(edge_rows), width="stretch", hide_index=True)

    with tab_adj:
        st.caption(
            "Representasi Adjacency List yang digunakan langsung oleh algoritma manual "
            "Dijkstra, BFS, dan DFS (hanya memuat sisi aktif)."
        )
        adj = graph.build_adjacency_list(closed_edge_ids=closed_edge_ids)
        adj_lines = []
        for loc_id in sorted(adj):
            neighbors_str = ", ".join(
                f"({nbr}, {w:.2f} {graph.weight_unit}, {eid})"
                for nbr, w, eid in adj[loc_id]
            )
            adj_lines.append(f"{loc_id} ({graph.locations[loc_id].name}): [{neighbors_str}]")
        st.code("\n".join(adj_lines), language="text")
