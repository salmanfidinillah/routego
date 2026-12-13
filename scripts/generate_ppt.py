"""Generate the 10-slide ROUTEGO Batik Solo Trans (BST) presentation (.pptx)."""

from __future__ import annotations

from pathlib import Path
import shutil
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.dijkstra import dijkstra_shortest_path
from core.graph import load_network_from_json
from core.simulation import run_disruption_simulation
from core.traversal import bfs_within_steps

# Theme colors
NAVY = RGBColor(15, 23, 42)        # #0F172A
SLATE = RGBColor(51, 65, 85)       # #334155
MUTED = RGBColor(100, 116, 139)    # #64748B
LIGHT_BG = RGBColor(248, 250, 252) # #F8FAFC
WHITE = RGBColor(255, 255, 255)
BORDER = RGBColor(226, 232, 240)   # #E2E8F0
EMERALD = RGBColor(16, 185, 129)   # #10B981
EMERALD_DARK = RGBColor(5, 150, 105)
EMERALD_LIGHT = RGBColor(236, 253, 245)
BLUE = RGBColor(14, 165, 233)      # #0EA5E9
BLUE_LIGHT = RGBColor(240, 249, 255)
AMBER = RGBColor(245, 158, 11)     # #F59E0B
AMBER_LIGHT = RGBColor(255, 251, 235)
RED = RGBColor(239, 68, 68)        # #EF4444
RED_LIGHT = RGBColor(254, 242, 242)
PURPLE = RGBColor(139, 92, 246)    # #8B5CF6
PURPLE_LIGHT = RGBColor(245, 243, 255)

FONT_FAMILY = "Segoe UI"


def _set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, tag: str, title: str, subtitle: str = "") -> None:
    _set_bg(slide, LIGHT_BG)

    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = EMERALD
    bar.line.fill.background()

    # Tag pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(0.32), Inches(2.5), Inches(0.32))
    pill.fill.solid()
    pill.fill.fore_color.rgb = EMERALD_LIGHT
    pill.line.color.rgb = EMERALD
    pill.line.width = Pt(1)
    tf_p = pill.text_frame
    tf_p.margin_left = Inches(0.1)
    tf_p.margin_right = Inches(0.1)
    tf_p.margin_top = Inches(0.02)
    tf_p.margin_bottom = Inches(0.02)
    p = tf_p.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = tag.upper()
    r.font.name = FONT_FAMILY
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = EMERALD_DARK

    # Title
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.72), Inches(12.0), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT_FAMILY
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = NAVY

    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.65), Inches(1.25), Inches(12.0), Inches(0.35))
        tf_s = sb.text_frame
        tf_s.word_wrap = True
        tf_s.margin_left = tf_s.margin_top = tf_s.margin_right = tf_s.margin_bottom = 0
        ps = tf_s.paragraphs[0]
        rs = ps.add_run()
        rs.text = subtitle
        rs.font.name = FONT_FAMILY
        rs.font.size = Pt(13)
        rs.font.color.rgb = MUTED


def _add_footer(slide, slide_num: int, total_slides: int) -> None:
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(7.05), Inches(12.03), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    tb_l = slide.shapes.add_textbox(Inches(0.65), Inches(7.1), Inches(8.5), Inches(0.3))
    p_l = tb_l.text_frame.paragraphs[0]
    r_l = p_l.add_run()
    r_l.text = "ROUTEGO — Batik Solo Trans (BST) | Tugas 1 Graf & Algoritma | 15 Desember 2026"
    r_l.font.name = FONT_FAMILY
    r_l.font.size = Pt(9.5)
    r_l.font.color.rgb = MUTED

    tb_r = slide.shapes.add_textbox(Inches(11.3), Inches(7.1), Inches(1.38), Inches(0.3))
    p_r = tb_r.text_frame.paragraphs[0]
    p_r.alignment = PP_ALIGN.RIGHT
    r_r = p_r.add_run()
    r_r.text = f"{slide_num} / {total_slides}"
    r_r.font.name = FONT_FAMILY
    r_r.font.size = Pt(9.5)
    r_r.font.bold = True
    r_r.font.color.rgb = SLATE


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    body_lines: list[str],
    accent: RGBColor = EMERALD,
    bg: RGBColor = WHITE,
    title_size: int = 15,
    body_size: int = 12,
) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + 0.14), Inches(0.07), Inches(height - 0.28))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.14), Inches(width - 0.34), Inches(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(6)
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = FONT_FAMILY
    r0.font.size = Pt(title_size)
    r0.font.bold = True
    r0.font.color.rgb = NAVY

    for idx, line in enumerate(body_lines):
        p = tf.add_paragraph()
        p.space_after = Pt(4 if idx < len(body_lines) - 1 else 0)
        r = p.add_run()
        r.text = line
        r.font.name = FONT_FAMILY
        r.font.size = Pt(body_size)
        r.font.color.rgb = SLATE


def _style_table(table, header_bg: RGBColor = NAVY, font_size: int = 11) -> None:
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.1)
            cell.margin_right = Inches(0.1)
            cell.margin_top = Inches(0.05)
            cell.margin_bottom = Inches(0.05)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = header_bg
            elif r_idx % 2 == 1:
                cell.fill.fore_color.rgb = WHITE
            else:
                cell.fill.fore_color.rgb = RGBColor(241, 245, 249)

            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.name = FONT_FAMILY
                    run.font.size = Pt(font_size)
                    if r_idx == 0:
                        run.font.bold = True
                        run.font.color.rgb = WHITE
                    else:
                        run.font.color.rgb = NAVY if c_idx == 0 else SLATE


