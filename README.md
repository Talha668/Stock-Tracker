# PSX Tracker

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-5-37814A?logo=celery&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-14+-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

A market-tracking application for the **PSX (Pakistan Stock Exchange)** index, global commodities (Brent, WTI, gold, silver) and Bitcoin, built with Django, Celery and Redis. Prices are collected automatically by scheduled Celery workers, stored in PostgreSQL, streamed to the browser over **WebSockets (Django Channels)**, and exposed through a REST API (Django REST Framework).

| | |
|---|---|
| **Market dashboard** | Live prices, 24h change badges and 7-day charts for every asset |
| **Portfolio page** | Server-rendered holdings with live P/L over WebSocket |
| **Watchlists** | Personal watchlists per user |
| **Admin panel** | Full Django admin for assets, prices, portfolios, alerts |

## Screenshots

> The screenshots below were taken with seeded demo data (the same pages show
> live scraped prices when the Celery workers and Redis are running).

### Market Dashboard

Live price cards with 7-day sparkline charts, market stats bar and a manual
"fetch latest prices" button that queues the Celery tasks:

![Market Dashboard](screenshots/dashboard.png)

Responsive down to phone size:

![Mobile Dashboard](screenshots/dashboard_mobile.png)

### Portfolio Detail

Holdings are rendered server-side with the latest prices; the WebSocket stream
keeps current value and P/L live (green = profit):

![Portfolio Detail](screenshots/portfolio.png)

### Watchlists

![Watchlists](screenshots/watchlist.png)

### Django Admin

![Django Admin](screenshots/admin.png)

## Features

- **Automated data collection** — Celery Beat schedules scraping tasks (PSX data portal, commodity and crypto sources) with retries and fallback sources
- **Real-time updates** — every saved price is broadcast to connected browsers via Django Channels (`ws://…/ws/prices/`), with graceful polling fallback if WebSockets are unavailable
- **REST API** — Django REST Framework viewsets for assets, price history, alerts, portfolios, watchlists, stocks, technical indicators and commodities
- **PostgreSQL-tuned models** — BRIN indexes on time-series columns, JSON metadata fields, range fields and `DISTINCT ON` aggregations
- **Django admin** — manage assets, holdings, watchlists and alerts out of the box

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 5.2, Django REST Framework |
| Database | PostgreSQL (SQLite supported for quick local runs) |
| Task queue | Celery + Redis (worker + beat) |
| WebSockets | Django Channels + channels-redis (daphne ASGI server in dev) |
| Scraping | requests, curl_cffi, BeautifulSoup4, yfinance |
| Frontend | Django templates + vanilla JS + Chart.js (no build step) |

## Architecture

```
Celery Beat ──schedule──▶ Celery Worker ──scrape──▶ PSX / commodity / crypto sources
                              │
                              ▼
                        PostgreSQL ◀── REST API ──▶ Browser (Django templates + Chart.js)
                              │
                              └── price saved ──▶ Channels ──▶ Redis ──▶ WebSocket ──▶ Browser
```

## Project Structure

```
psx_tracker/
├── manage.py
├── requirements.txt
├── .env.example
├── tracker/                 # project configuration
│   ├── settings.py          # env-driven settings (decouple)
│   ├── celery.py            # Celery app + beat schedule
│   ├── asgi.py              # HTTP + WebSocket protocol routing
│   └── urls.py
└── assets/                  # main app
    ├── models.py            # Asset, PriceHistory, Portfolio, Watchlist, …
    ├── views.py             # dashboard pages + REST endpoints
    ├── serializers.py
    ├── tasks.py             # Celery scraping tasks
    ├── consumers.py         # WebSocket consumers (prices, alerts)
    ├── routing.py
    ├── signals.py           # broadcast price updates, refresh portfolio values
    ├── admin.py
    ├── management/commands/ # seed_demo_data, seed_psx_data, init_market_data
    └── templates/assets/    # dashboard.html, portfolio_detail.html, watchlist.html
```

## Prerequisites

- Python 3.11+
- PostgreSQL 14+ (or SQLite for a quick look — see `.env`)
- Redis 7+ (used by Celery and Channels)
- Windows / Linux / macOS

## Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/Talha668/Stock-Tracker.git
   cd psx_tracker
   ```

2. **Create a virtual environment and install dependencies**

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure the environment** — copy `.env.example` to `.env` and fill in your values:

   ```bash
   cp .env.example .env
   ```

   Key settings: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DB_*` (PostgreSQL),
   `REDIS_URL` (used by Celery **and** Channels), `CHANNEL_LAYER_BACKEND`.

4. **Create the PostgreSQL database**

   ```sql
   CREATE DATABASE psx_tracker;
   ```

