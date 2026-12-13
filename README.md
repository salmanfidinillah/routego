# ROUTEGO — Sistem Rekomendasi Rute Halte Batik Solo Trans (BST)

Aplikasi web berbasis **Python + Streamlit** untuk memodelkan jaringan halte dan koridor **Batik Solo Trans (BST Koridor 1–6)** di Solo Raya sebagai graf berbobot menggunakan data jalan asli **OpenStreetMap (OSMnx)**, lengkap dengan implementasi manual **Dijkstra**, **Simulasi Penutupan Jalur/Koridor**, dan **BFS/DFS Jangkauan Maksimal $N$ Langkah**.

## Struktur Proyek
```
routego/
├── app.py                        # Entry point aplikasi Streamlit
├── requirements.txt              # Dependensi Python
├── data/
│   └── network.json              # Dataset graf jaringan jalan Solo (OSMnx)
├── scripts/
│   └── build_solo_network.py     # Skrip ekstraksi data jalan Solo dari OpenStreetMap
├── core/
│   ├── graph.py                  # Struktur data graf, adjacency list, validasi
│   ├── dijkstra.py               # Implementasi manual Dijkstra (heapq)
│   ├── traversal.py              # Implementasi manual BFS & DFS batas N langkah
│   └── simulation.py             # State & perbandingan simulasi penutupan jalur
├── ui/
│   ├── dashboard.py              # Ringkasan KPI, tabel data, adjacency list viewer
│   ├── route_page.py             # Halaman pencarian rute, gangguan, & jangkauan
│   └── graph_view.py             # Visualisasi peta Solo (Folium) & graf (Plotly)
└── tests/
    └── test_routego.py           # Pengujian otomatis TC-01 s.d. TC-12
```

## Cara Menjalankan
1. Aktifkan virtual environment:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
2. (Opsional) Perbarui dataset jalan Solo langsung dari OpenStreetMap:
   ```powershell
   python scripts/build_solo_network.py
   ```
3. Jalankan aplikasi web Streamlit:
   ```powershell
   streamlit run app.py
   ```
4. Jalankan pengujian otomatis (`pytest`):
   ```powershell
   pytest -v
   ```
