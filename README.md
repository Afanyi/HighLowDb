# Trading 212 Stock Database

A private dashboard for up to **1,000 approved Trading 212 stocks across 23 developed-market
country quotas**, plus a separate CoinGecko crypto view. Stocks refresh manually; crypto refreshes
daily. Both views provide search, percentage-distance filters, sorting by up to three columns and
optional grouping into percentage ranges.

## Current stock universe

The deployed list is a **placeholder selected in ISIN order, without volatility ranking**.
The last recorded production verification on **2026-11-30** found **999 approved stocks, all
priced**; Italy's quota had one unfilled seat after candidates without prices were excluded.
These are historical counts, not a live status check.

The intended replacement is a reviewed list ranked by home-exchange volatility, with liquidity
and data-quality gates. That selection remains blocked on a decision about issuers listed only
outside their ISIN country. Independent price validation is also unfinished. See the
[active stock plan](docs/PLAN_stock_db.md) for decisions, status and release requirements.

Only approved `STOCK` members in `universe_members` are refreshed. ETFs, warrants and funds are
excluded. A fresh database has no members: **Sync Now does not fetch Trading 212 or Yahoo data
until a list is approved**.

## Run locally

Requires Docker with Compose. From the repository root:

```sh
cp .env.example .env
chmod 600 .env
# Edit .env before starting:
# T212_API_KEY=<your demo key>
# T212_API_SECRET=<its secret, or empty for a legacy key-only credential>
# T212_ENVIRONMENT=demo
# COINGECKO_API_KEY=<your CoinGecko Demo key>
docker compose up -d --build
```

Use the owner-approved **demo** Trading 212 environment. The example file still defaults to
`live`, so change it explicitly. The app uses instrument metadata access and places no orders.
Keep credentials private and never commit `.env`.

