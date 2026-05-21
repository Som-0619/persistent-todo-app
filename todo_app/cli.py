"""Command-line interface for the persistent todo app."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from todo_app import __version__
from todo_app.db import (
    DEFAULT_DB_PATH,
    create_todo,
    delete_all_done,
    delete_todo,
    format_todo,
    format_todos,
    get_todo,
    init_db,
    list_todos,
    update_todo,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todo",
        description="Persistent todo mini-app — CRUD with search, filter, and sort.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help=f"SQLite database path (default: {DEFAULT_DB_PATH})",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    add_p = sub.add_parser("add", help="Create a new todo")
    add_p.add_argument("title", help="Todo title")
    add_p.add_argument("-d", "--description", default="", help="Optional description")
    add_p.add_argument(
        "-p",
        "--priority",
        choices=["low", "medium", "high"],
        default="medium",
        help="Priority (default: medium)",
    )

    sub.add_parser("list", help="List todos with optional filters")

    show_p = sub.add_parser("show", help="View a single todo by id")
    show_p.add_argument("id", type=int, help="Todo id")

    update_p = sub.add_parser("update", help="Update a todo")
    update_p.add_argument("id", type=int, help="Todo id")
    update_p.add_argument("-t", "--title", help="New title")
    update_p.add_argument("-d", "--description", help="New description")
    update_p.add_argument(
        "-s",
        "--status",
        choices=["pending", "done"],
        help="New status",
    )
    update_p.add_argument(
        "-p",
        "--priority",
        choices=["low", "medium", "high"],
        help="New priority",
    )

    delete_p = sub.add_parser("delete", help="Delete a todo by id")
    delete_p.add_argument("id", type=int, help="Todo id")

    done_p = sub.add_parser("done", help="Mark a todo as done")
    done_p.add_argument("id", type=int, help="Todo id")

    sub.add_parser("clear-done", help="Delete all completed todos")

    return parser


def _add_list_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--status",
        choices=["pending", "done"],
        help="Filter by status",
    )
    parser.add_argument(
        "--priority",
        choices=["low", "medium", "high"],
        help="Filter by priority",
    )
    parser.add_argument(
        "-q",
        "--search",
        help="Search title and description (case-insensitive substring)",
    )
    parser.add_argument(
        "--sort",
        choices=["updated", "created", "priority", "title"],
        default="updated",
        help="Sort order (default: updated, newest first)",
    )


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    list_p = parser._subparsers._group_actions[0].choices["list"]
    _add_list_flags(list_p)

    args = parser.parse_args(argv)
    db_path: Path = args.db
    init_db(db_path)

    try:
        if args.command == "add":
            todo = create_todo(args.title, args.description, args.priority, db_path)
            print(f"Created todo #{todo.id}")
            print(format_todo(todo))
            return 0

        if args.command == "list":
            todos = list_todos(
                status=args.status,
                priority=args.priority,
                search=args.search,
                sort=args.sort,
                db_path=db_path,
            )
            print(format_todos(todos))
            return 0

        if args.command == "show":
            todo = get_todo(args.id, db_path)
            if not todo:
                print(f"Todo #{args.id} not found.", file=sys.stderr)
                return 1
            print(format_todo(todo))
            return 0

        if args.command == "update":
            if not any([args.title, args.description, args.status, args.priority]):
                print("Provide at least one field to update.", file=sys.stderr)
                return 1
            todo = update_todo(
                args.id,
                title=args.title,
                description=args.description,
                status=args.status,
                priority=args.priority,
                db_path=db_path,
            )
            print(f"Updated todo #{todo.id}")
            print(format_todo(todo))
            return 0

        if args.command == "delete":
            if delete_todo(args.id, db_path):
                print(f"Deleted todo #{args.id}")
                return 0
            print(f"Todo #{args.id} not found.", file=sys.stderr)
            return 1

        if args.command == "done":
            todo = update_todo(args.id, status="done", db_path=db_path)
            print(f"Marked todo #{todo.id} as done")
            print(format_todo(todo))
            return 0

        if args.command == "clear-done":
            count = delete_all_done(db_path)
            print(f"Removed {count} completed todo(s).")
            return 0

    except (ValueError, LookupError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
