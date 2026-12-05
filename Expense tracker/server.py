import functools
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta

DB_PATH = "todostore.db"

# Purani DB mein jo columns nahi hain wo init_db() khud add kar dega,
# so purana data safe rahega, no stress.
EXTRA_COLUMNS = {
    "is_completed": "INTEGER DEFAULT 0",
    "due_date": "TEXT",                       # YYYY-MM-DD
    "priority": "INTEGER DEFAULT 2",          # 1 low, 2 medium, 3 high
    "category": "TEXT DEFAULT 'General'",
    "completed_at": "TEXT",                   # YYYY-MM-DD HH:MM:SS
}

# sort options whitelist (user input seedha SQL mein nahi jaata, sus hoga warna)
SORT_OPTIONS = {
    "due_date": "is_completed ASC, due_date IS NULL, due_date ASC, priority DESC",
    "priority": "is_completed ASC, priority DESC, due_date IS NULL, due_date ASC",
    "newest": "id DESC",
    "title": "title COLLATE NOCASE ASC",
}


class DBError(Exception):
    """Jab DB ka mood off ho jaye (sqlite3 ka koi bhi error)."""


def safe_db(func):
    """Decorator: sqlite3 error aaya to DBError mein wrap kar do, no cap."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except sqlite3.Error as e:
            raise DBError(f"{func.__name__} fumbled the bag: {e}") from e
    return wrapper


@contextmanager
def db():
    """Connection do: commit/rollback aur close khud handle hoga."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------- Setup ----------

@safe_db
def init_db():
    with db() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS TODOS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                is_completed INTEGER DEFAULT 0,
                due_date TEXT,
                priority INTEGER DEFAULT 2,
                category TEXT DEFAULT 'General',
                completed_at TEXT
            )
        """)

        # Migration: jo column missing hai wo add kar do
        existing = [row[1] for row in c.execute("PRAGMA table_info(TODOS)")]
        for col, definition in EXTRA_COLUMNS.items():
            if col not in existing:
                c.execute(f"ALTER TABLE TODOS ADD COLUMN {col} {definition}")

        # Index: tasks zyada ho jaye tab bhi queries fast rahengi
        c.execute("CREATE INDEX IF NOT EXISTS idx_todos_done ON TODOS(is_completed)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_todos_due ON TODOS(due_date)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_todos_category ON TODOS(category)")


# ---------- Create / Read ----------

@safe_db
def add_task(title, desc="", due_date=None, priority=2, category="General"):
    with db() as c:
        c.execute(
            """INSERT INTO TODOS (date, title, description, due_date, priority, category)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (now_str(), title, desc, due_date, priority, category),
        )


@safe_db
def get_task(task_id):
    with db() as c:
        row = c.execute("SELECT * FROM TODOS WHERE id = ?", (task_id,)).fetchone()
        return dict(row) if row else None


@safe_db
def list_tasks(search=None, category=None, priority=None, done=None,
               due=None, sort="due_date", limit=50, offset=0):
    """Ek hi function, saare filters. due: 'today' | 'overdue' | 'upcoming'."""
    where, params = [], []

    if search:
        where.append("(title LIKE ? OR description LIKE ?)")
        like = f"%{search}%"
        params += [like, like]
    if category:
        where.append("category = ? COLLATE NOCASE")
        params.append(category)
    if priority is not None:
        where.append("priority = ?")
        params.append(priority)
    if done is not None:
        where.append("is_completed = ?")
        params.append(1 if done else 0)

    today = date.today().isoformat()
    if due == "today":
        where.append("due_date = ?")
        params.append(today)
    elif due == "overdue":
        where.append("due_date < ? AND is_completed = 0")
        params.append(today)
    elif due == "upcoming":
        where.append("due_date > ?")
        params.append(today)

    sql = "SELECT * FROM TODOS"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += f" ORDER BY {SORT_OPTIONS.get(sort, SORT_OPTIONS['due_date'])}, id DESC"
    sql += " LIMIT ? OFFSET ?"
    params += [limit, offset]

    with db() as c:
        return [dict(r) for r in c.execute(sql, params)]


def list_all_task():
    return list_tasks()


def check_completed():
    return list_tasks(done=True)


@safe_db
def list_categories():
    with db() as c:
        rows = c.execute(
            """SELECT category, COUNT(*) AS total,
                      SUM(CASE WHEN is_completed = 0 THEN 1 ELSE 0 END) AS pending
               FROM TODOS GROUP BY category ORDER BY category COLLATE NOCASE"""
        )
        return [dict(r) for r in rows]


@safe_db
def weekly_summary(days=7):
    since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    today = date.today().isoformat()
    with db() as c:
        done = [
            dict(r) for r in c.execute(
                """SELECT * FROM TODOS
                   WHERE is_completed = 1 AND completed_at >= ?
                   ORDER BY completed_at DESC""",
                (since,),
            )
        ]
        pending = c.execute(
            "SELECT COUNT(*) FROM TODOS WHERE is_completed = 0"
        ).fetchone()[0]
        overdue = c.execute(
            "SELECT COUNT(*) FROM TODOS WHERE is_completed = 0 AND due_date < ?",
            (today,),
        ).fetchone()[0]
    return {
        "days": days,
        "completed_count": len(done),
        "pending_count": pending,
        "overdue_count": overdue,
        "completed": done,
    }


# ---------- Update / Delete ----------
# Neeche ke functions rowcount return karte hain:
# 1 = task mila aur change hua, 0 = is ID ka task hai hi nahi (ghosted)

@safe_db
def update_task(task_id, title, desc="", due_date=None, priority=2, category="General"):
    with db() as c:
        return c.execute(
            """UPDATE TODOS
               SET title = ?, description = ?, due_date = ?, priority = ?, category = ?
               WHERE id = ?""",
            (title, desc, due_date, priority, category, task_id),
        ).rowcount


@safe_db
def mark_completed_task(task_id):
    with db() as c:
        return c.execute(
            "UPDATE TODOS SET is_completed = 1, completed_at = ? WHERE id = ?",
            (now_str(), task_id),
        ).rowcount


@safe_db
def reopen_task(task_id):
    """Galti se complete ho gaya? Wapas pending kar do."""
    with db() as c:
        return c.execute(
            "UPDATE TODOS SET is_completed = 0, completed_at = NULL WHERE id = ?",
            (task_id,),
        ).rowcount


@safe_db
def delete_task(task_id):
    with db() as c:
        return c.execute("DELETE FROM TODOS WHERE id = ?", (task_id,)).rowcount