Open [localhost:8000](http://localhost:8000). Data persists in the Compose `data` volume:
`/data/trading212_stocks.db`, `/data/crypto.db` and the stock database's companion refresh-state file.

### Populate a fresh local stock database

Generate a placeholder proposal from Trading 212 metadata:

```sh
docker compose exec app python universe_select.py quick
```

The command prints paths to a review CSV and a country summary under `/data/universe/`.
Inspect both before approval, for example by copying the reported files to the Git-ignored
local `data/` directory. Review files are private (0600 in a 0700 directory). `quick` uses
country quotas and ISIN order; it does not fetch prices or rank volatility. Both `quick` and
`approve` request Trading 212 metadata; if rate-limited, wait before retrying.

After reviewing, replace `REVIEW_TIMESTAMP` below with the timestamp from the printed review path:

```sh
docker compose exec app python universe_select.py approve /data/universe/universe_review_REVIEW_TIMESTAMP.csv
```

Approval replaces membership in that database. Then press **Sync Now** in the Stocks view to
fetch prices. Runtime depends on provider availability, retries and symbol recovery; the recorded
999-stock manual run on 2026-11-30 took about 16 minutes.

These instructions bootstrap a fresh local database. Replacing the production placeholder with
the volatility-ranked selection requires the report and owner approval in the active plan.

## Stock prices and refreshes

- **Price and Date:** the latest valid close from a completed session, with its price date.
- **Highs and lows:** split-adjusted, without dividend adjustment. Year High/Low use 1 January
  to date, rather than a rolling 52-week window. Historical price bars are discarded after calculation.
- **Refresh:** manual only, using **Sync Now**. `SYNC_TIME_UTC` is a legacy setting still parsed
  by the app; it does not enable automatic stock refresh. Data is marked stale when no successful
  sync exists or the last success is older than seven days.
- **Failures:** previous valid values are kept and flagged; invalid legacy values are cleared.
  Missing data stays missing. The dashboard retains refresh attempts, completion status and counts
  across container recreation.
- **Symbols:** identity-checked overrides and current US `shortName` metadata handle known renames.
  Compatible saved ISIN matches are reused; conflicting US caches are discarded. ISIN recovery
  validates the expected exchange, and the summary reports new matches as `resolved_by_isin`.

The Type filter remains in the UI for compatibility; the approved stock universe excludes ETFs.

## Crypto

Switch to **Crypto** at the top of the page. It lists coins returned by CoinGecko's market-data
endpoint, with market-cap ranking, search and the same distance filters, sorting and grouping.

- Set `COINGECKO_API_KEY` to a CoinGecko Demo key.
- Automatic refresh runs daily at `CRYPTO_SYNC_TIME_UTC` (default **02:00 UTC**).
  **Sync Now** in Crypto starts a manual refresh. Stock and crypto jobs use separate locks and
  price databases, so they can run independently.
- Each run widens yearly high/low with the coin's 24-hour high/low. Up to
  `CRYPTO_HISTORY_CALLS_PER_RUN` coins per run (default **200**, biggest first) also receive a
  past-year history backfill. Set it to `0` to disable backfill. Request usage depends on the
  number of market-data pages, backfills and retries; extra manual runs consume more quota.
- `CRYPTO_VS_CURRENCY` defaults to `usd`. Changing it requires a fresh crypto database because
  stored yearly extrema retain their original quote currency.
- Keep CoinGecko attribution, which the crypto page includes, and follow the provider's terms.

## Security and provider use

Local Compose binds port 8000 to `127.0.0.1`. The app has CSRF-protected sync forms and **no
built-in login**. Public deployment requires an authenticated HTTPS reverse proxy, a private
upstream, `APP_PUBLIC_ORIGIN` and a stable private `APP_SECRET_KEY` of at least 32 random
characters. Keep one Gunicorn worker with four threads so the crypto scheduler is not duplicated.

Keep data, exports, review files and backups private. The
[dated source audit](docs/SOURCES.md) records Yahoo's prohibition on automated collection/database
building without prior permission and the owner's acceptance of that risk on 2026-11-22.
That acceptance is a recorded terms risk, not a licence to collect or redistribute Yahoo data.

## Automated verification

GitHub Actions runs **Application and deployment checks** on pushes to every branch and on
pull requests targeting any branch. Tag pushes are excluded. Testing is independent of
`ENABLE_AUTO_DEPLOY` and deployment secrets; a failed check fails verification.

Run the same checks locally:

```sh
bash tests/check_ci.sh
```

Requires Linux, Bash, Python 3.11+ and Docker with Compose >= 2.24 supporting
`config --no-env-resolution`. The script uses the local Unix Docker socket, downloads test
images and builds `allstocksdatabase-app:latest`. It runs CI regressions, offline application
unittests, deployment tests, an isolated setup/update/rollback/recovery drill, HTTPS/login/CSRF
smoke checks and a packaged-release dry run.

Tests use dummy credentials and disposable databases; no `.env`, SSH key or production access
is needed. Drills remove their own temporary resources; images, build cache and the private
release dry-run directory may remain for inspection.

## Deployment

The dashboard has already been deployed to the existing TradingSupport server. The remaining
deployment verification is tracked in Phase 6 of the active stock plan; the initial deployment
plan is [archived](docs/done/PLAN_deployment.md).

GitHub Actions deploys a verified `main` push only when `ENABLE_AUTO_DEPLOY` is exactly `true`.
The [CI/CD plan](docs/done/PLAN_ci_cd.md) records activation on 2026-11-27; the repository variable
controls its current state. **Actions → CI/CD → Run workflow** on `main` verifies and deploys
regardless of that switch; other branches only verify. Deployment rejects superseded commits,
serializes updates and preserves the existing backup, migration, health and rollback gates.
Application/provider secrets remain in the server's private `.env`.

Local/manual deployment remains supported:

```sh
bash deploy/update.sh --dry-run
# Deploy the reviewed code to the configured server:
bash deploy/update.sh
```

See [deployment settings and recovery](deploy/ROLLOUT.md#github-actions-deployment) and
[production configuration](docs/deployment.md). Older passages in those documents about
automatic weekday stock sync or a future initial rollout are superseded by the active stock
plan. Code deployment and data refresh are separate: stocks stay manual, while crypto stays daily.
