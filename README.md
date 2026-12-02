# Student Feedback Dashboard developed by Lin Mengge

MIS2001 Individual Assignment 3 — a web-based feedback system for a university
restaurant. Students submit feedback about food and services; restaurant
managers view live statistics, charts, and full feedback records.

**Technology stack:** HTML5 · CSS3 · JavaScript · Chart.js 4.4.3 (local copy) ·
Python Flask · PostgreSQL · Nginx

**Current status:** Step 3.3 Docker Containerization is complete. The three
containers (`frontend`, `backend`, `db`) build and run with Docker Compose.

---

## 1. Project File Structure

```
mis2001 assignment3/
├── .env.example                  # Template of environment variables (safe to commit)
├── .github/workflows/ci.yml      # CI + CD workflow
├── .gitignore                    # Excludes venv, caches, .env, local DB files
├── docker-compose.yml            # Builds from source (default local development)
├── docker-compose.published.yml  # Deploys using published GHCR images
├── README.md                     # This document
├── backend/
│   ├── .dockerignore             # Keeps venv/.env/caches out of the image
│   ├── Dockerfile                # python:3.12-slim + pinned dependencies
│   ├── app.py                    # Flask REST API: validation, submission, statistics
│   └── requirements.txt          # Pinned Python dependencies
├── database/
│   └── init.sql                  # PostgreSQL tables + 5 foods + 6 sample feedback rows
├── frontend/
│   ├── .dockerignore             # Keeps .env/caches out of the image
│   ├── Dockerfile                # nginx:alpine + static files + nginx.conf
│   ├── nginx.conf                # Static file serving + /api/ reverse proxy
│   └── html/
│       ├── index.html            # Static dashboard page (served by Nginx)
│       ├── css/style.css         # Blue-and-white theme, responsive layout
│       ├── js/script.js          # Form validation, API calls, Chart.js charts
│       └── vendor/
│           ├── chart.umd.min.js  # Chart.js 4.4.3, pinned local copy
│           └── LICENSE.chartjs.md # MIT licence for Chart.js
├── screenshot*.png               # Assignment screenshots
└── venv/                         # Local virtual environment (not submitted)
```

`database.db` may still exist locally from the original SQLite version. It is
ignored by Git and is **not used** by the new architecture.

---

## 2. Three-Tier Architecture and Communication

```
 Browser (user)
    │  GET / , /css/style.css , /js/script.js , /vendor/chart.umd.min.js
    ▼
 Frontend: Nginx
    │  location /api/  ──proxy_pass──►  http://backend:5000
    ▼
 Backend: Flask REST API
    │  psycopg2 + DATABASE_URL
    ▼
 Database: PostgreSQL
```

- **Frontend (Nginx)** — serves the static HTML/CSS/JS and the local Chart.js
  file. It no longer depends on Flask template rendering. The student name is
  written directly in `index.html`, so the visible UI is unchanged.
- **Backend (Flask)** — only exposes REST API endpoints. It validates input,
  writes feedback, and calculates statistics. It does not serve HTML.
- **Database (PostgreSQL)** — an independent service. Tables and sample data
  are created by `database/init.sql` on first initialisation.

Because the browser calls `/api/...` on the **same origin** as the page, Nginx
forwards those requests to Flask and **no CORS configuration is needed**.
`backend` is the Docker Compose service name and will be resolved by Docker's
internal DNS in Step 3.3.

---

## 3. API Endpoints

| Method | Endpoint           | Served by | Purpose                                    |
|--------|--------------------|-----------|--------------------------------------------|
| GET    | `/`                | Nginx     | Serve the static dashboard webpage         |
| GET    | `/api/food-items`  | Flask     | List all food items for the dropdown       |
| POST   | `/api/feedback`    | Flask     | Validate and store a new feedback record   |
| GET    | `/api/feedback`    | Flask     | Return all feedback records (JSON)         |
| GET    | `/api/stats`       | Flask     | Return summary statistics for the dashboard|

All JSON field names and messages are unchanged from the original version.

---

## 4. Database Design & Data Dictionary (PostgreSQL)

Two related tables in PostgreSQL. **Relationship: one-to-many** — one
`food_items` row can receive many `feedback` rows. `feedback.food_id` is a
foreign key referencing `food_items.food_id`.

