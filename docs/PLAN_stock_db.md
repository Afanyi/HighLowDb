# Implementation Plan: `stock-db` 1,000 Volatile Stocks

## 1. Goal

Turn the existing stock dashboard into a small, correct, manually refreshed list of **up to
1,000 of the most volatile eligible Trading 212 stocks across 23 developed markets**. Seats stay
empty when not enough stocks are eligible.

For each selected stock, the only market values stored are:

- all-time max and min;
- current price, defined as the latest valid close, with its price date;
- calendar-year max and min, if available.

Identity, selection and quality fields listed under "Data changes" may also be stored. A missing
value is better than a wrong value.

Deployment maintenance in Phases 9–10 adds automatic backup retention so ordinary repeated
deployments do not fail merely because ten backup directories have accumulated.

## 2. Non-Goals

- No all-stock coverage, ETFs, warrants or funds in the selected list.
- No price-history tracking, `daily_bars` table, alerts, charts or trading signals.
- No automatic stock sync, timer or second scheduler. The older blanket ban on automatic
  code deployment is superseded only by the owner-approved GitHub Actions CI/CD work in
  `docs/done/PLAN_ci_cd.md`; local/manual deployment remains supported.
- No new service, container, database engine, job queue or provider framework.
- No TradingView data, duplicate provider accounts, key rotation to bypass provider limits,
  proxies or IP rotation. The older blanket key-rotation exclusion is superseded only for the
  owner-requested Trading 212 credential replacement below.
- No publication, sharing or commercial use of raw data.
- No crypto changes. Crypto keeps its automatic CoinGecko schedule.

## 3. Constraints

- **Owner-requested retention plan (2026-12-09):** plan the permanent fix in Phases 9–10 of
  this existing active plan. The planned policy retains the newest **five complete backups**
  plus any additional material required for unresolved recovery. It supersedes the fixed
  ten-directory/manual-archive policy in `deploy/manage.py`, `deploy/ROLLOUT.md` and the
  archived deployment plan for this scope. It also supersedes Phase 8's preserve-all-complete
  restriction for future reviewed retention, not for that already recorded cleanup. The
  current request authorizes planning only: no implementation, server deletion or deployment.
  **Execution authorization:** the owner subsequently requested Phase 9. Implement and verify
  that phase locally; Phase 10 and all production operations remain unstarted.
  **Latest owner clarification:** cover local/manual updates and GitHub Actions automatic
  and manual deployments through the same retention implementation; preserve both paths.
  Phase 9 owns deployment-tool retention and its documentation; Phase 5 retains stock-data
  release approval and unrelated documentation work. Other phases' statuses/evidence remain.
- **Owner-requested durable-fix rule (2026-12-09):** add a standing rule to `AGENTS.md`
  requiring diagnosis and prevention of recurrence when suggesting, planning or implementing
  fixes. Phase 8's deletion was temporary recovery, not a durable retention solution. This
  follow-up changed instructions only; automatic retention is now planned in Phases 9–10
  and remains unfinished.
- **Owner-requested backup cleanup (2026-12-09):** Phase 8 may delete the three identified
  incomplete deployment backups to clear the ten-backup deployment limit. This supersedes
  archive-only guidance for these incomplete sets; all complete database snapshots stay intact.
  Local Git preserves code, not database or private environment snapshots. No deployment,
  retention-policy change or live-data deletion is authorized by this cleanup.
- **Owner-requested README maintenance (2026-12-09):** correct `README.md` now in
  Phase 7 using current code and dated deployment evidence. The owner's follow-up also
  adds a conventional open-source README format rule to `AGENTS.md`, omitting license
  discussion while preserving security/provider-use disclosures. The latest follow-up applies
  that structure to README itself; historical production counts and phase-by-phase narration
  stay in this plan. This supersedes deferring all
  README corrections to Phase 5. Phase 5 still owns documentation of its eventual reviewed
  selection/release and the remaining deployment/environment documents. This maintenance
  does not start blocked selection, validation, production operations or deployment work.
- **Owner decision on CI/CD (2026-11-27):** `docs/done/PLAN_ci_cd.md` may coexist as the sole
  additional active plan under the `AGENTS.md` exception. **Latest owner clarification:**
  it governs automatic tests on all branches and PRs, with automatic deployment only from
  `main` after every required check passes, and preserves local/manual deployment. This supersedes the older
  manual-only code-deployment restriction, including Phase 6's blanket prohibition. It does
  not authorize automatic stock refresh, unreviewed migrations or bypassing Phase 5's report,
  owner approval and reviewed data release. Historical deployment evidence remains unchanged.
- **Owner decision on Trading 212 access (2026-11-25):** the owner will create a replacement
  **demo API key only for now**, correcting the earlier live-key assumption, because the
  existing IP restrictions cannot be edited. **Latest owner decision:** enable all available
  permissions on this demo key, including order execution, to allow future demo trading without
  another key solely for currently available permissions. This supersedes the metadata-only
  recommendation. The owner accepts changes to the demo account; this grants no live trading
  authority and does not add trading implementation or order placement to the current work.
  Use `T212_ENVIRONMENT=demo`. Allow only the server's and
  local machine's public outbound IP addresses, using individual addresses rather than broad
  network ranges. The configured local demo key passed a metadata GET on 2026-11-25; its
  other permissions and provider-side IP restrictions were not independently inspected.
  Live API access is deferred until a later explicit owner instruction; the earlier request
  to configure live credentials now is superseded. **Owner continuation (2026-11-25):** resume
  Phase 1 using the demo universe and explicitly demo-derived quotas. The older live-universe
  requirement is superseded for this demo-only audit; live supply remains unverified and must
  be checked before any future owner-authorized switch to live broker access.
- **Owner decision on Yahoo (2026-11-22):** Yahoo stays the primary source. The owner was told
  its [terms](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) prohibit automated
  collection and building a database without express prior permission, including through a
  manually started script, and accepted that risk. Never describe Yahoo data as licensed,
  permitted or verified. Yahoo can block the server, so failure must leave old values intact.
- **Owner decisions on selection (2026-11-22):** measure liquidity and volatility on each company's
  verified **home exchange**, while each selected stock stays tied to its Trading 212 line. Use
  **ECB euro reference rates** for traded-value conversion, citing the ECB and stating that values
  are converted. ECB rates are used only for the selection gate and are not republished.
- Validators are used only within their own current terms. If terms are unreadable or do not
  allow the use, skip that validator.
- Extremes use split-adjusted, **not dividend-adjusted** prices (`auto_adjust=False`, never
  `Adj Close`). A calendar year means 1 January to date, not 52 weeks.
- Temporary price history may be held in memory during a run and must then be discarded.
- Keep one Gunicorn worker, four threads, the 512 MiB app limit and the existing deployment gate.
- Reuse the current app, SQLite database and `unittest` style. Add no dependency unless a phase
  records why it is unavoidable.
- Each phase ends with passing checks, a summary and owner approval. No commit or push unless
  the owner asks.
- The original ban on live stock sync before Phase 5 is superseded only for the
  owner-approved placeholder release/syncs in Phases 3a–3c. Those phases use the corrected,
  approved-member-only sync. Phase 5 still governs replacing that placeholder with the
  reviewed volatility selection.

## 4. Current Understanding

### Verified on 2026-11-22

- `sync.py` fetches Trading 212 instruments, maps Yahoo symbols, calculates metrics and upserts
  `stocks`. `app.py` serves the dashboard and manual `POST /sync`.
- `sync.py:212` calls yfinance `history(period="max", actions=False)` with default adjustment.
  The export has 309 rows with `all_time_min <= 0` (277 negative, 244 on Frankfurt), 471 with
  ATH/ATL above 10,000 and 3 without year values. It has no row without a Yahoo symbol.
- The demo Trading 212 list has 10,371 stocks, 6,775 ETFs, 20 warrants and 9,166 unique stock
  ISINs. Stock currencies are USD, EUR, GBX, CAD and CHF. Japan, Australia, the Nordics and
  similar markets appear through foreign lines, so **country is the ISIN prefix**.
- Issuers with ISIN prefixes such as KY, BM, VG, JE and GG are outside the 23 countries unless a
  later reviewed rule maps them.
- The live app runs release `c9bad96e9fd67e20`. **Its automatic stock scheduler is removed**; crypto
  remains scheduled. The change is committed as `bc0bad4`.
- `deploy/manage.py` allows only known app environment keys. Its update flow stops on schema or
  row-count changes, so Phase 5 needs a reviewed migration.
- `deploy/release.py` ships an explicit file list. Any new runtime module must be added to it and
  to the `Dockerfile`.
- At this audit date README, `.env.example`, `deploy/ROLLOUT.md` and `docs/deployment.md`
  still described automatic or all-stock behavior. This plan wins; Phase 7 corrects README
  now, while Phase 5 retains the remaining documentation updates.
- The server has 1 CPU, 1.9 GB RAM and about 33 GB free disk, shared with TradingSupport.
- WallStreetOdds is US-only and its terms on automated storage are unclear. EODHD's free plan has
  no stock all-time fields. Neither is part of this plan.

### Findings Phase 1 must confirm or refute

- Prices stop at the 2026-11-13 close.
- Extremes are dividend-adjusted (reported 184 of 185 sampled rows, ROST 0.083, XEB.F about −2.8m).
- Seven wrong Yahoo symbols: Archer Aviation ACIC→ACHR, Barrick Mining GOLD→B, Core Natural
  Resources CNX→CNR, Crane NXT CR→CXT, Mexedia ALAIR.PA→ALMEX.PA, Sono Group SEV→SSM, Under
  Armour Class A UA→UAA.
- LOBO is 10× too low after a reverse split.
- Stored values show float32 artifacts.

### Unknown — inspect before implementation

Live Trading 212 list and quotas (deferred by the 2026-11-25 demo-only owner decision;
use demo credentials in `T212_API_KEY`, `T212_API_SECRET` and `T212_ENVIRONMENT=demo` for now);
Yahoo fields and throttling for the selected size; whether
each quota can fill after home-exchange filters; current Massive and Alpha Vantage terms
and non-US coverage; how yfinance's split-adjusted values behave for serial reverse splits.

## 5. Areas to Inspect

`sync.py`, `app.py`, `refresh.py`, `templates/index.html`, `tests/test_sync.py`, `tests/test_app.py`,
`deploy/release.py`, `deploy/manage.py`, the live stock DB (read-only) and research report
`Volatile stock universe selection` from 2026-11-22.

For retention: `deploy/manage.py` (`apply`, `recover`, `restore`, `locked`, `preflight`),
`deploy/data.py`, `deploy/release.py`, `tests/check_deploy.py`, `tests/check_deploy_docker.py`,
`tests/check_ci.sh` and `deploy/ROLLOUT.md`. Use Phase 8's dated server inventory; planning
does not require another production connection.

## 6. Simplest Implementation Strategy

### Target flow

1. **Monthly, manual selection:** fetch instruments, filter, score and propose up to 1,000 members.
2. **About twice weekly, manual sync:** for approved members only, fetch history, validate, calculate
   the five values, save them and discard history. With no approved members, the sync refuses to
   call Yahoo.
3. **Manual validation:** compare a rotating sample with independent providers.

**Current US symbol mapping:** identity-checked Phase 1 overrides take precedence; otherwise
use valid normalized Trading 212 `shortName` for US lines. Discard a conflicting saved Yahoo
symbol instead of pricing a possibly different company. Compatible caches and non-US
exchange validation retain their existing behavior; missing/invalid short names fall back to
the existing mapping/ISIN path. This supersedes the old US ticker-only mapping.

At 0.5 s pacing a member sync is estimated at about 16 minutes (measured 0.93 s per stock). Selection is the larger Yahoo job because
it needs 63 sessions for each eligible candidate.

### Country quotas

