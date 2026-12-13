"""Interactive Solo map (Folium/OSM) and graph topology (Plotly) visualizations."""

from __future__ import annotations

import folium
import plotly.graph_objects as go

from core.graph import RoadGraph, RouteEdge


def _edge_coords(graph: RoadGraph, edge: RouteEdge) -> list[tuple[float, float]]:
    if edge.geometry:
        return list(edge.geometry)
    src = graph.locations[edge.source]
    dst = graph.locations[edge.target]
    if src.lat is not None and src.lon is not None and dst.lat is not None and dst.lon is not None:
        return [(src.lat, src.lon), (dst.lat, dst.lon)]
    return []


def build_solo_folium_map(
    graph: RoadGraph,
    closed_edge_ids: set[str] | None = None,
    highlighted_edge_ids: list[str] | None = None,
    highlighted_nodes: list[str] | None = None,
    baseline_edge_ids: list[str] | None = None,
    reachable_steps: dict[str, int] | None = None,
    traversed_edge_ids: list[str] | None = None,
    origin_id: str | None = None,
    target_id: str | None = None,
) -> folium.Map:
    """Builds an interactive OpenStreetMap Folium map of Solo with graph overlays."""
    closed = closed_edge_ids or set()
    route_edges = set(highlighted_edge_ids or [])
    route_nodes = set(highlighted_nodes or [])
    baseline_edges = set(baseline_edge_ids or [])
    traversed_edges = set(traversed_edge_ids or [])
    reach_map = reachable_steps or {}

    lats = [loc.lat for loc in graph.locations.values() if loc.lat is not None]
    lons = [loc.lon for loc in graph.locations.values() if loc.lon is not None]
    center_lat = sum(lats) / len(lats) if lats else -7.5666
    center_lon = sum(lons) / len(lons) if lons else 110.8180

    fmap = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=13,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    # Layer 1: Base / non-highlighted edges
    for edge in graph.edges.values():
        coords = _edge_coords(graph, edge)
        if not coords:
            continue
        if edge.id in route_edges or edge.id in closed or edge.id in traversed_edges:
            continue

        is_baseline_only = edge.id in baseline_edges and baseline_edges != route_edges
        color = "#f59e0b" if is_baseline_only else "#64748b"
        weight = 4 if is_baseline_only else 3
        opacity = 0.75 if is_baseline_only else 0.55
        dash = "6, 6" if is_baseline_only else None
        status_label = "Rute Normal (Terdampak)" if is_baseline_only else "Aktif"

        corridor_str = ", ".join(edge.corridors) if edge.corridors else "-"
        tooltip_text = (
            f"<b>{edge.id}</b>: {edge.source} ↔ {edge.target}<br>"
            f"<b>Koridor BST:</b> {corridor_str}<br>"
            f"{edge.road_name}<br>"
            f"Jarak: <b>{edge.weight:.2f} {edge.unit}</b> | Status: {status_label}"
        )
        folium.PolyLine(
            locations=coords,
            color=color,
            weight=weight,
            opacity=opacity,
            dash_array=dash,
            tooltip=folium.Tooltip(tooltip_text),
        ).add_to(fmap)

    # Layer 2: Closed edges
    for edge_id in sorted(closed):
        edge = graph.edges.get(edge_id)
        if not edge:
            continue
        coords = _edge_coords(graph, edge)
        if not coords:
            continue
        corridor_str = ", ".join(edge.corridors) if edge.corridors else "-"
        tooltip_text = (
            f"<b>{edge.id} [DITUTUP]</b>: {edge.source} ↔ {edge.target}<br>"
            f"<b>Koridor BST:</b> {corridor_str}<br>"
            f"{edge.road_name}<br>"
            f"Jarak: {edge.weight:.2f} {edge.unit}"
        )
        folium.PolyLine(
            locations=coords,
            color="#ef4444",
            weight=5,
            opacity=0.9,
            dash_array="8, 8",
            tooltip=folium.Tooltip(tooltip_text),
        ).add_to(fmap)

    # Layer 3: Traversed reachability edges (BFS/DFS)
    for edge_id in traversed_edges:
        if edge_id in route_edges or edge_id in closed:
            continue
        edge = graph.edges.get(edge_id)
        if not edge:
            continue
        coords = _edge_coords(graph, edge)
        if not coords:
            continue
        tooltip_text = (
            f"<b>{edge.id} [Jangkauan]</b>: {edge.source} ↔ {edge.target}<br>"
            f"{edge.road_name} ({edge.weight:.2f} {edge.unit})"
        )
        folium.PolyLine(
            locations=coords,
            color="#8b5cf6",
            weight=5,
            opacity=0.85,
            tooltip=folium.Tooltip(tooltip_text),
        ).add_to(fmap)

    # Layer 4: Selected shortest/alternative route edges
    for edge_id in route_edges:
        edge = graph.edges.get(edge_id)
        if not edge:
            continue
        coords = _edge_coords(graph, edge)
        if not coords:
            continue
        corridor_str = ", ".join(edge.corridors) if edge.corridors else "-"
        tooltip_text = (
            f"<b>{edge.id} [RUTE TERPILIH]</b>: {edge.source} ↔ {edge.target}<br>"
            f"<b>Koridor BST:</b> {corridor_str}<br>"
            f"{edge.road_name}<br>"
            f"Jarak: <b>{edge.weight:.2f} {edge.unit}</b>"
        )
        folium.PolyLine(
            locations=coords,
            color="#10b981",
            weight=7,
            opacity=0.95,
            tooltip=folium.Tooltip(tooltip_text),
        ).add_to(fmap)

    # Layer 5: Location markers
    for loc in graph.locations.values():
        if loc.lat is None or loc.lon is None:
            continue

        if loc.id == origin_id:
            fill_color = "#16a34a"
            border_color = "#ffffff"
            radius = 9
            role = "Titik Asal"
        elif loc.id == target_id:
            fill_color = "#dc2626"
            border_color = "#ffffff"
            radius = 9
            role = "Titik Tujuan"
        elif loc.id in route_nodes:
            fill_color = "#10b981"
            border_color = "#064e3b"
            radius = 7
            role = "Simpul Rute"
        elif loc.id in reach_map:
            fill_color = "#8b5cf6"
            border_color = "#ffffff"
            radius = 7
            role = f"Terjangkau ({reach_map[loc.id]} langkah)"
        else:
            fill_color = "#1e293b"
            border_color = "#cbd5e1"
            radius = 6
            role = "Simpul Lokasi"

        corridor_badge = ", ".join(loc.corridors) if loc.corridors else "-"
        popup_html = (
            f"<b>{loc.id} — {loc.name}</b><br>"
            f"<i>{role}</i> | <b>Koridor BST:</b> {corridor_badge}<br>"
            f"{loc.description}<br>"
            f"<small>Koordinat: {loc.lat:.5f}, {loc.lon:.5f}</small>"
        )
        folium.CircleMarker(
            location=[loc.lat, loc.lon],
            radius=radius,
            color=border_color,
            weight=2,
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.95,
            tooltip=f"{loc.id} — {loc.name} ({role})",
            popup=folium.Popup(popup_html, max_width=260),
        ).add_to(fmap)

    return fmap


