"""
Student Feedback Dashboard - MIS2001 Assignment
Flask REST API backend (PostgreSQL version).

This file only provides REST API endpoints for the frontend.
Database tables and sample data are created by database/init.sql.
"""

import os
from datetime import datetime

import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, jsonify, request

# Database connection is read from the environment; no password is hardcoded.
DATABASE_URL = os.environ.get("DATABASE_URL")

app = Flask(__name__)


def get_db_connection():
    """
    Open a PostgreSQL connection.
    Docker Compose supplies independent POSTGRES_* variables. Using them
    directly avoids URL-encoding problems when a password contains special
    characters. DATABASE_URL is kept as a fallback for other environments.
    """
    user = os.environ.get("POSTGRES_USER")
    password = os.environ.get("POSTGRES_PASSWORD")
    dbname = os.environ.get("POSTGRES_DB")
    if user and password and dbname:
        return psycopg2.connect(
            dbname=dbname,
            user=user,
            password=password,
            host=os.environ.get("POSTGRES_HOST", "db"),
            port=os.environ.get("POSTGRES_PORT", "5432"),
        )
    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL environment variable is required, e.g. "
            "postgresql://user:password@db:5432/campus_eats"
        )
    return psycopg2.connect(DATABASE_URL)


def close_db(conn, cur):
    """Close the cursor and connection if they were opened."""
    if cur is not None:
        cur.close()
    if conn is not None:
        conn.close()


# ------------------------------------------------------------
# API endpoints (return JSON for JavaScript)
# ------------------------------------------------------------
@app.route("/api/food-items", methods=["GET"])
def get_food_items():
    """Return the list of available food items for the dropdown menu."""
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            "SELECT food_id, food_name, category, price FROM food_items ORDER BY food_name"
        )
        rows = cur.fetchall()
        return jsonify({"success": True, "food_items": [dict(r) for r in rows]})
    except Exception as e:
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500
    finally:
        close_db(conn, cur)


@app.route("/api/feedback", methods=["POST"])
def submit_feedback():
    """
    Receive feedback from the browser, validate it on the server side,
    and store it in PostgreSQL using a parameterised (safe) SQL query.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"success": False, "message": "Invalid request body."}), 400

    food_id = data.get("food_id")
    rating = data.get("rating")
    student_name = (data.get("student_name") or "").strip()
    comment = (data.get("comment") or "").strip()

    # --- Server-side validation (unchanged from the original version) ---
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

    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        # Check the food item actually exists (foreign key safety)
        cur.execute("SELECT food_id FROM food_items WHERE food_id = %s", (food_id,))
        food = cur.fetchone()
        if food is None:
            return (
                jsonify({"success": False, "message": "Selected food item does not exist."}),
                400,
            )

        cur.execute(
            """
            INSERT INTO feedback (student_name, food_id, rating, comment, submitted_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (student_name, food_id, rating, comment, submitted_at),
        )
        conn.commit()
        return jsonify(
            {"success": True, "message": "Thank you! Your feedback has been submitted."}
        )
    except Exception as e:
        if conn is not None:
            conn.rollback()
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500
    finally:
        close_db(conn, cur)


@app.route("/api/feedback", methods=["GET"])
def get_feedback():
    """Return all feedback records joined with the food item names."""
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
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
        )
        rows = cur.fetchall()
        return jsonify({"success": True, "feedback": [dict(r) for r in rows]})
    except Exception as e:
        return jsonify({"success": False, "message": f"Database error: {e}"}), 500
    finally:
        close_db(conn, cur)


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Calculate and return the dashboard summary statistics."""
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute("SELECT COUNT(*) AS total FROM feedback")
        total_feedback = cur.fetchone()["total"]

        avg_rating = 0
        if total_feedback > 0:
            # PostgreSQL AVG() returns Decimal; cast to float for jsonify.
            cur.execute("SELECT AVG(rating) AS avg_rating FROM feedback")
            avg_value = cur.fetchone()["avg_rating"]
            avg_rating = round(float(avg_value), 2)

        cur.execute("SELECT COUNT(*) AS cnt FROM feedback WHERE rating >= 4")
        positive = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM feedback WHERE rating = 3")
        neutral = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM feedback WHERE rating <= 2")
        negative = cur.fetchone()["cnt"]

        rating_distribution = {str(i): 0 for i in range(1, 6)}
        cur.execute("SELECT rating, COUNT(*) AS cnt FROM feedback GROUP BY rating")
        for row in cur.fetchall():
            rating_distribution[str(row["rating"])] = row["cnt"]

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
    finally:
        close_db(conn, cur)


# ------------------------------------------------------------
# Start the app
# ------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
