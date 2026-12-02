-- PostgreSQL schema and sample data for Campus Eats.
-- This file is mounted at /docker-entrypoint-initdb.d/init.sql and runs
-- automatically once, when the PostgreSQL volume is first initialised.
-- The structure and sample data are the same as the original SQLite version.

CREATE TABLE IF NOT EXISTS food_items (
    food_id   SERIAL PRIMARY KEY,
    food_name TEXT NOT NULL,
    category  TEXT NOT NULL,
    price     DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    feedback_id  SERIAL PRIMARY KEY,
    student_name TEXT,
    food_id      INTEGER NOT NULL REFERENCES food_items (food_id),
    rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment      TEXT,
    submitted_at TEXT NOT NULL
);

-- Seed food items only when the table is empty (same guard as the original app).
INSERT INTO food_items (food_name, category, price)
SELECT v.food_name, v.category, v.price
FROM (VALUES
    ('Chicken Rice', 'Main Course', 5.50),
    ('Beef Noodle Soup', 'Main Course', 7.00),
    ('Vegetarian Fried Rice', 'Main Course', 6.00),
    ('Iced Lemon Tea', 'Beverage', 2.50),
    ('Chocolate Cake', 'Dessert', 3.80)
) AS v(food_name, category, price)
WHERE NOT EXISTS (SELECT 1 FROM food_items);

-- Seed feedback only when the table is empty.
INSERT INTO feedback (student_name, food_id, rating, comment, submitted_at)
SELECT v.student_name, v.food_id, v.rating, v.comment, v.submitted_at
FROM (VALUES
    ('Alice Wong'::text, 1, 5, 'The chicken rice was tender and very tasty!'::text, '2026-09-28 12:30:00'::text),
    ('Ben Tan'::text, 2, 4, 'Generous portion, soup could be a bit hotter.'::text, '2026-09-28 13:05:00'::text),
    (NULL::text, 3, 3, 'Fried rice was okay, slightly oily for my taste.'::text, '2026-09-29 12:45:00'::text),
    ('Cathy Lee'::text, 4, 5, 'Iced lemon tea is refreshing and affordable.'::text, '2026-09-29 15:20:00'::text),
    ('David Chen'::text, 5, 2, 'Cake was dry, seemed not fresh today.'::text, '2026-09-30 14:10:00'::text),
    (NULL::text, 1, 4, 'Good value for money, will come again.'::text, '2026-10-01 12:55:00'::text)
) AS v(student_name, food_id, rating, comment, submitted_at)
WHERE NOT EXISTS (SELECT 1 FROM feedback);
