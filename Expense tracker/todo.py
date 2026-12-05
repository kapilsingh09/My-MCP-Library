import os
import sqlite3
from datetime import datetime

os.system("")  # Windows terminal mein ANSI colors enable karne ke liye

# Claude Code style colors
ORANGE = "\033[38;5;173m"
GREEN = "\033[38;5;71m"
RED = "\033[38;5;167m"
GRAY = "\033[38;5;244m"
BOLD = "\033[1m"
DIM = "\033[2m"
STRIKE = "\033[9m"
RESET = "\033[0m"

DB_PATH = 'mytodos.db'
LINE = f"{GRAY}{'─' * 60}{RESET}"


def init_db():
    '''Initialize the database and create the todos table if it doesn't exist.'''
    with sqlite3.connect(DB_PATH) as c:
        c.execute('''
            CREATE TABLE IF NOT EXISTS TODOS (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                is_completed INTEGER DEFAULT 0
            );
        ''')


init_db()


# ---------- DB functions ----------

def add_task(date, title, desc):
    with sqlite3.connect(DB_PATH) as c:
        c.execute(
            'INSERT INTO TODOS(date, title, description) VALUES (?, ?, ?)',
            (date, title, desc)
        )


def fetch_tasks(only_completed=False):
    query = "SELECT id, date, title, description, is_completed FROM TODOS"
    if only_completed:
        query += " WHERE is_completed = 1"
    with sqlite3.connect(DB_PATH) as c:
        return c.execute(query).fetchall()


def update_task(id, title, desc):
    with sqlite3.connect(DB_PATH) as c:
        c.execute(
            "UPDATE TODOS SET title = ?, description = ? WHERE id = ?",
            (title, desc, id)
        )


def mark_completed_task(id):
    with sqlite3.connect(DB_PATH) as c:
        c.execute('UPDATE TODOS SET is_completed = 1 WHERE id = ?', (id,))


def delete_task(id):
    with sqlite3.connect(DB_PATH) as c:
        c.execute('DELETE FROM TODOS WHERE id = ?', (id,))


# ---------- UI helpers (Claude Code style) ----------

def say(msg, color=ORANGE):
    print(f"\n{color}●{RESET} {msg}")


def sub(msg):
    print(f"  {GRAY}⎿{RESET}  {msg}")


def ask(label):
    return input(f"  {GRAY}⎿{RESET}  {label}{GRAY}›{RESET} ").strip()


def show_tasks(rows, title):
    if not rows:
        say(f"{BOLD}{title}{RESET}")
        sub(f"{DIM}No tasks found{RESET}")
        return False

    say(f"{BOLD}{title}{RESET} {GRAY}({len(rows)}){RESET}")
    for r in rows:
        tid, time, name, desc, done = r
        if done == 1:
            sub(f"{GREEN}☒{RESET} {GRAY}{tid}.{RESET} {STRIKE}{DIM}{name}{RESET}  {GRAY}· {time}{RESET}")
        else:
            sub(f"☐ {ORANGE}{tid}.{RESET} {BOLD}{name}{RESET}  {GRAY}· {time}{RESET}")
        if desc:
            print(f"        {GRAY}{desc}{RESET}")
    return True


def show_header():
    print(f"\n{ORANGE}╭{'─' * 52}╮{RESET}")
    print(f"{ORANGE}│{RESET} {ORANGE}✻{RESET} {BOLD}Welcome to Todo CLI{RESET}{' ' * 30}{ORANGE}│{RESET}")
    print(f"{ORANGE}│{RESET}{' ' * 52}{ORANGE}│{RESET}")
    print(f"{ORANGE}│{RESET}   {GRAY}type a number to run a command{RESET}{' ' * 19}{ORANGE}│{RESET}")
    print(f"{ORANGE}╰{'─' * 52}╯{RESET}")


def show_menu():
    print()
    print(f"  {ORANGE}1{RESET}  add        {GRAY}Add new task{RESET}")
    print(f"  {ORANGE}2{RESET}  list       {GRAY}View all tasks{RESET}")
    print(f"  {ORANGE}3{RESET}  done       {GRAY}View completed tasks{RESET}")
    print(f"  {ORANGE}4{RESET}  complete   {GRAY}Mark task as completed{RESET}")
    print(f"  {ORANGE}5{RESET}  update     {GRAY}Update a task{RESET}")
    print(f"  {ORANGE}6{RESET}  delete     {GRAY}Delete a task{RESET}")
    print(f"  {ORANGE}7{RESET}  exit       {GRAY}Quit{RESET}")
    print()


def prompt():
    print(LINE)
    choice = input(f"{BOLD}>{RESET} ").strip()
    print(LINE)
    return choice


# ---------- Main loop ----------

show_header()

while True:
    show_menu()
    choice = prompt()

    if choice == '1':
        say("Add new task")
        title = ask("Title ")
        desc = ask("Description ")
        add_task(date=datetime.now().strftime("%I:%M %p"), title=title, desc=desc)
        say("Task added", GREEN)

    elif choice == '2':
        show_tasks(fetch_tasks(), "Todos")

    elif choice == '3':
        show_tasks(fetch_tasks(only_completed=True), "Completed")

    elif choice == '4':
        if show_tasks(fetch_tasks(), "Todos"):
            task_id = ask("ID to complete ")
            mark_completed_task(id=task_id)
            say("Task marked as completed", GREEN)

    elif choice == '5':
        if show_tasks(fetch_tasks(), "Todos"):
            task_id = ask("ID to update ")
            title = ask("New title ")
            desc = ask("New description ")
            update_task(id=task_id, title=title, desc=desc)
            say("Task updated", GREEN)

    elif choice == '6':
        if show_tasks(fetch_tasks(), "Todos"):
            task_id = ask("ID to delete ")
            delete_task(id=task_id)
            say("Task deleted", RED)

    elif choice == '7':
        say("Bye! Have a productive day 👋")
        print()
        break

    else:
        say("Invalid choice, enter a number between 1 and 7", RED)
