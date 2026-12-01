# Signlab Database Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore the existing signlab website with a persistent fresh MySQL DB and real initial learning content.

**Architecture:** Add MySQL to the existing EC2 Compose stack. Generate and persist DB secrets once, atomically update only DB settings, wait for MySQL readiness, and seed missing learning categories through existing application APIs.

**Tech Stack:** Docker Compose, MySQL 8.4, Python standard library, existing FastAPI/SQLModel APIs, GitHub Actions and AWS SSM.

**Spec:** `docs/superpowers/specs/2026-12-01-database-recovery-design.md`

## Global Constraints

- The user authorized a new DB and requested prompt service recovery; do not restart password guessing or ask for design approval again.
- Existing domain is `signlanguagelab.scarlett-project.cloud`; root still opens the company introduction.
- Do not publish DB ports, put passwords in Git/logs, change unrelated application secrets, or remove existing volumes/videos.
- Generate strong URL-safe DB passwords on the server, retain them across redeploys, and keep root credentials out of the app environment.
- Populate the new DB with existing learning seed data; do not fabricate users, usage, or historical learning records.

## Review Focus

- Redeploy must preserve passwords and DB data.
- Existing DB storage with missing secrets must fail explicitly rather than generate incompatible credentials.
- Updating DB settings must preserve other `.env` fields and retain a protected rollback copy.
- App startup must wait for DB readiness; MySQL stays inside the Docker network.
- Empty lesson categories must be initialized and actual DB-backed public API checks must pass before claiming recovery.

### Task 1: Inspect capacity and implement persistent DB configuration

**Files:** create `scripts/prepare_database.py`, `tests/test_database_setup.py`; modify `docker-compose.yml`.

**Interfaces:** `prepare_database(directory: Path, existing_database: bool = False) -> dict` creates or reuses password files, updates the five DB settings, and returns only nonsensitive status.

- [x] Read EC2 capacity, disk, current containers, and video inventory through SSM.
- [x] Write tests for first preparation, idempotent redeploy, missing secrets on initialized storage, and preservation of existing configuration.
- [x] Run tests to observe the missing implementation fail, implement preparation, then pass tests.
- [x] Add persistent MySQL, private networking, generated-secret files and readiness dependency to Compose.

### Task 2: Integrate deployment and existing learning initialization

**Files:** create `scripts/bootstrap_database.py`; modify `.github/workflows/ci-cd.yml`, `scripts/deploy_ec2.sh`, `scripts/check_deployment_health.sh`.

**Interfaces:** bootstrap existing seed APIs only for empty lesson categories and verify nonempty lists; CI and manual deployment use the same preparation and bootstrap behavior.

- [x] Reuse existing seed paths and check their supported categories and data sources.
- [x] Transfer/run preparation before Compose starts; preserve secrets across subsequent deploys.
- [x] Run existing seeds when needed after startup; verify DB-backed ranking and lessons as part of deployment checks.
- [x] Check workflow/shell/Compose syntax and run appropriate tests; independently review before deployment.

### Task 3: Deploy and verify the website and application identity

- [x] Deploy to the original EC2, wait for DB and app readiness, seed content and confirm public responses.
- [x] Verify company/home/learning/login pages, lesson lists, videos, browser resources and responsive layouts.
- [ ] Compare company website/email and available AWS account identity with the rejection requirements using official AWS guidance.
- [ ] Record deployment evidence, fresh-data limits and remaining application steps; do not claim Activate approval.

### Responsive follow-up requested during verification

- The user requires full responsive behavior across all pages. Preserve the existing design and blue brand.
- Browser inspection found a localhost ranking URL, collapsed learning video columns, hidden mobile navigation, and missing login/register viewport metadata. Fix these and responsive cards, forms and personal learning layouts.
- Pre-deployment browser validation: 10 product pages at widths 320, 390, 568, 768, 820, 1024, 1440 (70 checks), all passed: status 200, no horizontal page overflow, all four menu links visible, learning video widths at least 180px.
- [x] Deploy UI fixes and repeat the checks against production without browser overrides.

Actual deployment: commit 6f5598b, CI run 46588147949 succeeded. Fresh browser context without overrides: all70 production layout checks passed at 7 widths; learning videos occupy 280px at320px viewport. Existing browser cache can retain old HTML, so add Cache-Control:no-cache to HTML/JS/CSS routes for future revalidation. API and video cache behavior stays unchanged.