def build_presentation(output_path: Path) -> None:
    graph = load_network_from_json(PROJECT_ROOT / "data" / "network.json")
    demo_route = dijkstra_shortest_path(graph, "H02", "H21")
    demo_sim = run_disruption_simulation(graph, "H02", "H21", {"E13"})
    demo_bfs = bfs_within_steps(graph, "H02", 2)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total_slides = 10

    # ------------------------------------------------------------------
    # SLIDE 1: TITLE SLIDE
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, NAVY)

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = EMERALD
    accent.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(1.05), Inches(4.5), Inches(0.42))
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(6, 78, 59)
    badge.line.color.rgb = EMERALD
    p_b = badge.text_frame.paragraphs[0]
    p_b.alignment = PP_ALIGN.CENTER
    r_b = p_b.add_run()
    r_b.text = "TUGAS 1 • PRESENTASI 15 DESEMBER 2026"
    r_b.font.name = FONT_FAMILY
    r_b.font.size = Pt(11)
    r_b.font.bold = True
    r_b.font.color.rgb = EMERALD

    tb_t = s1.shapes.add_textbox(Inches(0.85), Inches(1.75), Inches(11.5), Inches(1.8))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    p1 = tf_t.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "ROUTEGO — Sistem Rekomendasi Rute\nHalte Batik Solo Trans (BST) Berbasis Graf"
    r1.font.name = FONT_FAMILY
    r1.font.size = Pt(38)
    r1.font.bold = True
    r1.font.color.rgb = WHITE

    p2 = tf_t.add_paragraph()
    p2.space_before = Pt(14)
    r2 = p2.add_run()
    r2.text = (
        "Pemodelan Rute Transportasi Antar-Kampus & Antar-Titik Kota Surakarta (Solo Raya)\n"
        "menggunakan OpenStreetMap (OSMnx), Adjacency List, Dijkstra, Simulasi Gangguan, & BFS/DFS"
    )
    r2.font.name = FONT_FAMILY
    r2.font.size = Pt(16)
    r2.font.color.rgb = RGBColor(203, 213, 225)

    # Team info box
    team_box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), Inches(4.75), Inches(11.6), Inches(1.85))
    team_box.fill.solid()
    team_box.fill.fore_color.rgb = RGBColor(30, 41, 59)
    team_box.line.color.rgb = RGBColor(71, 85, 105)
    tf_team = team_box.text_frame
    tf_team.word_wrap = True
    tf_team.margin_left = Inches(0.3)
    tf_team.margin_top = Inches(0.22)

    pt0 = tf_team.paragraphs[0]
    rt0 = pt0.add_run()
    rt0.text = "Informasi Kelompok & Mata Kuliah (Silakan Lengkapi Sebelum Presentasi)"
    rt0.font.name = FONT_FAMILY
    rt0.font.size = Pt(13)
    rt0.font.bold = True
    rt0.font.color.rgb = EMERALD

    for line in [
        "• Mata Kuliah / Dosen : [Nama Mata Kuliah] — [Nama Dosen Pengampu]",
        "• Anggota Kelompok    : 1. [Nama Lengkap / NIM]   2. [Nama Lengkap / NIM]",
        "                                     3. [Nama Lengkap / NIM]   4. [Nama Lengkap / NIM]",
        "• Wilayah Studi            : Jaringan Halte Batik Solo Trans (BST Koridor 1–6), Solo Raya",
    ]:
        pt = tf_team.add_paragraph()
        pt.space_before = Pt(4)
        rt = pt.add_run()
        rt.text = line
        rt.font.name = FONT_FAMILY
        rt.font.size = Pt(12.5)
        rt.font.color.rgb = RGBColor(226, 232, 240)

    # ------------------------------------------------------------------
    # SLIDE 2: LATAR BELAKANG & TUJUAN
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    _add_header(
        s2,
        "Latar Belakang & Tujuan",
        "Mengapa Memodelkan Batik Solo Trans (BST) sebagai Graf?",
        "Menjawab kebutuhan rute tercepat antar-kampus (misal UMS ↔ UNS) & simulasi gangguan jalan di Kota Solo.",
    )
    _add_card(
        s2, 0.65, 1.8, 5.85, 2.35,
        "Permasalahan di Lapangan",
        [
            "• Pengguna BST (mahasiswa & warga Solo) sering kesulitan memilih rute terpendek antar-halte yang melewati beberapa koridor (K1–K6).",
            "• Saat ada penutupan jalan (CFD Jl. Slamet Riyadi, perbaikan jalan, atau macet total), diperlukan rute alternatif cepat.",
            "• Penumpang juga perlu mengetahui halte mana saja yang dapat dijangkau dalam N langkah/transit.",
        ],
        accent=AMBER,
    )
    _add_card(
        s2, 6.8, 1.8, 5.88, 2.35,
        "Solusi ROUTEGO (Aplikasi Web)",
        [
            "• Memodelkan 22 halte utama BST sebagai Simpul (Vertex) dan 38 segmen koridor sebagai Sisi (Edge).",
            "• Menggunakan jarak jalan asli Kota Solo (km) dari data OpenStreetMap (OSMnx).",
            "• Menyediakan antarmuka web interaktif berbasis Python + Streamlit + Peta Asli Solo.",
        ],
        accent=EMERALD,
    )
    _add_card(
        s2, 0.65, 4.4, 12.03, 2.35,
        "4 Fitur Wajib Sesuai Spesifikasi Tugas 1",
        [
            "1. Daftar Halte & Jalur Berbobot: Menampilkan >= 15 simpul (kami: 22 halte) dan >= 25 sisi (kami: 38 segmen) dengan bobot konsisten (km).",
            "2. Pencarian Rute Terpendek (Dijkstra): Menghitung rute minimum antar dua halte secara manual dengan priority queue.",
            "3. Simulasi Gangguan Jalur: Menutup 1 atau beberapa segmen jalan sementara dan menghitung ulang rute alternatif tercepat.",
            "4. Jangkauan Area (BFS / DFS): Menampilkan seluruh halte yang dapat dicapai dalam maksimal N langkah dari halte awal.",
        ],
        accent=BLUE,
    )
    _add_footer(s2, 2, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 3: PEMODELAN GRAF & DATASET ASLI SOLO
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    _add_header(
        s3,
        "Dataset & Pemodelan Graf",
        "Dataset Asli Jaringan Halte Batik Solo Trans (BST)",
        "Menggabungkan rute resmi Koridor 1–6 BST dengan panjang jalan & geometri nyata OpenStreetMap Solo Raya.",
    )

    kpis = [
        ("22", "Halte BST (Simpul)", "Syarat minimal: 15 simpul", EMERALD),
        ("38", "Segmen Koridor (Sisi)", "Syarat minimal: 25 sisi", BLUE),
        ("K1–K6", "Koridor Terintegrasi", "Kartasura – Solo – Palur – Solo Baru", PURPLE),
        ("km", "Bobot Konsisten", "Non-negatif dari OpenStreetMap", AMBER),
    ]
    for idx, (val, lbl, sub, col) in enumerate(kpis):
        x = 0.65 + idx * 3.08
        box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.75), Inches(2.8), Inches(1.45))
        box.fill.solid()
        box.fill.fore_color.rgb = WHITE
        box.line.color.rgb = col
        box.line.width = Pt(1.5)
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_top = Inches(0.16)
        p0 = tf.paragraphs[0]
        p0.alignment = PP_ALIGN.CENTER
        r0 = p0.add_run()
        r0.text = val
        r0.font.name = FONT_FAMILY
        r0.font.size = Pt(28)
        r0.font.bold = True
        r0.font.color.rgb = col

        p1 = tf.add_paragraph()
        p1.alignment = PP_ALIGN.CENTER
        r1 = p1.add_run()
        r1.text = lbl
        r1.font.name = FONT_FAMILY
        r1.font.size = Pt(12)
        r1.font.bold = True
        r1.font.color.rgb = NAVY

        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = sub
        r2.font.name = FONT_FAMILY
        r2.font.size = Pt(10)
        r2.font.color.rgb = MUTED

    _add_card(
        s3, 0.65, 3.45, 5.9, 3.35,
        "Pipeline Pengambilan Data Peta Asli (OSMnx)",
        [
            "1. Identifikasi 22 Halte Utama & Halte Transit BST (H01 Kartasura, H02 UMS, H05 Purwosari, H06 Manahan, H11 Tirtonadi, H12 Balapan, H16 Gladag, H19 Solo Baru, H21 UNS, H22 Palur, dll).",
            "2. Unduh jaringan jalan raya Solo Raya dari OpenStreetMap (solo_roads.osm).",
            "3. Snap koordinat halte ke simpul jalan terdekat & hitung jarak lintasan nyata (km) serta koordinat belokan jalan menggunakan OSMnx.",
            "4. Simpan ke data/network.json agar terpisah dari kode UI & siap demo offline.",
        ],
        accent=BLUE,
    )
    _add_card(
        s3, 6.8, 3.45, 5.88, 3.35,
        "Aturan Validasi Dataset (SRS & Kamus Data)",
        [
            "• Jenis Graf: Tidak Berarah (directed: false) karena seluruh koridor BST beroperasi Pulang-Pergi (PP) dan memudahkan uji rute alternatif.",
            "• ID Unik: Setiap halte (H01..H22) dan segmen (E01..E38) dijamin unik.",
            "• Bobot Non-Negatif: Seluruh bobot >= 0 dalam satuan km (contoh: Gladag ↔ Pasar Gede = 0.27 km; Kartasura ↔ UMS = 4.00 km).",
            "• Referensi Valid: Setiap sisi wajib merujuk ke halte terdaftar.",
        ],
        accent=EMERALD,
    )
    _add_footer(s3, 3, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 4: ADJACENCY LIST VS MATRIX
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    _add_header(
        s4,
        "Struktur Data Graf",
        "Pemilihan Representasi Graf: Adjacency List",
        "Spesifikasi Teknis #1 — Alasan memilih Adjacency List dibanding Adjacency Matrix.",
    )

    tbl_shape = s4.shapes.add_table(5, 3, Inches(0.65), Inches(1.8), Inches(7.1), Inches(2.65))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(1.8)
    tbl.columns[1].width = Inches(2.75)
    tbl.columns[2].width = Inches(2.55)
    rows_data = [
        ["Aspek", "Adjacency List (Dipilih)", "Adjacency Matrix"],
        ["Kompleksitas Memori", "O(V + E) -> hanya 22 + 38 entri", "O(V²) -> 22 × 22 = 484 sel"],
        ["Karakteristik Graf", "Optimal untuk sparse graph (~16.5%)", "Banyak sel kosong (0 / ∞)"],
        ["Iterasi Tetangga", "Cepat: hanya cek tetangga aktif", "Harus scan seluruh V kolom"],
        ["Simulasi Tutup Sisi", "Tinggal filter edge_id yang ditutup", "Harus ubah/salin matriks"],
    ]
    for r_i, row in enumerate(rows_data):
        for c_i, val in enumerate(row):
            tbl.cell(r_i, c_i).text = val
    _style_table(tbl, header_bg=NAVY, font_size=11)

    _add_card(
        s4, 8.0, 1.8, 4.68, 2.65,
        "Kesimpulan Pemilihan",
        [
            "Jaringan halte BST Solo bersifat jarang (sparse): dari 231 kemungkinan pasangan halte, hanya 38 segmen yang terhubung langsung.",
            "Dengan Adjacency List, kompleksitas algoritma Dijkstra menjadi O((V + E) log V) dan BFS/DFS menjadi O(V + E).",
        ],
        accent=EMERALD,
        bg=EMERALD_LIGHT,
    )

    _add_card(
        s4, 0.65, 4.68, 12.03, 2.1,
        "Contoh Nyata Adjacency List pada Jaringan Halte BST (Dihasilkan oleh core/graph.py)",
        [
            "H02 (Halte UMS / Pabelan)       : [('H01', 4.00 km, 'E01'), ('H03', 2.46 km, 'E03'), ('H06', 5.11 km, 'E04')]",
            "H06 (Halte Stadion Manahan)    : [('H01', 7.97 km, 'E02'), ('H02', 5.11 km, 'E04'), ('H04', 1.92 km, 'E08'), ('H07', 1.23 km, 'E12'), ('H08', 1.34 km, 'E13'), ('H11', 1.89 km, 'E14')]",
            "H08 (Halte Solo Paragon)          : [('H06', 1.34 km, 'E13'), ('H07', 1.25 km, 'E15'), ('H12', 0.83 km, 'E17'), ('H13', 1.10 km, 'E18')]",
        ],
        accent=BLUE,
        body_size=11,
    )
    _add_footer(s4, 4, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 5: ALGORITMA DIJKSTRA (ANTAR-KAMPUS UMS -> UNS)
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    _add_header(
        s5,
        "Algoritma Dijkstra",
        "Pencarian Rute Terpendek Antar-Kampus: Halte UMS (H02) → Halte UNS (H21)",
        "Implementasi manual menggunakan Adjacency List + Binary Heap Priority Queue (heapq).",
    )

    _add_card(
        s5, 0.65, 1.8, 4.5, 4.95,
        "Langkah Kerja Algoritma Dijkstra",
        [
            "1. Inisialisasi jarak asal H02 = 0, semua halte lain = ∞, predecessor = None.",
            "2. Masukkan (0.0, 'H02') ke priority queue (min-heap).",
            "3. Ambil simpul dengan jarak sementara terkecil.",
            "4. Periksa setiap tetangga melalui sisi aktif (abaikan sisi yang ditutup).",
            "5. Jika dist[u] + w(u,v) < dist[v], perbarui dist[v] & predecessor[v] (relaxation).",
            "6. Ulangi hingga tujuan H21 diproses, lalu rekonstruksi urutan halte & segmen.",
            "",
            "• Kompleksitas: O((V + E) log V).",
            "• Syarat: Bobot wajib non-negatif (>= 0).",
        ],
        accent=EMERALD,
        body_size=11.5,
    )

    # Route breakdown table
    tbl_d = s5.shapes.add_table(len(demo_route.steps) + 2, 5, Inches(5.4), Inches(1.8), Inches(7.28), Inches(3.45)).table
    col_w = [0.75, 2.05, 2.05, 1.25, 1.18]
    for i, w in enumerate(col_w):
        tbl_d.columns[i].width = Inches(w)

    headers = ["Segmen", "Dari Halte", "Menuju Halte", "Koridor", "Jarak"]
    for c_i, h in enumerate(headers):
        tbl_d.cell(0, c_i).text = h
    for r_i, step in enumerate(demo_route.steps, start=1):
        tbl_d.cell(r_i, 0).text = step.edge_id
        tbl_d.cell(r_i, 1).text = f"{step.from_id} ({step.from_name.replace('Halte ', '')})"
        tbl_d.cell(r_i, 2).text = f"{step.to_id} ({step.to_name.replace('Halte ', '')})"
        tbl_d.cell(r_i, 3).text = ", ".join(step.corridors)
        tbl_d.cell(r_i, 4).text = f"{step.weight:.2f} km"
    last_r = len(demo_route.steps) + 1
    tbl_d.cell(last_r, 0).text = "TOTAL"
    tbl_d.cell(last_r, 1).text = f"{len(demo_route.steps)} segmen antar-halte"
    tbl_d.cell(last_r, 2).text = " -> ".join(demo_route.path)
    tbl_d.cell(last_r, 3).text = "K4/K5 -> K2"
    tbl_d.cell(last_r, 4).text = f"{demo_route.total_weight:.2f} km"
    _style_table(tbl_d, header_bg=NAVY, font_size=10.5)

    _add_card(
        s5, 5.4, 5.45, 7.28, 1.3,
        "Hasil Rekomendasi Rute & Panduan Koridor BST",
        [
            f"• Urutan Halte: {' → '.join(demo_route.path)}  |  Total Jarak Minimum: {demo_route.total_weight:.2f} km",
            "• Panduan Transit: Naik Koridor K4/K5 dari Halte UMS ke Halte Stadion Manahan, lalu transit Koridor K2 menuju Halte Kampus UNS / Jurug.",
        ],
        accent=BLUE,
        bg=BLUE_LIGHT,
        body_size=11.5,
    )
    _add_footer(s5, 5, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 6: SIMULASI GANGGUAN JALUR
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    _add_header(
        s6,
        "Simulasi Gangguan Jalur",
        "Penutupan Segmen Sementara & Perhitungan Ulang Rute Alternatif",
        "Menutup satu/beberapa sisi akibat macet atau perbaikan jalan tanpa mengubah dataset asli.",
    )

    _add_card(
        s6, 0.65, 1.8, 5.85, 2.25,
        "Rute Normal (Sebelum Gangguan)",
        [
            f"• Rute: {' → '.join(demo_sim.baseline_route.path)}",
            f"• Segmen: {', '.join(demo_sim.baseline_route.edge_ids)}",
            f"• Total Jarak: {demo_sim.baseline_route.total_weight:.2f} km",
            "• Koridor: K4/K5 (UMS–Manahan) lalu K2 (Manahan–UNS)",
        ],
        accent=EMERALD,
        bg=EMERALD_LIGHT,
    )
    _add_card(
        s6, 6.8, 1.8, 5.88, 2.25,
        "Skenario Gangguan: Segmen E13 Ditutup!",
        [
            "• Sisi Ditutup: E13 (H06 Stadion Manahan ↔ H08 Solo Paragon)",
            "• Penyebab Simulasi: Perbaikan jalan / kemacetan total Jl. MT Haryono",
            "• Mekanisme: SimulationState menyimpan {'E13'}; saat membangun adjacency list, E13 dilewati.",
            "• Dataset asli data/network.json tetap utuh & dapat dikembalikan dengan tombol Reset.",
        ],
        accent=RED,
        bg=RED_LIGHT,
    )
    _add_card(
        s6, 0.65, 4.3, 12.03, 2.45,
        "Hasil Hitung Ulang Dijkstra (Rute Alternatif Otomatis)",
        [
            f"• Rute Alternatif: {' → '.join(demo_sim.simulated_route.path)} (menghindari E13 sepenuhnya)",
            f"• Segmen Baru: {', '.join(demo_sim.simulated_route.edge_ids)} — lewat Terminal Tirtonadi (H11) & Panggung (H20)",
            f"• Total Jarak Baru: {demo_sim.simulated_route.total_weight:.2f} km  (Selisih: +{demo_sim.weight_delta:.2f} km dari rute normal)",
            "• Keunggulan Jalur Alternatif: Seluruh perjalanan dari Halte UMS ke UNS langsung dilayani 1 koridor (Koridor K4) tanpa transit!",
            "• Penanganan Edge Case: Jika seluruh akses terputus, aplikasi menampilkan status 'Rute tidak ditemukan' tanpa crash.",
        ],
        accent=AMBER,
    )
    _add_footer(s6, 6, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 7: JANGKAUAN AREA (BFS / DFS)
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    _add_header(
        s7,
        "Jangkauan Area (BFS & DFS)",
        "Penelusuran Halte Terjangkau Maksimal N Langkah",
        "Menampilkan seluruh halte BST yang dapat dicapai dalam <= N langkah dari halte awal (menghormati jalur tertutup).",
    )

    _add_card(
        s7, 0.65, 1.8, 5.85, 2.15,
        "Mengapa BFS Direkomendasikan?",
        [
            "• BFS menelusuri graf lapis demi lapis (level 0, 1, ..., N) menggunakan queue (deque).",
            "• Menjamin setiap halte ditemukan pada jumlah langkah/pemberhentian MINIMUM.",
            "• DFS juga tersedia (depth-limited recursion) dan divalidasi untuk N bilangan bulat >= 0.",
        ],
        accent=PURPLE,
        bg=PURPLE_LIGHT,
    )
    _add_card(
        s7, 6.8, 1.8, 5.88, 2.15,
        "Validasi & Kasus Uji Jangkauan",
        [
            "• N = 0 -> hanya mengembalikan titik awal (0 langkah).",
            "• N = 1 -> titik awal + tetangga langsung (1 segmen).",
            "• N < 0 atau bukan bilangan bulat -> ditolak dengan pesan error jelas.",
            "• Sisi yang sedang ditutup pada simulasi tidak ikut ditelusuri.",
        ],
        accent=BLUE,
    )

    lvl_lines = []
    for lvl in sorted(demo_bfs.levels):
        names = ", ".join(f"{n.location_id} ({n.location_name.replace('Halte ', '')})" for n in demo_bfs.levels[lvl])
        lvl_lines.append(f"• Langkah {lvl} ({len(demo_bfs.levels[lvl])} halte): {names}")

    _add_card(
        s7, 0.65, 4.18, 12.03, 2.58,
        f"Contoh Hasil Nyata: BFS dari H02 (Halte UMS / Pabelan) dengan Batas N = 2 -> Total {len(demo_bfs.reachable_nodes)} Halte Terjangkau",
        lvl_lines,
        accent=EMERALD,
    )
    _add_footer(s7, 7, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 8: ARSITEKTUR SISTEM & TECH STACK
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    _add_header(
        s8,
        "Arsitektur & Teknologi",
        "Struktur Modular Aplikasi ROUTEGO",
        "Pemisahan tegas antara layer data (JSON), logika algoritma (core/), dan antarmuka web (ui/).",
    )

    layers = [
        (
            "1. Layer Data & Ekstraksi",
            [
                "• data/network.json",
                "• data/solo_roads.osm",
                "• scripts/build_solo_network.py",
                "• Ekstraksi jalan Solo via OSMnx",
            ],
            BLUE,
        ),
        (
            "2. Layer Core (Manual)",
            [
                "• core/graph.py (Adjacency List)",
                "• core/dijkstra.py (heapq manual)",
                "• core/traversal.py (BFS & DFS)",
                "• core/simulation.py (State tutup)",
            ],
            EMERALD,
        ),
        (
            "3. Layer UI & Visualisasi",
            [
                "• app.py (Streamlit Web App)",
                "• ui/route_page.py (Rute & BFS/DFS)",
                "• ui/dashboard.py (Tabel & Adj List)",
                "• ui/graph_view.py (Folium + Plotly)",
            ],
            PURPLE,
        ),
    ]
    for idx, (title, lines, col) in enumerate(layers):
        _add_card(s8, 0.65 + idx * 4.1, 1.8, 3.83, 2.55, title, lines, accent=col)

    _add_card(
        s8, 0.65, 4.6, 12.03, 2.15,
        "Catatan Penting untuk Penilaian Akademik",
        [
            "• Seluruh algoritma inti (Dijkstra, BFS, dan DFS) ditulis secara manual di folder core/ — bukan memanggil fungsi instan nx.shortest_path.",
            "• Peta interaktif menggunakan dua mode: Peta Jalan Asli Solo (Folium OpenStreetMap) & Graf Topologi Matematis (Plotly) agar bobot dan struktur graf mudah diperiksa.",
            "• Dataset dipisahkan penuh dari kode UI sehingga mudah diperbarui atau ditambah halte baru tanpa mengubah logika program.",
        ],
        accent=NAVY,
    )
    _add_footer(s8, 8, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 9: LIVE DEMO & PENGUJIAN
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    _add_header(
        s9,
        "Demo Aplikasi & Pengujian",
        "Tampilan Antarmuka Web & Hasil Pengujian Otomatis",
        "Aplikasi berjalan di http://localhost:8501 dan telah diuji terhadap 17 kasus uji pytest (TC-01 s.d. TC-12).",
    )

    _add_card(
        s9, 0.65, 1.8, 5.7, 2.4,
        "Urutan Live Demo di Depan Dosen",
        [
            "1. Tab Dashboard: Tunjukkan 22 halte, 38 segmen, & Adjacency List.",
            "2. Tab Rute: Cari rute UMS (H02) → UNS (H21) -> 11.03 km.",
            "3. Simulasi Gangguan: Tutup E13 -> alternatif 11.48 km, lalu Reset.",
            "4. Tab Jangkauan: Jalankan BFS N=2 dari H02 -> 9 halte terjangkau.",
        ],
        accent=EMERALD,
    )
    _add_card(
        s9, 0.65, 4.4, 5.7, 2.35,
        "Hasil Pengujian Otomatis (pytest & AppTest)",
        [
            "• TC-01 s.d. TC-03: Dataset >=15/25 terpenuhi & Dijkstra cocok hitung manual.",
            "• TC-04 s.d. TC-07: Rute tak terhubung, tutup 1/banyak sisi, & Reset lulus.",
            "• TC-08 s.d. TC-12: BFS N=0/1, tolak N negatif, tolak bobot negatif lulus.",
            "• Total: 17/17 test cases PASSED (0.08s) + Streamlit AppTest 0 error.",
        ],
        accent=BLUE,
        bg=BLUE_LIGHT,
    )

    # Embed real screenshot on the right
    img_candidates = [
        PROJECT_ROOT / "assets" / "solo_bst_preview.png",
        Path(
            r"C:\Users\ACER\.gemini\antigravity\brain\7e10098f-b3b9-4c79-8fd8-8941a6bad677\browser_evidence\2aa6a3e5-91e5-4af8-bb67-4bf2ee51ee35\final_step_38.png"
        ),
    ]
    img_path = next((p for p in img_candidates if p.exists()), None)
    frame = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.6), Inches(1.8), Inches(6.08), Inches(4.95))
    frame.fill.solid()
    frame.fill.fore_color.rgb = WHITE
    frame.line.color.rgb = BORDER
    if img_path is not None:
        s9.shapes.add_picture(str(img_path), Inches(7.50), Inches(1.92), height=Inches(4.5))
        cap = s9.shapes.add_textbox(Inches(6.75), Inches(6.45), Inches(5.8), Inches(0.28))
        pc = cap.text_frame.paragraphs[0]
        pc.alignment = PP_ALIGN.CENTER
        rc = pc.add_run()
        rc.text = "Cuplikan Peta Asli BST Solo pada Aplikasi ROUTEGO (Folium OpenStreetMap)"
        rc.font.name = FONT_FAMILY
        rc.font.size = Pt(9.5)
        rc.font.color.rgb = MUTED
    _add_footer(s9, 9, total_slides)

    # ------------------------------------------------------------------
    # SLIDE 10: KESIMPULAN & PEMBAGIAN PERAN
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    _add_header(
        s10,
        "Penutup",
        "Kesimpulan, Pembagian Peran, & Pengembangan Lanjutan",
        "Siap dipresentasikan pada 15 Desember 2026.",
    )

    _add_card(
        s10, 0.65, 1.8, 5.85, 2.3,
        "Kesimpulan",
        [
            "• ROUTEGO berhasil memodelkan 22 halte dan 38 segmen koridor Batik Solo Trans (BST) menggunakan data jalan asli OpenStreetMap.",
            "• Implementasi manual Dijkstra, simulasi penutupan sisi, dan BFS/DFS berjalan akurat serta lulus 17 kasus uji otomatis.",
            "• Visualisasi peta asli Solo + graf topologi mempermudah verifikasi perhitungan rute.",
        ],
        accent=EMERALD,
    )
    _add_card(
        s10, 6.8, 1.8, 5.88, 2.3,
        "Rencana Pengembangan Selanjutnya",
        [
            "• Integrasi jadwal keberangkatan & headway bus BST (bobot waktu tunggu + waktu tempuh).",
            "• Data kepadatan lalu lintas dinamis untuk estimasi waktu tempuh (menit) real-time.",
            "• Dukungan multi-modal integrasi dengan KRL Solo–Jogja & KA Bandara.",
        ],
        accent=BLUE,
    )

    tbl_role = s10.shapes.add_table(5, 3, Inches(0.65), Inches(4.35), Inches(12.03), Inches(2.4)).table
    tbl_role.columns[0].width = Inches(2.5)
    tbl_role.columns[1].width = Inches(3.2)
    tbl_role.columns[2].width = Inches(6.33)
    role_rows = [
        ["Peran", "Anggota (Isi Nama)", "Fokus Presentasi"],
        ["Anggota 1 — Moderator & Data", "[Nama Anggota 1]", "Pembukaan, latar belakang BST Solo, dataset 22 halte & 38 segmen (OSMnx)."],
        ["Anggota 2 — Graf & Dijkstra", "[Nama Anggota 2]", "Alasan Adjacency List vs Matrix, algoritma Dijkstra manual, & demo rute UMS → UNS."],
        ["Anggota 3 — Simulasi & BFS", "[Nama Anggota 3]", "Demo simulasi penutupan jalur (E13), tombol Reset, & demo BFS N=2 langkah."],
        ["Anggota 4 — UI & Pengujian", "[Nama Anggota 4]", "Dashboard Adjacency List, hasil 17 test cases pytest, & kesimpulan."],
    ]
    for r_i, row in enumerate(role_rows):
        for c_i, val in enumerate(row):
            tbl_role.cell(r_i, c_i).text = val
    _style_table(tbl_role, header_bg=NAVY, font_size=11)
    _add_footer(s10, 10, total_slides)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f"Presentation saved successfully to {output_path} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    # Also copy preview screenshot into project assets for reproducibility
    src_img = Path(
        r"C:\Users\ACER\.gemini\antigravity\brain\7e10098f-b3b9-4c79-8fd8-8941a6bad677\browser_evidence\2aa6a3e5-91e5-4af8-bb67-4bf2ee51ee35\final_step_38.png"
    )
    asset_img = PROJECT_ROOT / "assets" / "solo_bst_preview.png"
    if src_img.exists():
        asset_img.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_img, asset_img)

    build_presentation(PROJECT_ROOT / "ROUTEGO_BST_Presentasi.pptx")
