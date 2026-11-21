<p align="center">
  <img src="public/favicon.svg" alt="OpenAshare Logo" width="96" />
</p>

<h1 align="center">OpenAshare</h1>

<p align="center">
  <strong>An open-source AI stock research desk for US, mainland China, and Hong Kong markets.</strong>
</p>

<p align="center">
  <a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/ZhiweiChen-coder/OpenAshare/stargazers"><img src="https://img.shields.io/github/stars/ZhiweiChen-coder/OpenAshare?style=flat&amp;label=Stars&amp;color=0b7568" alt="GitHub Stars" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-16a34a" alt="MIT License" /></a>
  <a href="https://github.com/ZhiweiChen-coder/OpenAshare/actions/workflows/ci.yml"><img src="https://github.com/ZhiweiChen-coder/OpenAshare/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <a href="https://nextjs.org/"><img src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&amp;logoColor=white" alt="Next.js 16" /></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&amp;logoColor=white" alt="FastAPI" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.12+" /></a>
  <a href="https://nodejs.org/"><img src="https://img.shields.io/badge/Node.js-22-339933?logo=nodedotjs&amp;logoColor=white" alt="Node.js 22" /></a>
</p>

<p align="center">
  <strong><a href="https://openashare.com">Live demo → https://openashare.com</a></strong>
  ·
  <a href="#quick-start">Quick start</a>
  ·
  <a href="#features">Features</a>
</p>

<p align="center">
  <img src="public/marketing/demo-deep-research.jpg" alt="OpenAshare research desk showing a cited answer alongside a stock chart and technical indicators" width="960" />
</p>

<p align="center">
  <a href="public/marketing/openashare-30s-product.mp4"><strong>Watch the 30-second demo</strong></a>
</p>

<!-- TODO(maintainer): drag openashare-30s-product.mp4 into the GitHub editor and paste the user-attachments URL here for inline playback -->

## Why OpenAshare?

- **Answers grounded in live workspace evidence**: Unlike a blank chat box, responses are tied to price charts, company news, SEC filings, and verifiable source links in one research desk.
- **Facts, inference, and gaps stay separate**: Source-backed facts, model interpretation, and missing data are kept distinct so you can inspect the evidence before forming a view.
- **Three markets, self-hostable with your key**: Research US, mainland China, and Hong Kong equities in one MIT-licensed workspace, hosted locally or via Docker with any OpenAI-compatible model key.

## Features

### Research desk & agent
- Bilingual (English / Simplified Chinese) research workspace with Quick and Deep research modes
- Streaming tool-call progress, source-coverage disclosures, and follow-up question suggestions
- Rule-based fallback when no LLM API key is configured, plus Markdown report and source exports

### Charts & technicals
- Interactive `lightweight-charts` candlestick views with MA20, MA60, MACD, RSI, and KDJ indicators
- Chart period selection that passes exact trading-date windows into agent follow-up questions

### News & hotspots
- Company headlines, global market news, and aggregated theme hotspots with heat scores and linked tickers
- Market-regime context (`risk-on` / `neutral` / `risk-off`) and pre-market / intraday / post-market cues

### Portfolio & watchlists
- Local watchlist and portfolio tracking with cost basis, position sizing, P&L, and concentration risk checks
- Optional Supabase-backed authentication and cloud workspace persistence

### US SEC filings
- US company identity verification via SEC EDGAR ticker mappings and submissions
- Standardized GAAP/IFRS financial facts with exact taxonomy, unit, period dates, and filing source URLs

## Supported markets

| Market | Examples | Coverage |
| --- | --- | --- |
| US | `AAPL`, `NVDA` | Price history (`yfinance` / Finnhub), news where available, and SEC EDGAR filings for eligible companies. |
| Mainland China | `sh600036`, `sz000001` | A-share search and price history (Ashare / AkShare), plus China-focused news and market themes. |
| Hong Kong | `00700.HK` | Price history, charts, and Hang Seng market context. |

> Data coverage varies by market, symbol, and provider. Some data may be delayed or unavailable; verify linked sources and dates before relying on them.

## Architecture & tech stack

```mermaid
flowchart LR
  User["Researcher"] --> UI["Next.js 16 App Router"]
  UI --> API["FastAPI Service Layer"]
  API --> Stock["Stock & Chart Service"]
  API --> News["News & Hotspots Service"]
  API --> Portfolio["Portfolio & Watchlist Service"]
  API --> Agent["PydanticAI Agent"]
  Stock --> CN["Ashare / AkShare (CN & HK)"]
  Stock --> US["yfinance / Finnhub (US & HK)"]
  Agent --> EDGAR["SEC EDGAR Filings"]
  Agent --> LLM["OpenAI-compatible LLM"]
  Portfolio --> SQLite["SQLite (Local)"]
  API -. optional .-> Supabase["Supabase Auth & Persistence"]
```

