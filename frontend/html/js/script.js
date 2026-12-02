/* ============================================================
   Student Feedback Dashboard - Frontend JavaScript
   Handles: form validation, API calls, charts, table updates
   ============================================================ */

"use strict";

// ---------- Global chart instances (so we can update them later) ----------
let barChart = null;
let doughnutChart = null;

// ============================================================
// Helper functions
// ============================================================
function setError(elementId, message) {
    const el = document.getElementById(elementId);
    el.textContent = message || "";
}

function showFormMessage(type, text) {
    const box = document.getElementById("form-message");
    box.className = "form-message " + type;
    box.textContent = text;
}

function hideFormMessage() {
    const box = document.getElementById("form-message");
    box.className = "form-message hidden";
    box.textContent = "";
}

// Classify a rating: 4-5 positive, 3 neutral, 1-2 negative
function sentimentOf(rating) {
    if (rating >= 4) return "positive";
    if (rating === 3) return "neutral";
    return "negative";
}

// ============================================================
// 1. Load food items into the dropdown (GET /api/food-items)
// ============================================================
async function loadFoodItems() {
    try {
        const response = await fetch("/api/food-items");
        const data = await response.json();

        if (!data.success) throw new Error(data.message);

        const select = document.getElementById("food-select");
        select.innerHTML = '<option value="">-- Please select a food item --</option>';

        data.food_items.forEach((food) => {
            const option = document.createElement("option");
            option.value = food.food_id;
            option.textContent = `${food.food_name} (${food.category}) — RM ${food.price.toFixed(2)}`;
            select.appendChild(option);
        });
    } catch (err) {
        console.error("Failed to load food items:", err);
        document.getElementById("food-select").innerHTML =
            '<option value="">Failed to load food items</option>';
    }
}

// ============================================================
// 2. Handle feedback form submission
//    (client-side validation first, then POST /api/feedback)
// ============================================================
function validateForm() {
    let valid = true;

    // Food item is required
    const foodId = document.getElementById("food-select").value;
    if (!foodId) {
        setError("error-food", "Please select a food item.");
        valid = false;
    } else {
        setError("error-food", "");
    }

    // Rating is required
    const ratingChecked = document.querySelector('input[name="rating"]:checked');
    if (!ratingChecked) {
        setError("error-rating", "Please select a satisfaction rating (1–5).");
        valid = false;
    } else {
        setError("error-rating", "");
    }

    return valid;
}

