#!/usr/bin/env python3
"""
To-Do List Application
A command-line task manager that lets you create, update, complete,
delete, search, and persist your to-do items between sessions.

Usage:
    python todo_app.py
"""

import json
import os
from datetime import datetime
from pathlib import Path

DATA_FILE = Path(__file__).parent / "tasks.json"

PRIORITIES = {"1": "High", "2": "Medium", "3": "Low"}


class Task:
    def __init__(self, title, priority="Medium", due_date=None,
                 completed=False, created_at=None, task_id=None):
        self.id = task_id
        self.title = title
        self.priority = priority
        self.due_date = due_date  # string "YYYY-MM-DD" or None
        self.completed = completed
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d %H:%M")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "priority": self.priority,
            "due_date": self.due_date,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @staticmethod
    def from_dict(d):
        return Task(
            title=d["title"],
            priority=d.get("priority", "Medium"),
            due_date=d.get("due_date"),
            completed=d.get("completed", False),
            created_at=d.get("created_at"),
            task_id=d.get("id"),
        )


class ToDoList:
    def __init__(self, filepath=DATA_FILE):
        self.filepath = filepath
        self.tasks = []
        self.next_id = 1
        self.load()

    # ---------- Persistence ----------
    def load(self):
        if self.filepath.exists():
            try:
                with open(self.filepath, "r") as f:
                    data = json.load(f)
                self.tasks = [Task.from_dict(t) for t in data]
                if self.tasks:
                    self.next_id = max(t.id for t in self.tasks) + 1
            except (json.JSONDecodeError, KeyError):
                print("Warning: could not read existing data file. Starting fresh.")
                self.tasks = []

    def save(self):
        with open(self.filepath, "w") as f:
            json.dump([t.to_dict() for t in self.tasks], f, indent=2)

    # ---------- Core operations ----------
    def add_task(self, title, priority="Medium", due_date=None):
        task = Task(title=title, priority=priority, due_date=due_date, task_id=self.next_id)
        self.tasks.append(task)
        self.next_id += 1
        self.save()
        return task

    def get_task(self, task_id):
        for t in self.tasks:
            if t.id == task_id:
                return t
        return None

    def update_task(self, task_id, title=None, priority=None, due_date=None):
        task = self.get_task(task_id)
        if not task:
            return False
        if title:
            task.title = title
        if priority:
            task.priority = priority
        if due_date is not None:
            task.due_date = due_date if due_date != "" else None
        self.save()
        return True

    def delete_task(self, task_id):
        task = self.get_task(task_id)
        if not task:
            return False
        self.tasks.remove(task)
        self.save()
        return True

    def toggle_complete(self, task_id):
        task = self.get_task(task_id)
        if not task:
            return False
        task.completed = not task.completed
        self.save()
        return True

    def search(self, keyword):
        keyword = keyword.lower()
        return [t for t in self.tasks if keyword in t.title.lower()]

    def filtered(self, status="all"):
        if status == "pending":
            return [t for t in self.tasks if not t.completed]
        if status == "completed":
            return [t for t in self.tasks if t.completed]
        return self.tasks

    def sorted_tasks(self, tasks, by="priority"):
        priority_rank = {"High": 0, "Medium": 1, "Low": 2}
        if by == "priority":
            return sorted(tasks, key=lambda t: priority_rank.get(t.priority, 3))
        if by == "due_date":
            return sorted(tasks, key=lambda t: (t.due_date is None, t.due_date or ""))
        return tasks


# ---------------------- CLI helpers ----------------------

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def print_header(title):
    print("=" * 50)
    print(f"{title:^50}")
    print("=" * 50)


def print_task_row(task):
    status = "[x]" if task.completed else "[ ]"
    due = task.due_date if task.due_date else "-"
    print(f"{status} #{task.id:<3} | {task.priority:<6} | Due: {due:<10} | {task.title}")


def print_task_list(tasks):
    if not tasks:
        print("No tasks found.\n")
        return
    for t in tasks:
        print_task_row(t)
    print()


def prompt(text, allow_blank=True):
    val = input(text).strip()
    if not allow_blank and not val:
        return prompt(text, allow_blank)
    return val