- **Frontend**: Next.js 16 (App Router), React 19, TypeScript, `lightweight-charts`, Three.js
- **Backend**: FastAPI, Pydantic, PydanticAI (`pydantic-ai-slim`), SSE streaming
- **Market & Filing Data**: `yfinance`, AkShare, Finnhub, SEC EDGAR, pandas, MyTT
- **Storage**: SQLite (`MONITOR_DB_PATH`), browser storage, optional Supabase
- **AI**: Any OpenAI-compatible API (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`)

## Quick start

### Option 1: Run locally

Requirements: **Python 3.12+**, **Node.js 22**, and **npm**.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements_api.txt
npm install
```

Create a `.env` file in the project root (the app starts without a key, with AI features limited):

```env
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-flash
```

Start the FastAPI backend and Next.js frontend in two terminals:

```bash
./scripts/run_api.sh      # http://127.0.0.1:8000
npm run dev               # http://127.0.0.1:3000
```

Open [http://localhost:3000](http://localhost:3000). For SEC filing compliance and US research details, see [docs/pydantic-us-research.md](docs/pydantic-us-research.md).

### Option 2: Run with Docker Compose

`docker-compose.yml` mounts `.env` into the backend container via `env_file`, so create `.env` first:

```bash
cp .env.docker.example .env
# Optionally configure LLM_API_KEY and other services in .env
docker compose up --build
```

The workspace runs without a model key; model-powered features require `LLM_API_KEY`. Supabase is optional and provides authentication and cloud workspace persistence when configured.

- Web UI: [http://localhost:3000](http://localhost:3000) (proxies to `http://backend:8000` via `BACKEND_BASE_URL`)
- FastAPI API: [http://localhost:8000](http://localhost:8000)
- Persistent local data and logs are stored in `./data` and `./logs`.

## Configuration

| Variable | Purpose |
| --- | --- |
| `LLM_API_KEY` | API key for your OpenAI-compatible model provider |
| `LLM_BASE_URL` | Model API base URL (e.g. `https://api.deepseek.com`) |
| `LLM_MODEL` | Model identifier (e.g. `deepseek-flash`) |
| `LLM_THINKING_MODE` | Toggle DeepSeek thinking mode (`disabled` / `enabled`) |
| `SEC_USER_AGENT` | Identifying app name + contact email for SEC EDGAR requests |
| `FINNHUB_API_KEY` | Optional Finnhub key for US news and fallback US quotes |
| `EASTMONEY_TOKEN` | Optional token for Eastmoney online stock-search completion |
| `MONITOR_DB_PATH` | SQLite database path (default `./data/monitor.db`, `/app/data/monitor.db` in Docker) |
| `BACKEND_BASE_URL` | Internal FastAPI base URL used by Next.js server proxies |
| `NEXT_PUBLIC_SITE_URL` | Public HTTPS origin for canonical metadata and invite links |
| `SUPABASE_URL` | Optional Supabase project URL for auth and cloud workspace persistence |
| `SUPABASE_PUBLISHABLE_KEY` / `SUPABASE_ANON_KEY` | Optional Supabase public/anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-only Supabase admin key (never expose to browser code) |
| `SUPABASE_REQUIRE_AUTH` | Require Supabase auth for cloud-hosted workspace access (`true` / `false`) |

See [.env.docker.example](.env.docker.example) for the complete annotated template. Keep real keys out of git.

## Project structure

```text
.
├── api/          # FastAPI entrypoints, schemas, SSE streaming, and agent orchestration
├── app/          # Next.js 16 App Router pages and API proxy routes
├── components/   # Frontend UI components (research desk, charts, landing)
├── lib/          # Frontend API client, shared TypeScript types, i18n, and SEO helpers
├── ashare/       # Analysis engine, stock search, monitoring, and market data modules
├── docker/       # Backend (Python 3.12) and frontend (Node 22) Dockerfiles
├── scripts/      # Local startup and build helpers
├── tests/        # Backend pytest suite and Node .mjs unit tests
└── docs/         # Architecture, US research, and deployment documentation
```

## Testing

```bash
# Backend API tests
python -m pytest tests/test_api_app.py -q

# Full offline backend test suite
python -m pytest -q

# Frontend lint, production build, and Node unit tests
npm run lint
npm run build
node --test tests/*.test.mjs
```

## Roadmap

- Broader China and Hong Kong filings coverage, caching, and citation tracing
- Backtesting, trading-calendar awareness, and strategy performance views
- Richer multi-company comparison and saved research memory
- Team workspaces and streamlined self-hosted deployment templates

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Security issues should be reported privately as described in [SECURITY.md](SECURITY.md).

## Disclaimer

OpenAshare is for research and educational purposes only. It does **not** provide investment advice, recommendations, or trade execution. Market data may be delayed or incomplete, and AI-generated outputs may contain errors—always verify original sources and make your own decisions.

## Star history

<a href="https://www.star-history.com/?repos=ZhiweiChen-coder%2FOpenAshare&type=date&legend=top-left">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=ZhiweiChen-coder/OpenAshare&type=date&theme=dark&legend=top-left" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=ZhiweiChen-coder/OpenAshare&type=date&legend=top-left" />
    <img alt="OpenAshare GitHub Star History Chart" src="https://api.star-history.com/chart?repos=ZhiweiChen-coder/OpenAshare&type=date&legend=top-left" />
  </picture>
</a>

## License

OpenAshare is licensed under the [MIT License](LICENSE).
