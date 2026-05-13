"""
ScrapeLab — Dashboard Callbacks
All Dash callbacks: data loading, chart updates, table, stats, and re-scrape.
"""

import os
import glob
import threading
import logging

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, callback, no_update, ctx
from dash.exceptions import PreventUpdate

logger = logging.getLogger("scrapelab.callbacks")

# ---- Module-level state for async scrape ---- #
_scrape_thread = None
_scrape_done = False
_scrape_error = None
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


# ================================================================ #
#  Helpers                                                          #
# ================================================================ #

def _discover_datasets() -> dict[str, str]:
    """Find all cleaned CSV files in data/ subdirectories."""
    datasets: dict[str, str] = {}
    if not os.path.isdir(DATA_DIR):
        return datasets
    for root, _dirs, files in os.walk(DATA_DIR):
        for f in sorted(files):
            if f.endswith(".csv") and "cleaned" in f:
                label = f.replace("_cleaned_", " ").replace(".csv", "").replace("_", " ").title()
                datasets[label] = os.path.join(root, f)
    # Also include raw if no cleaned files exist
    if not datasets:
        for root, _dirs, files in os.walk(DATA_DIR):
            for f in sorted(files):
                if f.endswith(".csv") and "raw" in f:
                    label = f.replace("_raw_", " ").replace(".csv", "").replace("_", " ").title()
                    datasets[label] = os.path.join(root, f)
    return datasets


def _load_df(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    return df


def _build_stats_html(df: pd.DataFrame) -> list:
    from dash import html
    cards = []
    cards.append(html.Div([
        html.Span("Rows", className="stat-label"),
        html.Span(f"{len(df):,}", className="stat-value"),
    ], className="stat-card"))
    cards.append(html.Div([
        html.Span("Columns", className="stat-label"),
        html.Span(f"{len(df.columns)}", className="stat-value"),
    ], className="stat-card"))

    for col in df.columns[:6]:
        missing = df[col].isnull().sum()
        missing_pct = (missing / len(df) * 100) if len(df) > 0 else 0
        numeric = pd.to_numeric(df[col], errors="coerce")
        if numeric.notna().sum() > len(df) * 0.5:
            mean_val = numeric.mean()
            median_val = numeric.median()
            cards.append(html.Div([
                html.Span(col, className="stat-label"),
                html.Span(f"μ={mean_val:.1f}  M={median_val:.1f}  ∅={missing_pct:.0f}%", className="stat-value-sm"),
            ], className="stat-card"))
        else:
            unique = df[col].nunique()
            cards.append(html.Div([
                html.Span(col, className="stat-label"),
                html.Span(f"{unique} unique  ∅={missing_pct:.0f}%", className="stat-value-sm"),
            ], className="stat-card"))
    return cards


CHART_TEMPLATE = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#e0e0e0", family="Inter, sans-serif"),
    margin=dict(l=40, r=20, t=50, b=40),
    xaxis=dict(gridcolor="#1e2130"),
    yaxis=dict(gridcolor="#1e2130"),
)


# ================================================================ #
#  Callbacks                                                        #
# ================================================================ #

