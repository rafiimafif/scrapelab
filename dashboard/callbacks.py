"""
ScrapeLab — Dashboard Callbacks
All Dash callbacks: KPI cards, chart updates, table, stats, and re-scrape.
"""

import os
import threading
import logging

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, no_update, html
from dash.exceptions import PreventUpdate

logger = logging.getLogger("scrapelab.callbacks")

_scrape_thread = None
_scrape_done = False
_scrape_error = None
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

# Chart template (no title — applied separately to avoid conflicts)
CT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#94a3b8", family="Inter, sans-serif", size=11),
    margin=dict(l=40, r=16, t=44, b=36),
    xaxis=dict(gridcolor="rgba(148,163,184,0.06)", zeroline=False),
    yaxis=dict(gridcolor="rgba(148,163,184,0.06)", zeroline=False),
    hoverlabel=dict(bgcolor="#111520", font_color="#f0f4f8", font_size=12, bordercolor="rgba(0,200,150,0.3)"),
)


def _style_fig(fig, title: str, height: int = 320):
    """Apply chart template and a styled title."""
    fig.update_layout(
        **CT,
        height=height,
        title=dict(text=title, font=dict(size=13, color="#f0f4f8"), x=0.02, y=0.97),
    )
    return fig



def _discover_datasets() -> dict[str, str]:
    datasets: dict[str, str] = {}
    if not os.path.isdir(DATA_DIR):
        return datasets
    for root, _dirs, files in os.walk(DATA_DIR):
        for f in sorted(files):
            if f.endswith(".csv") and "cleaned" in f:
                label = f.replace("_cleaned_", " ").replace(".csv", "").replace("_", " ").title()
                datasets[label] = os.path.join(root, f)
    if not datasets:
        for root, _dirs, files in os.walk(DATA_DIR):
            for f in sorted(files):
                if f.endswith(".csv") and "raw" in f:
                    label = f.replace("_raw_", " ").replace(".csv", "").replace("_", " ").title()
                    datasets[label] = os.path.join(root, f)
    return datasets


def _load_df(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


def _apply_search(df: pd.DataFrame, search: str | None) -> pd.DataFrame:
    if not search:
        return df
    mask = df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
    return df[mask]


def _empty_fig(msg: str = ""):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color="#64748b"))
    _style_fig(fig, "", height=300)
    fig.update_layout(xaxis=dict(visible=False), yaxis=dict(visible=False))
    return fig


def _build_kpi_cards(df: pd.DataFrame) -> list:
    """Build 4 KPI cards for the hero row."""
    cards = []

    # 1. Total Rows
    cards.append(html.Div(className="kpi-card", children=[
        html.Div(className="kpi-left", children=[
            html.Span("Total Rows", className="kpi-label"),
            html.Span(f"{len(df):,}", className="kpi-value"),
            html.Span("records loaded", className="kpi-sub"),
        ]),
        html.Div(className="kpi-icon-wrap kpi-icon-green", children=[
            html.I(className="fas fa-layer-group"),
        ]),
    ]))

    # 2. Columns
    cards.append(html.Div(className="kpi-card", children=[
        html.Div(className="kpi-left", children=[
            html.Span("Columns", className="kpi-label"),
            html.Span(f"{len(df.columns)}", className="kpi-value"),
            html.Span("data fields", className="kpi-sub"),
        ]),
        html.Div(className="kpi-icon-wrap kpi-icon-blue", children=[
            html.I(className="fas fa-th-large"),
        ]),
    ]))

    # 3. Data completeness
    total_cells = len(df) * len(df.columns)
    filled = total_cells - df.isnull().sum().sum() if total_cells > 0 else 0
    pct = (filled / total_cells * 100) if total_cells > 0 else 0
    cards.append(html.Div(className="kpi-card", children=[
        html.Div(className="kpi-left", children=[
            html.Span("Completeness", className="kpi-label"),
            html.Span(f"{pct:.1f}%", className="kpi-value"),
            html.Span("data filled", className="kpi-sub"),
        ]),
        html.Div(className="kpi-icon-wrap kpi-icon-purple", children=[
            html.I(className="fas fa-check-circle"),
        ]),
    ]))

    # 4. Unique values (first text column)
    text_cols = df.select_dtypes(include=["object"]).columns
    if len(text_cols) > 0:
        unique = df[text_cols[0]].nunique()
        cards.append(html.Div(className="kpi-card", children=[
            html.Div(className="kpi-left", children=[
                html.Span("Unique Entries", className="kpi-label"),
                html.Span(f"{unique:,}", className="kpi-value"),
                html.Span(f"in {text_cols[0]}", className="kpi-sub"),
            ]),
            html.Div(className="kpi-icon-wrap kpi-icon-amber", children=[
                html.I(className="fas fa-fingerprint"),
            ]),
        ]))
    else:
        num_cols = df.select_dtypes(include=[np.number]).columns
        if len(num_cols) > 0:
            avg = df[num_cols[0]].mean()
            cards.append(html.Div(className="kpi-card", children=[
                html.Div(className="kpi-left", children=[
                    html.Span("Average", className="kpi-label"),
                    html.Span(f"{avg:,.1f}", className="kpi-value"),
                    html.Span(f"in {num_cols[0]}", className="kpi-sub"),
                ]),
                html.Div(className="kpi-icon-wrap kpi-icon-amber", children=[
                    html.I(className="fas fa-calculator"),
                ]),
            ]))

    return cards