def choose_priority():
    print("Priority: [1] High  [2] Medium  [3] Low  (default: Medium)")
    choice = input("Choose: ").strip()
    return PRIORITIES.get(choice, "Medium")


def validate_date(date_str):
    if not date_str:
        return None
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        print("Invalid date format, ignoring due date (use YYYY-MM-DD).")
        return None


# ---------------------- Menu actions ----------------------

def action_add(todo):
    print_header("Add New Task")
    title = prompt("Task title: ", allow_blank=False)
    priority = choose_priority()
    due = validate_date(prompt("Due date (YYYY-MM-DD, optional): "))
    task = todo.add_task(title, priority, due)
    print(f"\nAdded task #{task.id}: {task.title}\n")


def action_view(todo):
    print_header("Your Tasks")
    print("Filter: [1] All  [2] Pending  [3] Completed")
    f_choice = input("Choose (default: All): ").strip()
    status = {"2": "pending", "3": "completed"}.get(f_choice, "all")

    print("Sort by: [1] Priority  [2] Due Date  [3] None")
    s_choice = input("Choose (default: Priority): ").strip()
    sort_by = {"2": "due_date", "3": "none"}.get(s_choice, "priority")

    tasks = todo.filtered(status)
    tasks = todo.sorted_tasks(tasks, sort_by) if sort_by != "none" else tasks
    print()
    print_task_list(tasks)


def action_update(todo):
    print_header("Update Task")
    try:
        task_id = int(prompt("Task ID to update: ", allow_blank=False))
    except ValueError:
        print("Invalid ID.\n")
        return
    task = todo.get_task(task_id)
    if not task:
        print("Task not found.\n")
        return
    print(f"Editing: {task.title}")
    new_title = prompt(f"New title (leave blank to keep '{task.title}'): ")
    print("Leave priority blank to keep current.")
    new_priority = choose_priority() if prompt("Change priority? (y/n): ").lower() == "y" else None
    new_due = prompt(f"New due date (YYYY-MM-DD, blank to keep '{task.due_date}', 'clear' to remove): ")
    due_val = None
    if new_due.lower() == "clear":
        due_val = ""
    elif new_due:
        due_val = validate_date(new_due)

    todo.update_task(
        task_id,
        title=new_title if new_title else None,
        priority=new_priority,
        due_date=due_val if new_due else None,
    )
    print("Task updated.\n")


def action_toggle(todo):
    print_header("Mark Complete / Incomplete")
    try:
        task_id = int(prompt("Task ID: ", allow_blank=False))
    except ValueError:
        print("Invalid ID.\n")
        return
    if todo.toggle_complete(task_id):
        print("Status toggled.\n")
    else:
        print("Task not found.\n")


def action_delete(todo):
    print_header("Delete Task")
    try:
        task_id = int(prompt("Task ID to delete: ", allow_blank=False))
    except ValueError:
        print("Invalid ID.\n")
        return
    task = todo.get_task(task_id)
    if not task:
        print("Task not found.\n")
        return
    confirm = prompt(f"Delete '{task.title}'? (y/n): ").lower()
    if confirm == "y":
        todo.delete_task(task_id)
        print("Task deleted.\n")
    else:
        print("Cancelled.\n")


def action_search(todo):
    print_header("Search Tasks")
    keyword = prompt("Keyword: ", allow_blank=False)
    results = todo.search(keyword)
    print()
    print_task_list(results)


MENU = """
1. Add task
2. View tasks
3. Update task
4. Toggle complete/incomplete
5. Delete task
6. Search tasks
7. Exit
"""


def main():
    todo = ToDoList()
    while True:
        print_header("TO-DO LIST MANAGER")
        print(MENU)
        choice = input("Select an option (1-7): ").strip()

        if choice == "1":
            action_add(todo)
        elif choice == "2":
            action_view(todo)
        elif choice == "3":
            action_update(todo)
        elif choice == "4":
            action_toggle(todo)
        elif choice == "5":
            action_delete(todo)
        elif choice == "6":
            action_search(todo)
        elif choice == "7":
            print("Goodbye! Your tasks are saved in tasks.json")
            break
        else:
            print("Invalid option, please try again.\n")

        input("Press Enter to continue...")
        clear_screen()


if __name__ == "__main__":
    main()
