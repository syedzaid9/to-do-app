import sqlite3
from datetime import datetime

class TodoDB:
    def __init__(self, db_name="tasks.db"):
        # check_same_thread=False is required for the notifier thread to access the DB
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.create_table()

    def create_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    due_date TEXT,
                    priority TEXT,
                    completed INTEGER DEFAULT 0,
                    notified INTEGER DEFAULT 0
                )
            """)

    def add_task(self, title, due_date, priority):
        with self.conn:
            self.conn.execute("INSERT INTO tasks (title, due_date, priority) VALUES (?, ?, ?)",
                             (title, due_date, priority))

    def get_all_tasks(self, search_query=""):
        cursor = self.conn.cursor()
        if search_query:
            cursor.execute("SELECT * FROM tasks WHERE title LIKE ? ORDER BY due_date ASC", ('%' + search_query + '%',))
        else:
            cursor.execute("SELECT * FROM tasks ORDER BY due_date ASC")
        return cursor.fetchall()

    def toggle_completed(self, task_id, current_status):
        new_status = 0 if current_status else 1
        with self.conn:
            self.conn.execute("UPDATE tasks SET completed = ? WHERE id = ?", (new_status, task_id))

    def delete_task(self, task_id):
        with self.conn:
            self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    def get_pending_reminders(self):
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        cursor = self.conn.cursor()
        # Find tasks that are pending, not yet notified, and reached their due date
        cursor.execute("SELECT * FROM tasks WHERE completed = 0 AND notified = 0 AND due_date <= ?", (now,))
        return cursor.fetchall()

    def mark_notified(self, task_id):
        with self.conn:
            self.conn.execute("UPDATE tasks SET notified = 1 WHERE id = ?", (task_id,))