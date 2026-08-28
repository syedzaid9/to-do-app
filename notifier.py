import time
import threading
from plyer import notification
try:
    import winsound  # Windows only for sound support
except ImportError:
    winsound = None

def start_notification_thread(db):
    def check_reminders():
        while True:
            try:
                pending = db.get_pending_reminders()
                for task in pending:
                    notification.notify(
                        title="Task Reminder! 🔔",
                        message=f"Time to: {task[1]}\nPriority: {task[3]}",
                        app_name="To-Do App",
                        timeout=10
                    )
                    if winsound:
                        winsound.Beep(1000, 500)
                    db.mark_notified(task[0])
            except Exception as e:
                print(f"Notification Error: {e}")
            
            time.sleep(30)  # Check every 30 seconds

    thread = threading.Thread(target=check_reminders, daemon=True)
    thread.start()