5. **Apply migrations**

   ```bash
   python manage.py migrate
   ```

6. **Create an admin user** (optional, for the admin panel and portfolio pages)

   ```bash
   python manage.py createsuperuser
   ```

7. **Seed demo data** (optional — 6 assets and 7 days of price history so the
   dashboard has something to show before the workers collect real data)

   ```bash
   python manage.py seed_demo_data
   ```

## Running

You need **four** processes (five with beat):

```bash
# 1. Django + WebSockets (daphne serves ASGI automatically via runserver)
python manage.py runserver

# 2. Celery worker
celery -A tracker worker -l info

# 3. Celery beat (periodic scraping schedules)
celery -A tracker beat -l info
```

On Windows, `celery.py` already applies the `FORKED_BY_MULTIPROCESSING` fix; a thread pool is recommended:

```bash
celery -A tracker worker -l info --pool=threads --concurrency=2
```

Open <http://127.0.0.1:8000/> for the dashboard.

> **No Redis yet?** Set `CHANNEL_LAYER_BACKEND=channels.layers.InMemoryChannelLayer`
> in `.env` for a dev-only in-memory channel layer (no cross-process delivery),
> and skip the worker until you need live scraping.

## API Endpoints

### Dashboard / pages

| Method | URL | Description |
|---|---|---|
| GET | `/` | Market dashboard |
| GET | `/portfolio/<id>/` | Portfolio detail with live P/L |
| GET | `/watchlist/` | User watchlists (login required) |

### Market data

| Method | URL | Description |
|---|---|---|
| GET | `/api/assets/` | All assets with latest price + 24h change |
| GET | `/api/assets/<symbol>/historical/?days=7` | Historical prices for an asset |
| GET | `/api/assets/<symbol>/` | Detailed asset info + 24h stats |
| GET | `/api/prices/?asset=<id>` | Raw price history rows |
| GET | `/api/market-overview/` | Indices / commodities / crypto grouped |
| GET | `/api/market-summary/` | Aggregate market statistics |
| GET | `/api/sector-performance/` | Sector-wise averages |

### Commodities / oil

| Method | URL | Description |
|---|---|---|
| GET | `/api/commodities/` | All commodities |
| GET | `/api/commodities/energy/` | Energy commodities |
| GET | `/api/oil/prices/` | Brent + WTI with 24h high/low and hourly chart data |
| GET | `/api/oil/<symbol>/` | 7-day oil detail with stats and indicators |
| GET | `/api/oil/comparison/` | Brent vs WTI spread history |

### ViewSets (router)

| Prefix | Endpoints |
|---|---|
| `/api/assets/` | CRUD + `GET /{id}/price-history/?days=N` |
| `/api/stocks/` | CRUD + `GET ?by_sector` style actions: `by-sector/`, `top-gainers/` |
| `/api/portfolios/` | CRUD + `GET /{id}/performance/` |
| `/api/watchlists/` | CRUD + `POST /{id}/add_asset/` |
| `/api/alerts/` | CRUD + `POST /check_alerts/` |
| `/api/indicators/` | Read-only + `GET /latest/?asset=&type=` |
| `/api/commodities/` | Read-only + `GET /by_type/?type=` |

### Tasks

| Method | URL | Description |
|---|---|---|
| GET | `/api/fetch-all-prices/` | Queue the scraping tasks (worker must be running) |
| GET | `/api/psql-stats/` | Table sizes / row counts from `pg_stat_user_tables` |

### WebSockets

| URL | Description |
|---|---|
| `ws://…/ws/prices/` | All price updates (`price_update` messages) |
| `ws://…/ws/prices/<SYMBOL>/` | Updates for a single symbol |
| `ws://…/ws/alerts/` | Triggered alerts for the logged-in user |

## Scheduled Tasks (Celery Beat)

| Task | Schedule |
|---|---|
| `fetch_kse100_data` | every minute |
| `fetch_bitcoin_price` | every 2 minutes |
| `fetch_gold_silver_prices` | every 5 minutes |
| `fetch_oil_prices` | every 5 minutes |
| `update_portfolio_values` | every 5 minutes |
| `calculate_technical_indicators` | hourly |
| `fetch_market_news` | hourly (:30) |
| `cleanup_old_data` | daily at 00:00 |

## Notes

- **PostgreSQL vs SQLite** — the models use Postgres-specific features (BRIN indexes, range fields, `DISTINCT ON`). Those degrade gracefully on SQLite (a small dev backend shim skips the unsupported index types), but production should run PostgreSQL.
- **Secrets** — nothing infrastructure-related is hardcoded; hosts, broker URLs and credentials all come from `.env` (never commit it).
- **Disclaimer** — this is a personal tracking project, not investment advice; scraped data may be delayed or imperfect.