def _build_stats_html(df: pd.DataFrame) -> list:
    cards = []
    cards.append(html.Div([
        html.Span("Rows", className="stat-label"),
        html.Span(f"{len(df):,}", className="stat-value"),
    ], className="stat-card"))
    cards.append(html.Div([
        html.Span("Columns", className="stat-label"),
        html.Span(f"{len(df.columns)}", className="stat-value"),
    ], className="stat-card"))

    for col in df.columns[:5]:
        missing = df[col].isnull().sum()
        missing_pct = (missing / len(df) * 100) if len(df) > 0 else 0
        numeric = pd.to_numeric(df[col], errors="coerce")
        if numeric.notna().sum() > len(df) * 0.5:
            mean_val = numeric.mean()
            median_val = numeric.median()
            cards.append(html.Div([
                html.Span(col, className="stat-label"),
                html.Span(f"μ {mean_val:.1f} · M {median_val:.1f} · ∅ {missing_pct:.0f}%", className="stat-value-sm"),
            ], className="stat-card"))
        else:
            unique = df[col].nunique()
            cards.append(html.Div([
                html.Span(col, className="stat-label"),
                html.Span(f"{unique} unique · ∅ {missing_pct:.0f}%", className="stat-value-sm"),
            ], className="stat-card"))
    return cards


