# Student Feedback Dashboard developed by Lin Mengge

MIS2001 Individual Assignment — a web-based feedback system for a university
restaurant. Students submit feedback about food and services; restaurant
managers view live statistics, charts, and full feedback records.

**Technology stack:** HTML5 · CSS3 · JavaScript · Python (Flask) · SQLite · Chart.js

---

## 1. Project File Structure

```
mis2001 assignment3/
├── app.py                      # Flask backend: database + API endpoints
├── requirements.txt            # Python dependency (Flask)
├── .gitignore                  # Excludes venv, caches, local DB, secrets
├── database.db                 # SQLite database (auto-created on first run, not submitted)
├── templates/
│   └── index.html              # Webpage structure (rendered by Flask)
├── static/
│   ├── style.css               # Blue-and-white theme, responsive layout
│   └── script.js               # Form validation, API calls, Chart.js charts
├── screenshot*.png             # Assignment screenshots
└── venv/                       # Python virtual environment (local, not submitted)
```

Chart.js is loaded from a public CDN in `index.html`, so an internet
connection is needed for the charts to render.

## 2. How the Files Communicate

```
 Browser (user)
    │  loads page
    ▼
 templates/index.html  ◄── Flask renders it at GET /  (app.py)
    │  includes
    ├──► static/style.css      (appearance)
    └──► static/script.js      (behaviour)
             │  fetch() JSON requests
             ▼
        app.py  (Flask API)
             │  parameterised SQL
             ▼
        database.db  (SQLite)
```

1. When you open `http://127.0.0.1:5000/`, Flask runs the `index()` function in
   `app.py`, injects the student name into the title, and returns `index.html`.
2. `script.js` runs in the browser. It calls three APIs with `fetch()`:
   - `GET /api/food-items` → fills the food dropdown
   - `GET /api/stats` → fills the 4 stat cards and both charts
   - `GET /api/feedback` → fills the records table
3. When the student submits the form, `script.js` first **validates in the
   browser** (food item + rating required), then sends `POST /api/feedback`.
   `app.py` **validates again on the server**, inserts the record into SQLite
   with a parameterised query, and returns JSON. `script.js` then shows a
   confirmation message and refreshes the stats, charts, and table —
   so everything on the dashboard comes from the real database, never hardcoded.

## 3. API Endpoints

| Method | Endpoint         | Purpose                                    |
|--------|------------------|--------------------------------------------|
| GET    | `/`              | Serve the dashboard webpage (HTML)         |
| GET    | `/api/food-items`| List all food items for the dropdown       |
| POST   | `/api/feedback`  | Validate and store a new feedback record   |
| GET    | `/api/feedback`  | Return all feedback records (JSON)         |
| GET    | `/api/stats`     | Return summary statistics for the dashboard|

## 4. Database Design & Data Dictionary

Two related tables in `database.db`. **Relationship: one-to-many** — one
`food_items` row can receive many `feedback` rows. `feedback.food_id` is a
foreign key referencing `food_items.food_id`.

### Table 1: `food_items`

| Field      | Data type | Key / Constraint     | Description                  |
|------------|-----------|----------------------|------------------------------|
| `food_id`  | INTEGER   | **Primary key**, auto-increment | Unique dish ID      |
| `food_name`| TEXT      | NOT NULL             | Name of the dish             |
| `category` | TEXT      | NOT NULL             | Main Course / Beverage / Dessert |
| `price`    | REAL      | NOT NULL             | Price in RM                  |

### Table 2: `feedback`

| Field          | Data type | Key / Constraint                  | Description                          |
|----------------|-----------|-----------------------------------|--------------------------------------|
| `feedback_id`  | INTEGER   | **Primary key**, auto-increment   | Unique feedback ID                   |
| `student_name` | TEXT      | Optional (NULL allowed)           | Student name (anonymous if empty)    |
| `food_id`      | INTEGER   | **Foreign key** → `food_items.food_id`, NOT NULL | Which dish the feedback is about |
| `rating`       | INTEGER   | NOT NULL, CHECK (1–5)             | Satisfaction rating from 1 to 5      |
| `comment`      | TEXT      | Optional (NULL allowed)           | Written comment                      |
| `submitted_at` | TEXT      | NOT NULL                          | Submission date & time (auto)        |

### Sample data (seeded automatically on first run)

**food_items (5 rows):** Chicken Rice (RM 5.50), Beef Noodle Soup (RM 7.00),
Vegetarian Fried Rice (RM 6.00), Iced Lemon Tea (RM 2.50), Chocolate Cake (RM 3.80)

**feedback (6 rows seeded):** ratings of 5, 4, 3, 5, 2, 4 across the dishes,
with a mix of named and anonymous comments, so the charts show a realistic
spread of positive / neutral / negative feedback on first launch.