### Table 1: `food_items`

| Field       | PostgreSQL type | Key / Constraint          | Description                       |
|-------------|-----------------|---------------------------|-----------------------------------|
| `food_id`   | SERIAL          | **Primary key**, auto-increment | Unique dish ID               |
| `food_name` | TEXT            | NOT NULL                  | Name of the dish                  |
| `category`  | TEXT            | NOT NULL                  | Main Course / Beverage / Dessert  |
| `price`     | DOUBLE PRECISION| NOT NULL                  | Price in RM                       |

### Table 2: `feedback`

| Field           | PostgreSQL type | Key / Constraint                     | Description                       |
|-----------------|-----------------|--------------------------------------|-----------------------------------|
| `feedback_id`   | SERIAL          | **Primary key**, auto-increment      | Unique feedback ID                |
| `student_name`  | TEXT            | Optional (NULL allowed)              | Student name (Anonymous if empty) |
| `food_id`       | INTEGER         | **Foreign key** → `food_items.food_id`, NOT NULL | Which dish the feedback is about |
| `rating`        | INTEGER         | NOT NULL, CHECK (1–5)                | Satisfaction rating from 1 to 5   |
| `comment`       | TEXT            | Optional (NULL allowed)              | Written comment                   |
| `submitted_at`  | TEXT            | NOT NULL                             | Submission date & time (auto)     |

`DOUBLE PRECISION` is used instead of `NUMERIC` because PostgreSQL `NUMERIC`
becomes a Python `Decimal`, which `jsonify` cannot serialise. `SERIAL` replaces
SQLite `AUTOINCREMENT`, and `%s` placeholders replace SQLite `?` placeholders.
Foreign keys are enforced by PostgreSQL by default, so the SQLite
`PRAGMA foreign_keys = ON` line is no longer needed.

### Sample data (unchanged)

`database/init.sql` inserts the same 5 food items and the same 6 feedback
records as the original SQLite version. Both inserts are guarded by
`WHERE NOT EXISTS (...)` so they run only on a fresh database.

---

## 5. Sentiment Classification Rule

| Rating | Classification |
|--------|----------------|
| 4–5    | Positive       |
| 3      | Neutral        |
| 1–2    | Negative       |

This rule and the average-rating calculation are unchanged.

---

## 6. Environment Variables

Copy `.env.example` to `.env` and replace the placeholder values:

```env
POSTGRES_USER=campus
POSTGRES_PASSWORD=change_me
POSTGRES_DB=campus_eats
```

The real `.env` is ignored by Git. No database password is hardcoded in the
source code. Docker Compose uses the same three values for the PostgreSQL
container, the backend container, and the following `DATABASE_URL`:

```
DATABASE_URL=postgresql://<user>:<password>@db:5432/<database>
```

The Flask backend uses the independent `POSTGRES_USER`, `POSTGRES_PASSWORD`,
`POSTGRES_DB`, `POSTGRES_HOST` and `POSTGRES_PORT` variables first, so a
password containing URL-special characters does not need URL-encoding.
`DATABASE_URL` is kept as a fallback for environments that provide only a URL.

---

## 7. Installation & Running (Docker Compose)

### Step 1 — Install and start Docker

Install Docker Desktop for your platform (macOS Apple Silicon or Intel,
Windows, or Linux) and start it. Verify:

```bash
docker --version
docker compose version
docker info
```

### Step 2 — Get the project and configure environment variables

```bash
git clone <your-repository-url>
cd MIS2001-Assignment3-CampusEats
cp .env.example .env
```

Open `.env` and set `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB`.
The file is ignored by Git and will never be uploaded.

### Step 3 — Build and start the three containers

```bash
docker compose up -d --build
```

This builds `backend` and `frontend`, pulls `postgres:16-alpine`, creates the
`pgdata` volume, runs `database/init.sql` on the first start, then starts all
three services. The first start may take a few minutes.

### Step 4 — Open the dashboard

Visit **http://localhost:8080** (or **http://127.0.0.1:8080**). Only the
frontend port is published to the host; Nginx forwards `/api/...` to the
backend inside the Docker network.

### Step 5 — Check status and logs

