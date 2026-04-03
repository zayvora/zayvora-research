#!/usr/bin/env python3
"""Project Sync - Synchronizes tasks with GitHub Project board."""

import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class ProjectItem:
    """Represents an item on the GitHub Project board."""
    issue_number: int
    title: str
    repository: str
    status: str = "Todo"
    priority: str = "medium"
    labels: List[str] = None
    assigned_to: Optional[str] = None
    created_at: str = None

    def __post_init__(self):
        if self.labels is None:
            self.labels = []
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()


class ProjectSync:
    """Manages synchronization with GitHub Project board."""

    STATUS_COLUMNS = ["Todo", "In Progress", "In Review", "Done"]

    def __init__(self, project_file: str = "project_board.json"):
        self.project_file = Path(project_file)
        self.items: Dict[int, ProjectItem] = self._load_project()

    def _load_project(self) -> Dict[int, ProjectItem]:
        """Load project from file."""
        if self.project_file.exists():
            with open(self.project_file) as f:
                data = json.load(f)
                return {
                    int(issue_num): ProjectItem(**item_data)
                    for issue_num, item_data in data.items()
                }
        return {}

    def _save_project(self):
        """Save project to file."""
        data = {
            str(issue_num): {
                "issue_number": item.issue_number,
                "title": item.title,
                "repository": item.repository,
                "status": item.status,
                "priority": item.priority,
                "labels": item.labels,
                "assigned_to": item.assigned_to,
                "created_at": item.created_at,
            }
            for issue_num, item in self.items.items()
        }
        with open(self.project_file, "w") as f:
            json.dump(data, f, indent=2)

    def add_item(
        self,
        issue_number: int,
        title: str,
        repository: str,
        status: str = "Todo",
        priority: str = "medium",
        labels: List[str] = None,
        assigned_to: Optional[str] = None,
    ) -> ProjectItem:
        """Add an item to the project board."""
        if status not in self.STATUS_COLUMNS:
            raise ValueError(f"Invalid status: {status}")

        item = ProjectItem(
            issue_number=issue_number,
            title=title,
            repository=repository,
            status=status,
            priority=priority,
            labels=labels or [],
            assigned_to=assigned_to,
        )
        self.items[issue_number] = item
        self._save_project()
        return item

    def update_status(self, issue_number: int, new_status: str) -> ProjectItem:
        """Update the status of an item."""
        if issue_number not in self.items:
            raise ValueError(f"Issue not found: {issue_number}")
        if new_status not in self.STATUS_COLUMNS:
            raise ValueError(f"Invalid status: {new_status}")

        item = self.items[issue_number]
        item.status = new_status
        self._save_project()
        return item

    def get_board_status(self) -> Dict[str, List[ProjectItem]]:
        """Get current board status grouped by column."""
        board = {status: [] for status in self.STATUS_COLUMNS}
        for item in self.items.values():
            board[item.status].append(item)

        # Sort by priority within each column
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        for status in board:
            board[status].sort(
                key=lambda x: priority_order.get(x.priority, 999)
            )

        return board

    def list_items(
        self,
        status: Optional[str] = None,
        repository: Optional[str] = None,
    ) -> List[ProjectItem]:
        """List items, optionally filtered."""
        items = self.items.values()
        if status:
            items = [i for i in items if i.status == status]
        if repository:
            items = [i for i in items if i.repository == repository]
        return sorted(items, key=lambda x: x.created_at, reverse=True)

    def assign_item(self, issue_number: int, assignee: str) -> ProjectItem:
        """Assign an item to a team member."""
        if issue_number not in self.items:
            raise ValueError(f"Issue not found: {issue_number}")

        item = self.items[issue_number]
        item.assigned_to = assignee
        self._save_project()
        return item

    def get_statistics(self) -> Dict:
        """Get project statistics."""
        board = self.get_board_status()
        return {
            "total_items": len(self.items),
            "by_status": {status: len(items) for status, items in board.items()},
            "by_priority": {
                priority: sum(
                    1 for item in self.items.values() if item.priority == priority
                )
                for priority in ["critical", "high", "medium", "low"]
            },
        }


def main():
    """CLI interface for project synchronization."""
    parser = argparse.ArgumentParser(description="Zayvora Project Sync")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Add item
    add_parser = subparsers.add_parser("add", help="Add item to project")
    add_parser.add_argument("issue_number", type=int, help="GitHub issue number")
    add_parser.add_argument("--title", required=True, help="Issue title")
    add_parser.add_argument("--repo", required=True, help="Repository")
    add_parser.add_argument("--status", default="Todo", help="Initial status")
    add_parser.add_argument("--priority", default="medium", help="Priority level")

    # Update status
    status_parser = subparsers.add_parser("update-status", help="Update item status")
    status_parser.add_argument("issue_number", type=int, help="GitHub issue number")
    status_parser.add_argument("status", help="New status")

    # List items
    list_parser = subparsers.add_parser("list", help="List project items")
    list_parser.add_argument("--status", help="Filter by status")
    list_parser.add_argument("--repo", help="Filter by repository")

    # View board
    subparsers.add_parser("board", help="View project board")

    # Statistics
    subparsers.add_parser("stats", help="Show project statistics")

    args = parser.parse_args()
    syncer = ProjectSync()

    try:
        if args.command == "add":
            item = syncer.add_item(
                issue_number=args.issue_number,
                title=args.title,
                repository=args.repo,
                status=args.status,
                priority=args.priority,
            )
            print(f"✓ Added issue #{item.issue_number}: {item.title}")

        elif args.command == "update-status":
            item = syncer.update_status(args.issue_number, args.status)
            print(f"✓ Updated issue #{item.issue_number} → {item.status}")

        elif args.command == "list":
            items = syncer.list_items(args.status, args.repo)
            if items:
                print(f"\n{len(items)} item(s):")
                for item in items:
                    print(
                        f"  #{item.issue_number} [{item.status}] {item.title} ({item.repository})"
                    )
            else:
                print("No items found.")

        elif args.command == "board":
            board = syncer.get_board_status()
            for status in syncer.STATUS_COLUMNS:
                items = board[status]
                print(f"\n{status} ({len(items)}):")
                for item in items:
                    print(f"  #{item.issue_number} {item.title}")

        elif args.command == "stats":
            stats = syncer.get_statistics()
            print(f"\nProject Statistics")
            print(f"  Total items: {stats['total_items']}")
            print(f"\n  By Status:")
            for status, count in stats["by_status"].items():
                print(f"    {status}: {count}")
            print(f"\n  By Priority:")
            for priority, count in stats["by_priority"].items():
                print(f"    {priority}: {count}")

        else:
            parser.print_help()

    except Exception as e:
        print(f"✗ Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
