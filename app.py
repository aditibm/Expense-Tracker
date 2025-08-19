from flask import Flask, request, jsonify, render_template, g
import sqlite3
from datetime import datetime

DB_PATH = "expenses.db"

app = Flask(__name__)

# ---------- DB Helpers ----------
def get_db():
    db = getattr(g, "_db", None)
    if db is None:
        db = g._db = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, "_db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.execute('''CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    amount REAL NOT NULL,
                    date TEXT NOT NULL,
                    description TEXT
                 )''')
    db.commit()

with app.app_context():
    init_db()

# ---------- Pages ----------
@app.route("/")
def index():
    return render_template("index.html")

# ---------- APIs ----------
@app.route("/api/add", methods=["POST"])
def api_add():
    data = request.get_json(force=True)
    category = (data.get("category") or "").strip()
    amount = float(data.get("amount") or 0)
    date = (data.get("date") or "").strip() or datetime.today().strftime("%Y-%m-%d")
    description = (data.get("description") or "").strip()

    if not category or amount <= 0:
        return jsonify({"ok": False, "error": "Invalid category or amount"}), 400

    db = get_db()
    db.execute("INSERT INTO expenses (category, amount, date, description) VALUES (?, ?, ?, ?)",
               (category, amount, date, description))
    db.commit()
    return jsonify({"ok": True, "message": "Expense added"})

@app.route("/api/expenses", methods=["GET"])
def api_expenses():
    month = request.args.get("month", "").strip()  # format YYYY-MM
    db = get_db()
    if month:
        rows = db.execute("SELECT * FROM expenses WHERE date LIKE ? ORDER BY date DESC, id DESC",
                          (f"{month}%",)).fetchall()
    else:
        rows = db.execute("SELECT * FROM expenses ORDER BY date DESC, id DESC").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/api/breakdown", methods=["GET"])
def api_breakdown():
    month = request.args.get("month", "").strip()  # optional month filter
    db = get_db()
    if month:
        rows = db.execute("SELECT category, SUM(amount) AS total FROM expenses WHERE date LIKE ? GROUP BY category",
                          (f"{month}%",)).fetchall()
    else:
        rows = db.execute("SELECT category, SUM(amount) AS total FROM expenses GROUP BY category").fetchall()
    return jsonify([{"category": r["category"], "total": r["total"]} for r in rows])

@app.route("/api/summary", methods=["GET"])
def api_summary():
    """Return totals: overall/month, highest, lowest"""
    month = request.args.get("month", "").strip()
    db = get_db()
    if month:
        total = db.execute("SELECT SUM(amount) AS s FROM expenses WHERE date LIKE ?", (f"{month}%",)).fetchone()["s"]
        highest = db.execute("SELECT * FROM expenses WHERE date LIKE ? ORDER BY amount DESC LIMIT 1", (f"{month}%",)).fetchone()
        lowest = db.execute("SELECT * FROM expenses WHERE date LIKE ? ORDER BY amount ASC LIMIT 1", (f"{month}%",)).fetchone()
    else:
        total = db.execute("SELECT SUM(amount) AS s FROM expenses").fetchone()["s"]
        highest = db.execute("SELECT * FROM expenses ORDER BY amount DESC LIMIT 1").fetchone()
        lowest = db.execute("SELECT * FROM expenses ORDER BY amount ASC LIMIT 1").fetchone()

    def row_to_obj(r):
        if not r: return None
        return {"id": r["id"], "category": r["category"], "amount": r["amount"], "date": r["date"], "description": r["description"]}

    return jsonify({
        "total": total or 0,
        "highest": row_to_obj(highest),
        "lowest": row_to_obj(lowest)
    })

@app.route("/api/delete/<int:exp_id>", methods=["DELETE"])
def api_delete(exp_id):
    db = get_db()
    cur = db.execute("DELETE FROM expenses WHERE id = ?", (exp_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"ok": False, "error": "Not found"}), 404
    return jsonify({"ok": True, "message": "Deleted"})

@app.route("/api/update/<int:exp_id>", methods=["PUT"])
def api_update(exp_id):
    data = request.get_json(force=True)
    category = (data.get("category") or "").strip()
    amount = data.get("amount")
    date = (data.get("date") or "").strip()
    description = (data.get("description") or "").strip()

    sets, vals = [], []
    if category: sets.append("category = ?"); vals.append(category)
    if amount is not None: sets.append("amount = ?"); vals.append(float(amount))
    if date: sets.append("date = ?"); vals.append(date)
    sets.append("description = ?"); vals.append(description)
    vals.append(exp_id)

    if not sets:
        return jsonify({"ok": False, "error": "No fields to update"}), 400

    db = get_db()
    db.execute(f"UPDATE expenses SET {', '.join(sets)} WHERE id = ?", vals)
    db.commit()
    return jsonify({"ok": True, "message": "Updated"})

if __name__ == "__main__":
    app.run(debug=True)
