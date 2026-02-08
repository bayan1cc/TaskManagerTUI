import json
import os
from textual.app import App, ComposeResult
from textual.widgets import DataTable, Button, Input, Select, Static, Header, Footer, Label, ListView, ListItem
from textual.containers import Horizontal, Vertical, Grid, Center
from textual.screen import ModalScreen

class Task:
    def __init__(self, title, desc):
        self.title = title
        self.desc = desc
    
    def to_dict(self):
        return {"title": self.title, "desc": self.desc}

class TaskManager:
    def __init__(self):
        self.tasks = {
            "ToDo": [],
            "InProgress": [],
            "Completed": []
        }
        self.load_tasks()
    
    def load_tasks(self):
        if os.path.exists("tasks.json"):
            with open("tasks.json", "r", encoding="utf-8") as f:
                data = json.load(f)
            for status in self.tasks:
                self.tasks[status] = []
            for status, task_list in data.items():
                if status in self.tasks:
                    for task_data in task_list:
                        obj = Task(task_data["title"], task_data["desc"])
                        self.tasks[status].append(obj)
    
    def save_tasks(self):
        tasks_dict = {}
        for status, task_list in self.tasks.items():
            tasks_dict[status] = [task.to_dict() for task in task_list]
        with open("tasks.json", "w", encoding="utf-8") as f:
            json.dump(tasks_dict, f, ensure_ascii=False, indent=4)
    
    def add_task(self, category, title, desc):
        if category in self.tasks:
            self.tasks[category].append(Task(title, desc))
            self.save_tasks()
            return True
        return False
    
    def delete_task(self, status, index):
        if status in self.tasks and 0 <= index < len(self.tasks[status]):
            self.tasks[status].pop(index)
            self.save_tasks()
            return True
        return False
    
    def move_task(self, from_status, to_status, index):
        if (from_status in self.tasks and to_status in self.tasks and 
            0 <= index < len(self.tasks[from_status])):
            task = self.tasks[from_status].pop(index)
            self.tasks[to_status].append(task)
            self.save_tasks()
            return True
        return False

class AddTaskScreen(ModalScreen):
    def compose(self) -> ComposeResult:
        yield Grid(
            Label("Add New Task", id="title"),
            Select([("ToDo", "ToDo"), ("InProgress", "InProgress"), ("Completed", "Completed")], 
                   prompt="Select category", id="category"),
            Input(placeholder="Task title", id="title_input"),
            Input(placeholder="Task description", id="desc_input"),
            Horizontal(
                Button("Add", variant="primary", id="add"),
                Button("Cancel", variant="error", id="cancel"),
            ),
            id="dialog"
        )
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "add":
            category = self.query_one("#category", Select).value
            title = self.query_one("#title_input", Input).value
            desc = self.query_one("#desc_input", Input).value
            if category and title:
                self.dismiss((category, title, desc))
        else:
            self.dismiss(None)

class MoveTaskScreen(ModalScreen):
    def __init__(self, from_status, task_title):
        super().__init__()
        self.from_status = from_status
        self.task_title = task_title
    
    def compose(self) -> ComposeResult:
        options = []
        if self.from_status != "ToDo":
            options.append(("To Do", "ToDo"))
        if self.from_status != "InProgress":
            options.append(("In Progress", "InProgress"))
        if self.from_status != "Completed":
            options.append(("Completed", "Completed"))
        
        yield Grid(
            Label(f"Move Task: {self.task_title}", id="title"),
            Label(f"From: {self.from_status}"),
            Select(options, prompt="Select new category", id="new_category"),
            Horizontal(
                Button("Move", variant="primary", id="move"),
                Button("Cancel", variant="error", id="cancel"),
            ),
            id="dialog"
        )
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "move":
            new_category = self.query_one("#new_category", Select).value
            if new_category:
                self.dismiss(new_category)
        else:
            self.dismiss(None)