def build_plotly_topology_figure(
    graph: RoadGraph,
    closed_edge_ids: set[str] | None = None,
    highlighted_edge_ids: list[str] | None = None,
    highlighted_nodes: list[str] | None = None,
    reachable_steps: dict[str, int] | None = None,
    traversed_edge_ids: list[str] | None = None,
    origin_id: str | None = None,
    target_id: str | None = None,
) -> go.Figure:
    """Builds a clean mathematical graph topology view using Solo geographic coordinates."""
    closed = closed_edge_ids or set()
    route_edges = set(highlighted_edge_ids or [])
    route_nodes = set(highlighted_nodes or [])
    traversed_edges = set(traversed_edge_ids or [])
    reach_map = reachable_steps or {}

    fig = go.Figure()

    def _add_edge_group(
        edges: list[RouteEdge],
        name: str,
        color: str,
        width: float,
        dash: str = "solid",
    ) -> None:
        if not edges:
            return
        xs: list[float | None] = []
        ys: list[float | None] = []
        mid_x: list[float] = []
        mid_y: list[float] = []
        mid_text: list[str] = []
        hover_text: list[str] = []

        for edge in edges:
            u = graph.locations[edge.source]
            v = graph.locations[edge.target]
            if u.lon is None or u.lat is None or v.lon is None or v.lat is None:
                continue
            xs.extend([u.lon, v.lon, None])
            ys.extend([u.lat, v.lat, None])
            mid_x.append((u.lon + v.lon) / 2)
            mid_y.append((u.lat + v.lat) / 2)
            mid_text.append(f"{edge.weight:.2f}")
            corridor_str = ", ".join(edge.corridors) if edge.corridors else "-"
            hover_text.append(
                f"{edge.id}: {edge.source} ↔ {edge.target}<br>"
                f"Koridor BST: {corridor_str}<br>"
                f"{edge.road_name}<br>Bobot: {edge.weight:.2f} {edge.unit}"
            )

        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                line={"color": color, "width": width, "dash": dash},
                name=name,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=mid_x,
                y=mid_y,
                mode="text",
                text=mid_text,
                textfont={"size": 9, "color": color},
                hovertext=hover_text,
                hoverinfo="text",
                showlegend=False,
            )
        )

    normal_edges = [
        e
        for e in graph.edges.values()
        if e.id not in closed and e.id not in route_edges and e.id not in traversed_edges
    ]
    closed_list = [e for e in graph.edges.values() if e.id in closed]
    traversed_list = [
        e for e in graph.edges.values() if e.id in traversed_edges and e.id not in closed
    ]
    route_list = [e for e in graph.edges.values() if e.id in route_edges]

    _add_edge_group(normal_edges, "Jalur Aktif", "#94a3b8", 1.5, "solid")
    _add_edge_group(traversed_list, "Jalur Jangkauan", "#8b5cf6", 3.0, "solid")
    _add_edge_group(closed_list, "Jalur Ditutup", "#ef4444", 2.5, "dash")
    _add_edge_group(route_list, "Rute Terpilih", "#10b981", 4.0, "solid")

    node_x: list[float] = []
    node_y: list[float] = []
    node_labels: list[str] = []
    node_colors: list[str] = []
    node_sizes: list[int] = []
    node_hover: list[str] = []

    for loc in graph.locations.values():
        if loc.lon is None or loc.lat is None:
            continue
        node_x.append(loc.lon)
        node_y.append(loc.lat)
        node_labels.append(loc.id)

        if loc.id == origin_id:
            node_colors.append("#16a34a")
            node_sizes.append(16)
        elif loc.id == target_id:
            node_colors.append("#dc2626")
            node_sizes.append(16)
        elif loc.id in route_nodes:
            node_colors.append("#10b981")
            node_sizes.append(13)
        elif loc.id in reach_map:
            node_colors.append("#8b5cf6")
            node_sizes.append(13)
        else:
            node_colors.append("#1e293b")
            node_sizes.append(11)

        step_info = (
            f"<br>Jarak langkah: {reach_map[loc.id]}"
            if loc.id in reach_map
            else ""
        )
        node_hover.append(f"<b>{loc.id} — {loc.name}</b><br>{loc.description}{step_info}")

    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=node_labels,
            textposition="top center",
            textfont={"size": 10, "color": "#0f172a"},
            marker={
                "size": node_sizes,
                "color": node_colors,
                "line": {"width": 1.5, "color": "#ffffff"},
            },
            hovertext=node_hover,
            hoverinfo="text",
            name="Simpul Lokasi",
        )
    )

    fig.update_layout(
        title="Representasi Graf Jaringan Halte Batik Solo Trans (Bobot dalam km)",
        xaxis={"title": "Longitude", "showgrid": True, "zeroline": False},
        yaxis={
            "title": "Latitude",
            "showgrid": True,
            "zeroline": False,
            "scaleanchor": "x",
            "scaleratio": 1,
        },
        height=500,
        margin={"l": 20, "r": 20, "t": 45, "b": 20},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "left", "x": 0},
    )
    return fig
