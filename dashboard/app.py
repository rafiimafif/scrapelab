"""
ScrapeLab — Dashboard Entry Point
Launches the Dash web app on http://localhost:8050
"""

import os
import sys
import logging

import dash
import dash_bootstrap_components as dbc

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dashboard.layout import build_layout
from dashboard.callbacks import register_callbacks

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s — %(message)s",
    datefmt="%H:%M:%S",
)

external_stylesheets = [
    dbc.themes.DARKLY,
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css",
    "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap",
]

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

app.index_string = open(
    os.path.join(os.path.dirname(__file__), "index.html"), "r"
).read()

server = app.server

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8050)
