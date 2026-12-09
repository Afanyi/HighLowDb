# Trading 212 Stock Database

A Flask and SQLite dashboard for tracking Trading 212 stock prices and CoinGecko crypto data.
Compare current prices with calendar-year and all-time highs and lows, filter results and refresh
your data from the browser.

## Features

- Up to 1,000 approved Trading 212 stocks across 23 developed-market country quotas.
- Latest valid closing price and price date, with split-adjusted highs and lows that exclude
  dividend adjustment.
- Manual stock refreshes and daily crypto refreshes, with persistent status and stale-data warnings.
- Search, percentage-distance filters, sorting by up to three columns and percentage-range grouping.
- Separate stock and crypto databases in a persistent Docker volume.

The current stock universe uses deterministic, ISIN-ordered placeholders. Volatility-ranked
selection and independent price validation are still under development. ETFs, warrants and funds
are excluded from the stock universe.

## Prerequisites

- Docker Engine and Docker Compose.
- A Trading 212 **demo** API key with instrument metadata access, plus its secret if applicable.
- A CoinGecko Demo API key for crypto refreshes.

Full local verification also requires Linux, Bash, Python 3.11+ and Compose >= 2.24 with
`config --no-env-resolution` support.

## Installation

From the checked-out repository, create your local configuration:

```sh
cp .env.example .env
chmod 600 .env
```

Edit `.env` using the settings below. Set `T212_ENVIRONMENT=demo` explicitly: the example file
currently defaults to `live`. Then build and start the app:

```sh
docker compose up -d --build
```

Open [localhost:8000](http://localhost:8000). A fresh database has no approved stocks; follow
[stock setup](#stock-setup) to populate it.

## Configuration

Keep credentials in `.env` and never commit them. The app reads Trading 212 instrument metadata
and places no orders.

| Variable | Purpose | Setup value or default |
| --- | --- | --- |
| `T212_API_KEY` | Trading 212 metadata access | Your demo API key |
| `T212_API_SECRET` | Secret paired with the key | Your secret; empty for a legacy key-only credential |
| `T212_ENVIRONMENT` | Trading 212 environment | Set explicitly to `demo` |
| `YAHOO_REQUEST_DELAY` | Delay between stock price requests | `0.5` seconds |
| `COINGECKO_API_KEY` | CoinGecko market data access | Your Demo API key |
| `CRYPTO_SYNC_TIME_UTC` | Daily crypto refresh time | `02:00` UTC |
| `CRYPTO_HISTORY_CALLS_PER_RUN` | Maximum yearly-history backfills per crypto run | `200`; `0` disables backfill |
| `CRYPTO_VS_CURRENCY` | Crypto quote currency | `usd` |

`SYNC_TIME_UTC` remains a legacy setting parsed by the app; it does not schedule stock refreshes.
Changing `CRYPTO_VS_CURRENCY` requires a fresh crypto database because existing yearly extrema
retain their original quote currency.

## Usage

### Stock setup

Generate a placeholder proposal for a fresh local database:

```sh
docker compose exec app python universe_select.py quick
```

The command prints paths to a review CSV and country summary under `/data/universe/`.
Review both files before approving membership. You can copy them to the Git-ignored local
`data/` directory for inspection; keep copied files private. Generated files use mode 0600
in a 0700 directory.

Replace `REVIEW_TIMESTAMP` with the timestamp from the printed review path:

```sh
docker compose exec app python universe_select.py approve /data/universe/universe_review_REVIEW_TIMESTAMP.csv
```

Approval replaces membership in that database. Both commands request Trading 212 metadata;
if rate-limited, wait before retrying. `quick` uses country quotas and ISIN order, without
fetching prices or ranking volatility.

Press **Sync Now** in the Stocks view to fetch prices for approved members. With no approved
members, stock sync returns without calling Trading 212 or Yahoo. Production membership changes
follow the reviewed release process in the [stock plan](docs/PLAN_stock_db.md).

### Stock refreshes

Stock refreshes run manually. **Price** is the latest valid close from a completed session;
**Date** identifies that session. Yearly highs and lows cover 1 January to date, rather than a
rolling 52-week window. Historical price bars are discarded after calculation.

Failed requests preserve previous valid values and flag affected rows; invalid legacy values
are cleared. Data is stale when no successful sync exists or the last success is older than
seven days. Symbol mapping uses identity-checked overrides, current US metadata and compatible
saved ISIN matches; new ISIN recoveries appear as `resolved_by_isin` in the summary.

### Crypto

Switch to **Crypto** for CoinGecko market data, sorted by market-cap rank by default.
Refreshes run daily at `CRYPTO_SYNC_TIME_UTC`; **Sync Now** starts a manual refresh.
Stock and crypto jobs can run independently.

Each crypto run widens yearly high/low with the coin's 24-hour high/low and backfills up to
`CRYPTO_HISTORY_CALLS_PER_RUN` yearly histories, biggest coins first. Request usage depends
on market-data pages, backfills and retries; extra manual runs consume more quota.
Keep the CoinGecko attribution included in the crypto view.

### Data storage

The Compose `data` volume persists `/data/trading212_stocks.db`, `/data/crypto.db`, refresh-state
metadata and private review files across container recreation. Keep data, exports and backups private.

## Testing

Run the same verification used by GitHub Actions:

```sh
bash tests/check_ci.sh
```

The script uses the local Unix Docker socket, downloads test images and builds the app image.
It runs offline application unittests, CI/deployment regressions, isolated deployment and recovery
drills, HTTPS/login/CSRF smoke checks and a packaged-release dry run.

Tests use dummy credentials and disposable databases; no `.env`, SSH key or production access
is needed. Drills clean up their temporary resources; images, build cache and private dry-run
artifacts may remain. GitHub Actions runs verification on every branch push and pull request;
tag pushes are excluded.

## Deployment

See the [deployment guide](deploy/ROLLOUT.md) for setup, manual updates, recovery and guarded
GitHub Actions deployment, and [production configuration](docs/deployment.md) for proxy settings.
The [active stock plan](docs/PLAN_stock_db.md) supersedes older passages in these guides about
automatic weekday stock refreshes or a pending initial rollout.

Automatic code deployment requires successful checks on `main` and `ENABLE_AUTO_DEPLOY=true`.
A manual **Run workflow** on `main` verifies and deploys independently of that switch.
Code deployment preserves the backup, migration, health and rollback gates. Stock refreshes
remain manual and crypto refreshes remain daily.

## Security and provider use

Local Compose binds port 8000 to `127.0.0.1`. The app has CSRF-protected sync forms and no built-in
login. Public access requires an authenticated HTTPS reverse proxy, a private upstream,
`APP_PUBLIC_ORIGIN` and a stable private `APP_SECRET_KEY` of at least 32 random characters.
Keep one Gunicorn worker with four threads to avoid duplicating the crypto scheduler.

Provider restrictions and the existing owner-accepted Yahoo terms risk are recorded in the
[source audit](docs/SOURCES.md). Yahoo prohibits automated collection and database building
without prior permission; the recorded risk acceptance does not grant that permission.
Keep provider data private and retain required attribution.

## Contributing

Read [AGENTS.md](AGENTS.md) for repository workflow and documentation conventions. Keep changes
focused, update relevant documentation and run the applicable checks before submitting a pull
request. Keep credentials, databases, exports and private review files out of commits.