async function submitFeedback(event) {
    event.preventDefault();   // stop the browser from reloading the page
    hideFormMessage();

    // --- Step 1: JavaScript validation ---
    if (!validateForm()) {
        showFormMessage("error", "Please correct the highlighted fields before submitting.");
        return;
    }

    // --- Step 2: Collect form data ---
    const payload = {
        student_name: document.getElementById("student-name").value.trim(),
        food_id: parseInt(document.getElementById("food-select").value, 10),
        rating: parseInt(document.querySelector('input[name="rating"]:checked').value, 10),
        comment: document.getElementById("comment").value.trim(),
    };

    // --- Step 3: Send to the Python backend ---
    const submitBtn = document.getElementById("submit-btn");
    submitBtn.disabled = true;
    submitBtn.textContent = "Submitting...";

    try {
        const response = await fetch("/api/feedback", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const data = await response.json();

        if (data.success) {
            showFormMessage("success", data.message);
            document.getElementById("feedback-form").reset();
            setError("error-food", "");
            setError("error-rating", "");
            // --- Step 4: refresh all dashboard data ---
            await refreshDashboard();
        } else {
            showFormMessage("error", data.message || "Submission failed. Please try again.");
        }
    } catch (err) {
        console.error("Submission error:", err);
        showFormMessage("error", "Cannot reach the server. Is the Flask app running?");
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Submit Feedback";
    }
}

// ============================================================
// 3. Load dashboard statistics (GET /api/stats)
// ============================================================
async function loadStats() {
    try {
        const response = await fetch("/api/stats");
        const data = await response.json();
        if (!data.success) throw new Error(data.message);

        const s = data.stats;
        document.getElementById("stat-total").textContent = s.total_feedback;
        document.getElementById("stat-avg").textContent = s.average_rating.toFixed(2) + " / 5";
        document.getElementById("stat-positive").textContent = s.positive;
        document.getElementById("stat-negative").textContent = s.negative;

        updateCharts(s);
    } catch (err) {
        console.error("Failed to load stats:", err);
    }
}

// ============================================================
// 4. Load feedback records into the table (GET /api/feedback)
// ============================================================
async function loadFeedbackTable() {
    const tbody = document.querySelector("#feedback-table tbody");
    try {
        const response = await fetch("/api/feedback");
        const data = await response.json();
        if (!data.success) throw new Error(data.message);

        tbody.innerHTML = "";

        if (data.feedback.length === 0) {
            tbody.innerHTML =
                '<tr><td colspan="6" class="loading-cell">No feedback yet. Be the first to submit!</td></tr>';
            return;
        }

        data.feedback.forEach((row, index) => {
            const tr = document.createElement("tr");

            const sentiment = sentimentOf(row.rating);
            const stars = "★".repeat(row.rating) + "☆".repeat(5 - row.rating);

            tr.innerHTML = `
                <td>${index + 1}</td>
                <td>${row.submitted_at}</td>
                <td>${row.food_name}</td>
                <td>${row.student_name}</td>
                <td><span class="badge ${sentiment}">${stars} ${row.rating}</span></td>
                <td>${row.comment ? row.comment : "<em style='color:#94a3b8'>—</em>"}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        console.error("Failed to load feedback:", err);
        tbody.innerHTML =
            '<tr><td colspan="6" class="loading-cell">Failed to load records.</td></tr>';
    }
}

// ============================================================
// 5. Chart.js visualisation (created once, updated afterwards)
// ============================================================
function updateCharts(stats) {
    const dist = stats.rating_distribution;   // {"1": n, ..., "5": n}

    // ----- Bar chart: rating distribution -----
    const barCtx = document.getElementById("barChart");
    if (barChart) {
        barChart.data.datasets[0].data = [dist["1"], dist["2"], dist["3"], dist["4"], dist["5"]];
        barChart.update();
    } else {
        barChart = new Chart(barCtx, {
            type: "bar",
            data: {
                labels: ["1 ★", "2 ★", "3 ★", "4 ★", "5 ★"],
                datasets: [{
                    label: "Number of Feedback",
                    data: [dist["1"], dist["2"], dist["3"], dist["4"], dist["5"]],
                    backgroundColor: [
                        "#dc2626", "#f97316", "#f59e0b", "#60a5fa", "#1d4ed8"
                    ],
                    borderRadius: 6,
                    maxBarThickness: 60,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { stepSize: 1, precision: 0 },
                        grid: { color: "#e2e8f0" },
                    },
                    x: { grid: { display: false } },
                },
            },
        });
    }

    // ----- Doughnut chart: sentiment proportion -----
    const doughnutCtx = document.getElementById("doughnutChart");
    const sentimentData = [stats.positive, stats.neutral, stats.negative];
    if (doughnutChart) {
        doughnutChart.data.datasets[0].data = sentimentData;
        doughnutChart.update();
    } else {
        doughnutChart = new Chart(doughnutCtx, {
            type: "doughnut",
            data: {
                labels: ["Positive (4–5 ★)", "Neutral (3 ★)", "Negative (1–2 ★)"],
                datasets: [{
                    data: sentimentData,
                    backgroundColor: ["#16a34a", "#f59e0b", "#dc2626"],
                    borderWidth: 2,
                    borderColor: "#ffffff",
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: "bottom" },
                },
            },
        });
    }
}

// ============================================================
// 6. Refresh everything (called on page load and after submit)
// ============================================================
async function refreshDashboard() {
    await Promise.all([loadStats(), loadFeedbackTable()]);
}

// ============================================================
// Page initialisation
// ============================================================
document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("feedback-form").addEventListener("submit", submitFeedback);

    document.getElementById("reset-btn").addEventListener("click", () => {
        setError("error-food", "");
        setError("error-rating", "");
        hideFormMessage();
    });

    loadFoodItems();
    refreshDashboard();
});
