"""
ScrapeLab — Dashboard Entry Point
Launches the Dash web app on http://localhost:8050
"""

import os
import sys
import logging

import dash
import dash_bootstrap_components as dbc

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dashboard.layout import build_layout
from dashboard.callbacks import register_callbacks

# ---- Logging ---- #
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s — %(message)s",
    datefmt="%H:%M:%S",
)

# ---- External stylesheets ---- #
external_stylesheets = [
    dbc.themes.DARKLY,
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css",
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap",
]

# ---- App instance ---- #
app = dash.Dash(
    __name__,
    title="🧪 ScrapeLab",
    external_stylesheets=external_stylesheets,
    suppress_callback_exceptions=True,
    meta_tags=[
        {"name": "viewport", "content": "width=device-width, initial-scale=1.0"},
        {"name": "description", "content": "ScrapeLab — Advanced Data Scraper with Visual Dashboards"},
    ],
)

app.layout = build_layout()
register_callbacks(app)

# ---- Custom CSS injection ---- #
app.index_string = """<!DOCTYPE html>
<html>
<head>
    {%metas%}
    <title>{%title%}</title>
    {%favicon%}
    {%css%}
    <style>
        /* ============================================ */
        /*  ScrapeLab — Dark Lab Theme                  */
        /* ============================================ */
        :root {
            --bg-primary: #0f1117;
            --bg-secondary: #161b22;
            --bg-card: #1c2333;
            --bg-sidebar: #131720;
            --accent: #00c896;
            --accent-hover: #00e5a0;
            --accent-glow: rgba(0, 200, 150, 0.25);
            --text-primary: #e6edf3;
            --text-secondary: #8b949e;
            --border: #21262d;
            --danger: #f85149;
            --warning: #d29922;
            --info: #58a6ff;
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }

        body {
            background-color: var(--bg-primary) !important;
            color: var(--text-primary) !important;
            font-family: 'Inter', -apple-system, sans-serif !important;
            min-height: 100vh;
        }

        /* Navbar */
        .app-navbar {
            background: var(--bg-secondary) !important;
            border-bottom: 1px solid var(--border);
            padding: 0.6rem 1.5rem;
            backdrop-filter: blur(12px);
        }
        .brand-text {
            font-size: 1.35rem !important;
            font-weight: 700 !important;
            color: var(--accent) !important;
            letter-spacing: -0.5px;
        }
        .brand-icon { font-size: 1.5rem; }
        .rescrape-btn {
            background: linear-gradient(135deg, var(--accent), #00a87a) !important;
            border: none !important;
            font-weight: 600 !important;
            padding: 0.4rem 1.2rem !important;
            border-radius: 8px !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 2px 12px var(--accent-glow) !important;
        }
        .rescrape-btn:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 4px 20px var(--accent-glow) !important;
        }

        /* Main content */
        .main-content {
            padding: 1.5rem 1rem;
            min-height: calc(100vh - 120px);
        }

        /* Sidebar */
        .sidebar-col { padding-right: 0.5rem; }
        .sidebar-panel {
            background: var(--bg-sidebar);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            position: sticky;
            top: 1rem;
        }
        .sidebar-title {
            color: var(--accent) !important;
            font-weight: 600;
            margin-bottom: 0.5rem;
        }
        .filter-label {
            color: var(--text-secondary);
            font-size: 0.78rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            margin-bottom: 0.35rem;
            display: block;
        }

        /* Dropdowns */
        .filter-dropdown .Select-control,
        .filter-dropdown .Select-menu-outer {
            background: var(--bg-card) !important;
            border-color: var(--border) !important;
            color: var(--text-primary) !important;
        }

        /* Search input */
        .filter-search {
            background: var(--bg-card) !important;
            border: 1px solid var(--border) !important;
            color: var(--text-primary) !important;
            border-radius: 8px !important;
        }
        .filter-search:focus {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 2px var(--accent-glow) !important;
        }

        /* Stats panel */
        .stats-panel {
            margin-top: 1rem;
        }
        .stat-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 0.6rem 0.8rem;
            margin-bottom: 0.5rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: border-color 0.2s;
        }
        .stat-card:hover {
            border-color: var(--accent);
        }
        .stat-label {
            color: var(--text-secondary);
            font-size: 0.75rem;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .stat-value {
            color: var(--accent);
            font-family: 'JetBrains Mono', monospace;
            font-size: 1.05rem;
            font-weight: 600;
        }
        .stat-value-sm {
            color: var(--text-primary);
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
        }

        /* Content area */
        .content-col { padding-left: 0.5rem; }
        .content-panel { }

        /* Charts */
        .chart-row { margin-bottom: 1rem; }
        .chart-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 0.5rem;
            transition: border-color 0.3s;
        }
        .chart-card:hover { border-color: var(--accent); }

        /* Plotly modebar */
        .modebar { background: transparent !important; }
        .modebar-btn path { fill: var(--text-secondary) !important; }

        /* Table */
        .table-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1rem;
            margin-top: 1rem;
        }
        .table-title {
            color: var(--accent) !important;
            font-weight: 600;
            margin-bottom: 0.8rem;
        }

        /* AG Grid dark overrides */
        .ag-theme-alpine-dark {
            --ag-background-color: var(--bg-card) !important;
            --ag-header-background-color: var(--bg-secondary) !important;
            --ag-odd-row-background-color: rgba(255,255,255,0.02) !important;
            --ag-row-hover-color: rgba(0,200,150,0.08) !important;
            --ag-border-color: var(--border) !important;
            --ag-font-family: 'JetBrains Mono', monospace !important;
            --ag-font-size: 0.8rem !important;
            border-radius: 8px;
            overflow: hidden;
        }

        /* Footer */
        .app-footer {
            text-align: center;
            padding: 1.2rem;
            color: var(--text-secondary);
            font-size: 0.8rem;
            border-top: 1px solid var(--border);
            margin-top: 2rem;
            font-family: 'JetBrains Mono', monospace;
        }

        /* Scrape feedback */
        .scrape-feedback {
            margin-top: 1rem;
            font-size: 0.85rem;
        }
        .text-info { color: var(--info) !important; }
        .text-success { color: var(--accent) !important; }
        .text-warning { color: var(--warning) !important; }
        .text-danger { color: var(--danger) !important; }

        .no-data-msg {
            color: var(--text-secondary);
            font-style: italic;
            font-size: 0.85rem;
        }

        /* Scrollbar */
        ::-webkit-scrollbar { width: 8px; height: 8px; }
        ::-webkit-scrollbar-track { background: var(--bg-primary); }
        ::-webkit-scrollbar-thumb {
            background: var(--border);
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover { background: var(--text-secondary); }

        /* Animations */
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .sidebar-panel, .chart-card, .table-card, .stat-card {
            animation: fadeIn 0.4s ease-out;
        }

        /* Dash component overrides */
        .dash-dropdown .Select-value-label { color: var(--text-primary) !important; }
        .dash-dropdown .Select-placeholder { color: var(--text-secondary) !important; }
        .DateInput_input { background: var(--bg-card) !important; color: var(--text-primary) !important; }
    </style>
</head>
<body>
    {%app_entry%}
    <footer>
        {%config%}
        {%scripts%}
        {%renderer%}
    </footer>
</body>
</html>"""

server = app.server  # For production WSGI

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8050)