```bash
docker compose ps
docker compose logs --tail=50
docker compose exec db pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

If your shell does not load the `.env` variables, run
`set -a; . ./.env; set +a` first.

### Step 6 — Stop the application

```bash
docker compose down
```

This stops and removes the containers and the internal network but **keeps the
`pgdata` volume**, so feedback is not lost. To reset to the original sample
data, stop the app and run `docker compose down -v` (this deletes the volume).

### Running without Docker (optional)

Install dependencies with `pip install -r backend/requirements.txt`, start a
PostgreSQL instance, apply `database/init.sql`, set `DATABASE_URL`, then run
`python backend/app.py`. The UI itself is static files and needs a static
server such as Nginx; the Docker route is the recommended setup.

---

## 8. Testing Checklist

### 8.1 Verified on the original single-tier version (Step 1)

| # | Test case                          | Result |
|---|------------------------------------|--------|
| 1 | Page loads with title, 4 stat cards, 2 charts, form, table | Pass |
| 2 | Food dropdown shows 5 seeded items | Pass |
| 3 | Empty form shows validation errors | Pass |
| 4 | Name/comment optional, stored as Anonymous/NULL | Pass |
| 5 | Valid submission shows green success message | Pass |
| 6 | New row stored with automatic timestamp | Pass |
| 7 | Stats update immediately after submission | Pass |
| 8 | Bar chart updates | Pass |
| 9 | Doughnut chart updates | Pass |
| 10 | New record appears at top of table | Pass |
| 11 | Invalid API data is rejected by server | Pass |
| 12 | Responsive layout on narrow screens | Pass |

### 8.2 Static checks

- `python -m py_compile backend/app.py` — passed.
- `docker compose config --quiet` — passed.
- No Jinja placeholders, `sqlite3`, `render_template` or CDN references remain
  in the application source.
- Local Chart.js 4.4.3 and its MIT licence are present.
- `.env` and `database.db` are ignored by Git; `.env.example` is trackable.

### 8.3 Verified with Docker Compose (Step 3.3)

- `docker compose up -d --build` built both images and started all three
  containers; `db` reported `healthy`.
- `pg_isready` succeeded; `database/init.sql` created 5 food items and 6
  feedback rows.
- All static files and API endpoints returned HTTP 200 through
  `http://127.0.0.1:8080`.
- API submission stored a new row in PostgreSQL and updated `/api/stats`
  from 6 to 7 records.
- Invalid rating and missing food item were still rejected by the server.
- A headless browser confirmed both Chart.js charts render from the local
  vendor file and update after a UI submission; no JavaScript errors occurred.
- Test rows were removed, restoring the original 6 sample records.
- `docker compose down` (without `-v`) followed by `docker compose up -d`
  preserved an identifiable test row; the test row was then removed.
- Baseline stats after cleanup: total 6, average 3.83, positive 4, neutral 1,
  negative 1, distribution `{1:0, 2:1, 3:1, 4:2, 5:2}`.

**Bug found and fixed during testing:** `psycopg2` `cursor.execute()` returns
`None`, so the first version of `/api/stats` chained `.fetchone()` and returned
HTTP 500. It was changed to call `execute()` and `fetchone()` separately, then
the backend image was rebuilt and re-tested successfully.

---

## 9. Assignment Screenshots

Three screenshots from the original working version:

1. `screenshot1_dashboard_overview.png` — header, stat cards, both charts
2. `screenshot2_feedback_form.png` — the filled-in feedback form
3. `screenshot3_feedback_records.png` — the records table after a real submission

---

## 10. Actual Development & Debugging Record

1. **Flask not installed** — `python3 -c "import flask"` failed with
   `ModuleNotFoundError`. **Fix:** created a virtual environment and installed
   Flask 3.0.3.
2. **agent-browser CLI unavailable** — switched to Python Playwright for
   browser screenshots.
3. **Duplicate default values on re-seeding** — fixed with `SELECT COUNT(*)`
   guards in the SQLite version; the PostgreSQL version uses
   `WHERE NOT EXISTS (...)` guards in `database/init.sql`.
4. **Architecture separation (Step 3.2)** — moved Flask-rendered HTML to a
   static Nginx-served page, replaced SQLite with PostgreSQL, changed `?` to
   `%s`, used `RealDictCursor`, cast `AVG()` to `float` so `jsonify` can
   serialise it, and stored Chart.js locally.
