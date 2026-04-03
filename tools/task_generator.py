#!/usr/bin/env python3
"""Task Generator - Creates research tasks and GitHub issues."""

import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List
from dataclasses import dataclass, asdict


@dataclass
class Task:
    """Represents a research task."""
    title: str
    description: str
    repository: str
    priority: str = "medium"
    labels: List[str] = None
    assignee: Optional[str] = None
    created_at: str = None
    task_id: str = None

    def __post_init__(self):
        if self.labels is None:
            self.labels = []
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.task_id is None:
            self.task_id = f"task_{int(datetime.now().timestamp())}"


class TaskGenerator:
    """Generates and manages research tasks for Zayvora."""

    REPOSITORIES = [
        "zayvora-llm",
        "zayvora-agent",
        "zayvora-sensor-net",
        "zayvora-protocol-lab",
        "zayvora-sim-lab",
        "zayvora-infrastructure-ai",
        "zayvora-highway-v2i",
        "zayvora-research",
    ]

    PRIORITY_LEVELS = ["critical", "high", "medium", "low"]

    def __init__(self, tasks_file: str = "tasks.json"):
        self.tasks_file = Path(tasks_file)
        self.tasks: Dict[str, Task] = self._load_tasks()

    def _load_tasks(self) -> Dict[str, Task]:
        """Load tasks from file."""
        if self.tasks_file.exists():
            with open(self.tasks_file) as f:
                data = json.load(f)
                return {
                    task_id: Task(**task_data)
                    for task_id, task_data in data.items()
                }
        return {}

    def _save_tasks(self):
        """Save tasks to file."""
        data = {task_id: asdict(task) for task_id, task in self.tasks.items()}
        with open(self.tasks_file, "w") as f:
            json.dump(data, f, indent=2)

    def create_task(
        self,
        title: str,
        description: str,
        repository: str,
        priority: str = "medium",
        labels: List[str] = None,
        assignee: Optional[str] = None,
    ) -> Task:
        """Create a new research task."""
        if repository not in self.REPOSITORIES:
            raise ValueError(f"Invalid repository: {repository}")
        if priority not in self.PRIORITY_LEVELS:
            raise ValueError(f"Invalid priority: {priority}")

        task = Task(
            title=title,
            description=description,
            repository=repository,
            priority=priority,
            labels=labels or [],
            assignee=assignee,
        )
        self.tasks[task.task_id] = task
        self._save_tasks()
        return task

    def list_tasks(self, repository: Optional[str] = None) -> List[Task]:
        """List all tasks, optionally filtered by repository."""
        tasks = self.tasks.values()
        if repository:
            tasks = [t for t in tasks if t.repository == repository]
        return sorted(tasks, key=lambda t: t.created_at, reverse=True)

    def update_task(self, task_id: str, **updates) -> Task:
        """Update an existing task."""
        if task_id not in self.tasks:
            raise ValueError(f"Task not found: {task_id}")

        task = self.tasks[task_id]
        for key, value in updates.items():
            if hasattr(task, key):
                setattr(task, key, value)

        self._save_tasks()
        return task

    def delete_task(self, task_id: str):
        """Delete a task."""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self._save_tasks()

    def get_task(self, task_id: str) -> Task:
        """Retrieve a specific task."""
        if task_id not in self.tasks:
            raise ValueError(f"Task not found: {task_id}")
        return self.tasks[task_id]


def main():
    """CLI interface for task generation."""
    parser = argparse.ArgumentParser(description="Zayvora Task Generator")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Create task
    create_parser = subparsers.add_parser("create", help="Create a new task")
    create_parser.add_argument("title", help="Task title")
    create_parser.add_argument("--description", required=True, help="Task description")
    create_parser.add_argument("--repo", required=True, help="Target repository")
    create_parser.add_argument("--priority", default="medium", help="Task priority")
    create_parser.add_argument("--labels", nargs="+", help="Task labels")
    create_parser.add_argument("--assignee", help="Task assignee")

    # List tasks
    list_parser = subparsers.add_parser("list", help="List all tasks")
    list_parser.add_argument("--repo", help="Filter by repository")

    # Get task
    get_parser = subparsers.add_parser("get", help="Get task details")
    get_parser.add_argument("task_id", help="Task ID")

    # Update task
    update_parser = subparsers.add_parser("update", help="Update a task")
    update_parser.add_argument("task_id", help="Task ID")
    update_parser.add_argument("--title", help="New title")
    update_parser.add_argument("--priority", help="New priority")

    # Delete task
    delete_parser = subparsers.add_parser("delete", help="Delete a task")
    delete_parser.add_argument("task_id", help="Task ID")

    args = parser.parse_args()
    generator = TaskGenerator()

    try:
        if args.command == "create":
            task = generator.create_task(
                title=args.title,
                description=args.description,
                repository=args.repo,
                priority=args.priority,
                labels=args.labels,
                assignee=args.assignee,
            )
            print(f"✓ Task created: {task.task_id}")
            print(f"  Title: {task.title}")
            print(f"  Repository: {task.repository}")

        elif args.command == "list":
            tasks = generator.list_tasks(args.repo)
            if tasks:
                print(f"\n{len(tasks)} task(s) found:")
                for task in tasks:
                    print(f"  [{task.priority}] {task.task_id}: {task.title}")
            else:
                print("No tasks found.")

        elif args.command == "get":
            task = generator.get_task(args.task_id)
            print(f"\nTask: {task.task_id}")
            print(f"  Title: {task.title}")
            print(f"  Description: {task.description}")
            print(f"  Repository: {task.repository}")
            print(f"  Priority: {task.priority}")
            print(f"  Labels: {', '.join(task.labels) or 'None'}")

        elif args.command == "update":
            updates = {}
            if args.title:
                updates["title"] = args.title
            if args.priority:
                updates["priority"] = args.priority
            generator.update_task(args.task_id, **updates)
            print(f"✓ Task {args.task_id} updated")

        elif args.command == "delete":
            generator.delete_task(args.task_id)
            print(f"✓ Task {args.task_id} deleted")

        else:
            parser.print_help()

    except Exception as e:
        print(f"✗ Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
