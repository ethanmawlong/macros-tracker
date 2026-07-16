from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import uuid
from datetime import date, timedelta

app = FastAPI(title="Macro Tracker API")
DB_NAME = "macros.db"


class LogCreate(BaseModel):
    food_name: str
    weight_g: float
    protein_100g: float
    carbs_100g: float
    fats_100g: float
    calories_100g: float


# ---------------------------------------------------------------------------
# LOGS
# ---------------------------------------------------------------------------

@app.get("/api/logs/{log_date}")
def get_logs(log_date: str):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM daily_entries WHERE log_date = ?", (log_date,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/api/logs/{log_date}")
def add_log(log_date: str, entry: LogCreate):
    factor   = entry.weight_g / 100.0
    entry_id = str(uuid.uuid4())

    p   = round(entry.protein_100g  * factor, 1)
    c   = round(entry.carbs_100g    * factor, 1)
    f   = round(entry.fats_100g     * factor, 1)
    cal = round(entry.calories_100g * factor, 1)

    conn   = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO daily_entries (id, log_date, food_name, weight_g, protein, carbs, fats, calories)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (entry_id, log_date, entry.food_name, entry.weight_g, p, c, f, cal))

    # Conflict guard on name — requires UNIQUE INDEX on foods.name
    cursor.execute('''
        INSERT OR IGNORE INTO foods (id, name, protein, carbs, fats, calories)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (str(uuid.uuid4()), entry.food_name,
          entry.protein_100g, entry.carbs_100g,
          entry.fats_100g, entry.calories_100g))

    conn.commit()
    conn.close()
    return {"message": "Logged successfully", "id": entry_id}


@app.delete("/api/logs/{entry_id}")
def delete_log(entry_id: str):
    conn   = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM daily_entries WHERE id = ?", (entry_id,))
    conn.commit()
    changes = conn.total_changes
    conn.close()

    if changes == 0:
        raise HTTPException(status_code=404, detail="Entry not found")
    return {"message": "Deleted successfully"}


# ---------------------------------------------------------------------------
# HISTORY  — single endpoint replaces 7 individual /logs/{date} calls
# ---------------------------------------------------------------------------

@app.get("/api/history/7days")
def get_7day_history():
    """
    Returns a dict keyed by ISO date string (last 7 days, today first),
    each value being the list of daily_entries rows for that date.
    Replaces the 7 sequential GET /api/logs/{date} calls the frontend used to make.
    """
    today  = date.today()
    dates  = [str(today - timedelta(days=i)) for i in range(7)]

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    placeholders = ",".join("?" * len(dates))
    cursor.execute(
        f"SELECT * FROM daily_entries WHERE log_date IN ({placeholders}) ORDER BY log_date DESC",
        dates,
    )
    rows = cursor.fetchall()
    conn.close()

    # Group by date, preserving all 7 keys even when a day has no entries
    history: dict = {d: [] for d in dates}
    for row in rows:
        history[row["log_date"]].append(dict(row))

    return history


# ---------------------------------------------------------------------------
# FOOD SEARCH
# ---------------------------------------------------------------------------

@app.get("/api/foods/search/{food_name}")
def search_food(food_name: str):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM foods WHERE name LIKE ? LIMIT 1", (f"%{food_name}%",))
    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)
    raise HTTPException(status_code=404, detail="Food not found in library")


# ---------------------------------------------------------------------------
# SYSTEM / RESET
# ---------------------------------------------------------------------------

@app.delete("/api/logs/today/{log_date}")
def clear_today(log_date: str):
    """
    Deletes only the entries for a specific date — the normal user-facing reset.
    Much safer than wiping everything; scoped to what the UI implies.
    """
    try:
        conn   = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM daily_entries WHERE log_date = ?", (log_date,))
        conn.commit()
        deleted = conn.total_changes
        conn.close()
        return {
            "status":  "success",
            "message": f"Cleared {deleted} entries for {log_date}.",
        }
    except Exception as e:
        print(f"Backend error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/system/clear-all")
def clear_all_data():
    """
    Wipes every row in daily_entries across all dates.
    Foods library is intentionally preserved.
    Intended for dev/admin use — guarded in the UI by a confirmation phrase.
    """
    try:
        conn   = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        existing_tables = {row[0] for row in cursor.fetchall()}

        cleared_any = False
        if "daily_entries" in existing_tables:
            cursor.execute("DELETE FROM daily_entries;")
            cleared_any = True

        conn.commit()
        conn.close()

        return {
            "status":  "success",
            "message": "All daily logs purged." if cleared_any else "Database already empty.",
        }
    except Exception as e:
        print(f"Backend error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