class TaskManagerApp(App):
    CSS = """
    Screen { align: center middle; }
    #dialog { grid-size: 1; grid-gutter: 1; padding: 2; width: 60; height: auto; border: thick $background 80%; background: $surface; }
    #title { text-align: center; text-style: bold; }
    DataTable { height: 1fr; }
    .column { width: 1fr; border: solid $primary; padding: 1; }
    .column:focus-within { border: solid $accent; }
    .task-list { height: 1fr; overflow: auto; }
    """
    
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("a", "add_task", "Add Task"),
        ("r", "refresh", "Refresh"),
        ("m", "move_selected", "Move Selected"),
        ("d", "delete_selected", "Delete Selected"),
        ("escape", "deselect", "Deselect"),
    ]
    
    def __init__(self):
        super().__init__()
        self.manager = TaskManager()
        self.selected = None  
    
    def compose(self) -> ComposeResult:
        yield Header()
        yield Horizontal(
            Vertical(
                Label("[b]To Do[/b]", classes="header"),
                DataTable(id="todo_table", zebra_stripes=True, cursor_type="row"),
                classes="column"
            ),
            Vertical(
                Label("[b]In Progress[/b]", classes="header"),
                DataTable(id="progress_table", zebra_stripes=True, cursor_type="row"),
                classes="column"
            ),
            Vertical(
                Label("[b]Completed[/b]", classes="header"),
                DataTable(id="completed_table", zebra_stripes=True, cursor_type="row"),
                classes="column"
            ),
            id="main"
        )
        yield Footer()
    
    def on_mount(self) -> None:
        self.refresh_tables()
    
    def refresh_tables(self):
        for table_id, status in [("todo_table", "ToDo"), 
                                  ("progress_table", "InProgress"), 
                                  ("completed_table", "Completed")]:
            table = self.query_one(f"#{table_id}", DataTable)
            table.clear(columns=True)
            table.add_column("#", width=4)
            table.add_column("Title", width=20)
            table.add_column("Description")
            for i, task in enumerate(self.manager.tasks[status], 1):
                table.add_row(str(i), task.title, task.desc)
    
    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        table = event.data_table
        table_id = table.id
        
        if table_id is None:
            return
        
        status_map = {
            "todo_table": "ToDo",
            "progress_table": "InProgress", 
            "completed_table": "Completed"
        }
        status = status_map.get(table_id)
        
        if status:
            row_index = event.cursor_row
            if row_index < len(self.manager.tasks[status]):
                self.selected = (table_id, status, row_index)
                task = self.manager.tasks[status][row_index]
                self.notify(f"Selected: {task.title} ({status})", severity="information")
    
    def action_move_selected(self):
        if not self.selected:
            self.notify("No task selected! Click on a task first.", severity="warning")
            return
        
        table_id, from_status, row_index = self.selected
        task = self.manager.tasks[from_status][row_index]
        
        def do_move(new_status):
            if new_status:
                if self.manager.move_task(from_status, new_status, row_index):
                    self.refresh_tables()
                    self.notify(f"Moved '{task.title}' to {new_status}")
                    self.selected = None
        
        self.push_screen(MoveTaskScreen(from_status, task.title), do_move)
    
    def action_delete_selected(self):
        if not self.selected:
            self.notify("No task selected! Click on a task first.", severity="warning")
            return
        
        table_id, status, row_index = self.selected
        task = self.manager.tasks[status][row_index]
        
        if self.manager.delete_task(status, row_index):
            self.refresh_tables()
            self.notify(f"Deleted '{task.title}'", severity="warning")
            self.selected = None
    
    def action_deselect(self):
        self.selected = None
        self.notify("Selection cleared")
    
    def action_add_task(self):
        def check_result(result):
            if result:
                category, title, desc = result
                self.manager.add_task(category, title, desc)
                self.refresh_tables()
                self.notify(f"Task '{title}' added to {category}!")
        
        self.push_screen(AddTaskScreen(), check_result)
    
    def action_refresh(self):
        self.manager.load_tasks()
        self.refresh_tables()
        self.notify("Tasks refreshed!")

if __name__ == "__main__":
    import sys
    import traceback
    try:
        app = TaskManagerApp()
        app.run()
    except Exception as e:
        with open("error.log", "w") as f:
            f.write(f"Error: {e}\n")
            f.write(traceback.format_exc())
        print(f"Error: {e}")
        sys.exit(1)
