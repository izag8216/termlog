[![header](https://capsule-render.vercel.app/api?type=rect&height=200&fontSize=60&width=800&desc=Terminal%20Session%20Recorder%20%2B%20Full-Text%20Search&descAlignY=62&fontAlignY=42&color=1a1a2e:16213e&textColor=ffffff&section=header)](https://github.com/izag8216/termlog)

<img src="docs/header.svg" alt="termlog terminal session recorder" width="800"/>

# termlog

[![Python Version](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge&logo=law&logoColor=white)](LICENSE)

> Terminal session recorder with full-text search. Never lose a command output again.

**Problem:** Terminal history only saves commands, not their outputs. When you need to find that error message from three days ago, you're stuck re-running commands.

**Solution:** `termlog` records your terminal sessions (commands + outputs) to a local SQLite database with full-text search. Search across all past sessions instantly.

## Features

- **Record** terminal sessions with command + output
- **Search** across all sessions with full-text query
- **Replay** past sessions at configurable speed
- **Bookmark** important commands for quick reference
- **Time filtering** -- search last 7d, 24h, etc.
- **Local-only** -- no cloud, no account, your data stays on your machine

## Installation

```bash
pip install termlog
```

Or install from source:

```bash
git clone https://github.com/izag8216/termlog.git
cd termlog
pip install -e .
```

## Quick Start

### Record a session

```bash
termlog record --session debug-postgres
```

Type commands as usual. Exit with `exit` or Ctrl+D.

### Search across sessions

```bash
# Find all instances of an error message
termlog search "ERROR: connection refused"

# Search within last 7 days only
termlog search "python" --last 7d

# Search specific session
termlog search "git push" --session project-setup
```

### Replay a session

```bash
# Replay at normal speed
termlog replay debug-postgres

# Replay at 2x speed
termlog replay debug-postgres --speed 2
```

### Bookmark important commands

```bash
termlog bookmark --session debug-postgres --command 42
```

### List and manage sessions

```bash
# List all completed sessions
termlog list

# List including ongoing recordings
termlog list --all

# Delete a session
termlog delete old-session
```

## Commands

| Command | Description |
|---------|-------------|
| `termlog record [--session NAME]` | Start recording a session |
| `termlog search QUERY [--last N] [--session NAME] [--limit N]` | Search sessions |
| `termlog replay SESSION [--speed N]` | Replay a session |
| `termlog bookmark --session SESSION --command N` | Bookmark a command |
| `termlog list [--all]` | List recorded sessions |
| `termlog delete SESSION` | Delete a session |
| `termlog init` | Initialize database |

## How It Works

`termlog` wraps your shell session using the built-in `script` command concepts but stores everything in a local SQLite database with FTS5 full-text search indexing.

Data is stored at `~/.termlog/sessions.db`.

## License

MIT License - see [LICENSE](LICENSE) for details.

---

Made with by izag8216
