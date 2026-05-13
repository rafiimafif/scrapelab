"""
ScrapeLab — Dashboard Layout
Premium dark-lab UI with glassmorphism, KPI cards, and animated accents.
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
            html.Div(
                className="main-content",
                children=[
                    # KPI hero row
                    html.Div(id="kpi-row", className="kpi-row"),

                    # Body: sidebar + charts
                    html.Div(
                        className="body-grid",
                        children=[
                            _sidebar(),
                            _content_area(),
                        ],
                    ),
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
    return html.Nav(
        className="app-navbar",
        children=[
            html.Div(
                className="nav-inner",
                children=[
                    # Left: brand
                    html.Div(
                        className="nav-brand",
                        children=[
                            html.Div(className="brand-glow"),
                            html.Span("🧪", className="brand-icon"),
                            html.Span("Scrape", className="brand-word-1"),
                            html.Span("Lab", className="brand-word-2"),
                        ],
                    ),
                    # Right: actions
                    html.Div(
                        className="nav-actions",
                        children=[
                            html.Div(
                                className="nav-status-pill",
                                children=[
                                    html.Span(className="status-dot"),
                                    html.Span("Live", className="status-text"),
                                ],
                            ),
                            html.Button(
                                id="btn-rescrape",
                                className="rescrape-btn",
                                children=[
                                    html.I(className="fas fa-bolt"),
                                    html.Span("Re-scrape"),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )


def _sidebar():
    return html.Aside(
        className="sidebar-panel",
        children=[
            # Header
            html.Div(
                className="sidebar-header",
                children=[
                    html.Div(className="sidebar-header-icon", children=[
                        html.I(className="fas fa-sliders-h"),
                    ]),
                    html.Span("Control Panel", className="sidebar-title"),
                ],
            ),

            html.Div(className="sidebar-divider"),

            # Dataset selector
            html.Div(className="filter-group", children=[
                html.Div(className="filter-group-header", children=[
                    html.I(className="fas fa-database filter-icon"),
                    html.Label("Dataset", className="filter-label"),
                ]),
                dcc.Dropdown(
                    id="dd-dataset",
                    placeholder="Select a dataset…",
                    className="filter-dropdown",
                    clearable=False,
                ),
            ]),

            # Column filter
            html.Div(className="filter-group", children=[
                html.Div(className="filter-group-header", children=[
                    html.I(className="fas fa-columns filter-icon"),
                    html.Label("Column", className="filter-label"),
                ]),
                dcc.Dropdown(
                    id="dd-column",
                    placeholder="Select column…",
                    className="filter-dropdown",
                ),
            ]),

            # Date range (shown only when date columns exist)
            html.Div(
                id="date-range-container",
                style={"display": "none"},
                children=[
                    html.Div(className="filter-group", children=[
                        html.Div(className="filter-group-header", children=[
                            html.I(className="fas fa-calendar-alt filter-icon"),
                            html.Label("Date Range", className="filter-label"),
                        ]),
                        dcc.DatePickerRange(id="date-range", className="filter-date"),
                    ]),
                ],
            ),

            # Search input
            html.Div(className="filter-group", children=[
                html.Div(className="filter-group-header", children=[
                    html.I(className="fas fa-search filter-icon"),
                    html.Label("Search", className="filter-label"),
                ]),
                dbc.Input(
                    id="input-search",
                    placeholder="Filter rows…",
                    type="text",
                    className="filter-search",
                ),
            ]),

            html.Div(className="sidebar-divider"),

            # Summary stats
            html.Div(className="sidebar-section-header", children=[
                html.I(className="fas fa-chart-pie sidebar-section-icon"),
                html.Span("Statistics", className="sidebar-section-title"),
            ]),
            html.Div(id="stats-panel", className="stats-panel"),

            # Scrape status
            html.Div(id="scrape-feedback", className="scrape-feedback"),
        ],
    )


def _content_area():
    return html.Main(
        className="content-panel",
        children=[
            # Charts row 1: bar + line
            html.Div(
                className="charts-grid-2",
                children=[
                    html.Div(className="chart-wrapper", children=[
                        html.Div(className="chart-header", children=[
                            html.Div(className="chart-header-left", children=[
                                html.I(className="fas fa-chart-bar chart-icon"),
                                html.Span("Distribution", className="chart-label"),
                            ]),
                            html.Div(className="chart-badge", children="BAR"),
                        ]),
                        dcc.Graph(id="chart-bar", className="chart-graph",
                                  config={"displayModeBar": False}),
                    ]),
                    html.Div(className="chart-wrapper", children=[
                        html.Div(className="chart-header", children=[
                            html.Div(className="chart-header-left", children=[
                                html.I(className="fas fa-chart-line chart-icon"),
                                html.Span("Trend", className="chart-label"),
                            ]),
                            html.Div(className="chart-badge", children="LINE"),
                        ]),
                        dcc.Graph(id="chart-line", className="chart-graph",
                                  config={"displayModeBar": False}),
                    ]),
                ],
            ),

            # Chart row 2: scatter full width
            html.Div(
                className="charts-grid-1",
                children=[
                    html.Div(className="chart-wrapper chart-wrapper-wide", children=[
                        html.Div(className="chart-header", children=[
                            html.Div(className="chart-header-left", children=[
                                html.I(className="fas fa-braille chart-icon"),
                                html.Span("Correlation", className="chart-label"),
                            ]),
                            html.Div(className="chart-badge chart-badge-alt", children="SCATTER"),
                        ]),
                        dcc.Graph(id="chart-scatter", className="chart-graph",
                                  config={"displayModeBar": False}),
                    ]),
                ],
            ),

            # Data table
            html.Div(
                className="table-wrapper",
                children=[
                    html.Div(className="table-header", children=[
                        html.Div(className="table-header-left", children=[
                            html.I(className="fas fa-table table-icon"),
                            html.Span("Data Explorer", className="table-label"),
                        ]),
                        html.Div(className="table-row-count", id="table-row-badge"),
                    ]),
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
                        style={"height": "520px"},
                    ),
                ],
            ),
        ],
    )


def _footer():
    return html.Footer(
        className="app-footer",
        children=[
            html.Div(className="footer-glow"),
            html.Div(
                className="footer-inner",
                children=[
                    html.Span("🧪", className="footer-icon"),
                    html.Span("ScrapeLab v1.0.0", className="footer-brand"),
                    html.Span("—", className="footer-sep"),
                    html.Span("Experiment with Web Data", className="footer-tagline"),
                ],
            ),
        ],
    )