def register_callbacks(app):
    """Register all Dash callbacks on the app instance."""

    # ---- Dataset dropdown options ---- #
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

    # ---- Column dropdown options ---- #
    @app.callback(
        Output("dd-column", "options"),
        Output("dd-column", "value"),
        Input("dd-dataset", "value"),
    )
    def update_column_options(dataset_path):
        if not dataset_path or not os.path.exists(dataset_path):
            return [], None
        df = _load_df(dataset_path)
        options = [{"label": c, "value": c} for c in df.columns]
        return options, df.columns[0] if len(df.columns) > 0 else None

    # ---- Stats panel ---- #
    @app.callback(
        Output("stats-panel", "children"),
        Input("dd-dataset", "value"),
    )
    def update_stats(dataset_path):
        if not dataset_path or not os.path.exists(dataset_path):
            from dash import html
            return html.P("No data loaded.", className="no-data-msg")
        df = _load_df(dataset_path)
        return _build_stats_html(df)

    # ---- Bar chart ---- #
    @app.callback(
        Output("chart-bar", "figure"),
        Input("dd-dataset", "value"),
        Input("dd-column", "value"),
        Input("input-search", "value"),
    )
    def update_bar(dataset_path, column, search):
        if not dataset_path or not os.path.exists(dataset_path):
            return _empty_fig("No data")
        df = _load_df(dataset_path)
        df = _apply_search(df, search)
        if column and column in df.columns:
            numeric = pd.to_numeric(df[column], errors="coerce")
            if numeric.notna().sum() > len(df) * 0.3:
                fig = px.histogram(
                    df, x=column, nbins=20,
                    color_discrete_sequence=["#00c896"],
                    title=f"Distribution: {column}",
                )
            else:
                counts = df[column].value_counts().head(15)
                fig = px.bar(
                    x=counts.index.astype(str), y=counts.values,
                    color_discrete_sequence=["#00c896"],
                    title=f"Top Values: {column}",
                    labels={"x": column, "y": "Count"},
                )
        else:
            fig = _empty_fig("Select a column")
        fig.update_layout(**CHART_TEMPLATE)
        return fig

    # ---- Line chart ---- #
    @app.callback(
        Output("chart-line", "figure"),
        Input("dd-dataset", "value"),
        Input("dd-column", "value"),
        Input("input-search", "value"),
    )
    def update_line(dataset_path, column, search):
        if not dataset_path or not os.path.exists(dataset_path):
            return _empty_fig("No data")
        df = _load_df(dataset_path)
        df = _apply_search(df, search)
        if column and column in df.columns:
            numeric = pd.to_numeric(df[column], errors="coerce")
            if numeric.notna().sum() > 0:
                fig = px.line(
                    y=numeric.dropna().values,
                    color_discrete_sequence=["#00c896"],
                    title=f"Trend: {column}",
                    labels={"x": "Index", "y": column},
                )
            else:
                cumcounts = df[column].expanding().count()
                fig = px.line(
                    y=cumcounts.values,
                    color_discrete_sequence=["#00c896"],
                    title=f"Cumulative Rows: {column}",
                    labels={"x": "Index", "y": "Count"},
                )
        else:
            fig = _empty_fig("Select a column")
        fig.update_layout(**CHART_TEMPLATE)
        return fig

    # ---- Scatter / Heatmap ---- #
    @app.callback(
        Output("chart-scatter", "figure"),
        Input("dd-dataset", "value"),
        Input("input-search", "value"),
    )
    def update_scatter(dataset_path, search):
        if not dataset_path or not os.path.exists(dataset_path):
            return _empty_fig("No data")
        df = _load_df(dataset_path)
        df = _apply_search(df, search)
        num_cols = []
        for c in df.columns:
            numeric = pd.to_numeric(df[c], errors="coerce")
            if numeric.notna().sum() > len(df) * 0.3:
                num_cols.append(c)
        if len(num_cols) >= 2:
            fig = px.scatter(
                df, x=num_cols[0], y=num_cols[1],
                color_discrete_sequence=["#00c896"],
                title=f"Scatter: {num_cols[0]} vs {num_cols[1]}",
                opacity=0.7,
            )
        elif len(num_cols) == 1:
            fig = px.histogram(
                df, x=num_cols[0], nbins=25,
                color_discrete_sequence=["#00e5a0"],
                title=f"Distribution: {num_cols[0]}",
            )
        else:
            # Heatmap of missing values
            missing = df.isnull().astype(int)
            fig = px.imshow(
                missing.T, color_continuous_scale=["#0f1117", "#00c896"],
                title="Missing Values Heatmap",
                labels={"x": "Row", "y": "Column"},
                aspect="auto",
            )
        fig.update_layout(**CHART_TEMPLATE)
        return fig

    # ---- Data table ---- #
    @app.callback(
        Output("data-table", "columnDefs"),
        Output("data-table", "rowData"),
        Input("dd-dataset", "value"),
        Input("input-search", "value"),
    )
    def update_table(dataset_path, search):
        if not dataset_path or not os.path.exists(dataset_path):
            return [], []
        df = _load_df(dataset_path)
        df = _apply_search(df, search)
        col_defs = [{"field": c, "headerName": c.replace("_", " ").title()} for c in df.columns]
        row_data = df.head(500).to_dict("records")
        return col_defs, row_data

    # ---- Re-scrape button ---- #
    @app.callback(
        Output("scrape-feedback", "children"),
        Output("scrape-poll", "disabled"),
        Input("btn-rescrape", "n_clicks"),
        prevent_initial_call=True,
    )
    def trigger_rescrape(n_clicks):
        global _scrape_thread, _scrape_done, _scrape_error
        if _scrape_thread and _scrape_thread.is_alive():
            from dash import html
            return html.P("⏳ Scrape already running…", className="text-warning"), False

        _scrape_done = False
        _scrape_error = None

        def _run():
            global _scrape_done, _scrape_error
            try:
                import yaml
                config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")
                with open(config_path) as f:
                    config = yaml.safe_load(f)
                from scraper.scraper_router import ScraperRouter
                from pipeline.cleaner import DataCleaner
                router = ScraperRouter(config)
                cleaner = DataCleaner(config)
                raw_dfs = router.run_all()
                for name, raw_df in raw_dfs.items():
                    cleaner.clean(raw_df, name, output_dir=os.path.join(DATA_DIR, "latest"))
                _scrape_done = True
            except Exception as e:
                _scrape_error = str(e)
                _scrape_done = True

        _scrape_thread = threading.Thread(target=_run, daemon=True)
        _scrape_thread.start()

        from dash import html
        return html.P("🔄 Scraping started…", className="text-info"), False

    # ---- Poll scrape status ---- #
    @app.callback(
        Output("scrape-feedback", "children", allow_duplicate=True),
        Output("scrape-poll", "disabled", allow_duplicate=True),
        Output("current-dataset", "data", allow_duplicate=True),
        Input("scrape-poll", "n_intervals"),
        prevent_initial_call=True,
    )
    def poll_scrape(_):
        global _scrape_done, _scrape_error
        from dash import html
        if not _scrape_done:
            return html.P("⏳ Scraping in progress…", className="text-info"), False, no_update
        if _scrape_error:
            msg = html.P(f"❌ Error: {_scrape_error}", className="text-danger")
            _scrape_done = False
            return msg, True, no_update
        _scrape_done = False
        return html.P("✅ Scrape complete! Reloading…", className="text-success"), True, "reload"


# ================================================================ #
#  Utility                                                          #
# ================================================================ #

def _apply_search(df: pd.DataFrame, search: str | None) -> pd.DataFrame:
    if not search:
        return df
    mask = df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
    return df[mask]


def _empty_fig(msg: str = ""):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=16, color="#555"))
    fig.update_layout(**CHART_TEMPLATE, xaxis=dict(visible=False), yaxis=dict(visible=False))
    return fig
