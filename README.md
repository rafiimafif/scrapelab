# 🧪 ScrapeLab

> **Experiment with Web Data** — v1.0.0

ScrapeLab is a Python-based Advanced Data Scraper with Visual Dashboards. It demonstrates end-to-end data engineering: **scraping → cleaning → analysis → interactive visualization**.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Dash](https://img.shields.io/badge/Dash-Plotly-00c896?logo=plotly&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

### 🕷️ Scraping Layer
- **Dual engine** — BeautifulSoup for static pages, Selenium for JS-rendered content
- **Auto-detection** — Routes pages to the right engine automatically
- **Pagination** — Handles next-link and infinite-scroll patterns
- **Ethical scraping** — Respects `robots.txt`, configurable delays, User-Agent rotation
- **Structured output** — Extracts tables, lists, cards into consistent schemas

### 🧹 Data Cleaning (Pandas)
- Drops duplicates and null-heavy columns (configurable threshold)
- Normalizes data types: parses dates, casts numerics, strips whitespace
- Fills missing values (forward-fill, mean imputation, or sentinel)
- Produces an audit report for every cleaning run

### 🐕 Automated Data Watchdog
- **Data Drift Detection** — Automatically compares current scrape against previous runs
- **Volume Anomaly Alerts** — Detects sudden drops or spikes in scraped row count
- **Schema & Quality Guard** — Alerts if columns disappear or null percentages spike
- Integrated into the automated scheduler for proactive email alerts

### 📊 Interactive Dashboard (Plotly + Dash)
- Dark-themed lab UI with accent green (`#00c896`)
- Sidebar with dataset selector, column filters, and search
- 3 chart types: bar/histogram, time-series line, scatter plot
- Summary statistics panel (row count, mean, median, missing %)
- AG Grid data table with sorting, filtering, and pagination
- **Re-scrape** button — triggers live scraping from the dashboard

### ⏰ Automation (APScheduler)
- Configurable interval scheduling (e.g., every 6 hours)
- Versioned output folders (`data/YYYY-MM-DD_HH-MM/`)
- Logging to file + optional email notifications

---

## 📁 Project Structure

```
scrapelab/
├── scraper/
│   ├── static_scraper.py      # BeautifulSoup logic
│   ├── dynamic_scraper.py     # Selenium logic
│   └── scraper_router.py      # Decides which scraper to use
├── pipeline/
│   ├── cleaner.py             # Pandas cleaning pipeline
│   ├── validator.py           # Schema validation
│   └── watchdog.py            # Automated data drift & anomaly detector
├── dashboard/
│   ├── app.py                 # Dash app entry point
│   ├── layout.py              # UI layout definition
│   └── callbacks.py           # All Dash callbacks
├── scheduler.py               # Automated scraping schedule
├── main.py                    # CLI entry point
├── config.yaml                # URLs, intervals, thresholds
├── requirements.txt
└── README.md
```

---

## 🚀 Setup

### Option 1: Docker (Recommended)
The easiest way to run the full stack (Dashboard + Automated Scheduler) is using Docker Compose.

```bash
# Clone the repository
git clone <repo-url>
cd scrapelab

# Build and start the containers in the background
docker-compose up -d --build

# The Dashboard will be available at http://localhost:8050
# View scheduler logs:
docker-compose logs -f scheduler
```

### Option 2: Local Installation

#### Prerequisites
- Python 3.10+
- Google Chrome (for Selenium dynamic scraping)

#### Installation
```bash
# Clone the repository
git clone <repo-url>
cd scrapelab

# Create a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt
```

---

## 🔧 Usage

### Run a Full Scrape

```bash
# Scrape all targets defined in config.yaml
python main.py scrape

# Scrape a single target
python main.py scrape --target "Quotes to Scrape"

# Custom output directory
python main.py scrape --output data/custom_run
```

### Launch the Dashboard

```bash
python main.py dashboard
# or
python main.py dashboard --port 8050 --debug
```

Open **http://localhost:8050** in your browser.

### Start the Scheduler

```bash
python main.py schedule
```

Runs an initial scrape immediately, then repeats on the interval set in `config.yaml`.

---

## ➕ Adding a New Target URL

Edit `config.yaml` and add a new entry under `targets`:

```yaml
targets:
  - name: "My New Site"
    url: "https://example.com/data"
    type: auto          # auto | static | dynamic
    pagination:
      enabled: true
      strategy: next_link
      selector: "a.next-page"
      max_pages: 5
    selectors:
      container: "div.item-card"
      fields:
        title: "h2.title"
        price: "span.price"
        link: "a.product-link::attr(href)"
```

**No code changes needed** — the scraper reads targets from config at runtime.

---

## ⚙️ Configuration Reference

| Section | Key | Description |
|---------|-----|-------------|
| `targets` | `name` | Human-readable name for the target |
| `targets` | `type` | `auto`, `static`, or `dynamic` |
| `targets` | `pagination.strategy` | `next_link`, `infinite_scroll`, or `url_param` |
| `request` | `delay_min` / `delay_max` | Random delay range between requests (seconds) |
| `request` | `respect_robots_txt` | Honor robots.txt rules |
| `cleaning` | `null_threshold` | Drop columns with more than this % nulls |
| `cleaning` | `fill_strategy` | `forward_fill`, `mean`, or `sentinel` |
| `scheduler` | `interval_hours` | How often to auto-scrape |
| `scheduler` | `email_notifications` | SMTP config for post-run emails |

---

## 📄 License

MIT © ScrapeLab

---

<p align="center">
  <strong>🧪 ScrapeLab v1.0.0</strong> — Experiment with Web Data
</p>
