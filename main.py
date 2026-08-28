import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import csv
import os

from database import TodoDB
from notifier import start_notification_thread

class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Pro Todo - Task Manager")
        self.root.geometry("900x650")
        
        # Initialize Database
        self.db = TodoDB()
        
        # Theme State
        self.dark_mode = False
        
        # UI Styles
        self.style = ttk.Style()
        self.setup_styles()
        
        self.create_widgets()
        self.refresh_list()
        
        # Start Background Notifier
        start_notification_thread(self.db)

    def setup_styles(self):
        self.style.theme_use("clam")
        self.bg_color = "#f0f0f0"
        self.fg_color = "#333333"
        self.root.configure(bg=self.bg_color)

    def create_widgets(self):
        # --- Top Header ---
        header_frame = tk.Frame(self.root, bg="#2c3e50", height=60)
        header_frame.pack(fill="x", side="top")
        
        tk.Label(header_frame, text="📋 My Smart To-Do", font=("Helvetica", 18, "bold"), 
                 fg="white", bg="#2c3e50").pack(side="left", padx=20, pady=10)

        self.theme_btn = tk.Button(header_frame, text="🌙 Dark Mode", command=self.toggle_theme,
                                   bg="#34495e", fg="white", relief="flat")
        self.theme_btn.pack(side="right", padx=20)

        # --- Main Layout ---
        main_container = tk.Frame(self.root, bg=self.bg_color)
        main_container.pack(fill="both", expand=True, padx=20, pady=10)

        # --- Left Panel: Controls ---
        control_panel = tk.Frame(main_container, bg=self.bg_color)
        control_panel.pack(side="left", fill="y", padx=(0, 20))

        tk.Label(control_panel, text="New Task", font=("Helvetica", 12, "bold"), bg=self.bg_color).pack(anchor="w")
        self.task_entry = ttk.Entry(control_panel, width=30)
        self.task_entry.pack(pady=5)

        tk.Label(control_panel, text="Due (YYYY-MM-DD HH:MM)", font=("Helvetica", 10), bg=self.bg_color).pack(anchor="w")
        self.due_entry = ttk.Entry(control_panel, width=30)
        self.due_entry.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.due_entry.pack(pady=5)

        tk.Label(control_panel, text="Priority", font=("Helvetica", 10), bg=self.bg_color).pack(anchor="w")
        self.priority_cb = ttk.Combobox(control_panel, values=["Low", "Medium", "High"], state="readonly")
        self.priority_cb.current(1)
        self.priority_cb.pack(pady=5, fill="x")

        tk.Button(control_panel, text="➕ Add Task", bg="#27ae60", fg="white", 
                  font=("Helvetica", 10, "bold"), command=self.add_task).pack(fill="x", pady=10)
        
        tk.Frame(control_panel, height=2, bg="#ddd").pack(fill="x", pady=10)

        tk.Button(control_panel, text="🔄 Mark Completed", command=self.mark_done).pack(fill="x", pady=2)
        tk.Button(control_panel, text="✏️ Edit Task", command=self.edit_task).pack(fill="x", pady=2)
        tk.Button(control_panel, text="🗑️ Delete Task", bg="#e74c3c", fg="white", command=self.delete_task).pack(fill="x", pady=2)
        
        tk.Label(control_panel, text="Data Tools", font=("Helvetica", 10, "bold"), bg=self.bg_color).pack(anchor="w", pady=(20,0))
        tk.Button(control_panel, text="📥 Export CSV", command=self.export_csv).pack(fill="x", pady=2)
        tk.Button(control_panel, text="📤 Import CSV", command=self.import_csv).pack(fill="x", pady=2)

        # --- Right Panel: Search & List ---
        list_panel = tk.Frame(main_container, bg=self.bg_color)
        list_panel.pack(side="right", fill="both", expand=True)

        search_frame = tk.Frame(list_panel, bg=self.bg_color)
        search_frame.pack(fill="x", pady=(0, 10))
        tk.Label(search_frame, text="🔍 Search:", bg=self.bg_color).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.refresh_list())
        ttk.Entry(search_frame, textvariable=self.search_var).pack(side="left", fill="x", expand=True, padx=5)

        # --- Treeview Task List ---
        columns = ("id", "title", "due", "priority", "status")
        self.tree = ttk.Treeview(list_panel, columns=columns, show="headings")
        self.tree.heading("id", text="ID")
        self.tree.heading("title", text="Task Description")
        self.tree.heading("due", text="Due Date & Time")
        self.tree.heading("priority", text="Priority")
        self.tree.heading("status", text="Status")
        
        self.tree.column("id", width=30, anchor="center")
        self.tree.column("title", width=250)
        self.tree.column("due", width=150, anchor="center")
        self.tree.column("priority", width=80, anchor="center")
        self.tree.column("status", width=100, anchor="center")

        # Scrollbar
        scrollbar = ttk.Scrollbar(list_panel, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Status Bar
        self.status_bar = tk.Label(self.root, text="Ready", bd=1, relief="sunken", anchor="w")
        self.status_bar.pack(side="bottom", fill="x")

        # Row Colors
        self.tree.tag_configure("overdue", foreground="red")
        self.tree.tag_configure("completed", foreground="gray")

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        if self.dark_mode:
            self.bg_color = "#2c3e50"
            self.fg_color = "#ecf0f1"
            self.theme_btn.config(text="☀️ Light Mode")
        else:
            self.bg_color = "#f0f0f0"
            self.fg_color = "#333333"
            self.theme_btn.config(text="🌙 Dark Mode")
        
        self.root.configure(bg=self.bg_color)
        self.refresh_list()

    def refresh_list(self):
        """Clears and re-populates the task list."""
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        search = self.search_var.get()
        tasks = self.db.get_all_tasks(search_query=search)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        for t in tasks:
            tid, title, due, prio, done, notified = t
            status = "✅ Done" if done else "⏳ Pending"
            tags = ()
            if done:
                tags = ("completed",)
            elif due and due < now:
                tags = ("overdue",)
                
            self.tree.insert("", "end", values=(tid, title, due, prio, status), tags=tags)
        
        self.status_bar.config(text=f"Total Tasks: {len(tasks)}")

    def add_task(self):
        title = self.task_entry.get()
        due = self.due_entry.get()
        prio = self.priority_cb.get()
        
        if not title:
            messagebox.showwarning("Input Error", "Please enter a task description.")
            return
        
        try:
            # Basic format validation
            datetime.strptime(due, "%Y-%m-%d %H:%M")
            self.db.add_task(title, due, prio)
            self.task_entry.delete(0, tk.END)
            self.refresh_list()
        except ValueError:
            messagebox.showerror("Format Error", "Use YYYY-MM-DD HH:MM for date.")

    def mark_done(self):
        selected = self.tree.selection()
        if not selected: return
        
        for item in selected:
            values = self.tree.item(item, "values")
            task_id = values[0]
            status_text = values[4]
            current_status = 1 if "Done" in status_text else 0
            self.db.toggle_completed(task_id, current_status)
            
        self.refresh_list()

    def delete_task(self):
        selected = self.tree.selection()
        if not selected: return
        
        if messagebox.askyesno("Confirm", "Delete selected tasks?"):
            for item in selected:
                task_id = self.tree.item(item, "values")[0]
                self.db.delete_task(task_id)
            self.refresh_list()

    def edit_task(self):
        selected = self.tree.selection()
        if not selected: return
        
        item = selected[0]
        values = self.tree.item(item, "values")
        
        # Simple in-place edit using the entry fields
        self.task_entry.delete(0, tk.END)
        self.task_entry.insert(0, values[1])
        self.due_entry.delete(0, tk.END)
        self.due_entry.insert(0, values[2])
        
        # Change add button temporarily
        msg = "Update the fields and delete/add for now or add a custom dialog."
        messagebox.showinfo("Editor", "Values loaded into left panel for modification.")

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not path: return
        
        tasks = self.db.get_all_tasks()
        with open(path, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Title", "Due Date", "Priority", "Completed"])
            writer.writerows(tasks)
        messagebox.showinfo("Success", "Tasks exported successfully!")

    def import_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if not path: return
        
        try:
            with open(path, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.db.add_task(row['Title'], row['Due Date'], row['Priority'])
            self.refresh_list()
            messagebox.showinfo("Success", "Tasks imported successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to import: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = TodoApp(root)
    root.mainloop()
