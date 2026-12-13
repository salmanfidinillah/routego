"""Main Streamlit entry point for ROUTEGO — Solo Graph Routing & Disruption Simulator."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from core.graph import load_network_from_json
from ui.dashboard import render_dashboard_tab
from ui.route_page import render_reachability_tab, render_route_and_simulation_tab

DATA_PATH = Path(__file__).resolve().parent / "data" / "network.json"


def main() -> None:
    st.set_page_config(
        page_title="ROUTEGO \u2014 Peta Rute Batik Solo Trans",
        page_icon="\U0001F68C",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        """
        <style>
        .stApp { background: radial-gradient(ellipse at 88% 0%, rgba(249, 115, 22, .07), transparent 34%), #f4f6fa; }
        [data-testid="stHeader"] { background: rgba(244, 246, 250, .82); }
        [data-testid="stSidebar"] { background: #fff; border-right: 1px solid #e5eaf1; }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 { color: #18263b; letter-spacing: -.04em; }
        .block-container { max-width: 1600px; padding: 1.25rem 2rem 3rem; }
        h1, h2, h3, h4 { color: #18263b; letter-spacing: -.03em; }
        [data-testid="stCaptionContainer"] p { color: #64748b; line-height: 1.55; }
        [data-testid="stRadio"] label p { font-weight: 550; }
        [data-testid="stVerticalBlockBorderWrapper"] { border-color: #e2e8f0 !important; border-radius: 1rem !important; box-shadow: 0 8px 28px rgba(15, 23, 42, .045); background: rgba(255, 255, 255, .85); }
        [data-testid="stMetric"] { background: #fff; border: 1px solid #e8edf4; border-radius: .9rem; padding: 1rem 1.1rem; box-shadow: 0 4px 14px rgba(15, 23, 42, .035); }
        [data-testid="stMetricLabel"] { color: #64748b; }
        [data-testid="stMetricValue"] { color: #172235; }
        [data-baseweb="select"] > div, [data-baseweb="input"] > div { border-radius: .7rem; }
        .stButton > button { border-radius: .7rem; font-weight: 600; }
        [data-testid="stDataFrame"] { border: 1px solid #e2e8f0; border-radius: .8rem; overflow: hidden; }
        @media (max-width: 700px) { .block-container { padding: 1rem .8rem 2rem; } }
        </style>
        """,
        unsafe_allow_html=True,
    )

    try:
        graph = load_network_from_json(DATA_PATH)
    except Exception as exc:
        st.error(f"Gagal memuat dataset jaringan Solo: {exc}")
        st.stop()

    st.sidebar.markdown("## \U0001F68C ROUTEGO")
    st.sidebar.caption("Jelajahi jaringan Batik Solo Trans")
    st.sidebar.markdown("---")
    page = st.sidebar.radio(
        "NAVIGASI",
        ["Peta & Rute", "Jangkauan Halte", "Data Jaringan"],
        label_visibility="collapsed",
        key="main_navigation",
    )
    st.sidebar.markdown("---")
    st.sidebar.caption(f"{len(graph.locations)} halte \u00b7 {len(graph.edges)} segmen \u00b7 Koridor K1\u2013K6")

    st.markdown(
        "<div style='display:flex;align-items:center;gap:.65rem;margin:.25rem 0 1rem'>"
        "<span style='font-size:1.1rem;font-weight:750;color:#18263b'>ROUTEGO</span>"
        "<span style='color:#94a3b8'>/</span>"
        "<span style='color:#64748b'>Peta jaringan Batik Solo Trans</span></div>",
        unsafe_allow_html=True,
    )

    violations = graph.validate_minimum_requirements(min_locations=15, min_edges=25)
    if violations:
        st.warning("Catatan Dataset: " + " ".join(violations))

    if page == "Peta & Rute":
        render_route_and_simulation_tab(graph)
    elif page == "Jangkauan Halte":
        render_reachability_tab(graph)
    else:
        closed_set = set(st.session_state.get("closed_edges", []))
        render_dashboard_tab(graph, closed_set)

if __name__ == "__main__":
    main()