Use the square root of MSCI ACWI IMI developed-market weights at
[30 June 2026](https://www.msci.com/downloads/web/msci-com/research-and-insights/video/acwi-imi-complete-geographic-breakdown/oct-2026/A%20Complete%20Geographic%20Breakdown%20of%20the%20MSCI%20ACWI%20IMI.pdf),
with the owner's US maximum of 200 and target minimum of 10 per country. Other countries are capped
at 15% of the total and 75% of their unique ISINs, except that the owner's minimum of 10 overrides
the 75% limit where supply allows. Quotas are ceilings. A country may be below 10 only because of
too little supply or too few stocks passing the gates; empty seats stay empty rather than admitting
weak stocks. Recalculate from the configured demo ISIN counts in Phase 1 using this same rule.
These are demo quotas, not verified live-account supply or eligibility counts.

```python
COUNTRY_QUOTAS = {
    "US": 200, "JP": 104, "GB": 77, "CA": 76, "FR": 62, "CH": 60, "DE": 59, "AU": 54,
    "NL": 50, "ES": 39, "SE": 39, "IL": 26, "BE": 23, "DK": 23, "FI": 22, "NO": 19,
    "AT": 14, "IE": 12, "SG": 12, "IT": 10, "PT": 10, "NZ": 6, "HK": 3,
}  # Total 1,000. NZ and HK have only 6 and 3 unique ISINs in the demo list.
```

### Selection rule (starting values, calibrate on real data)

- Keep `type == "STOCK"` and one Trading 212 line per ISIN: its home-exchange line if offered,
  otherwise its highest median EUR traded-value line. That line supplies the stored five values.
- Resolve a separate Yahoo home-listing symbol for screening. Accept it only if ISIN or validated
  company name, country and exchange agree. No verified home listing means the stock is ineligible.
- Calculate all gates and RYZ63 on the home listing. Convert traded value with ECB rates. Missing FX
  means the stock is ineligible.
- **Phase 1 clarification (2026-11-25):** home listings need ECB rates for JPY, AUD, SEK, DKK,
  NOK, ILS, SGD, NZD and HKD as well as the original USD, GBP, CAD and CHF. Normalize GBX/GBp
  through GBP and ILA (agorot) through ILS at 100 minor units per major unit. Load enough FX
  history for all 63 trading sessions; the 90-calendar-day file can be too short. Never use a
  future FX observation. Phase 3 owns this conversion and coverage behavior.
- A new listing needs 68 sessions: skip its first 5, then use the next 63.
- Over 63 sessions, require at least 57 valid sessions, median traded value of at least €1m,
  at least 90% trading days, at most 6 zero-volume days, at most 20% zero-return days and a
  price of at least about $2. Current members use €0.75m, 85%, 9, 25% and $1.50.
- Exclude a stock with invalid OHLC, high/low of at least 3, or an unexplained split-like jump.
- Rank each country by RYZ63, a Yang-Zhang volatility with daily components clipped at
  median ± 6 scaled MAD. Retain eligible current members ranked within 1.3 × the country's quota,
  best first, then fill remaining seats by rank. Retained members count toward the quota, which is
  never exceeded. The first selection has no current members.

### Data changes

Extend the existing migration pattern in `sync.init_db`. Add to `stocks`: `current_price`,
`price_date`, `isin`, `country`, `verification`, `quality_flags`. Add `universe_members`:
`ticker`, `isin`, `country`, `rank`, `volatility`, `selected_at`. It holds approved members only;
proposals stay in the private review file. No history table.

`current_price` replaces `opening_price` in dashboard values and distance calculations. Existing
columns remain until the Phase 5 reviewed migration. The original deferral of all non-member-row
deletion to Phase 5 is superseded for the owner-approved placeholder cleanup in Phases 3b/3c;
Phase 5 still governs replacement with the reviewed volatility selection.

Verification values: `SINGLE_SOURCE`, `CONSISTENT`, `DISAGREES`. Agreement means consistency,
not proof.

### Validation

Every member must satisfy, when values exist:
`0 < all_time_min <= year_min <= current_price <= year_max <= all_time_max`.
A failed row keeps its last good values, is flagged and is reported. A legacy value that violates
this rule or came from the old dividend-adjusted calculation is **not** a good value: it becomes
missing unless a new valid value replaces it.

Massive may check US current prices with one grouped-daily call. Alpha Vantage may check about 22
non-US current prices per day after its terms are confirmed. All-time values remain Yahoo-only.
With validation run only on two sync days, a full 800-stock non-US rotation takes about 18 weeks;
if the manual validation command is run daily, it takes about 5 weeks.

### Automatic deployment backup retention (Phases 9–10)

**Observed cause:** `apply()` refuses any installation with ten entries in `backups/` before
building the candidate. It counts incomplete attempts and temporary directories as well as
usable snapshots. There is no automatic rotation or durable attempt-outcome classification.
`recovery.json` is written before the databases, so its presence does not prove a usable backup
or a successful deployment. Phase 8 removed three incomplete attempts; seven complete sets
remain in that dated inventory. Normal deployments will reach ten again without this change.

**Smallest implementation:** extend the existing updater and recovery metadata, using only the
standard library and existing helpers. No new module/service, scheduler, CLI setting, environment
variable, database schema or GitHub workflow is needed. A fixed, reviewed retention constant of
five is sufficient; do not add a generic retention framework. Both manual and CI deployment
already call the same updater. Retention runs during deployment, not as a separate background job.

**Policy and ordering:**

- Manage only validated direct children of this app's `backups/` with the existing backup-ID
  format. Order by the validated UTC timestamp in the ID, with the suffix as a deterministic
  tie-breaker, not mutable filesystem modification times.
- A complete backup has the private environment/recovery metadata, all three consistent SQLite
  snapshots and a matching `data.json` report. Reuse snapshot integrity/schema/count inspection;
  existence and nonzero file sizes alone are insufficient. Snapshot completeness and deployment
  outcome are separate facts: a failed candidate can still leave a usable complete backup.
- Keep the newest five validated complete sets, including the current attempt once verified.
  Always protect the current in-flight attempt and any unresolved cutover/rollback/recovery
  material, even if older than five. Protected extras may exceed five; never impose another
  arbitrary directory-count failure on them. Unknown or unsafe material is preserved and
  reported for investigation rather than deleted to meet a count.
- Add small optional, versioned lifecycle metadata to the existing `recovery.json`, preserving
  its `previous`, `candidate` and `backup` fields. Atomically record snapshot readiness, whether
  cutover has begun, and the terminal outcome (deployed, rolled back, or aborted before cutover).
  Persist cutover intent before changing live configuration. Interrupted or failed rollback
  stays unresolved until explicit verified recovery; do not infer resolution from age alone.
  Recognize and validate only the expected private atomic-write leftovers from `write_private`
  during restart reconciliation; arbitrary extra files remain an error, not cleanup targets.
  Execution clarification: record snapshot readiness after the previous-image compatibility
  check; candidate compatibility still gates cutover. If candidate validation fails before
  cutover, the verified previous-image snapshot can participate in rotation on the abort path.
  This supersedes requiring both compatibility checks before rotation on that no-cutover path,
  preventing repeated rejected candidates from accumulating complete copies indefinitely.
  A new attempt that never reached snapshot readiness is disposable after a proven pre-cutover
  abort; it cannot justify retiring older complete snapshots. Adopted legacy records use a
  distinct settled outcome rather than inventing their historical deployment result.
- Hold the existing exclusive deployment lock for classification, metadata changes and pruning.
  Keep the existing refresh gate around snapshots/cutover/recovery. Validate the candidate and
  current installation before deleting material. Build/test, create and verify the fresh
  snapshot with existing compatibility/rollback-image checks, then prune eligible old complete
  sets before cutover. Never remove the last good snapshot to make a new backup possible.
- Remove provably abandoned incomplete pre-cutover attempts automatically on the next updater
  run. A normal handled failure records its outcome; a killed process is reconciled under the
  lock from persisted lifecycle state and verified runtime state. An unresolved cutover stops
  another deployment with an actionable recovery error before creating more attempts.
- Pruning must be restart-safe: validate the whole proposed deletion set first, durably mark
  eligible sets as retired, then remove only expected private files, recovery metadata last.
  A retry resumes an interrupted retired-set deletion or removes its empty directory without
  reclassifying it as a valid snapshot. No unrestricted recursive or wildcard removal.
- Retention replaces only the ten-entry guard. Host identity, ownership, disk/memory headroom,
  backup integrity, migration, refresh drain, health and rollback checks remain. Insufficient
  space or unsafe/unresolved state still fails safely. Failures before cutover leave the
  running app alone; cleanup errors must not be reported as a successful completed update.

**Existing backups and recovery compatibility:** legacy records without lifecycle metadata
remain recoverable. Validate their paths, file safety, snapshots and reports read-only before
adoption. Use a matching current release/image, healthy runtime and an unambiguous latest legacy
candidate checkpoint to reconcile older settled attempts; any later/ambiguous attempt remains
protected and requires investigation. Do not equate "no lifecycle field" with "safe to delete".
The seven-complete-backup Phase 8 fixture must rotate on the first new updater run without
manual pre-cleanup. The updated explicit recovery path must record successful resolution so
the protected set does not grow forever; preserve failed recovery material. Old helpers must
still be able to read retained records with optional fields, and no release/image pruning is added.

**Operational boundary:** this prevents routine backup-count exhaustion, not real disk failures
or unsafe recovery states. Record secret-free backup IDs, counts and cleanup/failure stage;
never print environment contents, raw provider errors or raw Docker inspection. Detailed
retention documentation belongs in `deploy/ROLLOUT.md`, not an internal-history README section.

## 7. Security Considerations

Keep secrets in ignored env files and out of logs, reports and fixtures. Treat provider and
Trading 212 text as untrusted: use parameterized SQL, template escaping, CSV formula escaping and
validated symbols. Manual stock sync stays behind login and CSRF. Selection and validation are
CLI-only, with no public maintenance route or Docker socket. Local exports stay private and Git-ignored.

Retention deletes private recovery data as root: validate directories and every child without
following links; reject unexpected ownership, shared modes, hard links, symlinks, special files,
path escapes and unknown entries. Keep operations confined to the fixed app backup tree and
the existing lock. Protect unfinished recovery, and preserve secrets and app data. Tests must
prove that adversarial entries cannot redirect deletion or cause protected backups to be removed.

## 8. Implementation Phases

### Phase 0: Stop automatic stock sync on the server

**Status:** Done — Passed Review
**Depends on:** None

#### Goal

The server no longer starts a stock sync by itself, while manual stock sync and crypto keep working.

#### Scope

The changes in `app.py` and `templates/index.html`, committed as `bc0bad4`, one manual update and
live verification.

#### Do Not Change

Stock data, sync logic, crypto schedule, proxy, TradingSupport services or server environment.

#### Reuse First

`deploy/update.sh`, including its drain, backup, health check and rollback.

#### Steps

1. Confirm no job is running.
2. Operator runs `bash deploy/update.sh` before 2026-11-23 14:45 UTC.
3. Verify the deployed code, status, data counts and other services.

#### Acceptance Criteria

- The running app has no stock scheduler thread and the dashboard says "manual only".
- ~~No scheduled stock attempt appears after 2026-11-23 14:45 UTC.~~ **Waived by owner on 2026-11-22;
  not observed.** Running code has no stock scheduler.
- Manual sync route remains protected by login and CSRF.
- Crypto remains scheduled; row counts and TradingSupport container IDs are unchanged.

#### Verification

Local dry run, deployment tests and production checks passed on 2026-11-22. After deployment, use
read-only container inspection, refresh status, logs and row-count queries.

#### Security Check

Confirm no new route, published port, secret output or weakened form protection.

#### Execution Evidence (2026-11-22)

- `bash deploy/update.sh` completed at about 14:38 UTC with packaged offline application tests.
  Live release is `c9bad96e9fd67e20`, started `14:38:23Z`, healthy, `unless-stopped`, with no
  published ports. Backup: `backups/20261122T143815-16bb99e4`.
- Running code has 0 stock scheduler starts and 1 crypto scheduler start. The Stocks page says
  "manual only" and shows no next run; the Crypto page still shows its next scheduled run.
- Stocks 9,695 and crypto 18,311 rows are unchanged; all three SQLite integrity checks are `ok`.
  Stock refresh state is still `never`. Crypto next due is `2026-11-23T02:00:00Z`.
- Without credentials, `/`, `/health`, `POST /sync` and `POST /sync/crypto` return 401. Port 8000
  has no host listener. A valid-login manual sync was deliberately not run.
- All five TradingSupport container IDs are unchanged. `engine` shows a new start time of
  `2026-11-22T10:39:15Z`, about four hours before this update and with the same container ID;
  this update did not cause it.
- The stored stock `due_at` remains but no thread reads it.

#### Review Result (2026-11-22)

- **Done — Passed Review by owner instruction.** The app diff removes only the stock scheduler
  start. Running code has 0 stock scheduler starts, no stock sync started in the logs after
  release, and no app timer or cron entry exists.
- The owner accepted closing the phase before `2026-11-23T14:45:00Z`, so the observation that no
  attempt occurs at that time was **not run**.

### Phase 1: Audit current data and confirm the demo universe

**Status:** Done — Passed Review
**Depends on:** Phase 0

#### Goal

Produce evidence in `docs/AUDIT.md` and `docs/SOURCES.md` for every later phase.

#### Scope

Read-only code and data inspection, a small read-only Yahoo sample, and those two documents.

#### Do Not Change

Application code, databases, schedules or server configuration.

#### Reuse First

Existing DB, `sync.py` mappings and the 2026-11-22 research report.

#### Steps

1. Confirm or refute every section 4 finding with counts and examples.
2. Fetch the demo Trading 212 list using read-only metadata requests and recalculate ISIN counts
   and demo quotas. **Superseded by the demo-only owner decision:** the earlier requirement to
   fetch live-account metadata in Phase 1. Broader demo key permissions do not authorize orders.
3. Map countries, exchanges, Yahoo suffixes and currencies, including GBX.
4. Check Massive, Alpha Vantage and FX-source terms and coverage.
5. Sample Yahoo to measure runtime, memory, raw/split-adjusted fields and filter pass rates.

#### Acceptance Criteria

- Every finding is marked confirmed or refuted with evidence.
- The demo quota table totals at most 1,000, has US at most 200 and shows each country's demo
  supply. Label the table demo-derived; do not present it as live-account verification or as
  proof that quotas will fill after home-exchange filters. The older live-table requirement
  is superseded for Phase 1 by the demo-only owner decision.
- Every country below 10 is listed with the reason.
- The FX source is approved, or the blocker is recorded.
- Each provider has limits, terms, source links and check date recorded.

#### Verification

Rerun audit queries on a read-only connection and confirm matching counts. This phase's changes are
limited to the two new documents and this plan.

#### Security Check

Confirm neither document or sampled output contains a key, secret or credential.

#### Execution Evidence (2026-11-22)

- `docs/AUDIT.md` written: every section 4 finding marked confirmed/refuted with evidence;
  CSV audit re-run reproduces 309 rows with `all_time_min <= 0` (277 negative, 244 Frankfurt),
  389 with ATH/ATL > 10,000, 3 without year values, 0 without a Yahoo symbol; float32 artifact
  examples recorded; XEB.F (−2,816,771.75) and ROST (0.0833) dividend-adjustment confirmed via
  live Yahoo sample vs split-adjusted (`auto_adjust=False`) values 4.63 and 0.1133.
- `docs/SOURCES.md` written: Yahoo, Trading 212, Massive, Alpha Vantage and FX-source limits,
  terms, source links and check dates recorded; no key values present.
- Trading 212 demo fetch succeeded: 17,166 instruments (10,371 STOCK / 6,775 ETF / 20 WARRANT),
  9,166 unique stock ISINs, matching the plan's demo description; country supply and quota
  table calculated (totals 1,000, US 200; NZ supply 6 and HK supply 3 below 10 due to supply).
- Full unittest suite passes: 187 tests OK.
- Blockers recorded: `T212_ENVIRONMENT=demo` (Phase 1 requires `live` + live keys); no FX source
  approved yet; latest Yahoo price-close date not yet confirmed.

#### Review Result (2026-11-22)

**Review Failed.** No security blocker was found. Only this review record was added.

Reproduced: 9,695 rows, 309 at or below 0 (277 negative, 244 Frankfurt), 3 without year values,
0 without a Yahoo symbol, 17,166 demo instruments, 9,166 unique stock ISINs, 63 prefixes, 8,244 ISINs
in the 23 countries and all country and currency counts. **187 unittests passed** in an isolated
container with no network. Live release is `c9bad96e9fd67e20`, with 0 stock scheduler starts, 1 CPU,
1.9 GB RAM and 33 GB free. Yahoo samples were not rerun.

Blocking:

1. **Finding 4.4 is wrongly refuted.** The finding is the ATH/ATL **ratio** above 10,000, which
   reproduces at **471**. The audit counted individual values above 10,000 (389).
2. **Findings A, C and D are neither confirmed nor refuted.** Price end date, all seven symbol
   mappings and LOBO can be checked with a small Yahoo sample and do not depend on the live list.
   The CSV shows each of the seven symbols is shared by two instruments, but that is not proof.
3. **The live Trading 212 list was not fetched,** so final supply and quotas are not established.
4. **Step 5 is incomplete.** Runtime and memory were not measured, filter pass rates are absent, and
   two symbols do not reproduce the reported 184 of 185 result.
5. **`docs/AUDIT.md` contradicts itself.** It says no country is below 10 in supply and that NZ/HK
   supply is not exhausted, while showing NZ 6 and HK 3 with quotas equal to all supply.
6. **Some statuses lack evidence.** Finding 4.14 is "Confirmed" while "Not re-inspected", and 4.15 is
   unverified although read-only server access exists.
7. **`docs/SOURCES.md` is incomplete.** FX terms are unconfirmed; Alpha Vantage storage is not answered;
   Massive's deletion within 30 days after the licence ends is missing; the Yahoo terms are labeled
   "owner-reviewed" without a record; and the Twelve Data, Finnhub and FMP exclusion reason is unsupported.

Optional: remove placeholder tickers `XYZm_EQ` and `ABCz_EQ` from the section labeled as confirmed
against demo tickers, and delete or restrict `/tmp/t212_instruments.json` (mode 0664; instrument
metadata). A pattern scan of the two audit documents found no credentials.

#### Rework Evidence (2026-11-22)

- All blocking review items that do not need owner input are fixed in `docs/AUDIT.md` and
  `docs/SOURCES.md`. Findings 4.4, A, B, C and D are confirmed with evidence.
- Yahoo sample: 418 ISINs across 23 countries, 363 with data, 0 exceptions, 390.5 s, 146.6 MiB peak.
  104 passed all gates. 249 failed the EUR 1m liquidity gate.
- Likely unfilled quotas with the current rule: JP, DE, AU, SE, DK, FI, NO, SG, IT, NZ, HK. In a German test of 30 stocks, 0
  passed through `.F` and 8 through `.DE`, so the current Frankfurt measurement needs an owner decision.
- ECB and Massive terms were read, and Alpha Vantage's PDF text was extracted.
- Full suite last run: 187 tests passed in an isolated container with no network.
- **Owner decisions (2026-11-22):** use the home exchange for liquidity and volatility; ECB approved.
- **Rework continuation (2026-11-25):** demo supply, quotas and the home-exchange sample are now
  checked as recorded below. Historical live-key blockers are superseded for this demo audit
  and do not authorize live access. The phase awaits review.

#### Continuation Evidence (2026-11-25)

- Owner requested demo only, then resumed Phase 1. Updated this phase's title, steps and quota
  criterion accordingly; no live broker access, orders, application changes or production writes.
- Local demo metadata GET returned HTTP 200: 17,162 instruments, 10,371 stocks, 9,166 unique stock
  ISINs and 8,246 in the 23 selected countries. Demo quotas recalculated from the cited MSCI
  weights and current supply still total 1,000, US 200; NZ 6 and HK 3 are limited by supply.
- CSV and read-only server SQLite counts reproduce 9,695 rows, 309 nonpositive lows (277 negative),
  471 ATH/ATL ratios above 10,000 and 3 missing year ranges. Server integrity is `ok`; no stock
  scheduler start remains in running app source.
- Completed-session home-exchange probe: 45 selected ISINs across 23 countries, 155.88 s,
  233.26 MiB peak in a 512 MiB / 1 CPU container. Initially 42 passes, 1 exclusion and 2 unavailable
  symbols. Issuer/exchange-backed follow-up verified ROP.SW and A5G.IR (7.56 s, 233.64 MiB),
  bringing this selected sample to 44 passes; AIR.NZ fails liquidity, price and zero-return gates.
  This is not a representative sample or proof that country quotas will fill.
- Home screening requires 13 ECB currencies plus GBX/GBp and ILA unit normalization. The full FX
  history resolves the 90-day file's insufficient coverage of some 63-session windows. These
  requirements are assigned to Phase 3; completed price-session handling belongs to Phase 2.
- Additional Roche mapping evidence: T212 `ROGs_EQ`, ISIN `CH1499059983`, corresponds to ROP,
  not the discontinued ROG symbol; preserve the distinction from bearer share RO. A5G.IR is
  the verified AIB Dublin screening symbol. Evidence and primary-source links are in the audit.
- Split-only probes: LOBO and TBT each have one reverse split; diagnostic ETF SQQQ has eight.
  Positive lows and near-continuous split-date closes support that provider history is already
  split-adjusted. They do not prove every historic extreme; do not double-apply split factors.
- All 187 unittests passed in 3.638 s in a read-only container with no network, dummy keys and
  temporary databases. Quota bounds, the planned quota dictionary, sample identities, session
  counts, FX coverage and the eight-split aggregate passed direct consistency checks.
- Literal configured-secret scan of all three documents and temporary audit artifacts found no
  credentials. Env files remain 0600 and ignored; current audit data is 0600 in a 0700 directory.
  `git diff --check` passed. No security issue was identified in this documentation-only change.
- Updated `docs/AUDIT.md`, `docs/SOURCES.md` and this plan. **Ready for Review**, not passed review.
  Live broker supply, full candidate screening and later-phase implementations remain unverified.

#### Review Result (2026-11-25)

**Done — Passed Review.** Reviewed the whole active plan for consistency with the demo-only
owner decision, the actual plan diff, both audit documents, current application code and the
private metadata/sample artifacts. No blocking findings or credible security issues were found.

| Acceptance criterion | Review evidence | Result |
|---|---|---|
| Findings confirmed or refuted with evidence | Rechecked code references and CSV counts; independently fetched company metadata for the seven ticker-mismatch pairs. Under Armour's issuer FAQ confirms UAA = Class A and UA = Class C. Historical price/date and adjustment samples are explicitly dated; new LOBO/serial-split evidence is retained in the audit. | Passed |
| Demo quota table and country supply | Independently recomputed square-root allocations from the metadata and cited MSCI weights, including bounds and largest remainders; compared with both the audit table and plan dictionary. Supply 8,246; quotas 1,000; US 200. | Passed |
| Countries below 10 explained | NZ supply/quota 6 and HK 3; no other quota is below 10. Neither table claims the quotas will fill after screening. | Passed |
| FX approved or blocker recorded | ECB owner approval is explicit. Full-window FX, 13 currencies and GBX/GBp/ILA conversions agree with the probe and are assigned to Phase 3. | Passed |
| Provider limits, terms, sources and dates | Source document records the required details and uncertainties. Rechecked Alpha Vantage terms/25-call allowance and Massive personal-use/deletion terms against primary sources. Future validator use remains subject to Phase 4's terms check. | Passed |

- Fresh read-only server SQLite queries reproduce 9,695 rows, 309 nonpositive lows, 277 negative
  lows, 471 ATH/ATL ratios over 10,000 and 3 missing year ranges; integrity `ok`, latest update
  `2026-11-15 09:48:45`, no stock scheduler starts in running source. CSV counts agree.
- All 187 unittests passed again in 3.630 s in the isolated, read-only, network-disabled container
  with dummy keys and temporary databases. No application, database or server configuration changed.
- Reviewed aggregate sample evidence: 45 identities across 23 countries, 63 valid sessions and
  complete FX for each, 44 basic-probe passes after the two verified symbol corrections.
  The report correctly discloses selection bias and incomplete production-screen coverage.
- Literal and encoded configured-credential scan passed for the documents and retained artifacts;
  env/data permissions passed. `git diff --check` passed. No runtime files are in the diff.
- Review limits: did not rerun the historical 418-stock price sample or a full candidate screen,
  inspect the provider-side IP allowlist, exercise order permissions or use a live brokerage key.
  None is claimed as newly verified. No optional finding prevents acceptance of this audit.
- Phase 2's dependency is now satisfied; no later phase was started. The plan remains active
  because Phases 2–6 are unfinished.

### Phase 2: Correct the five stored values

**Status:** Done — Passed Review
**Depends on:** Phase 1

#### Goal

A sync calculates correct all-time, current and year values and never overwrites good data with
invalid data.

#### Scope

`sync.py`, `refresh.py` stock staleness, schema migration, symbol overrides confirmed in Phase 1,
stock dashboard fields and focused tests.

#### Do Not Change

Universe selection, crypto behavior, deployment or live data.

#### Reuse First

`compute_metrics`, `_Yahoo`, `_upsert`, `init_db`, `yahoo_symbols` and existing tests.

#### Current Owner Decision and Rework Scope (2026-11-27)

The owner explicitly requested completing and fixing stock Phase 2 before returning to CI/CD.
Phase 1 is `Done — Passed Review`. The 2026-11-26 amendment to use valid US Trading 212
`shortName` supersedes the earlier final review's completion status for the reopened mapping
work. Confirmed name/ISIN overrides remain first; a valid normalized US `shortName` must take
precedence over a conflicting saved symbol. Discard that conflicting cache entry. Reuse a saved
ISIN match when it agrees with current US metadata or when no valid US short name is available;
non-US exchange validation and fallback behavior remain unchanged. This clarifies Phase 5's
saved-match reuse criterion: a cache conflicting with current authoritative metadata is invalid.

Rechecked the whole plan's goals, constraints, strategy, dependencies and acceptance criteria.
Keep approved-member-only sync already introduced by Phase 3, all fixed overrides and no live
data/selection/deployment changes. Phase 3's older requirement to obtain an owner decision on
US `shortName` is superseded by the amendment and this rework; its other acceptance blockers
and unfinished status remain. No later stock phase is executed by this request.

Inspection also found raw provider exception logging in `run_sync`, contrary to the plan's
secret-free logging requirement and prior review evidence. Treat it as an in-scope security
blocker until a regression proves that only the exception type is logged. No real exposed
secret has been identified. Other confirmed gaps to repair after that blocker is resolved:
incomplete fallback price ordering/finite checks and loss of invalid-price counts in refresh
metadata/dashboard summaries. Existing public-key and CI/CD plan edits are preserved.

The failing-request regression reproduced raw synthetic provider-token text in log output.
Changed that in-scope handler to log the Trading 212 ticker and exception type only. The same
regression now passes while retaining its good-value preservation, legacy clearing and failure
flags. This resolves the security blocker before other Phase 2 rework resumes; no real secret
exposure or production change is claimed.

#### Steps

1. Request `auto_adjust=False` and use split-adjusted OHLC only.
2. Store `current_price` and `price_date` from the latest valid session.
   Exclude an unfinished current-day bar and discard event-only rows with no OHLC before
   choosing that session; an action row is not a price observation.
3. Reject impossible bars, enforce the ordering rule and retain last good values on failure.
4. Add overrides with name validation and quality flags.
5. Show `current_price` and `price_date`, and mark stock data stale when the last successful manual
   sync is older than 7 days.
6. Add regression tests.

#### Acceptance Criteria

- Dividend-adjusted fixtures cannot produce negative or non-traded lows.
- XEB.F, TBT.F, ROST, LOBO and every override confirmed in Phase 1 pass regression tests.
- A failed or empty Yahoo response leaves previous valid values unchanged and flags the row.
- A legacy invalid value is not retained as good data.
- Stock staleness no longer depends on a weekday schedule. Crypto status is unchanged.
- Year values use the calendar year; float64 values are preserved.
- No price history is written to the database.
- Valid normalized US `shortName` wins over a conflicting saved Yahoo symbol; matching caches,
  absent/invalid-metadata fallback, non-US mappings and fixed identity-checked overrides work.
- Invalid-price counts survive refresh persistence and dashboard restart; a stock run with
  invalid prices is partial and does not replace its last successful refresh timestamp.
- Stock sync logs retain exception type for diagnostics without raw provider exception text.

#### Verification

Run the full `unittest` suite in an isolated app-image container with dummy keys, temporary
databases and no network.

#### Security Check

Confirm parameterized SQL, safe symbol handling and no raw provider error text in stored status.

#### Review Result (2026-11-26)

**Review Failed.** No credible security issue found (SQL parameterized, symbols from a fixed
table, no provider text stored). 197 unittests pass on the host; the required isolated,
network-disabled container run was not performed. No execution evidence or status change
was recorded before review.

Blocking:

1. `templates/index.html`: stock header is Price, Date, Year High…, but cells render the price
   date after All-Time Low, so every stock column from Date onward is misaligned.
2. `sync._sync_one`: when the stored row is legacy-invalid and the new fetch fails or is
   invalid, nothing is written, so the legacy invalid values stay and the row is not flagged.
   Fails "legacy invalid value is not retained" and "failed response flags the row".
   Invalid new values with no stored row also return `"ok"`, inflating the summary.
3. `SYMBOL_OVERRIDES`: name check is a substring test (comment claims token match). "Barrick
   Gold" will not match the Trading 212 name "Barrick Mining", so that override silently falls
   back to the wrong symbol. Under Armour is resolved by ticker, but Phase 1 found only the ISIN
   distinguishes Class A (`US9043111072`) from Class C; key or validate it by ISIN.
   A failed name check must flag the row rather than silently use the old mapping.
4. Missing regression fixtures for XEB.F, TBT.F, ROST and LOBO (the negative-low test uses a
   synthetic all-invalid frame) and no test that overrides are actually applied in `run_sync`.
5. New status tags `STALE` and `INVALID_VALUES` are not accepted by `app.STATUS_PATTERN` and get
   the grey badge; filtering by them is impossible.

Optional: `country` is read from a nonexistent `inst["country"]` (plan: ISIN prefix);
`numeric_cols` one-liner in `app.py` is hard to read; dropping any bar dated today in UTC
also drops completed sessions in Asia/Europe after close (conservative, acceptable).

#### Rework Evidence (2026-11-26)

All five blocking review findings were addressed; ready for re-review, not passed.

1. Template: stock rows render Price then Date, matching the header; a test checks cell order.
2. `_sync_one` now has one fallback path. No data or invalid new values keep last good values,
   or clear stored values that break the ordering rule (legacy values become missing), and
   always flag the existing row (`STALE`/`NO_DATA` or `INVALID_VALUES`/`INVALID`). No row is
   created without valid values. Invalid results count as `invalid` in the summary, shown on
   the dashboard, not `ok`.
3. Overrides use the exact Trading 212 names from the 2026-11-22 export ("Barrick Mining",
   "Under Armour (Class A)"); Under Armour also requires ISIN `US9043111072`. The Mexedia key
   was wrong (`ALAIR_PA_EQ`); Trading 212 uses `ALAIRp_EQ`. A mismatched override fetches no
   prices, never falls back to the old symbol and flags an existing row `OVERRIDE_MISMATCH`.
4. Added run_sync regression tests for XEB.F, TBT.F, ROST and LOBO through a fake provider that
   returns dividend-adjusted OHLC unless `auto_adjust=False`. They assert every call disables
   adjustment and the stored values are the split-only ones. Fixture values come from the audit;
   they are synthetic frames, not recorded provider data. Added tests showing overrides are
   applied, mismatches are refused, and legacy invalid rows are cleared.
5. `STALE` and `INVALID_VALUES` are accepted by `STATUS_PATTERN`, selectable as stock filters
   and shown with a warning badge.

Also fixed the optional findings: `country` is the ISIN prefix, and `numeric_cols` is simplified.
Verification: 209 unittests passed on the host and in the app image (`--network none`,
`--read-only`, tmpfs, dummy keys, `DB_PATH`/`CRYPTO_DB_PATH` in `/tmp`; the default `/data`
is not writable by the image user). `git diff --check` passed. Security: SQL stays
parameterized, override symbols come from a fixed table, stored flags are fixed strings,
logs name only the ticker, the container could not read env files, and no history is stored.

#### Re-review Result (2026-11-26)

**Review Failed.** All five earlier blocking findings are fixed and verified (cell order, legacy
clearing and flagging, exact name/ISIN overrides including `ALAIRp_EQ`, provider regression
tests, new status filters). 209 tests pass in the isolated image. No security issue found.
Note: the same agent session implemented the rework, so this is not an independent review.

Blocking:

1. `sync.compute_metrics` compares the last bar's exchange-local date with today's **UTC** date.
   Between about 22:00 and 24:00 UTC, Australian and New Zealand bars are already dated the next
   local day, so a still-trading bar is kept. Reproduced: Sydney-indexed history with
   `now = 2026-11-24 23:30 UTC` (10:30 local, market open) stored `price_date` 2026-11-25. Fails
   step 2 ("exclude an unfinished current-day bar"). Fix: use today in the index's own time
   zone (`datetime.now(last_idx.tz)` when tz-aware), and add a test for this case.

Optional: `test_crypto_staleness_unchanged_by_stock_rule` checks only the schedule label, not the
crypto `stale` value; stock status still reports a weekday `schedule`/`next_run` although stock
sync is manual-only (Phase 0 area, not a Phase 2 criterion).

#### Rework Evidence 2 (2026-11-26)

Fixed the re-review blocker. `compute_metrics` now compares the last bar's date with today in
that bar's own exchange time zone (UTC only for a tz-naive index), so an Australian or New
Zealand session still trading after 22:00 UTC is dropped. Same-day bars are still dropped after
the close by design (conservative). New tests: Sydney bar at 23:30 UTC is excluded; a New York
bar dated the previous local day is kept. 211 unittests passed on the host and in the isolated
image (`--network none`, `--read-only`, tmpfs, dummy keys, databases in `/tmp`);
`git diff --check` passed. No new security-sensitive behavior.
Optional re-review notes were not changed.

#### Re-review Result 2 (2026-11-26)

**Review Failed.** The time-zone blocker is fixed and tested (Sydney bar at 23:30 UTC excluded,
previous-day New York bar kept); 211 tests pass in the isolated image; no security issue found.
Same-session review, not independent.

Blocking:

1. Acceptance criterion "A failed or empty Yahoo response leaves previous valid values unchanged
   and flags the row" is met only for empty/no-data responses. A request that raises on every
   retry pass (for example `ConnectionError`) is listed in `failed_tickers`, but its row is not
   flagged. Reproduced: an existing valid `BPl_EQ` row stayed `ACTIVE` with no `quality_flags`
   after four failed passes. Legacy invalid values in such a row are also left in place, which
   conflicts with "A legacy invalid value is not retained as good data". Fix: after the final
   pass, apply the existing fallback (keep or clear and flag, e.g. `STALE` / `FAILED`) to each
   still-failing ticker with a stored row, and add a test.

#### Rework Evidence 3 (2026-11-26)

- Tickers still failing after every retry pass now go through the same fallback as no-data
  responses (`_keep_last_good`): good values kept, invalid or legacy values cleared, row flagged
  `STALE` / `FAILED`, no new row created. The test covers a kept row, a cleared legacy row and an
  instrument without a row.
- Removed unreachable leftover code from the first rework at the end of the old `_sync_one`
  (it referenced an undefined `existing`). The `run_sync` docstring now lists `invalid`.
- 212 unittests passed on the host and in the isolated image (`--network none`, `--read-only`,
  tmpfs, dummy keys, databases in `/tmp`); `git diff --check` passed.

#### Final Review Result (2026-11-26)

**Done — Passed Review.** Full Phase 2 diff re-read (`sync.py`, `app.py`, `refresh.py`,
`templates/index.html`, tests). **Limitation:** the same agent session implemented and reviewed
this phase; an independent review by the owner or a fresh session is recommended before Phase 5.

| Acceptance criterion | Evidence | Result |
|---|---|---|
| Dividend-adjusted fixtures cannot produce negative or non-traded lows | Every Yahoo call sends `auto_adjust=False`; the fake provider returns adjusted OHLC otherwise; impossible bars are rejected | Passed |
| XEB.F, TBT.F, ROST, LOBO and all Phase 1 overrides pass | Full run_sync tests on audit-based synthetic frames; 7 overrides with exact T212 names, Under Armour ISIN, mismatch refusal | Passed |
| Failed or empty response keeps previous valid values and flags the row | No data → `STALE`/`NO_DATA`; failing every pass → `STALE`/`FAILED`; invalid → `INVALID_VALUES` | Passed |
| Legacy invalid value not retained as good data | Values that break the ordering rule are cleared on every fallback path | Passed |
| Stock staleness is 7 days; crypto unchanged | `refresh.status` tests; crypto keeps its schedule rule and `opening_price` | Passed |
| Calendar year; float64 preserved | `index.year == year`; Python float test, LOBO 57.900001525878906 kept | Passed |
| No price history written | Only `stocks` and `yahoo_symbols` tables; history discarded after `compute_metrics` | Passed |

Security: parameterized SQL, override symbols from a fixed table, fixed-string flags, logs name
only the ticker, no provider text stored; no issue found. Optional, not blocking: the crypto
staleness test checks only the schedule label; the stock status still shows a weekday schedule
(Phase 0 area); `current_year` uses server-local time.

#### Owner-Requested Phase 2 Completion: Execution Evidence (2026-11-27)

- Reopened only Phase 2 under the owner's latest request; Phase 1 dependency is satisfied.
  Preserved the existing CI/CD plan changes and production deployment blocker. The security
  regression first demonstrated raw synthetic provider-token text in logs, then passed after
  logging was limited to ticker/exception type. No actual exposed credential was identified.
- Added failing regressions before functional fixes: a saved `WWE` displaced current `TKO`;
  non-string short names crashed sync; a trailing newline bypassed symbol validation;
  missing-year and infinite legacy prices passed fallback validation; invalid-price counts
  disappeared from persistent refresh summaries. These failures were observed, not inferred.
- Reused `line_symbol`, saved-symbol handling, `_ordering_ok`, refresh counts and the existing
  dashboard. Added one small shared short-name normalizer; no dependency, database column,
  runtime module, alternative sync loop or deployment mechanism was introduced.
- Valid US metadata invalidates a conflicting cached symbol before prices are requested.
  Matching/absent-metadata caches, class-share normalization, non-US mapping, fixed overrides,
  approved-member filtering and ISIN exchange validation remain covered by regressions.
- Fallback validation now checks finite positive prices across the complete ordering chain,
  including when year extrema are absent. Invalid existing values are cleared; last good
  values and fixed failure flags are retained as appropriate. ISIN symbols require a full
  pattern match, including rejection of trailing newlines.
- Persist `invalid` counts; stock runs with invalid prices stay partial and retain their
  previous successful refresh timestamp. The dashboard shows invalid counts after in-memory
  summaries are lost. Added an actual crypto stale-value check across its next daily slot;
  crypto retains its existing schedule and freshness behavior.
- **Final verification passed:** built `allstocksdatabase-phase2-review:latest`, image
  `sha256:10011c73dda2f303b336eb8b6beaca107375aebb2b63cf1894d7447b753089f9`, and ran the
  complete **265-test** unittest suite as UID 10001 with `--network none`, `--read-only`,
  writable tmpfs `/tmp`, 512 MiB, 0.5 CPU, no host mounts, dummy provider keys and both DB
  paths under `/tmp`. The earlier 264-test run also passed before the final ISIN regression
  and explicit test-connection cleanup were added. **39 CI/deployment tests** also passed.
  `git diff --check` passed. No real selection, provider refresh or production rollout is
  represented by these fixture results.
- **Local test side effect:** one early targeted host command imported `app` and started its
  existing crypto scheduler with a dummy key before verification was moved into offline
  containers. It updated the existing local crypto refresh-state record; `crypto.db` retained
  its prior modification time. Used `refresh.status` to mark that abandoned attempt interrupted,
  asserting the prior success timestamp was preserved. Did not delete or invent a replacement
  for the existing metadata file. All final app verification was isolated; no server or live
  deployment was accessed during this Phase 2 task.
- No live migration, membership approval, production environment/configuration, stock sync,
  commit or push occurred. Later stock phases and CI/CD activation remain unfinished. Set
  Phase 2 `Ready for Review`; the plan stays active and is not archived.

#### Completion Review (2026-11-27)

**Done — Passed Review.** Switched from execution to review after recording `Ready for Review`.
Read the actual runtime/test diff, complete phase and all active-plan acceptance criteria;
checked security, correctness, scope, reuse and verification. The small shared normalizer and
existing fallback/refresh paths avoid duplicated sync logic, new dependencies and schema changes.
No blocking correctness or credible security issue remains in this phase's implementation.

| Current acceptance criterion | Verified evidence | Result |
| --- | --- | --- |
| Split-only extrema avoid dividend-adjusted negative/non-traded lows | `_Yahoo.history` requests `auto_adjust=False`; synthetic adjusted/split provider regression frames and impossible-bar tests | Passed |
| XEB.F, TBT.F, ROST, LOBO and confirmed overrides | Full sync fixture tests, all seven exact-name/ISIN override cases, mismatched-identity refusal and stock cell-order/filter tests | Passed |
| Failed/empty responses preserve good values and flag rows | Existing no-data, invalid-result and exhausted-retry regressions; good values retained and rows flagged | Passed |
| Invalid legacy values never count as good fallback data | Existing clearing tests plus non-finite, missing-year range and malformed-value regressions | Passed |
| Seven-day stock freshness; crypto unchanged | Stock age tests plus crypto stale-value assertions before/after its next daily slot; full crypto suite | Passed |
| Calendar-year values and float64 preserved | Calendar-year filtering, exchange-time unfinished-session exclusion, float64/LOBO fixture regressions | Passed |
| No stored price history | Runtime write paths retain aggregate stock values, symbol cache, pre-existing membership and refresh metadata; no history table/write path added | Passed: code inspection |
| Current US metadata precedes conflicting caches | Renamed ticker, share-class, conflicting/matching cache, missing/invalid metadata, fixed override and non-US regressions | Passed |
| Invalid counts persist, render and retain prior success | Eight-day stale/partial refresh and dashboard-restart regression; `invalid=2` is preserved and displayed | Passed |
| Safe provider failure diagnostics | Initially failing synthetic-secret regression now proves exception type retained and raw exception text excluded | Passed |

Verification applies to the final unchanged code/test image recorded above: **265 isolated
application tests**, **39 CI/deployment regressions**, Python AST parsing and `git diff --check`
passed. No additional expensive test repeat was needed after documentation-only review changes.
No criterion was waived. The local refresh-metadata side effect and its handling are explicitly
recorded above; no production operation or provider-backed data result is claimed.

Limit: this is a same-session review, not an independent external review. Prior optional
observations about the unused stock weekday status fields and server-local `current_year`
remain outside this rework; the previously weak crypto staleness assertion was strengthened.
No later stock phase was executed. Phase 3's dependency is now satisfied, but its remaining
home-listing/UK OHLC findings and fresh selection verification are still unresolved. Phases 4/5
and CI/CD's production approval/rollout remain unfinished; both active plans stay in place.

### Phase 3: Select the 1,000-stock universe

**Status:** Blocked — owner decision: score stocks whose only listings are outside their ISIN country?
**Depends on:** Phase 2

#### Goal

A manual selection command produces a reviewable list of top-volatile stocks by country.

#### Scope

Selection logic in the smallest suitable existing or new local module, `universe_members`, a CLI
command, a private CSV review file, member-only sync code, release/Dockerfile entries for any new
module and tests.

#### Do Not Change

Live membership, dashboard contents or the server until the owner approves the list in Phase 5.

#### Reuse First

`fetch_instruments`, `_Yahoo` pacing and ISIN lookup, `refresh.job_guard` locking, Phase 1 quotas and
ECB rates.

#### Steps

1. Build candidates by ISIN and country, keeping one Trading 212 line.
2. Resolve and validate each home-exchange listing.
3. Fetch 63 home-listing sessions with resumable progress, then discard them after scoring.
4. Apply ECB conversion, gates, RYZ63, quotas and the 1.3× membership buffer.
5. Write a private review CSV with Trading 212 line, home listing, reasons for exclusions and
   unfilled seats.
6. Restrict `run_sync` to approved members and refuse to call Yahoo when none exist.

#### Acceptance Criteria

- The output has at most 1,000 unique ISINs, at most 200 US and no ETF, warrant or fund.
- Every country is at or below quota. Any country below 10 has a stated supply or filter reason.
- Bad-tick, illiquid, duplicate-listing, IPO and reverse-split fixtures are handled as specified.
- Rerunning with the same fixtures gives the same list.
- Interrupting a run does not change current membership.
- Liquidity and volatility come from a verified home listing; an unverified listing is ineligible.
- Every selected stock remains mapped to a tradable Trading 212 line.
- Missing ECB FX makes a stock ineligible. All home-listing currencies above are supported;
  GBX/GBp is converted through GBP and ILA through ILS without a 100-fold unit error. FX history
  covers the entire screening window without future-date rates.
- A retained member never pushes a country above its quota.
- A sync updates approved members only. With none, it makes no Yahoo request.

#### Verification

Run unit tests with fake providers, then one owner-approved real selection in an isolated
environment with no live database writes, measuring runtime and peak memory.

#### Security Check

Confirm selection has no public route, review files are private and CSV text is escaped.

#### Review Result (2026-11-26)

**Blocked — Security**, with additional functional blockers. Reviewed the uncommitted diff
(`universe_select.py`, `tests/test_universe_select.py`, `sync.py`, `Dockerfile`,
`deploy/release.py`). 250 unittests pass on the host; the plan's isolated run and the
owner-approved real selection were not performed. The phase was never set to In Progress and
has no execution evidence.

Security (confirmed by code inspection):

1. `write_review_csv` writes Trading 212 names, tickers and other provider text with plain
   `csv.writer`; values starting with `=`, `+`, `-`, `@`, tab or CR are not escaped. Section 7
   and this phase's Security Check require CSV formula escaping.
2. The default output `universe_review.csv` is created in the working directory (the repo),
   which `.gitignore` does not cover, so the private review file can be committed. Use a
   Git-ignored private location (for example `data/`) and keep the 0600 mode.

Functional blockers (reproduced where noted):

3. Quota overflow (reproduced): 300 current US members with no non-members selects **260** US
   stocks (quota 200). The buffer must decide which members are *eligible* to stay (rank within
   1.3 × quota among all candidates); seats taken must never exceed the quota.
4. Screening window (reproduced): `_apply_gates` and `compute_ryz63` use the whole `period=max`
   history, not the last 63 sessions. A stock with zero volume for its last 63 sessions passed.
   Trading-day percentage is therefore meaningless. New-listing detection ("first bar in the
   current year") does not implement "68 sessions, skip 5".
5. No home-listing resolution: the screening symbol is the chosen T212 line's own symbol, and
   `_validate_home_listing` checks only that a name exists (no ISIN/name/country/exchange
   agreement). Issuers offered only via foreign lines (most JP/AU/Nordic) can never qualify.
   Line choice falls back to the first line, not the highest median EUR traded-value line.
6. RYZ63 is not Yang-Zhang: variances are centred on the median, the close-to-close variance
   replaces the Rogers-Satchell term, and `k` is wrong (`0.34 / (1.34 + (n+1)/(n-1))`).
7. FX: currency comes from the T212 line, not the home listing; Yahoo `GBp` is not normalized;
   `_fx_rate_on_or_before` scans and sorts the full ECB history on every call (per session per
   candidate), and has no staleness bound.
8. Missing gates: no split-like-jump detection (high/low >= 3 is labelled as one), no softer
   current-member thresholds.
9. No resumable progress; `job_guard` is imported but unused, so selection takes no lock.
10. Review CSV omits stocks rejected before ranking (gates, FX, listing) and unfilled seats.
11. Sync restriction: `run_sync` defaults to `approved_only=False` and `app.py` calls it that way,
    so the manual sync still updates every instrument. `_run_sync_approved_only` duplicates
    the sync loop and drops Phase 2 behavior: symbol overrides, the ISIN fallback, saved-symbol
    exchange validation, the override flags. Filter `work` inside `run_sync` instead.
12. Fixtures required by the criteria (bad tick, duplicate listing, IPO, reverse split,
    interruption, determinism) were not checked against the above defects; `--no-network` is a
    stub; `deploy/release.py` has stray whitespace.

#### Rework Evidence (2026-11-26)

Rewrote `universe_select.py` and its tests; all review findings above are addressed.

- Security: every CSV text cell starting with `=`, `+`, `-`, `@`, tab or CR is prefixed with `'`
  (`approve` reverses it). Review, country-summary and progress files are created `O_EXCL |
  O_NOFOLLOW` with mode 0600 in a 0700 directory, by default `<db dir>/universe/`, which is now
  in `.gitignore`. The app has no selection route (tested); logs name only ISINs and error types.
- `select` groups Trading 212 STOCK lines by ISIN (23 countries; ETFs, warrants, funds and
  non-quota ISIN prefixes dropped). The home listing comes from a Trading 212 line already on
  the home exchange, else Yahoo's ISIN search, and is accepted only when Yahoo's company country,
  home-exchange suffix (US: national exchanges, no OTC) and name agree, with exactly one match.
- Gates use only the latest 63 completed sessions of one year of home history (new listing:
  first 5 sessions skipped, 68 needed); invalid OHLC, high/low >= 3 (bad tick) and an overnight
  gap >= 3x either way (split-like jump) exclude; member thresholds are the softer set.
  Traded value converts each session with that day's ECB rate or the latest earlier one at most
  7 days old (never later); GBX/GBp and ILA are divided by 100 first; a gap means `missing_fx`.
- RYZ63 is Yang-Zhang (overnight, open-close and Rogers-Satchell, k = 0.34/(1.34+(n+1)/(n-1)),
  annualised by 252) with each component clipped at median ± 6 scaled MAD; tested against the
  formula. Allocation retains eligible members ranked within floor(1.3 x quota), never more than
  the quota, then fills by rank (ties by ISIN). Unfilled seats get `supply` or
  `too_few_pass_gates` in the country summary.
- Line choice: home line, else the only line, else highest median EUR traded value.
- Progress is saved every 25 ISINs and on any interruption; `--resume` reuses it for at most
  7 days and only for ISINs still offered. Provider errors are reported and retried on resume.
- `approve REVIEW_CSV` validates every SELECTED row (patterns, country = ISIN prefix, unique,
  quotas, still a priceable Trading 212 STOCK line for that ISIN) and replaces
  `universe_members` in one transaction under `refresh.job_guard`.
- `run_sync` syncs approved STOCK members only and returns before calling Trading 212 or Yahoo
  when there are none; the duplicate `_run_sync_approved_only` loop was removed, so overrides,
  ISIN fallback and Phase 2 fallbacks apply to members. Shared helpers `completed_sessions`,
  `yahoo_line` and `override_matches` live in `sync.py`; `_Yahoo` gained paced `search`/`info`.
  Existing sync tests now approve their stocks; ETF sync expectations changed accordingly.
- Verification: the full unittest suite (about 250 tests; an earlier "289" was an arithmetic
  error) passed on the host and in the app image (`--network none`,
  `--read-only`, tmpfs, dummy keys, databases in `/tmp`); `git diff --check` passed.
  **Not run:** the owner-approved real selection (needs the demo Trading 212 key, ECB and
  roughly three Yahoo requests per ISIN for about 8,200 ISINs).

#### Real Selection Run (2026-11-26, owner-approved)

Demo Trading 212 key, full ECB history, live Yahoo; isolated container (512 MiB, 1 CPU,
read-only, temporary database, only the three T212 variables passed). Exit 0 in 15,545 s
(4 h 19 min); peak memory 135 MiB. 8,246 ISINs screened, 3,471 eligible, **934 selected**
(934 unique ISINs, US 200, no ETF). Review files 0600 in a 0700 directory, outside the repo.
Unfilled: NL 13, IL 24, DK 1, IE 7, SG 11, IT 4, NZ 5, HK 1 (all `too_few_pass_gates`).
Exclusions: unverified home listing 1,701; illiquid 1,257; no home listing 646; provider
error 377 (Yahoo HTTPError, retryable with `--resume`); invalid OHLC 234; others smaller.

**Findings that block acceptance:**

1. **Stale Trading 212 tickers.** The instrument `ticker` keeps old symbols; the metadata field
   `shortName` holds the current one (WWE_US_EQ -> TKO, CSWI -> CSW, SYX -> GIC, FSRV -> KPLT,
   and the Phase 1 cases ACIC -> ACHR, GOLD -> B). 1,318 of 5,822 demo US stock lines differ.
   Selection therefore rejects many real US companies as unverified, and **Phase 2's sync maps
   the same stale symbols**, which can fetch a different company that now uses the old symbol
   (as GOLD did). The seven manual overrides cover only part of this.
2. **ISIN search misses home listings.** Yahoo's ISIN search returned only `ICL` (NYSE) for ICL
   Group, while a name search returns `ICL.TA`; most IL/SG/IE/NL `no_home_listing` results
   are unexamined for this. Some are correct (Flex, Trinseo have no home listing).
3. UK `invalid_ohlc` (195) is unexamined; it may be genuine Yahoo unit errors or overly strict.

Changing symbol mapping touches Phase 2 (Done — Passed Review), so the owner must decide the
fix before Phase 3 continues.

**Superseded mapping-decision blocker (2026-11-27):** the owner approved US `shortName`
mapping on 2026-11-26 and has now requested its Phase 2 completion/re-review. The shared mapping
repair belongs there. Findings 2/3 above and re-verification of selection after that repair remain
Phase 3 work; no Phase 3 finding is marked passed or waived by Phase 2's tests.

#### Findings 2/3 Probe (2026-11-30)

Read-only probe (local, demo T212 key, live Yahoo/ECB, temporary DB; script outside the repo)
using the current `resolve_home` and `screen_history` on random samples:

- **Finding 3 (UK `invalid_ohlc`) — resolved by existing code.** 79 GB ISINs reached screening:
  0 `invalid_ohlc` (`screen_history` widens High/Low to cover Open/Close prints). Reasons:
  eligible 20, illiquid 25, zero-return days 22, price too low 5, zero-volume days 4, split-like
  jump 3.
- **Finding 2 (home listings) — not a search gap; the rule excludes them.** 120 sampled
  IL/SG/IE/NL ISINs: 31 resolved, 2 unverified, 77 `no_home_listing`. Of the 77, **74 had only
  foreign listings** in both the ISIN and the name search (the name fallback already runs), 3 had
  no results. Examples: CRH, Allegion (NYSE), DCC, Aminex (LSE), Flex, Karooooo, Primech
  (Nasdaq), XP Power (LSE), Lifeward, PRF (Nasdaq), AerCap (NYSE), InflaRx (Nasdaq),
  STMicroelectronics (Paris). Supply: IL 87, SG 17, IE 61, NL 125 ISINs.
- **Owner decision needed:** these issuers' primary listing is outside the ISIN country, so the
  "home listing = ISIN-country exchange" rule leaves IL/SG/IE/NL structurally short.

### Phase 3a: Quick placeholder universe and first release

**Status:** Done — Passed Review
**Depends on:** Phase 2, Phase 4b

#### Owner Decision (2026-11-27) — supersedes earlier ordering for the first run

The owner wants the pipeline functional as soon as possible: "just select 1000 top
candidates ... keep everything in the db null at first". Decisions:
- **Selection:** quota fill from one Trading 212 instrument call only (no Yahoo, no price
  history, minutes not hours). Same country quotas and stock-only/priceable-line rules as
  `candidate_groups`; stable order (ISIN) within each country; `volatility` 0, `rank` 1..N.
  It is **not** ranked by volatility. Phase 3's real selection replaces it later through the
  same `approve` path.
- **Deploy now:** release with blank stock prices until a sync. This **supersedes** Phase 4b's
  "tooling only" decision and Phase 5's approval-before-release **for this first release
  only**; Phase 5's report/approval still governs replacing the placeholder list and deleting rows.
- **Existing rows:** keep all ~9,695 rows; no deletion and no row-count migration.
  *Superseded 2026-11-30 by the owner decision in Phase 3b: delete every non-member stock row.*
- Not authorized: automatic stock sync, unreviewed migrations, weakening the data check.

#### Scope

A `quick` subcommand in `universe_select.py` that writes the same private review CSV format,
its tests, approving that CSV on production with the existing `approve` command, and the
deployment of the current code.

#### Do Not Change

`approve` validation, `sync` mapping, the deploy data check, automatic-sync status, crypto.

#### Reuse First

`candidate_groups`, `COUNTRY_QUOTAS`, `write_review`, `read_selected`/`run_approve`.

#### Steps

1. Add `quick` (writes review CSV; never changes membership) and tests.
2. Run the local suites. Owner pushes/merges to `main`; CI deploys (auto-deploy on).
3. On the server, run `quick` then `approve` inside the app container; verify member count.

#### Acceptance Criteria

- `quick` output passes `read_selected` (quotas, ISIN/country, no duplicates, no ETFs) and has
  at most 1,000 rows; unfilled quotas are reported, not padded.
- Production runs the new release, is healthy, and `universe_members` holds the approved rows.
- Stock prices may be blank; no automatic stock sync runs; no stock rows deleted (by Phase 3a;
  deletion is Phase 3b).

#### Verification

`tests/check_deploy.py`, app unit tests, the hosted CI run, read-only SQLite counts after approve.

#### Security Check

Review CSV private (0600/0700); T212 key stays in the server environment; no new web route.

#### Execution Evidence (2026-11-27)

- `universe_select.py`: `run_quick(out_dir, instruments=None)` and the `quick` subcommand reuse
  `candidate_groups` (stocks only, priceable line, ISIN in a quota country, one row per ISIN),
  fill each `COUNTRY_QUOTAS` entry in ISIN order with the alphabetically first line, and write
  the existing private review files via `write_review` (`reason` `quick_placeholder`,
  `volatility` 0). Unfilled quotas are reported, never padded. No Yahoo or ECB call.
- Tests (`tests/test_universe_select.py`): no Yahoo/ECB used, membership unchanged until
  approve, file 0600, ETF/warrant/Cayman/duplicate excluded, approve loads it, quota capping.
- `bash tests/check_ci.sh` exit 0: app suite **267 OK**, deploy suite **37 OK**, Docker deploy
  and production checks, dry run. `git diff --check` clean.
- Nothing pushed, deployed or approved yet.

#### Release and Approve Attempt (2026-11-27)

- Owner merged PR #7; `main` run [46003591075](https://github.com/Afanyi/HighLowDb/actions/runs/46003591075)
  for `3e013e5` passed verification and deployed release `b077e98f1619bc13` (backup
  `20261127T130530-f9d2b2dc`). Container healthy; `stocks` 9,695 rows, 0 priced, 0 members.
- `universe_select.py quick` in the production container failed: Trading 212 demo
  `/equity/metadata/instruments` returned **401 Unauthorized**. No review file was written and
  no membership changed. `T212_ENVIRONMENT=demo`; key and secret are set, but their SHA-256
  prefixes differ from the working local pair (values not printed): the server still holds the
  old credentials, not the 2026-11-25 replacement demo key. Server IP `92.5.106.5` must also
  be allowed on that key.
- **Blocked — server Trading 212 credentials outdated.** Owner must put the replacement demo
  key/secret into the server environment (e.g. `deploy/update.sh --env <private file>`), then
  rerun `quick` + `approve`.

#### Credentials Update and Quick Run (2026-11-30)

- The owner told the agent to update the server credentials directly, without CI/CD. A private
  0600 env file (server values, with only `T212_API_KEY`/`T212_API_SECRET` replaced by the
  working local pair) was applied via `deploy/update.sh --env`.
- First attempts stopped before cutover (`docker` exit 125): `current.json` named image
  `sha256:1fbb6ede…`, which Docker no longer had after rebuilds of the same release tag. With
  owner approval: backed up `current.json` (`current.json.bak-20261130`), pointed it at the rebuilt
  image of the same release `350e230d84ec1a95`, tagged that image `350e230d84ec1a95-prev`, and
  recreated the app on it with the release's own `compose`/`healthy` under the refresh gate.
  Then `update.sh --env` completed normally (backup, check, rollback-image check, health).
- `universe_select.py quick` in production: 1,000 selected, no unfilled quotas; review
  `/data/universe/universe_review_20261130T192619Z.csv` (0600, dir 0700); `read_selected`
  accepts 1,000 rows. Read-only counts: `stocks` 9,695, priced 0, `universe_members` 0.
- The agent's first `approve` attempt was blocked by its permission check. An owner-reported
  approval left `universe_members` at 0. With explicit owner permission, the agent then ran
  `approve` in the production container: `Approved 1000 members`. Read-only counts afterwards:
  `universe_members` 1,000, `stocks` 9,695 (none deleted), priced 0. No automatic stock sync.
- Owner-requested manual stock sync started 2026-11-30 19:57:38 UTC through the app's own
  `POST /sync` (CSRF flow, inside the container); `refresh.py status`: `running`, source
  `manual`. The app starts only the crypto scheduler; the stock schedule shown in status is
  display only. Result pending.

#### Review Result (2026-11-30)

- **Done — Passed Review.** Code diff (commit `e789e48`): `run_quick` + `quick` subcommand in
  `universe_select.py` and tests only; reuses `candidate_groups`, `COUNTRY_QUOTAS`,
  `write_review`; no Yahoo/ECB, no membership change, no new route. Re-ran
  `tests.test_universe_select`: **44 OK**.
- Criteria, verified on production read-only: review CSV passes `read_selected` (1,000 rows,
  no unfilled quotas); `universe_members` = 1,000 and equals the review's tickers; release
  `350e230d84ec1a95` running and healthy, `current.json` matches the running image; prices
  blank until sync; only crypto is scheduled (stock sync running, source `manual`); no stock
  rows deleted (`stocks` grew to 9,708 as the sync added members).
- Security: CSV 0600 / dir 0700; T212 key only in the root server `.env`; the temporary
  private env file was deleted; no secrets printed (hash prefixes only). No credible issue.
- Optional, non-blocking: leftover server artifacts `current.json.bak-20261130` and image tag
  `allstocks-database:350e230d84ec1a95-prev` can be removed later; the deploy tool lost a
  previous image when the same release tag was rebuilt; consider tagging by image ID in a
  future deploy-tooling change.

### Phase 3b: Delete stock rows outside the approved universe

**Status:** Done — Passed Review
**Depends on:** Phase 3a

#### Owner Decision (2026-11-30) — supersedes "keep all rows" (Phase 3a) and Phase 5's report-before-deletion for this deletion

The owner saw 9,695 rows live and said: "change plan delete all old existing stocks". Every
`stocks` row whose `ticker` is not in `universe_members`, and its `yahoo_symbols` cache row, is
deleted from production now, without waiting for Phase 5's rebuild report. Phase 5 still governs
replacing the placeholder list with the real selection.

#### Goal

Production `stocks` holds only the approved members, so the dashboard shows at most 1,000 rows.

#### Scope

One manual, owner-authorized data operation on the production stock database: private backup,
delete under the refresh gate, read-only verification. No code, schema or deploy change.

#### Do Not Change

`universe_members`, schema, crypto and refresh databases, app code, deploy checks,
automatic-sync status.

#### Reuse First

`refresh.py hold` (deployment gate, waits for a running sync), SQLite's backup API inside the
app container, existing read-only count checks.

#### Steps

1. Wait until the running manual sync is not `running` (`refresh.py status`).
2. Hold the gate (`refresh.py hold`), so no sync starts during the change.
3. Write a private (0600, dir 0700) consistent SQLite backup of the stock database under `/data`.
4. In one transaction: delete `yahoo_symbols` and `stocks` rows whose ticker is not in
   `universe_members`; refuse and roll back if `universe_members` is empty or the remaining
   `stocks` count exceeds the member count.
5. Release the gate; verify counts read-only and that the app is healthy.

#### Acceptance Criteria

- Every remaining `stocks` and `yahoo_symbols` ticker is in `universe_members`; `stocks` ≤ 1,000.
- `universe_members` is still 1,000; crypto database unchanged.
- A private backup taken immediately before the delete can restore the previous rows.
- The app stays healthy; no automatic stock sync starts.
- The dashboard "Shown" count is at most 1,000 (owner check after login).

#### Verification

Read-only SQLite counts before and after, backup integrity check (`PRAGMA integrity_check` and
row count on the backup), `refresh.py status`, container health.

#### Security Check

Backup stays private inside the data volume; no secrets printed; no new route or port.
Note: the next `deploy/update.sh` compares a fresh backup with its own copy, so pre-deleted rows
are not a row-count change for its check.

#### Execution Evidence (2026-11-30)

- Waited for the manual sync: finished 20:31:19 UTC, state `partial`, summary `ok` 962,
  `no_data` 36, `invalid` 1, `failed` 1, `resolved_by_isin` 20, no error.
- One process in the app container (script piped via stdin, not stored in the image) held
  `refresh.deployment_guard`, wrote `/data/backups/stocks_before_phase3b_20261130T203210Z.db`
  (0600, dir 0700) via SQLite's backup API (`integrity_check` ok, 9,749 stock rows), then in one
  transaction deleted **8,785** `stocks` and **192** `yahoo_symbols` rows not in
  `universe_members` (guards: members non-empty, remaining ≤ members).
- Read-only after: `stocks` 964, `universe_members` 1,000, non-member `stocks`/`yahoo_symbols`
  0, `yahoo_symbols` 26, priced 962, price ≤ 0: 0. 36 members have no `stocks` row (the sync's
  `no_data` tickers). App healthy; stock state `partial`, crypto `completed`; no new sync started.
- Remaining criterion: the owner confirms the dashboard "Shown" count (expected 964) after login.

#### Review Result (2026-11-30)

- **Done — Passed Review.** No repository code changed; the operation was the documented
  one-off script under `refresh.deployment_guard`, with backup, `integrity_check` and
  transaction guards (empty members / remaining > members roll back).
- Criteria re-verified read-only: every `stocks`/`yahoo_symbols` ticker is a member, `stocks`
  ≤ 1,000 (964 then; 999 after Phase 3c). `universe_members` was 1,000 right after the delete
  (Phase 3c later changed it to 999). Backup `stocks_before_phase3b_20261130T203210Z.db`:
  integrity ok, 9,749 stocks, 218 `yahoo_symbols` (= 26 kept + 192 deleted), so it can restore
  the previous rows. Crypto DB mtime 02:11:29 UTC, before the delete (unchanged). App healthy;
  no automatic stock sync.
- Dashboard: the app's own page (fetched inside the container, behind Caddy's login) shows
  **Shown 999** now (964 at the time of 3b). Owner confirmation after login is still welcome but
  the count is verified.
- Security: backups 0600 in a 0700 dir inside the data volume; no secrets printed; no new
  route or port. No credible issue.
- Optional, non-blocking: the backups live on the same volume as the data; copy them off-host
  if long-term retention matters. The 3c cleanup reused the `stocks_before_phase3b_` name.

### Phase 3c: Refill the placeholder universe to 1,000 priced stocks

**Status:** Done — Passed Review
**Depends on:** Phase 3a

#### Owner Decision (2026-11-30)

After Phase 3b, 964 rows remained (36 members had no Yahoo data; 2 more stayed unpriced). The
owner asked: "do the quick fix, fill to 1000". The placeholder stays ISIN-ordered and
unranked; Phase 3/5 still replace it.

#### Scope

`quick --refill` in `universe_select.py` and its tests; then on production: `quick --refill`,
`approve`, manual sync, delete non-member rows (Phase 3b procedure); repeat while gaps remain
and candidates exist.

#### Do Not Change

`approve` validation, `sync` mapping, quotas, deploy checks, automatic-sync status, crypto.

#### Reuse First

`run_quick`, `candidate_groups`, `write_review`, `approve`, `POST /sync`, the Phase 3b script.

#### Steps

1. `--refill`: members without a stored `current_price` are added to a private
   `quick_excluded.txt` (0600) in the output directory; ISINs whose chosen ticker is excluded are
   skipped; each quota is filled in ISIN order as before.
2. Tests: excluded tickers skipped and remembered, priced members kept, file private.
3. Local suites; deploy via `deploy/update.sh`; run the production loop.

#### Acceptance Criteria

- Unit tests prove excluded tickers are never re-picked and priced members keep their place.
- After the last round, every `stocks` row is a member and priced rows are as close to 1,000
  as candidates allow; any remaining gap is reported per country, not padded.
- No automatic stock sync; private files 0600/0700; backup before each deletion.

#### Verification

`tests.test_universe_select`, full app suite, `tests/check_deploy.py`, read-only production counts.

#### Security Check

No new route; exclusion file private and contains tickers only; T212 key stays server-side.

#### Execution Evidence (2026-11-30)

- `universe_select.py`: `_quick_exclusions` + `run_quick(..., refill_db=)` + `quick --refill`.
  New test `test_quick_refill_skips_unpriced_members_for_good`; mutation (ignore exclusions)
  fails it. Local: `tests.test_universe_select` **45 OK**, app suite OK, `tests.check_deploy`
  OK, `git diff --check` clean. Deployed release `d812823415ae847a` via `deploy/update.sh`
  (server `.env` preserved); healthy.
- Round 1: `quick --refill` excluded 38 unpriced tickers, selected 1,000 (no unfilled);
  `approve` and the first sync attempt hit Trading 212 **429** right after `quick` and were
  retried ~70 s later (no change on failure). Approved 1,000; manual sync 20:41–20:57 UTC
  `completed`: `ok` 999, `no_data` 1. Backup `stocks_before_phase3b_20261130T205758Z.db`, then
  deleted 2 non-member rows: `stocks` 999, all priced, price ≤ 0: 0.
- Round 2: excluded `ALTTUp_EQ` (IT, no data); Italy has no further candidate, so 999 selected
  (`unfilled` IT 1, reported, not padded). Approved 999; sync started 21:00:33 UTC.
- **999 is the maximum for the placeholder** with current Trading 212 supply and exclusions.
- Round 2 sync finished 21:16:55 UTC `completed`: `ok` 999, no `no_data`/`invalid`/`failed`.
  Read-only: `stocks` 999, priced 999, price ≤ 0: 0, `universe_members` 999, non-member
  `stocks`/`yahoo_symbols` 0 (no deletion needed). App healthy. Reaching 1,000 needs a quota
  change (Italy exhausted), which this phase does not make.

#### Review Result (2026-11-30)

- **Done — Passed Review.** Code committed by the owner in `ae7f540` (`universe_select.py`:
  `_quick_exclusions`, `refill_db`, `--refill`; one new test). It reuses `run_quick`,
  `candidate_groups`, `write_review`; `approve`, sync mapping and quotas are unchanged. The
  deployed `/app/universe_select.py` hash equals `ae7f540`'s (`fbecf62cd479`).
  `tests.test_universe_select` re-run: **OK**.
- Criteria: the test proves excluded tickers are never re-picked (including after they stop
  being members) and priced members keep their places. Production: 999 stocks, all priced,
  all members, `unfilled` IT 1 reported, not padded; backup before the deletion round; no
  automatic stock sync; `quick_excluded.txt` 0600 with 39 tickers only.
- Security: read-only DB access via URI; private temp file + `os.replace` (O_EXCL/O_NOFOLLOW);
  no new route; no secrets printed. No credible issue.
- Optional, non-blocking: `with sqlite3.connect(...)` does not close the connection (short CLI
  run, harmless); a ticker excluded once stays excluded even if Yahoo gets data later
  (intended for the placeholder; Phase 3/5 replace it); the exclusion file is saved before the
  Trading 212 call, so a failed fetch still records the exclusions (harmless).

### Phase 4: Add independent validation

**Status:** Not Started
**Depends on:** Phase 3

#### Goal

Selected rows show whether an independent source is consistent with Yahoo.

#### Scope

Small Massive and Alpha Vantage clients using `SDB_MASSIVE_API_KEY` and `SDB_ALPHAVANTAGE_API_KEY`,
persisted daily call counts, a manual validation command, verification labels, and the matching
`.env.example` and `deploy/manage.py` allowed keys. Other `SDB_` variables are unused by this plan.

#### Do Not Change

Yahoo-derived values. A validator never overwrites a price.

#### Reuse First

`requests`, existing timeout/backoff patterns and `quality_flags`.

#### Steps

1. Reconfirm terms before coding each provider.
2. Compare same-date US prices through Massive.
3. Rotate non-US checks through Alpha Vantage within a 10% quota margin.
4. Treat currency, unit, date and split mismatches as disagreements.

#### Acceptance Criteria

- No client exceeds its configured limit, and a 401, 403 or 429 stops that provider for the run.
- A mismatch sets `DISAGREES` without changing stored prices.
- A missing validator leaves `SINGLE_SOURCE`.
- The UI never labels a row "verified" or "true".
- No validator data is stored beyond the comparison result allowed by its terms.

#### Verification

Run recorded-fixture tests with no live calls, then the full suite.

#### Security Check

Confirm fixed HTTPS hosts, encoded symbols and no key in logs, stored errors or fixtures.

### Phase 4b: Accept the reviewed additive stock schema in the deploy check

**Status:** Done — Passed Review
**Depends on:** Phase 2

#### Goal

The updater's compatibility check accepts exactly the reviewed additive stock schema change
from Phase 2 and still refuses every other schema or row-count change. This is deployment
tooling only; it does not release anything.

#### Owner Decision (2026-11-27)

Main run [45993051015](https://github.com/Afanyi/HighLowDb/actions/runs/45993051015) (release
`2638b1ea632b0956`) was refused by `deploy/data.py check`. A read-only diff on a disposable copy
of backup `20261127T114905-4317a0a6` showed the only differences: six nullable columns added
to `stocks` (`current_price`, `price_date`, `isin`, `country`, `verification`,
`quality_flags`) and a new empty `universe_members` table. Existing row counts were unchanged.
The owner chose to teach the check this reviewed migration rather than migrate by hand
(option 1), **tooling only**: no production deploy before Phase 5 approval, because the new app
shows stock `current_price`, which stays empty on live data until the approved release and sync.
This keeps Phase 5's approval order and the CI/CD plan's ban on unreviewed migrations.

#### Scope

`deploy/data.py` (`check`) and deployment regression tests (`tests/check_deploy.py`,
`tests/check_deploy_docker.py` as applicable).

#### Do Not Change

`sync.init_db` schema, live data, `deploy/manage.py` cutover/rollback flow, the
`ENABLE_AUTO_DEPLOY` switch, crypto and refresh databases.

#### Reuse First

The existing `describe()` before/after comparison in `deploy/data.py` and existing deploy test
fixtures.

#### Steps

1. Inspect `deploy/data.py`, the deploy tests and `sync.init_db` migrations.
2. Add one explicit reviewed list in `deploy/data.py`: per database and table, the exact
   expected `CREATE` SQL after migration and the allowed new tables. Keep it data, not logic.
3. In `check`, still fail unless every before/after difference matches that list exactly:
   existing tables keep identical row counts, allowed new tables are empty, other databases
   are unchanged, and an already migrated database (no difference) still passes.
4. Add regression tests: old schema → migrates and passes; migrated → passes; any other
   column/table/SQL change, a row-count change or a non-empty new table → refused.
5. Prove rollback safety: `restore()` reruns the previous image on the migrated live volume,
   so the previous release (`c9bad96e9fd67e20`) must start and pass its `check` and health
   on a migrated copy. Rehearse in an isolated, network-disabled container on a disposable copy.

#### Acceptance Criteria

- `deploy/data.py check` with the candidate image passes on a copy of backup
  `20261127T114905-4317a0a6` and still raises
  `Database schema/count change requires a reviewed migration` for any unlisted change.
- New regression tests cover each allowed and refused case and pass with the existing
  deployment suites.
- The previous release image runs its `check` successfully on a migrated copy (rollback safety).
- No live database, deployment, workflow run or `ENABLE_AUTO_DEPLOY` change occurs; CI/CD
  Phase 3 stays blocked until Phase 5 approval.

#### Verification

Run the deployment suites (`tests/check_deploy.py`, `tests/check_deploy_docker.py`), the
offline application tests and `git diff --check`. Do the server rehearsal read-only, with
backup mounts read-only and no network.

#### Security Check

Confirm the check cannot be widened by input (the allowlist is code-reviewed constants only),
no secrets or environment files are read by the check, and backups stay private and read-only.

#### Execution Evidence (2026-11-27)

- `deploy/data.py`: `check` now calls `reviewed(before, after)` only when snapshots differ. It
  accepts exactly: `stocks` DDL equal to the old DDL with `STOCK_COLUMNS` appended before the
  closing parenthesis (or unchanged), plus a new `universe_members` whose whitespace-normalized
  DDL equals `UNIVERSE_MEMBERS` and has 0 rows. Every other table, index, row count and the
  crypto/refresh databases must be identical. Constants only; no input can widen it.
- `tests/check_deploy.py`: new `test_only_the_reviewed_stock_migration_passes_the_data_check`
  uses the exact installed-release DDL: legacy passes, already-migrated passes, backup stays
  untouched; refused: unreviewed column, stock row added, non-empty new table, unlisted table,
  new index, changed other database, different `universe_members` DDL. Mutation check: forcing
  `reviewed` to `True` fails 6 subcases, forcing `False` fails the legacy case.
- Local: `python3 -m unittest tests.check_deploy -q` **37 OK**; `python3 tests/check_deploy_docker.py`
  OK (including the isolated failed-cutover rollback drill); app image `-m unittest` **265 OK**;
  `git diff --check` clean. The full hosted `tests/check_ci.sh` was not run.
- Server rehearsal (read-only backup mounts, `--network none`, private root temp dir, removed
  afterwards; live volume not mounted): new check with candidate image `2638b1ea632b0956` on
  backup `20261127T114905-4317a0a6` **passes**; candidate `init_db` on a disposable copy gives
  counts `stocks 9695, yahoo_symbols 198, universe_members 0`; previous release
  `c9bad96e9fd67e20` `check` on that migrated copy **passes** and its `app._query_rows("stocks")`
  returns **9695** rows (rollback safety); an injected unreviewed column is **refused** with the
  original error. Limit: the old app's HTTP health endpoint was not started on the copy; the
  existing updater `healthy()` gate still guards real rollbacks.
- No live data, deployment, workflow run, `ENABLE_AUTO_DEPLOY`, commit or push. CI/CD Phase 3
  stays blocked until Phase 5 approval.

#### Review Result (2026-11-27)

- **Done — Passed Review.** Diff limited to `deploy/data.py` (`STOCK_COLUMNS`,
  `UNIVERSE_MEMBERS`, `reviewed()`, one-line `check` change) and one new test in
  `tests/check_deploy.py`; plan edits are evidence only. No `manage.py`, `sync.init_db`,
  workflow, live data or deployment-switch change.
- Security: the allowance is code constants only; the check still runs on disposable copies;
  crypto/refresh databases must be identical; `reviewed()` does not mutate the returned report.
  Rollback/recovery use each release's own `data.py`, and the rehearsal showed the previous
  release passes its check on migrated data. No credible issue found.
- Re-verified independently: `tests.check_deploy` **37 OK**, `git diff --check` clean. Extra
  probes: a partial migration (only some columns) and new columns without `universe_members`
  are refused; the full reviewed migration is accepted; the report's counts stay intact.
- Every acceptance criterion has recorded evidence. Known limit (accepted): the old app's
  HTTP health was not started on a migrated copy; the updater's `healthy()` gate covers it.
- Optional, non-blocking: in the new test, `wrong_table` is a lambda assignment and the nested
  `other_database` lacks a preceding blank line.

### Phase 5: Review, replace and release

**Status:** Not Started
**Depends on:** Phase 4, Phase 4b

#### Goal

After owner approval, the live dashboard shows the corrected list of up to 1,000 stocks.

#### Scope

A rebuild on a database copy, `docs/REBUILD_REPORT.md`, a reviewed schema/data migration, owner
review, manual release, first sync, and updates to README, `.env.example`, `deploy/ROLLOUT.md` and
`docs/deployment.md`.

Phase 7 brings README up to date ahead of this release; this phase must update it again to match
the approved replacement selection. The placeholder release, manual syncs and cleanup in
Phases 3a–3c are already owner-approved exceptions to this phase's original ordering.

#### Do Not Change

TradingSupport, crypto data or automatic-sync status.

#### Reuse First

`deploy/data.py` snapshots, `deploy/update.sh` and existing rollback.

#### Steps

1. Build the list and values on a private database copy.
2. Report old vs new values, change reasons, exclusions, unfilled quotas, removed rows and flags.
3. Stop for explicit owner approval.
4. Rehearse the migration and rollback on a copy (the update tool accepts only the Phase 4b
   reviewed schema; it stops on any other schema or
   row-count changes.
5. Back up, release, apply the approved migration and activate membership.
6. Run one manual sync, verify the dashboard and update the listed docs.

#### Acceptance Criteria

- **The owner approves the report before this phase changes live data.** The earlier blanket
  prerequisite is superseded only for the placeholder operations in Phases 3a–3c.
- The live list matches the approved list, has at most 1,000 stocks and has no stored price at or
  below 0.
- Every row passes the ordering rule or is flagged and reported.
- A backup can restore the previous stock data.
- A second manual sync with unchanged provider data changes no stored market values.
- No automatic stock run occurs.
- A selected stock whose mapped symbol has no data can recover through a valid ISIN match.
- A saved ISIN match compatible with current US `shortName` metadata and the expected exchange
  is reused on the next manual sync without a new ISIN lookup. A conflicting cache is invalid
  under the Phase 2 owner decision and must be discarded.
- No selected row contains data from a market that conflicts with its Trading 212 listing.
- ETFs and warrants are not in the selected list.
- The updated docs describe manual stock sync and the selected universe.

#### Verification

Run all suites, deployment checks and production checks. Use read-only SQLite checks and app-scoped
Docker inspection after release.

#### Security Check

Confirm login/CSRF coverage, private backups and exports, no published port and clean logs.

### Phase 6: Finish the migrated TradingSupport deployment verification

**Status:** Partial — deployed; Remaining: owner confirmation that the Crypto view loads after login
**Depends on:** Deployment Phases 1–3 in `docs/done/PLAN_deployment.md` (`Done — Passed Review`)

Migrated from Deployment Phase 4 on 2026-11-22. **Owner decision:** automatic stock refresh is
removed, so the scheduled-stock-run step and criterion below are superseded. Crypto's automatic-run
evidence and all other criteria still apply. Historical evidence is preserved unchanged.

#### Goal

Keep the protected dashboard live on TradingSupport with manual stock sync and automatic crypto.

#### Scope

Close the remaining live checks and evidence for the existing deployment.

#### Do Not Change

TradingSupport's other services, data or credentials, global Docker/SSH settings, provider quotas
or stock data. Do not reboot the shared server just to test this app.

#### Reuse First

Existing release, proxy route, persistent volume, crypto scheduler and refresh-status records.

#### Steps

1. Owner confirms that the Crypto view loads after login.
2. Record the result and compare it with the existing evidence.

#### Acceptance Criteria

- The HTTPS hostname serves Stocks and Crypto with valid credentials. Missing or wrong credentials
  fail, and port 8000 is not publicly reachable.
- Container and database health are verified, data survives an app-only restart, and Docker restarts
  the app and crypto scheduler after boot.
- Automatic crypto is preserved and a real scheduled completion is recorded.
- No automatic stock sync is active. Automatic code deployment is permitted only through
  the owner-approved GitHub Actions CI/CD plan; the older blanket prohibition is superseded.
- Existing TradingSupport services stay healthy, with no recreation or restart caused by this app's
  work. The app stays within measured host capacity.

Superseded: the scheduled weekday stock run requirement. The original text is in
`docs/done/PLAN_deployment.md`.

#### Verification

Use the recorded live evidence plus the owner's browser confirmation. Do not put credentials in
URLs or evidence.

#### Security Check

Verify public authentication/CSRF coverage, no upstream bypass, private credential
and backup permissions, clean secret-free release/log evidence, scoped proxy
changes and no new exposure of TradingSupport databases or Docker control sockets.

#### Historical Evidence

The records below keep their original wording and old phase numbers. Where they mention scheduled stock
runs or pending stock evidence, the current criteria above win.

#### Validation Readiness Review (2026-11-21)

- Phase 4 remains `Not Started`; it cannot be marked `Done — Passed Review`.
  Phases 1–3 have passed review, but this plan contains no Phase 4 execution
  evidence. The working tree was clean when this validation was requested.
- Missing evidence: actual TradingSupport installation and release identity,
  protected public HTTPS access and private upstream, database integrity and
  restart persistence, server restart/scheduler configuration, completed automatic
  weekday stock and daily crypto runs, and comparison of other service health
  and host resources against the deployment baseline.
- Phase 3's isolated tests do not establish these live acceptance criteria.
  No live checks or deployment commands were run during this readiness review;
  actual server deployment/access/refresh state remains unverified. Only this
  review record was added. Execute Phase 4 and collect its specified evidence
  before requesting completion review; this validation request did not start
  the rollout or change its status.

#### Execution Evidence (started 2026-11-22 Europe/Berlin)

- Dependencies verified: Phases 1–3 are `Done — Passed Review`. Started Phase 4
  with read-only inventory over strict, noninteractive SSH. Confirmed target
  `live` is `tradingsupport-vnic` (ARM64), Docker 29.1.3, Compose 2.40.3, Docker
  enabled at boot. Inventory timestamp: `2026-11-21T23:15:06Z`.
- Baseline: 1,236,224 KiB available RAM, 1,927,212 KiB free swap and
  35,689,971,712 bytes free disk. All five TradingSupport services were running;
  PostgreSQL was healthy. Container identities/start times recorded below for
  later comparison. No app installation, app container or target app volume was
  present. No port 8000 listener was present.

  | Existing service | Container ID prefix | Started at (UTC) |
  | --- | --- | --- |
  | web | `b34c473f2cc6` | `2026-10-30T10:28:17Z` |
  | engine | `9bf46ff28827` | `2026-11-21T10:38:44Z` |
  | api | `0dc773a2a874` | `2026-10-30T10:28:17Z` |
  | caddy | `d595921cae4f` | `2026-10-29T21:45:26Z` |
  | postgres | `c461f1835dde` | `2026-10-29T20:14:44Z` |

- Verified `trading-assistant_default` remains a non-internal bridge containing
  Caddy, web and engine. Caddy still binds the expected read-only Caddyfile, and
  both existing login settings are populated; no login values were printed.
  Authoritative local and live Caddyfiles match SHA-256
  `8bfcd84e1c7d2609b23c5d6967ee8b0b57ae0a9e6f269385846c25580fbd21fe`.
  Prepared the original and combined app route privately under
  `/tmp/allstocks-phase4-proxy-eb1xbe4n`; neither proxy source nor live proxy was
  changed. TradingSupport updates ship committed files and refuse a dirty source
  tree; the eventual source edit must be included in the operator's deployed code.
- DNS checks from outside the sandbox resolved both `stocks.skyboyz1.duckdns.org`
  and `skyboyz1.duckdns.org` to `92.5.106.5`. Verified HTTPS on the existing host
  returned 401 without credentials. The proposed stocks HTTPS endpoint did not
  establish a verified connection; its app route/certificate have not been enabled.
- Checked the existing local data volume read-only: stocks **9,695** rows,
  crypto **18,230** rows, both SQLite integrity checks `ok`. Latest row timestamps
  were respectively `2026-11-15 09:48:45` and `2026-11-15 02:03:17`. No data was
  copied, initialized or refreshed. Import/bootstrap remains pending installation.
- Created ignored private `deploy/server.env` (0600) with the reviewed existing
  SSH alias/key path. Reran `bash deploy/update.sh --dry-run`: packaged offline
  application tests passed; release `67d598327c896059`, private artifact
  `/tmp/allstocks-release-4jjpr_lh/review`. No server candidate was staged or built.
- Required credential check found no CoinGecko key in this app's environment.
  At the owner's request, checked the ctrade alert bot locally: no CoinGecko
  setting or integration was found, and no source credential was copied. The
  owner then requested a placeholder: appended empty `COINGECKO_API_KEY=` to this
  app's private `.env`, preserving its other values and mode 0600.
- **Blocker:** supply a real CoinGecko Demo API key in the private environment
  before resuming the reviewed setup, which requires both provider keys. An empty
  placeholder is not a valid deployment credential. No application installation,
  proxy modification, live data writes, manual provider run or scheduled refresh
  occurred. Automatic code deployment remains absent. Remaining Phase 4 work is
  installation, proxy integration, live security/persistence/resource checks and
  real scheduled weekday stock/daily crypto evidence after deployment.

#### Live State Verification (2026-11-22, 06:10–06:12 UTC)

- The CoinGecko blocker above is resolved: `.env` and `.env.production` (0600,
  Git-ignored) have the key set. Values were not printed.
- The server was already installed when this check began; the install and proxy
  activation were not recorded above and were not performed in this session.
  Release `79623e5c930fd942`, image `sha256:bc1f40bbbd5f...`, container
  `allstocks-database-app-1` started `2026-11-22T00:16:50Z`, healthy,
  `unless-stopped`, no published ports, 164.7 MiB of its 512 MiB limit.
- Data: stocks 9,695 rows, crypto 18,311 rows; all three SQLite files report
  integrity `ok`. Pre-import backups are in `bootstrap-backups/20261122T001633`.
- **Crypto automatic run evidenced:** scheduled start `02:00:00Z`, finish
  `02:11:28Z` on 2026-11-22; 17,373 coins, 200 backfilled, 16,778 backfill pending,
  0 failed, 271 calls. Next due `2026-11-23T02:00:00Z`.
- **Stock automatic run not yet evidenced:** state `never`; 2026-11-22 is a Sunday.
  First due `2026-11-23T14:45:00Z`.
- Active Caddy config routes `stocks.skyboyz1.duckdns.org` with authentication to
  `allstocks-database-app:8000`; the Let's Encrypt certificate verifies. Without
  credentials, `/`, `/crypto` and `/health` return 401. Port 8000 has no host
  listener and an external connection attempt did not connect.
- All five TradingSupport containers keep their baseline IDs and start times.
  Available RAM 1,105,708 KiB versus 1,236,224 KiB at baseline.
- **Open risk:** local and server Caddyfiles match (SHA-256 `af8f6e8e...`), but the
  local TradingSupport change is uncommitted. Its update workflow ships committed
  files and refuses a dirty tree, so the route must be committed by the owner.
- Open risk resolved: owner-requested TradingSupport commit `0d8b5de` on local
  `dev` contains only the route. Its Caddyfile hash matches the server (`af8f6e8e...`).
  It was not pushed, and no TradingSupport update was run.
- Owner reported on 2026-11-22 that login works on the live host, and supplied a
  Stocks view screenshot showing the expected pre-first-run status: next run
  `2026-11-23T14:45:00+00:00`, last attempt never, stale-data warning. Not separately
  confirmed: that the Crypto view loads, and live sync-form submission
  (deliberately not exercised before the first scheduled stock run).
  Gunicorn logs a nonfatal control-server error at each startup
  (`Permission denied: '/home/app'`); the app stayed healthy.
- Final comparison (2026-11-22T14:43Z, release `c9bad96e9fd67e20`): 1,134,356 KiB available RAM
  (baseline 1,236,224), 1,893,072 KiB free swap, 34,926,284,800 bytes free disk, app 127.1 MiB
  of 512 MiB. All five TradingSupport services are running with their baseline container IDs.
  No automatic code-deployment timer or cron entry exists for this app.
- **App-only restart passed (owner-approved, 2026-11-22T06:12Z).** No job was
  running. `docker restart` of `allstocks-database-app-1` returned to healthy on the
  same image, started `06:12:24Z`. Row counts, integrity, refresh status and next
  due times were identical before and after. Docker is enabled at boot and the
  restart policy is `unless-stopped`; the shared server was not rebooted. All five
  TradingSupport containers kept their IDs and start times. Port 8000 still has no
  host listener, and the public route still returns 401 without credentials.

### Phase 7: Refresh README for the current placeholder dashboard

**Status:** Done — Passed Review
**Depends on:** Phase 3c

#### Goal

README accurately explains the implemented dashboard, local startup and remaining selection work.

#### Scope

`README.md`, the owner-requested README-format rule in `AGENTS.md`, and this plan's
maintenance/evidence only. The latest follow-up applies the conventional open-source structure
to README, superseding the earlier instruction-only follow-up's narrower scope.

#### Do Not Change

Application code, credentials, data, schedules, deployment settings or other phases' status.

#### Reuse First

Current app/CLI/Compose/workflow definitions and the dated Phase 3a–3c release evidence.

#### Steps

1. Compare README with the whole active plan and current code/configuration.
2. Correct stock coverage, price semantics, manual refresh, demo setup and deployment status.
3. Explain local placeholder proposal/review/approval and distinguish it from pending real selection.
4. Check local links, shell examples, factual claims and the diff without starting services/jobs.
5. Apply the README-format rule: overview, features, prerequisites, installation, configuration,
   usage, testing and contributor/documentation links; omit licensing discussion and keep
   internal history in supporting docs.

#### Acceptance Criteria

- Stocks are described as approved STOCK members only, up to 1,000 across 23 country quotas;
  the placeholder is clearly unranked. The earlier requirement to repeat the dated 999-stock
  count in README is superseded by the open-source structure request; its evidence stays here.
- Manual stock sync, latest valid close/date, split-only extrema and seven-day staleness match code.
- Fresh local setup explicitly chooses demo and requires member approval before stock prices load.
- Crypto's daily schedule and configurable history backfill remain correctly documented;
  unfinished volatility selection/validation is clearly identified.
- CI/CD and manual deployment descriptions agree with the workflow and the active plan;
  older deployment-document schedule text is explicitly superseded.
- README local links resolve, shell examples parse and `git diff --check` passes.
- `AGENTS.md` requires a conventional open-source README structure, omits license discussion
  and preserves required security/provider-use disclosures.
- README follows that structure, with no license section/badges/discussion, internal phase
  narration or deployment-history timeline; required security/provider-use disclosures remain.

#### Verification

Read-only source comparison, local Markdown-link checks, `bash -n` on shell examples and
`git diff --check`. No provider requests, production checks or application imports are required.

#### Security Check

Confirm no secret values, weakened login/CSRF guidance or new public port instructions;
retain private data/provider-use guidance and flag the recorded Yahoo terms risk.

#### Execution Evidence (2026-12-09)

- Working tree was clean at start; changes are limited to README and this plan. Read the
  whole active plan, checked dependencies (Phase 3c passed review) and reconciled older
  blanket sync/deletion/report restrictions with the existing Phase 3a–3c owner exceptions.
  Phase 5 retains the reviewed volatility release and future documentation updates; its goal
  now says "up to 1,000", matching the plan's existing quota/empty-seat rules.
- README now describes approved STOCK members, the dated 999-stock ISIN-ordered placeholder,
  unfinished volatility selection/validation, latest close/date, split-only extrema, calendar
  year, manual refresh and seven-day staleness. Compared these claims with `sync.py`,
  `app.py`, `refresh.py`, `universe_select.py` and Phase 3c's production evidence.
- Local setup explicitly corrects `.env.example`'s old live default to demo, explains the
  empty-membership no-op and documents `quick`, review and `approve` before manual sync.
  Crypto defaults/backfill/database behavior match `crypto_sync.py`; CI/CD and manual
  deployment descriptions match `.github/workflows/ci-cd.yml` and the existing deploy tools.
- Read-only Python standard-library checks passed: all **6 local Markdown links**, including
  the deployment fragment, resolve; all **5 shell blocks** pass `bash -n`; AST/source checks
  confirm **23 quotas totaling 1,000**, member-only sync, crypto-only scheduler, CLI names
  and review filename. Two-file diff scope and `git diff --check` passed.
- Security review: no secret values added/read, no runtime/security settings changed; private
  files, localhost binding, proxy login, CSRF, stable secret and recorded Yahoo terms risk
  remain explicit. No credible security issue found in this documentation change.
- No app imports, provider requests, service startup, production access, deployment, commit
  or push. Runtime tests were not run because no executable code changed. Phase 7 is
  **Ready for Review**; unfinished phases retain their status and the plan remains active.

#### Owner-Requested Instruction Follow-up (2026-12-09)

- Added `AGENTS.md`'s README-format rule: conventional open-source sections for users and
  contributors, practical examples, internal history kept in supporting docs, and no license
  section, badges or discussion. Required security/provider-use disclosures remain in scope.
- Updated this phase's scope and criterion for the explicit follow-up. Reviewed for consistency
  with the existing plan; README and runtime files are unchanged by this follow-up.
- Inspected the two-file diff; `git diff --check` passed. No runtime tests needed for this
  instruction-only change. No security controls changed; phase remains **Ready for Review**.

#### README Structure Follow-up (2026-12-09)

- Applied the README-format rule to README itself: concise overview, features, prerequisites,
  installation, configuration table, usage, testing, deployment, security/provider use and
  contributing. Kept historical counts and phase-by-phase deployment evidence in this plan;
  removed license discussion while preserving the explicit Yahoo terms risk and access controls.
- Retained demo setup, private credentials/files, approval before stock prices load, placeholder
  limitations, manual stock refresh, crypto schedule, storage and reviewed production changes.
  Reused existing commands/configuration; no runtime behavior or dependency changed.
- Checks passed: **9 standard sections**, **7 local links/anchors**, **5 shell examples** via
  `bash -n`, **8 configuration keys** against `.env.example`, no licensing discussion or internal
  history in README, and `git diff --check`. Inspected the actual README diff. Existing
  `AGENTS.md` changes were preserved; this follow-up changed only README and this plan.
- No app imports, provider calls, services, production access, commit or push. Runtime tests
  were not run for this documentation-only restructuring. No security issue identified;
  phase is **Ready for Review**. Later project work remains outside this follow-up.

#### Review Result (2026-12-12) — Done — Passed Review

- Re-checked the committed README: 9 standard sections; all 7 local links/anchors resolve; all 5
  shell blocks pass `bash -n`; no license discussion; Yahoo terms risk and access controls kept.
- Claims match code/config: up to 1,000 approved stocks across 23 quotas, unranked `quick`
  placeholder, explicit `T212_ENVIRONMENT=demo`, approval before sync, manual stock sync,
  seven-day staleness and the CI/CD triggers in `.github/workflows/ci-cd.yml`.
- `AGENTS.md` README-format rule is present. No secrets or weakened security guidance.
  No blocking issues.

### Phase 8: Remove incomplete backups blocking deployment

**Status:** Done — Passed Review
**Depends on:** None

#### Goal

Reduce the active deployment backup count below ten while retaining every complete backup.

#### Scope

Delete only `20261130T191833-e71b1bd4`, `20261130T191929-f486d848` and
`20261130T192231-ca0b2dd6` under `/home/ubuntu/allstocksDatabase/backups`.
Read-only inspection found each contains only `environment` and `recovery.json`, with no DB.
The owner's follow-up also adds the durable-fix rule to `AGENTS.md` and records that this cleanup
does not prevent the backup-limit failure from recurring. It does not implement retention.

#### Do Not Change

Complete backups, releases/images, deployment code/gates, live data/configuration or services.
Do not rerun deployment as part of this cleanup.

#### Reuse First

The existing deployment lock and fixed backup directory; use exact names, no broad deletion.

#### Steps

1. Inventory backup contents and confirm app health without reading credential values.
2. Hold the existing deployment lock; revalidate host, paths, exact contents and retained sets.
3. Delete only the two metadata files and directory in each approved incomplete set.
4. Verify seven complete backups remain, current release/data paths are untouched and app healthy.
5. Add the owner-requested durable-fix rule and identify the remaining recurrence risk.

#### Acceptance Criteria

- The three named incomplete backups are absent; all seven complete backup sets remain unchanged.
- Active backup count is seven, below the updater's ten-backup limit.
- Current release stays `d812823415ae847a` and the app stays healthy; no deployment or live-data write.
- No credential values are printed and no symlink or unexpected backup contents are deleted.
- `AGENTS.md` requires addressing recurring causes and clearly labeling temporary workarounds;
  this cleanup is explicitly documented as temporary recovery, not a retention-policy fix.

#### Verification

Under the deployment lock compare retained file identities, sizes and timestamps before/after;
check count, exact remaining names, release record and Docker health. `git diff --check`.

#### Security Check

Strict SSH trust; known server only; refuse unsafe paths, unexpected files or changed state;
retain complete snapshots/private permissions; no credential contents in output.

#### Execution Evidence (2026-12-09)

- Read-only inventory confirmed ten sets, including the three named failed-attempt sets with
  only `environment`/`recovery.json`; seven sets contain all three databases and recovery data.
  Explained that local Git does not preserve database/private-configuration snapshots.
- Owner-authorized cleanup ran over strict SSH on the verified host under the existing exclusive
  deployment lock. Revalidated exact paths, ownership/private modes, regular files, link counts,
  expected recovery metadata and app health before deleting only the three incomplete sets.
- Result: **7 complete backups remain**, below the ten-set gate. All 42 retained files have
  identical inode, size, modification timestamp and mode before/after. Current release record
  is byte-identical (`d812823415ae847a`); the app remains healthy. No live data, configuration,
  releases/images, retention settings or service state changed; no deployment was triggered.
- No credential values printed; no security issue identified. `git diff --check` passed.
  Phase is **Ready for Review**; retrying the production deployment is separate work.

#### Durable-Fix Instruction Follow-up (2026-12-09)

- Added `AGENTS.md`'s durable-fix rule: diagnose recurrence under normal future use, address
  causes, preserve safeguards, and explicitly label temporary recovery with a permanent follow-up.
- The three-set deletion leaves seven backups; further deployments can reach ten again.
  Clearing the count did not fix retention. Permanent follow-up, **not implemented**: define
  and implement bounded automatic app-backup retention under the deployment lock (now planned
  in Phases 9–10), preserving
  required complete/recovery snapshots and handling incomplete failed-attempt sets. Verify
  repeated deployments beyond the retention threshold plus failure/recovery cases.
- This follow-up changed instructions/plan only, preserving earlier cleanup evidence and
  all other phases' status. Inspected the instruction diff; `git diff --check` passed.
  No runtime tests, server operations or security-control changes; phase is **Ready for Review**.

#### Review Result (2026-12-12) — Done — Passed Review

- Reviewed from the recorded execution evidence; production was not accessed again for this
  review. Evidence covers every criterion: only the three named incomplete sets deleted under
  the deployment lock with strict SSH, seven complete sets with 42 unchanged file identities,
  release `d812823415ae847a` byte-identical, app healthy, no credentials printed.
- The durable-fix rule is present in the working-tree `AGENTS.md`, and the cleanup is labeled as
  temporary. The permanent fix is Phase 9 (passed review); Phase 10 must still release it.
  No blocking issues.

### Phase 9: Implement automatic backup retention for local and CI deployment

**Status:** Done — Passed Review
**Depends on:** None

#### Goal

The shared updater automatically keeps five complete backups plus protected recovery material,
so repeated local or GitHub Actions deployments do not exhaust a folder-count limit.

#### Scope

`deploy/manage.py`, retention-only clarification in `deploy/ROLLOUT.md`, and the existing host
and Docker deployment tests. Reuse `deploy/data.py` snapshot validation without changing its
migration allowance. Change that helper only if necessary to expose the existing read-only
validation; record the reason. Keep all logic in existing modules. Verify the current release
allowlist already ships changed runtime helpers; do not expand it without an actual new need.

This phase is implementation and isolated verification only. It does not depend on Phase 8's
one-time deletion: the first new updater must handle an installation already at or above ten.

#### Do Not Change

Application behavior/data/schema, schedules, provider access, live credentials, proxy, other services,
GitHub workflow eligibility, `ENABLE_AUTO_DEPLOY`, SSH trust, deployment/refresh locks or the
reviewed migration allowance. No image/release/staging cleanup, new cron/service, public route,
retention CLI/environment option, production access, commit, push or live deployment.

#### Reuse First

`locked`, `write_private`, `record_at`, `inspect_app`, `data_operation`, `healthy`, `restore`,
`recover`, `release.private_file`, and the three database names/validation in `deploy/data.py`.
Extend existing `tests/check_deploy.py` fixtures and `tests/check_deploy_docker.py` drill instead
of creating another runner. Local `deploy/update.sh` and `deploy/ci.py` already share `apply()`.

#### Steps

1. Recheck the whole plan and actual updater/recovery flow. Establish regression fixtures for
   the ten-entry failure, Phase 8's seven complete legacy sets, incomplete attempts, and
   unresolved rollback. Confirm the full private backup-file schema before implementing deletion.
2. Implement the fixed five-complete-backup policy and optional lifecycle metadata specified in
   section 6. Preserve old recovery fields and compatibility. Add a small shared validation/
   classification/pruning path inside `manage.py`; do not duplicate it in the CI client or shell.
3. Integrate classification and interrupted-attempt reconciliation under the existing deployment
   lock. Replace the ten-entry check, retain disk/headroom checks, and protect unknown or pending
   recovery. Handle first-upgrade legacy adoption conservatively; never infer safety from age,
   folder count, filenames alone or missing lifecycle metadata.
4. Persist snapshot readiness and cutover intent in the correct order. Verify a new consistent
   snapshot and both compatibility checks before retiring any older complete backup. Integrate
   terminal success/abort/rollback state and successful explicit recovery, including interrupted
   writes. A rollback failure keeps its material protected and stops another update safely.
5. Implement validated, bounded, restart-safe deletion of eligible retired sets and abandoned
   pre-cutover partial sets. Interrupted deletion resumes safely; permission/validation failure
   returns a clear secret-free error before cutover. No whole-tree/wildcard deletion or deletion
   of material outside this app's backup tree. Do not silently ignore cleanup failure.
6. Add recurrence, recovery and adversarial-path tests below. Extend the existing isolated Docker
   drill with an installation seeded beyond ten backups and real snapshot/update/rollback/recovery
   operations. Use host fixtures for long repeated sequences, avoiding twelve image rebuilds.
7. Update only the retention/recovery passages of `deploy/ROLLOUT.md`: five plus protected sets,
   incomplete-attempt cleanup, legacy behavior, preserved gates, recovery on failure and the same
   behavior for local/manual and automatic/manual GitHub Actions deployment. Remove the obsolete
   ten-set/manual-archive requirement. Preserve unrelated historical/deployment instructions.
8. Run targeted tests, required full verification and security review. Record actual results,
   known limits and changed files; stop at Ready for Review without production operations.

#### Acceptance Criteria

- **Recurrence:** at least 16 consecutive successful `apply()` update invocations on disposable
  fixtures complete without manual deletion; after each settled update exactly the newest five
  complete backups remain once five exist, with a temporary extra allowed while creating the next
  verified snapshot. Exercise the real retention/integration path, not a mocked pruning helper.
- **First upgrade:** a legacy fixture matching Phase 8's seven complete sets and a valid fixture
  with at least ten legacy complete sets plus abandoned partials both update and rotate safely.
  Required retained legacy snapshots/records are unchanged except optional lifecycle adoption;
  legacy explicit recovery and old-reader compatibility with extra fields are demonstrated.
- **Protection:** an older unresolved recovery set survives normal retention even outside the
  newest five. A pending cutover/failed rollback blocks unsafe new cutover, not because of count.
  Explicit verified recovery settles it and makes later retention possible; failed recovery
  leaves it protected. Ambiguous legacy material is preserved with an actionable diagnostic.
- **Failure sequencing:** build/test, snapshot, candidate-check, rollback-image-check and cleanup
  failures before cutover do not change the live image/environment/data. A partial new backup
  never justifies deleting the last good complete backup. Repeated pre-cutover failures do not
  leave an unbounded pile of safely classifiable partials or block on ten directories.
- **Interruption:** injected termination before snapshot completion, before/after cutover intent,
  after health/current-record update and midway through retired-set deletion has defined safe
  restart behavior. Recoverable cleanup resumes idempotently; uncertain cutover stays protected.
- **Deletion security:** symlinked root/sets/children, hard-linked/shared/wrong-owner files,
  malformed IDs/records, path traversal, special or unexpected files and corrupted databases/
  mismatched reports are refused without deleting protected material or changing an outside
  sentinel. Validate the entire selected batch before deleting its first member.
- **Shared entrypoints:** local updater, automatic verified-main CI and manual-main CI all reach
  the same policy with no duplicated retention implementation. Existing source-revision,
  switch, credential, failed-check, non-main and manual-deployment eligibility tests still pass.
  Client `--dry-run` performs no cleanup, reads no production environment and uses no SSH.
- **Recovery and isolation:** the real Docker drill seeded past ten completes update, failed-
  cutover rollback and explicit recovery of a retained set; stock/crypto integrity and counts,
  refresh metadata and private environment are preserved. An unrelated sentinel remains running
  with its original identity. Tests use disposable state and dummy keys, with no production SSH.
- **Safeguards and observability:** existing host/trust, disk/memory, drain, data-compatibility,
  health and rollback checks remain effective. Messages report only backup IDs, counts and safe
  stages; credential fixtures never appear in logs. No new dependency/service/config surface.
- **Documentation and checks:** obsolete ten-set guidance is replaced with the implemented policy
  for both deployment paths. Required checks below pass on the final implementation; no plan
  criterion is claimed passed merely because a fixture was specified.

#### Verification

Start with `python3 -m unittest tests.check_deploy -q` for the targeted host regressions.
Then run `bash tests/check_ci.sh` on the final change: it includes host CI/deployment regressions,
network-disabled app unittests, the real Docker deployment/recovery drill, production security smoke
checks and the packaged updater dry run. These are isolated checks, not production rollout.
Run `git diff --check` and inspect `git diff --stat` plus every changed-file diff. Do not import
`app` on the host or use real provider credentials. Record any unavailable check as unverified.

#### Security Check

Review deletion boundaries and restart windows before functional approval. Prove that locks and
path/file ownership checks cannot be bypassed, secrets stay private, protected rollback material
survives errors, and no global Docker prune/live database restore occurs. No mutation is allowed
merely because a directory is old or the count is high. Keep the existing app/deployment security
gates; unsafe state remains a failure requiring investigation.

#### Execution Security Gate (2026-12-09)

- Final review found the initial deletion loop re-enumerated directory contents after validation.
  An isolated injected-file regression failed: an unexpected private file added during retirement
  was deleted. Marked the phase security-blocked; no production files were involved.
- Corrected the in-scope boundary: recheck the complete retirement batch after metadata writes,
  and delete only names from the original validated inventory. New/unexpected names are preserved
  and cause a safe failure. The previously failing regression now passes. Resumed In Progress
  after resolving this blocker; full final verification is required again before readiness.

#### Final Verification Evidence (2026-12-12)

- `python3 -m unittest tests.check_deploy -q`: 53 tests OK.
- `bash tests/check_ci.sh`: exit 0. Docker drill PASS for first upgrade (twelve legacy complete
  sets plus an abandoned partial rotated to five), real install/update, corrupted staging and
  active refresh blocking cutover, unhealthy-cutover rollback, explicit recovery, unrelated
  sentinel unchanged, Compose/TLS/auth/sync-route security smoke checks, offline app tests and
  packaged dry run (no SSH, environment read/upload or deployment).
- `git diff --check`: clean. Log scan found no credential-like strings.
- Security re-review of `prune_backups`: deletes only names from the validated inventory after a
  full-batch content recheck; per-file `lstat` (regular, owner, single link, private mode) before
  `unlink`; non-recursive `rmdir`; pending/unknown recovery sets skipped. No blocker found.
- Not done (by scope): production access, commit, push, live deployment (Phase 10).

#### Review Result (2026-12-12) — Done — Passed Review

- Security: deletion limited to the validated inventory of app-owned private files; batch
  recheck, per-file `lstat` owner/link/mode check, non-recursive `rmdir`; symlinks, traversal,
  malformed IDs/records and unexpected files refused; pending cutover and ambiguous legacy sets
  protected; work runs under the existing deployment lock and refresh gate; messages carry only
  backup IDs/counts. No credible issue found.
- Criteria: each is covered by a named host regression (16-update recurrence through real
  `apply()`, 7/12 legacy upgrade, protection/recovery, failure sequencing, interruption and hard
  process death, unsafe inventory, file added after validation, lock, secret-free cleanup error)
  or the Docker drill seeded with 13 sets; all passed in the 2026-12-12 verification.
- Scope: changes stay in `deploy/manage.py`, `deploy/ROLLOUT.md` and the two existing tests;
  `deploy/data.py` and the release allowlist are unchanged. The `AGENTS.md` diff is an unrelated
  owner rule change, not Phase 9 work.
- Optional, non-blocking: `apply()` now requires the current app to pass the health check before
  backup reconciliation. That stricter gate is used to settle legacy records safely, but a broken
  live app can no longer be fixed by a forward update; use explicit recovery first. A cleanup
  error after a healthy cutover reports failure although the new release is live (documented).

### Phase 9a: Retarget deployment code to the new server

**Status:** Done — Passed Review
**Depends on:** Phase 9

#### Goal

All deployment paths (local `deploy/setup.sh`/`update.sh` and GitHub Actions) target only the new
server `138.3.242.231` (hostname `tradingsupport`, user `ubuntu`, home `/home/ubuntu`). The old
server `92.5.106.5` / `tradingsupport-vnic` is superseded and no longer accepted.

#### Scope

`deploy/manage.py` (`SERVER_HOSTNAME`), `tests/check_deploy.py` fixtures, `deploy/ROLLOUT.md`
host text. Owner records new values for the GitHub `DEPLOY_HOST`/`DEPLOY_KNOWN_HOSTS` variables.

#### Do Not Change

Strict host-key checking, the hostname/user/home identity check itself, sudo/root preflight,
Caddy/network/capacity gates, backup/rollback logic, schema, provider settings.

#### Reuse First

Existing `SERVER_HOSTNAME` constant and its two checks (privileged preflight and SSH bootstrap);
existing `deploy/server.env` (`AS_HOST=live`, already resolving to the new server). Changing the
constant is simpler than a new config value; server moves are rare.

#### Steps

1. Inspect every hostname/IP reference (`grep -rn "vnic\|92.5.106.5"` outside `docs/done/`).
2. Set `SERVER_HOSTNAME = "tradingsupport"`; update test fixtures (keep the mismatch cases) and
   `deploy/ROLLOUT.md`.
3. Verify the new host key in `~/.ssh/known_hosts` came from the owner's own server setup; give the
   owner the `DEPLOY_HOST`/`DEPLOY_KNOWN_HOSTS` values to set (agent does not change GitHub settings).
4. Run deploy tests and a local `--dry-run` where supported.

#### Acceptance Criteria

- No live code/test/doc reference to `tradingsupport-vnic` or `92.5.106.5` outside `docs/done/` and
  historical plan evidence.
- The SSH bootstrap accepts `tradingsupport`/`ubuntu`/`/home/ubuntu` and still rejects a wrong
  hostname, user or home (tests).
- `python -m unittest tests.check_deploy` (or the existing deploy test command) passes.

#### Verification

Deploy test suite; `git diff --check`; read-only `ssh live hostname` returns `tradingsupport`.

#### Security Check

Identity check and strict host-key verification remain enforced; no keys or env values logged.

#### Execution Evidence (2026-12-24)

- Changed `deploy/manage.py` (`SERVER_HOSTNAME = "tradingsupport"`), `tests/check_deploy.py`
  fixtures (mismatch cases kept), `deploy/ROLLOUT.md`, and `docs/deployment.md` (new-server
  section; old server kept only as a superseded record). `grep` finds no `vnic`/`92.5.106.5` in
  `deploy/`, `tests/`, README or workflows.
- `python3 -m unittest tests.check_deploy tests.check_ci`: 56 tests OK. `git diff --check` OK.
- Read-only `ssh live`: hostname `tradingsupport`, user `ubuntu`, home `/home/ubuntu`; host key
  for `138.3.242.231` is in `~/.ssh/known_hosts` (owner-added; agent did not add it).
- `bash deploy/update.sh --dry-run` stops with `docker failed (exit 125)` during the local image
  tests, with and without this change (pre-existing local issue, not verified further).
- Owner action: set GitHub variables `DEPLOY_HOST=138.3.242.231` and `DEPLOY_KNOWN_HOSTS` to the
  verified `138.3.242.231` host-key line; until then CI deploys target the old host.
- Found for Phase 9b: DNS `stocks.skyboyz1.duckdns.org` still resolves to `92.5.106.5`; new
  server has 952 MiB RAM (~660 MiB available), below the preflight's 1 GiB requirement, and is
  x86_64 (old was ARM64). The RAM gate must not be weakened silently; owner decision needed.

#### Review Evidence (2026-12-24)

- Diff limited to the constant, test fixtures and host docs; identity and strict host-key checks
  unchanged; no secrets in diff. 56 deploy/CI tests OK on rerun; `git diff --check` OK.
- Optional: add the old hostname `tradingsupport-vnic` as an explicit rejected identity in
  `tests/check_deploy.py`; remove the stray blank line in `docs/deployment.md`.
- Dry-run Docker failure is pre-existing and remains unresolved outside this phase.

### Phase 9b: Install the app on the new server

**Status:** Not Started
**Depends on:** Phase 9a

#### Goal

The app runs on the new server behind TradingSupport's Caddy with its stock and crypto data.

#### Scope

One owner-authorized first install via `bash deploy/setup.sh --env <private env file>`, the
TradingSupport Caddy route from `deploy/Caddyfile.stocks`, and the data source decision.

#### Do Not Change

TradingSupport app code or services beyond adding the existing route; firewall/SSH/system setup.

#### Reuse First

`deploy/setup.sh` preflight and install; `deploy/data.py` if a data import path exists
(Unknown — inspect before implementation); existing sync jobs for a fresh fill.

#### Steps

1. Blocker check (2026-12-24 read-only inspection): new server has no Docker containers or volumes,
   only `~/tradingSupport`. The owner must first start TradingSupport so `trading-assistant-caddy-1`
   and its network exist; preflight refuses otherwise.
2. Data: if the old server is reachable, copy a validated snapshot of the stock and crypto DBs with
   the existing backup/restore tooling; otherwise install empty and run the existing approve +
   sync steps (owner decision; record it here).
3. Run setup with the server `.env` (current demo T212 credentials, `APP_SECRET_KEY`,
   `APP_PUBLIC_ORIGIN`), add the Caddy route, verify health through the public origin.

#### Acceptance Criteria

- `setup.sh` completes; the app container is healthy; the public route serves the dashboard.
- Stock membership count and crypto rows match the chosen data source.
- Server `.env` and installation files are root-owned and private.

#### Verification

Setup output, health check, public URL check, read-only row counts.

#### Security Check

Credentials only in the private server `.env`; no public maintenance route; app stays UID 10001.

### Phase 10: Release and verify retention on the production deployment paths

**Status:** Blocked — superseded target: old server unreachable; owner switched completely to the new server (2026-12-24); waits for Phase 9b
**Depends on:** Phase 9b

> Superseded (2026-12-24, owner): "existing installation" now means the new-server install from
> Phase 9b; the old server `92.5.106.5` is no longer a deployment target.

#### Goal

The reviewed updater runs on the existing installation, rotates ordinary backups automatically
and remains usable through both local and GitHub Actions deployment.

#### Scope

One explicitly owner-authorized release using an existing supported deployment path, private
before/after inventory and evidence in this plan. No new deployment mechanism or separate backup job.
The request to plan does not authorize running this phase or deleting more production backups now.

#### Do Not Change

Stock membership/data release, database schema, provider permissions, refresh schedules, server
credentials, `ENABLE_AUTO_DEPLOY`, proxy, unrelated services or GitHub branch/environment controls.
Do not trigger stock sync, unreviewed migration, global cleanup, commit or push.

#### Reuse First

The Phase 9-reviewed `deploy/update.sh`, existing guarded automatic/manual GitHub Actions workflow,
backup/refresh locks, candidate tests, migration gate, health check, rollback and read-only inventory.

#### Steps

1. Confirm Phase 9 passed review and identify the exact reviewed candidate release/source. Confirm
   which existing release path the owner authorizes; do not infer a production rollout from plan
   approval. Preserve normal local/manual and verified-main CI eligibility and all server gates.
2. Read-only preflight: current release/image, app health, complete/partial/protected backup
   inventory, private ownership/modes, available capacity and unrelated service identities. If
   history cannot be reconciled safely, preserve it and resolve the blocker rather than deleting
   ambiguous sets. Do not perform another manual count-clearing cleanup as the rollout procedure.
3. Deploy through the authorized existing path. The candidate updater must handle the existing
   backups and perform rotation itself. Stop and use the existing recovery path on failure;
   record failed stage/outcome honestly, without logging secret contents.
4. Verify current release/image and health, expected retained/protected sets and snapshot integrity,
   unchanged stock membership/schema and deployment-time data preservation under the existing
   refresh gate. Crypto may resume its ordinary schedule after the gate releases.
5. Confirm the other entrypoint still invokes the same reviewed updater using Phase 9's client/
   integration evidence and a local `--dry-run` where applicable. A second production rollout
   solely to demonstrate the other entrypoint is not required. Record the actual path exercised
   and distinguish it from paths covered only by isolated tests.

#### Acceptance Criteria

- The authorized release succeeds without manual backup deletion; the app is healthy on the
  reviewed candidate, and the fresh snapshot validates. Settled ordinary complete sets are the
  newest five, plus explicitly enumerated protected extras; no routine ten-entry refusal remains.
- Retained recovery material is usable, private, and correctly associated with its recorded
  releases/images. Do not deliberately roll back or kill production just to test failure paths;
  Phase 9's isolated evidence covers those cases.
- Live stock membership/schema and provider environment remain unchanged by retention. Both data
  sets and refresh metadata remain intact through deployment; there is no automatic stock sync
  or disruption of the daily crypto scheduler, and unrelated services retain their identities.
- Local/manual and automatic/manual GitHub Actions paths remain supported. Evidence identifies
  the one actually exercised on production and the others verified by tests/dry run, without
  claiming multiple live deployments occurred.
- The plan records source/release identity, safe backup IDs/counts, validation results, health,
  other-service comparison, actual release path and any unresolved protected material. No secrets,
  invented test results or unsupported claim that all possible deployment failures are eliminated.

#### Verification

Use the passing Phase 9 full-check evidence, actual authorized updater/Actions result, app-scoped
Docker inspection and read-only backup/database checks. Record before/after counts while respecting
ongoing legitimate crypto refreshes. Run local dry run only with the reviewed source and normal
safe test image; never launch another real deployment implicitly. `git diff --check` for evidence.

#### Security Check

Preserve strict SSH trust/authentication, private backup/environment permissions, protected recovery
sets and all deployment gates. Scope inspection to this app and compare existing service identities;
no credentials in logs, public maintenance route or destructive testing on the shared server.

#### Execution Evidence (2026-12-12)

- Phase 9 is Done — Passed Review. Owner authorized one rollout via local `bash deploy/update.sh`
  from this working tree; `release.prepare` packages the allowlisted working-tree files, so the
  reviewed uncommitted Phase 9 changes ship without a commit. GitHub Actions is covered by tests
  and dry run only.
- Read-only preflight (step 2) could not run: strict SSH with the configured key timed out
  connecting to the server's port 22, twice. No data reached the server, no inventory was
  read, nothing was deployed and no production state changed.
- To unblock: restore SSH reachability (server running, network/firewall/security list allows
  this client), then rerun the preflight before `update.sh`.

#### Planning Evidence for Phases 9–10 (2026-12-09)

- Inspected updater/rollback/recovery, snapshot helpers, release allowlist, CI client, shell
  entrypoints, deployment guide and existing host/Docker fixtures. Rechecked the active plan's
  goals, constraints, phase boundaries, dependencies and acceptance criteria; explicitly scoped
  superseded count/archive rules and preserved unfinished stock work and cleanup evidence.
- Structural checks passed: one active plan, new phases Not Started, required phase sections,
  existing referenced paths, valid dependency graph, and unchanged prior phase statuses.
  `git diff --check` passed. No runtime tests or implementation results are claimed.
- This task changes only the active plan, preserving existing uncommitted `AGENTS.md` and earlier
  plan edits. No application/deployment code, provider requests, production access, deletion,
  workflow dispatch, deployment, commit or push. Next implementation work is Phase 9.
