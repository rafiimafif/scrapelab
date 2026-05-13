"""
ScrapeLab — Dashboard Layout
Defines the full Dash UI: sidebar, charts, stats panel, and data table.
"""

import dash_ag_grid as dag
from dash import dcc, html
import dash_bootstrap_components as dbc


def build_layout():
    """Return the top-level Dash layout."""
    return html.Div(
        id="app-container",
        children=[
            # -- Hidden stores --
            dcc.Store(id="current-dataset", data=None),
            dcc.Store(id="scrape-status", data=None),
            dcc.Interval(id="scrape-poll", interval=2000, disabled=True),

            # -- Navbar --
            _navbar(),

            # -- Main content --
            dbc.Container(
                fluid=True,
                className="main-content",
                children=[
                    dbc.Row([
                        # Sidebar
                        dbc.Col(_sidebar(), width=3, className="sidebar-col"),
                        # Content area
                        dbc.Col(_content_area(), width=9, className="content-col"),
                    ]),
                ],
            ),

            # -- Footer --
            _footer(),
        ],
    )


# ================================================================ #
#  Components                                                       #
# ================================================================ #

def _navbar():
    return dbc.Navbar(
        dbc.Container([
            dbc.NavbarBrand(
                [html.Span("🧪", className="brand-icon"), " ScrapeLab"],
                className="brand-text",
            ),
            dbc.Nav([
                dbc.NavItem(dbc.NavLink("Dashboard", href="/", active=True)),
                dbc.NavItem(
                    dbc.Button(
                        [html.I(className="fas fa-sync-alt me-2"), "Re-scrape"],
                        id="btn-rescrape",
                        color="success",
                        size="sm",
                        className="rescrape-btn",
                    )
                ),
            ], className="ms-auto", navbar=True),
        ], fluid=True),
        color="dark",
        dark=True,
        className="app-navbar",
    )


def _sidebar():
    return html.Div(
        className="sidebar-panel",
        children=[
            html.H5("⚙ Filters", className="sidebar-title"),
            html.Hr(),

            # Dataset selector
            html.Label("Dataset", className="filter-label"),
            dcc.Dropdown(
                id="dd-dataset",
                placeholder="Select a dataset…",
                className="filter-dropdown",
            ),

            html.Br(),

            # Column filter
            html.Label("Column", className="filter-label"),
            dcc.Dropdown(
                id="dd-column",
                placeholder="Select column…",
                className="filter-dropdown",
            ),

            html.Br(),

            # Date range (shown only when date columns exist)
            html.Div(
                id="date-range-container",
                style={"display": "none"},
                children=[
                    html.Label("Date Range", className="filter-label"),
                    dcc.DatePickerRange(
                        id="date-range",
                        className="filter-date",
                    ),
                    html.Br(),
                ],
            ),

            # Search input
            html.Label("Search Rows", className="filter-label"),
            dbc.Input(
                id="input-search",
                placeholder="Search…",
                type="text",
                className="filter-search",
            ),

            html.Br(),

            # Summary stats
            html.Div(id="stats-panel", className="stats-panel"),

            # Scrape status
            html.Div(id="scrape-feedback", className="scrape-feedback"),
        ],
    )


def _content_area():
    return html.Div(
        className="content-panel",
        children=[
            # Charts row 1
            dbc.Row([
                dbc.Col(dcc.Graph(id="chart-bar", className="chart-card"), md=6),
                dbc.Col(dcc.Graph(id="chart-line", className="chart-card"), md=6),
            ], className="chart-row"),

            # Charts row 2
            dbc.Row([
                dbc.Col(dcc.Graph(id="chart-scatter", className="chart-card"), md=12),
            ], className="chart-row"),

            # Data table
            html.Div(
                className="table-card",
                children=[
                    html.H5("📋 Raw Data", className="table-title"),
                    dag.AgGrid(
                        id="data-table",
                        columnDefs=[],
                        rowData=[],
                        defaultColDef={
                            "filter": True,
                            "sortable": True,
                            "resizable": True,
                            "floatingFilter": True,
                        },
                        dashGridOptions={
                            "pagination": True,
                            "paginationPageSize": 20,
                            "animateRows": True,
                        },
                        className="ag-theme-alpine-dark",
                        style={"height": "500px"},
                    ),
                ],
            ),
        ],
    )


def _footer():
    return html.Footer(
        html.P("ScrapeLab v1.0.0 — Experiment with Web Data"),
        className="app-footer",
    )