5. **Docker Containerization (Step 3.3)** — `/api/stats` initially returned
   HTTP 500 because `psycopg2` `cursor.execute()` returns `None`. **Fix:**
   call `execute()` and `fetchone()` separately, rebuild the backend image,
   and re-test. Docker Compose, health checks and volume persistence were then
   verified.

**Debugging method used (for your report):** reproduce the error → read the
terminal traceback / browser console (F12 → Console) → locate the failing file
and line → fix → re-test the same scenario to confirm.

---

## 11. Continuous Integration (GitHub Actions)

The CI workflow is defined in `.github/workflows/ci.yml`.

### Triggers

- `push` to `main` and `feature/ci-cd`
- `pull_request` targeting `main` (opened, synchronised, reopened)
- `workflow_dispatch` (manual run from the Actions tab)

### Runner and job

A single job `integration-tests` runs on `ubuntu-latest`. It uses a unique
`COMPOSE_PROJECT_NAME` per GitHub run, so CI containers and volumes never clash
with anything else.

### Steps

1. Checkout the repository.
2. Generate a CI-only `.env` with a randomly created password. The real local
   password is never used and the file is not committed.
3. `docker compose config --quiet` — validate the Compose configuration.
4. `docker compose build` — build the frontend and backend images.
5. `docker compose up -d` — start `frontend`, `backend` and `db`.
6. Wait for PostgreSQL (`pg_isready`) and the app (`/api/stats`) with a
   120-second timeout.
7. Verify seed data via the API and `psql`: 5 food items, 6 feedback rows,
   statistics (`total=6`, `average=3.83`, `positive=4`, `neutral=1`,
   `negative=1`) and the rating distribution.
8. Test the frontend page, static assets and all GET APIs.
9. Test a valid submission, an invalid rating and a missing food item, then
   confirm the statistics change from 6 to 7 records.
10. On failure, print `docker compose ps` and container logs.
11. Always run `docker compose down -v` to remove CI containers and the CI
    volume.

CI runs for every push and pull request listed above. Image publishing (CD) is
described below.

---

## 12. Continuous Delivery to GHCR

### CI vs CD

- **CI (Continuous Integration)** automatically builds and tests the code.
- **CD (Continuous Delivery)** automatically publishes tested Docker images to
  GitHub Container Registry (GHCR). It does not deploy to a server.

### CD trigger

The `publish-images` job has two conditions:

- `needs: integration-tests` — it runs only after the CI job succeeds.
- `if: github.event_name == 'push' && github.ref == 'refs/heads/main' ...`
  — it runs only for a push to `main`. Pull Requests and `feature/ci-cd`
  never publish images.

### Permissions and credentials

The CD job uses `GITHUB_TOKEN` with `packages: write` and `contents: read`.
No personal access token is created or committed.

### Image names and tags

- `ghcr.io/<lowercase-owner>/campus-eats-frontend`
- `ghcr.io/<lowercase-owner>/campus-eats-backend`
- Tags: `latest` and `sha-<full commit SHA>`

Both images are built for `linux/amd64` and `linux/arm64` using QEMU and
Buildx, so Intel and Apple Silicon machines can both use them. PostgreSQL
still uses the official `postgres:16-alpine` image.

### Access control

GHCR package visibility and permissions are managed separately from the
GitHub repository. Repository collaborators are not guaranteed to have pull
access to the packages; this must be checked and configured in the Packages
settings by someone with the appropriate rights. This workflow does not
change any visibility setting. For private images, local authentication
requires credentials that have pull permission for the package (for example,
a GitHub account with access used with `docker login ghcr.io`, or a token with
`read:packages`). Ask the repository owner to grant access if needed.

### Deploying with published images

```bash
cp .env.example .env
# edit .env with real values
# optional: export GHCR_OWNER=<lowercase-owner> IMAGE_TAG=latest
docker compose -f docker-compose.published.yml up -d
# stop with: docker compose -f docker-compose.published.yml down
```

Then open `http://localhost:8080`.

### Keeping the source-build workflow

```bash
docker compose up -d --build
```

The original `docker-compose.yml` still builds from source and remains the
default for local development.
