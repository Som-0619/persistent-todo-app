# Persistent Todo Mini-App

A command-line todo manager with **SQLite persistence**. Create, view, update, and delete todos; data survives between runs in `data/todos.db`.

Beyond plain CRUD, the app supports **search, filter, and sort** so you can find tasks quickly as the list grows.

## Requirements

- **Python 3.10+** (stdlib only — no `pip install` needed)
- macOS, Linux, or Windows with Python on `PATH`

Check your version:

```bash
python3 --version
```

## Run (single command)

From the project root:

```bash
python3 main.py --help
```

All commands use `python3 main.py <command> [options]`.

### Quick start

```bash
# Create todos
python3 main.py add "Buy milk" -p high -d "2% organic"
python3 main.py add "Read docs" -p low

# List everything (newest updates first)
python3 main.py list

# Search + filter + sort (beyond-CRUD feature)
python3 main.py list -q milk --status pending --sort priority

# View, update, complete, delete
python3 main.py show 1
python3 main.py update 1 -t "Buy oat milk" -p medium
python3 main.py done 1
python3 main.py delete 2

# Bulk cleanup of finished items
python3 main.py clear-done
```

### Persistence check

```bash
python3 main.py add "Survives restart"
python3 main.py list
# Stop the app, run again:
python3 main.py list
```

Todos remain in `data/todos.db` until you delete them.

### Optional: custom database path

```bash
python3 main.py --db /tmp/my-todos.db add "Portable store"
```

## Command reference

| Command | Description |
|---------|-------------|
| `add <title>` | Create todo (`-d` description, `-p` priority) |
| `list` | List with `-q` search, `--status`, `--priority`, `--sort` |
| `show <id>` | View one todo |
| `update <id>` | Patch title, description, status, priority |
| `done <id>` | Mark complete |
| `delete <id>` | Remove one todo |
| `clear-done` | Remove all completed todos |

## Project layout

```
main.py           # Entry point
todo_app/
  cli.py          # Argument parsing and commands
  db.py           # SQLite schema and queries
data/             # Created at runtime (gitignored)
  todos.db
```