def register_callbacks(app):

    # ---- Dataset dropdown ---- #
    @app.callback(
        Output("dd-dataset", "options"),
        Output("dd-dataset", "value"),
        Input("current-dataset", "data"),
    )
    def update_dataset_options(_):
        datasets = _discover_datasets()
        options = [{"label": k, "value": v} for k, v in datasets.items()]
        value = list(datasets.values())[0] if datasets else None
        return options, value

    # ---- Column dropdown ---- #
    @app.callback(
        Output("dd-column", "options"),
        Output("dd-column", "value"),
        Input("dd-dataset", "value"),
    )
    def update_column_options(path):
        if not path or not os.path.exists(path):
            return [], None
        df = _load_df(path)
        opts = [{"label": c, "value": c} for c in df.columns]
        return opts, df.columns[0] if len(df.columns) > 0 else None

    # ---- KPI cards ---- #
    @app.callback(
        Output("kpi-row", "children"),
        Input("dd-dataset", "value"),
    )
    def update_kpi(path):
        if not path or not os.path.exists(path):
            return []
        df = _load_df(path)
        return _build_kpi_cards(df)

    # ---- Stats panel ---- #
    @app.callback(
        Output("stats-panel", "children"),
        Input("dd-dataset", "value"),
    )
    def update_stats(path):
        if not path or not os.path.exists(path):
            return html.P("No data loaded.", className="no-data-msg")
        return _build_stats_html(_load_df(path))

    # ---- Bar chart ---- #
    @app.callback(
        Output("chart-bar", "figure"),
        Input("dd-dataset", "value"),
        Input("dd-column", "value"),
        Input("input-search", "value"),
    )
    def update_bar(path, column, search):
        if not path or not os.path.exists(path):
            return _empty_fig("No data")
        try:
            df = _apply_search(_load_df(path), search)
            if not column or column not in df.columns:
                return _empty_fig("Select a column")
            numeric = pd.to_numeric(df[column], errors="coerce")
            if numeric.notna().sum() > len(df) * 0.3:
                fig = go.Figure(go.Histogram(
                    x=numeric.dropna().values, nbinsx=20,
                    marker=dict(color="rgba(0,200,150,0.7)", line=dict(color="#00c896", width=1)),
                ))
                _style_fig(fig, f"Distribution — {column}")
            else:
                counts = df[column].value_counts().head(12)
                fig = go.Figure(go.Bar(
                    x=counts.index.astype(str), y=counts.values,
                    marker=dict(
                        color=counts.values,
                        colorscale=[[0, "rgba(0,200,150,0.3)"], [1, "#00c896"]],
                        line=dict(color="rgba(0,229,160,0.4)", width=1),
                    ),
                ))
                _style_fig(fig, f"Top Values — {column}")
            return fig
        except Exception:
            return _empty_fig("Error rendering chart")

    # ---- Line chart ---- #
    @app.callback(
        Output("chart-line", "figure"),
        Input("dd-dataset", "value"),
        Input("dd-column", "value"),
        Input("input-search", "value"),
    )
    def update_line(path, column, search):
        if not path or not os.path.exists(path):
            return _empty_fig("No data")
        try:
            df = _apply_search(_load_df(path), search)
            if not column or column not in df.columns:
                return _empty_fig("Select a column")
            numeric = pd.to_numeric(df[column], errors="coerce")
            if numeric.notna().sum() > len(df) * 0.1:
                vals = numeric.dropna().values
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    y=vals, mode="lines",
                    line=dict(color="#00c896", width=2, shape="spline"),
                    fill="tozeroy",
                    fillcolor="rgba(0,200,150,0.08)",
                ))
                _style_fig(fig, f"Trend — {column}")
            else:
                cumcounts = list(range(1, len(df) + 1))
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    y=cumcounts, mode="lines",
                    line=dict(color="#3b82f6", width=2, shape="spline"),
                    fill="tozeroy",
                    fillcolor="rgba(59,130,246,0.08)",
                ))
                _style_fig(fig, f"Cumulative — {column}")
            return fig
        except Exception:
            return _empty_fig("Error rendering chart")

    # ---- Scatter / Heatmap ---- #
    @app.callback(
        Output("chart-scatter", "figure"),
        Input("dd-dataset", "value"),
        Input("input-search", "value"),
    )
    def update_scatter(path, search):
        if not path or not os.path.exists(path):
            return _empty_fig("No data")
        df = _apply_search(_load_df(path), search)
        num_cols = [c for c in df.columns if pd.to_numeric(df[c], errors="coerce").notna().sum() > len(df) * 0.3]
        if len(num_cols) >= 2:
            fig = go.Figure(go.Scatter(
                x=df[num_cols[0]], y=df[num_cols[1]],
                mode="markers",
                marker=dict(
                    size=8, color="#00c896", opacity=0.6,
                    line=dict(color="#00e5a0", width=1),
                ),
            ))
            _style_fig(fig, f"Scatter — {num_cols[0]} vs {num_cols[1]}", height=340)
            fig.update_layout(xaxis_title=num_cols[0], yaxis_title=num_cols[1])
        elif len(num_cols) == 1:
            fig = go.Figure(go.Histogram(
                x=df[num_cols[0]], nbinsx=25,
                marker=dict(color="rgba(139,92,246,0.6)", line=dict(color="#8b5cf6", width=1)),
            ))
            _style_fig(fig, f"Distribution — {num_cols[0]}", height=340)
        else:
            missing = df.isnull().astype(int)
            fig = px.imshow(
                missing.T, color_continuous_scale=[[0, "#0c0e14"], [1, "#00c896"]],
                title="Missing Values Heatmap", aspect="auto",
            )
            _style_fig(fig, "Missing Values Heatmap", height=340)
        return fig

    # ---- Data table ---- #
    @app.callback(
        Output("data-table", "columnDefs"),
        Output("data-table", "rowData"),
        Output("table-row-badge", "children"),
        Input("dd-dataset", "value"),
        Input("input-search", "value"),
    )
    def update_table(path, search):
        if not path or not os.path.exists(path):
            return [], [], ""
        df = _apply_search(_load_df(path), search)
        col_defs = [{"field": c, "headerName": c.replace("_", " ").title()} for c in df.columns]
        rows = df.head(500).to_dict("records")
        return col_defs, rows, f"{len(df):,} rows"

    # ---- Re-scrape ---- #
    @app.callback(
        Output("scrape-feedback", "children"),
        Output("scrape-poll", "disabled"),
        Input("btn-rescrape", "n_clicks"),
        prevent_initial_call=True,
    )
    def trigger_rescrape(n):
        global _scrape_thread, _scrape_done, _scrape_error
        if _scrape_thread and _scrape_thread.is_alive():
            return html.P("⏳ Scrape already running…", className="text-warning"), False
        _scrape_done = False
        _scrape_error = None

        def _run():
            global _scrape_done, _scrape_error
            try:
                import yaml
                cfg_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")
                with open(cfg_path) as f:
                    config = yaml.safe_load(f)
                from scraper.scraper_router import ScraperRouter
                from pipeline.cleaner import DataCleaner
                router = ScraperRouter(config)
                cleaner = DataCleaner(config)
                for name, raw_df in router.run_all().items():
                    cleaner.clean(raw_df, name, output_dir=os.path.join(DATA_DIR, "latest"))
                _scrape_done = True
            except Exception as e:
                _scrape_error = str(e)
                _scrape_done = True

        _scrape_thread = threading.Thread(target=_run, daemon=True)
        _scrape_thread.start()
        return html.P("🔄 Scraping started…", className="text-info"), False

    # ---- Poll scrape ---- #
    @app.callback(
        Output("scrape-feedback", "children", allow_duplicate=True),
        Output("scrape-poll", "disabled", allow_duplicate=True),
        Output("current-dataset", "data", allow_duplicate=True),
        Input("scrape-poll", "n_intervals"),
        prevent_initial_call=True,
    )
    def poll_scrape(_):
        global _scrape_done, _scrape_error
        if not _scrape_done:
            return html.P("⏳ Scraping in progress…", className="text-info"), False, no_update
        if _scrape_error:
            msg = html.P(f"❌ Error: {_scrape_error}", className="text-danger")
            _scrape_done = False
            return msg, True, no_update
        _scrape_done = False
        return html.P("✅ Scrape complete!", className="text-success"), True, "reload"