## 5. Sentiment Classification Rule

| Rating | Classification |
|--------|----------------|
| 4–5    | Positive       |
| 3      | Neutral        |
| 1–2    | Negative       |

## 6. Installation & Running (beginner guide)

**Step 1 — Open a terminal and go to the project folder**

Replace `<project folder>` with the path where you placed this project:

```bash
cd "/path/to/<project folder>"
```

**Step 2 — (First time only) create a virtual environment and install Flask**

macOS / Linux:

```bash
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
```

Windows (Command Prompt):

```bat
py -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
```

**Step 3 — Start the application**

macOS / Linux:

```bash
./venv/bin/python app.py
```

Windows (Command Prompt):

```bat
venv\Scripts\python app.py
```

You will see output like `Running on http://127.0.0.1:5000`. On first run,
`database.db` is created automatically with both tables and the sample data.

If port 5000 is already in use (on macOS this can be the AirPlay Receiver),
choose another port with the `PORT` environment variable:

```bash
PORT=5001 ./venv/bin/python app.py
```

Windows (Command Prompt):

```bat
set PORT=5001
venv\Scripts\python app.py
```

**Step 4 — Open the dashboard**

Visit **http://127.0.0.1:5000** (or the port you chose in Step 3) in
Chrome/Safari. The title "Student Feedback Dashboard developed by Lin Mengge"
appears in the browser tab, the blue header, and the footer.

**Step 5 — Stop the application**

Press `Ctrl + C` in the terminal.

> To reset the database to the original sample data, stop the app, delete
> `database.db`, and start the app again.

## 7. Testing Checklist (all verified during development)

| # | Test case                          | Expected result                                            | Result |
|---|------------------------------------|------------------------------------------------------------|--------|
| 1 | Open `http://127.0.0.1:5000/`      | Page loads; title, 4 stat cards, 2 charts, form, table visible | Pass |
| 2 | Food dropdown                      | Shows 5 seeded food items fetched from `/api/food-items`   | Pass |
| 3 | Submit empty form                  | Red errors: "Please select a food item." / "Please select a rating." | Pass |
| 4 | Submit without name/comment        | Accepted (both fields optional), stored as Anonymous/NULL  | Pass |
| 5 | Submit valid feedback              | Green success message; form resets                          | Pass |
| 6 | Database storage                   | New row appears in `feedback` table with auto timestamp     | Pass |
| 7 | Dashboard auto-refresh             | Total count, average rating, positive/negative counts update immediately | Pass |
| 8 | Bar chart                          | Rating distribution bars update after submission            | Pass |
| 9 | Doughnut chart                     | Positive/Neutral/Negative proportions update                | Pass |
| 10| Records table                      | New record appears at top with date, dish, name, rating, comment | Pass |
| 11| Invalid data sent directly to API  | Server rejects: missing food item / rating outside 1–5      | Pass |
| 12| Responsive layout                  | Sidebar collapses on narrow screens (resize browser to check) | Pass |

**How to verify the database directly (optional):**

```bash
sqlite3 database.db "SELECT * FROM feedback;"
sqlite3 database.db "SELECT food_name, COUNT(*) FROM feedback f JOIN food_items fi ON f.food_id = fi.food_id GROUP BY food_name;"
```

## 8. Assignment Screenshots

Three ready-to-use screenshots were generated (each clearly shows the title
"Student Feedback Dashboard developed by Lin Mengge"):

1. `screenshot1_dashboard_overview.png` — header, stat cards, both charts
2. `screenshot2_feedback_form.png` — the filled-in feedback form
3. `screenshot3_feedback_records.png` — the records table after a real submission

## 9. Actual Development & Debugging Record

All issues below were **actually encountered** while building and testing
this project (no invented errors):

1. **Flask not installed** — running `python3 -c "import flask"` failed with
   `ModuleNotFoundError`. **Fix:** created a virtual environment and ran
   `pip install -r requirements.txt` (Flask 3.0.3).
2. **agent-browser CLI unavailable** — the first screenshot tool could not be
   used because Node.js was not installed on this Mac (`command not found:
   agent-browser`). **Fix:** switched to Python Playwright
   (`pip install playwright` + `playwright install chromium`) to capture
   browser screenshots for UI verification.
3. **Duplicate default values on re-seeding** — during testing the database
   file was deleted and recreated several times; to guarantee the sample data
   is inserted only once per fresh database, seeding is guarded by
   `SELECT COUNT(*)` checks before every `INSERT` batch in `app.py`.

**Debugging method used (for your report):** reproduce the error → read the
terminal traceback / browser console (F12 → Console) → locate the failing file
and line → fix → re-test the same scenario to confirm.
