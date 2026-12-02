"""
Student Feedback Dashboard - MIS2001 Assignment
Flask backend application.

This file:
1. Creates and initialises the SQLite database (database.db)
2. Seeds sample data (5 food items, 6 feedback records)
3. Provides API endpoints for the frontend (HTML/JS)
"""

import os
import sqlite3
from datetime import datetime

from flask import Flask, jsonify, render_template, request

# ============================================================
# IMPORTANT: Replace "Your Full Name" with your real full name.
# It will appear in the webpage title automatically.
# ============================================================
STUDENT_FULL_NAME = "Lin Mengge"

DB_NAME = "database.db"

app = Flask(__name__)


# ------------------------------------------------------------
# Database helpers
# ------------------------------------------------------------
def get_db_connection():
    """Open a connection to the SQLite database."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # return rows as dict-like objects
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """
    Create the two tables if they do not exist, then insert
    sample data only when the tables are still empty.
    """
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS food_items (
            food_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            food_name TEXT NOT NULL,
            category  TEXT NOT NULL,
            price     REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            feedback_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT,
            food_id      INTEGER NOT NULL,
            rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
            comment      TEXT,
            submitted_at TEXT NOT NULL,
            FOREIGN KEY (food_id) REFERENCES food_items (food_id)
        )
        """
    )

    # --- Seed food_items (only if empty) ---
    if cur.execute("SELECT COUNT(*) FROM food_items").fetchone()[0] == 0:
        sample_foods = [
            ("Chicken Rice", "Main Course", 5.50),
            ("Beef Noodle Soup", "Main Course", 7.00),
            ("Vegetarian Fried Rice", "Main Course", 6.00),
            ("Iced Lemon Tea", "Beverage", 2.50),
            ("Chocolate Cake", "Dessert", 3.80),
        ]
        cur.executemany(
            "INSERT INTO food_items (food_name, category, price) VALUES (?, ?, ?)",
            sample_foods,
        )

    # --- Seed feedback (only if empty) ---
    if cur.execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 0:
        sample_feedback = [
            ("Alice Wong", 1, 5, "The chicken rice was tender and very tasty!", "2026-09-28 12:30:00"),
            ("Ben Tan", 2, 4, "Generous portion, soup could be a bit hotter.", "2026-09-28 13:05:00"),
            (None, 3, 3, "Fried rice was okay, slightly oily for my taste.", "2026-09-29 12:45:00"),
            ("Cathy Lee", 4, 5, "Iced lemon tea is refreshing and affordable.", "2026-09-29 15:20:00"),
            ("David Chen", 5, 2, "Cake was dry, seemed not fresh today.", "2026-09-30 14:10:00"),
            (None, 1, 4, "Good value for money, will come again.", "2026-10-01 12:55:00"),
        ]
        cur.executemany(
            """
            INSERT INTO feedback (student_name, food_id, rating, comment, submitted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            sample_feedback,
        )

    conn.commit()
    conn.close()


# ------------------------------------------------------------
# Page route (renders the HTML page)
# ------------------------------------------------------------
@app.route("/")
def index():
    """Serve the main dashboard page, passing the student name for the title."""
    return render_template("index.html", student_name=STUDENT_FULL_NAME)


# ------------------------------------------------------------
# API endpoints (return JSON for JavaScript)
# ------------------------------------------------------------
@app.route("/api/food-items", methods=["GET"])
def get_food_items():
    """Return the list of available food items for the dropdown menu."""
    try:
        conn = get_db_connection()
        rows = conn.execute(
            "SELECT food_id, food_name, category, price FROM food_items ORDER BY food_name"
        ).fetchall()
        conn.close()
        return jsonify({"success": True, "food_items": [dict(r) for r in rows]})
    except Exception as e:
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500


@app.route("/api/feedback", methods=["POST"])
def submit_feedback():
    """
    Receive feedback from the browser, validate it on the server side,
    and store it in SQLite using a parameterised (safe) SQL query.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"success": False, "message": "Invalid request body."}), 400

    food_id = data.get("food_id")
    rating = data.get("rating")
    student_name = (data.get("student_name") or "").strip()
    comment = (data.get("comment") or "").strip()

    # --- Server-side validation ---
    try:
        food_id = int(food_id)
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Please select a food item."}), 400

    try:
        rating = int(rating)
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Please provide a rating."}), 400

    if not (1 <= rating <= 5):
        return jsonify({"success": False, "message": "Rating must be between 1 and 5."}), 400

    if not student_name:
        student_name = None      # optional field
    if not comment:
        comment = None           # optional field

    submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        conn = get_db_connection()
        # Check the food item actually exists (foreign key safety)
        food = conn.execute(
            "SELECT food_id FROM food_items WHERE food_id = ?", (food_id,)
        ).fetchone()
        if food is None:
            conn.close()
            return jsonify({"success": False, "message": "Selected food item does not exist."}), 400

        conn.execute(
            """
            INSERT INTO feedback (student_name, food_id, rating, comment, submitted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (student_name, food_id, rating, comment, submitted_at),
        )
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Thank you! Your feedback has been submitted."})
    except Exception as e:
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500


@app.route("/api/feedback", methods=["GET"])
def get_feedback():
    """Return all feedback records joined with the food item names."""
    try:
        conn = get_db_connection()
        rows = conn.execute(
            """
            SELECT f.feedback_id,
                   COALESCE(f.student_name, 'Anonymous') AS student_name,
                   fi.food_name,
                   f.rating,
                   f.comment,
                   f.submitted_at
            FROM feedback f
            JOIN food_items fi ON f.food_id = fi.food_id
            ORDER BY f.submitted_at DESC
            """
        ).fetchall()
        conn.close()
        return jsonify({"success": True, "feedback": [dict(r) for r in rows]})
    except Exception as e:
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Calculate and return the dashboard summary statistics."""
    try:
        conn = get_db_connection()

        total_feedback = conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]

        avg_rating = 0
        if total_feedback > 0:
            avg_rating = round(
                conn.execute("SELECT AVG(rating) FROM feedback").fetchone()[0], 2
            )

        positive = conn.execute(
            "SELECT COUNT(*) FROM feedback WHERE rating >= 4"
        ).fetchone()[0]
        neutral = conn.execute(
            "SELECT COUNT(*) FROM feedback WHERE rating = 3"
        ).fetchone()[0]
        negative = conn.execute(
            "SELECT COUNT(*) FROM feedback WHERE rating <= 2"
        ).fetchone()[0]

        rating_distribution = {str(i): 0 for i in range(1, 6)}
        for row in conn.execute(
            "SELECT rating, COUNT(*) AS cnt FROM feedback GROUP BY rating"
        ).fetchall():
            rating_distribution[str(row["rating"])] = row["cnt"]

        conn.close()

        return jsonify(
            {
                "success": True,
                "stats": {
                    "total_feedback": total_feedback,
                    "average_rating": avg_rating,
                    "positive": positive,
                    "neutral": neutral,
                    "negative": negative,
                    "rating_distribution": rating_distribution,
                },
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500


# ------------------------------------------------------------
# Start the app
# ------------------------------------------------------------
if __name__ == "__main__":
    init_db()          # create tables + sample data on first run
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
