#!/usr/bin/env python3
"""
termlog -- Terminal session recorder with full-text search.

Records terminal sessions (command + output) to SQLite with FTS5 search.
"""

import argparse
import datetime
import os
import sys
import subprocess
import sqlite3
from pathlib import Path
from typing import Optional

__version__ = "0.1.0"
__author__ = "izag8216"
__license__ = "MIT"

DB_PATH = Path.home() / ".termlog" / "sessions.db"


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    _init_db(conn)
    return conn


def _init_db(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            started_at TEXT NOT NULL,
            ended_at TEXT,
            command_count INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            seq INTEGER NOT NULL,
            command TEXT NOT NULL,
            output TEXT NOT NULL DEFAULT '',
            timestamp TEXT NOT NULL,
            bookmarked INTEGER DEFAULT 0,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );

        CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
            command, output, content='entries', content_rowid='id'
        );

        CREATE TRIGGER IF NOT EXISTS entries_fts_insert AFTER INSERT ON entries BEGIN
            INSERT INTO entries_fts(rowid, command, output) VALUES (new.id, new.command, new.output);
        END;

        CREATE TRIGGER IF NOT EXISTS entries_fts_delete AFTER DELETE ON entries BEGIN
            INSERT INTO entries_fts(entries_fts, rowid, command, output) VALUES('delete', old.id, old.command, old.output);
        END;

        CREATE TRIGGER IF NOT EXISTS entries_fts_update AFTER UPDATE ON entries BEGIN
            INSERT INTO entries_fts(entries_fts, rowid, command, output) VALUES('delete', old.id, old.command, old.output);
            INSERT INTO entries_fts(rowid, command, output) VALUES (new.id, new.command, new.output);
        END;
    """)


def cmd_record(args: argparse.Namespace) -> int:
    """Record a terminal session."""
    session_name = args.session or datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    conn = get_db()

    existing = conn.execute(
        "SELECT id FROM sessions WHERE name = ?", (session_name,)
    ).fetchone()
    if existing:
        print(f"Session '{session_name}' already exists. Use a different name or delete it first.", file=sys.stderr)
        return 1

    conn.execute(
        "INSERT INTO sessions (name, started_at) VALUES (?, ?)",
        (session_name, datetime.datetime.now().isoformat())
    )
    conn.commit()
    session_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()

    print(f"Recording session: {session_name}")
    print("Type 'exit' or press Ctrl+D to end recording.")

    seq = 0
    entry_count = 0
    try:
        while True:
            try:
                line = input()
            except EOFError:
                break
            if line.strip() in ("exit", "quit"):
                break

            seq += 1
            timestamp = datetime.datetime.now().isoformat()

            output = ""
            try:
                result = subprocess.run(
                    line, shell=True, capture_output=True, text=True, timeout=30
                )
                output = result.stdout + result.stderr
            except subprocess.TimeoutExpired:
                output = "[command timed out after 30 seconds]"
            except Exception as e:
                output = f"[error running command: {e}]"

            conn = get_db()
            conn.execute(
                "INSERT INTO entries (session_id, seq, command, output, timestamp) VALUES (?, ?, ?, ?, ?)",
                (session_id, seq, line, output, timestamp)
            )
            conn.execute(
                "UPDATE sessions SET command_count = command_count + 1 WHERE id = ?",
                (session_id,)
            )
            conn.commit()
            conn.close()
            entry_count += 1

            print(f"  [{seq}] {line[:60]}")
    except KeyboardInterrupt:
        print("\nRecording interrupted.")

    conn = get_db()
    conn.execute(
        "UPDATE sessions SET ended_at = ? WHERE id = ?",
        (datetime.datetime.now().isoformat(), session_id)
    )
    conn.commit()
    conn.close()

    print(f"Session '{session_name}' saved with {entry_count} commands.")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    """Search recorded sessions."""
    query = args.query
    if not query:
        print("Error: query is required", file=sys.stderr)
        return 1

    conn = get_db()

    time_filter = ""
    params = [query]
    if args.last:
        days = 0
        if args.last.endswith("d"):
            days = int(args.last[:-1])
        elif args.last.endswith("h"):
            days = int(args.last[:-1]) / 24
        elif args.last.endswith("m"):
            days = int(args.last[:-1]) / (24 * 60)
        else:
            try:
                days = int(args.last)
            except ValueError:
                pass

        if days > 0:
            cutoff = datetime.datetime.now() - datetime.timedelta(days=days)
            time_filter = " AND e.timestamp >= ?"
            params.append(cutoff.isoformat())

    if args.session:
        time_filter += " AND s.name = ?"
        params.append(args.session)

    sql = f"""
        SELECT s.name, e.seq, e.command, e.output, e.timestamp, e.bookmarked
        FROM entries e
        JOIN sessions s ON e.session_id = s.id
        JOIN entries_fts f ON e.id = f.rowid
        WHERE entries_fts MATCH ? {time_filter}
        ORDER BY e.timestamp DESC
        LIMIT ?
    """
    params.append(args.limit or 50)

    rows = conn.execute(sql, params).fetchall()
    conn.close()

    if not rows:
        print("No results found.")
        return 0

    print(f"Found {len(rows)} results:\n")
    for name, seq, command, output, timestamp, bookmarked in rows:
        marker = " [BOOKMARKED]" if bookmarked else ""
        print(f"--- {name} | #{seq}{marker} | {timestamp} ---")
        print(f"$ {command}")
        if output.strip():
            output_lines = output.strip().split("\n")
            for line in output_lines[:5]:
                print(f"  {line}")
            if len(output_lines) > 5:
                print(f"  ... ({len(output_lines) - 5} more lines)")
        print()
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    """Replay a recorded session."""
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM sessions WHERE name = ?", (args.session,)
    ).fetchone()
    if not row:
        print(f"Session '{args.session}' not found.", file=sys.stderr)
        conn.close()
        return 1

    session_id = row[0]
    entries = conn.execute(
        "SELECT seq, command, output FROM entries WHERE session_id = ? ORDER BY seq",
        (session_id,)
    ).fetchall()
    conn.close()

    if not entries:
        print("Session has no entries.")
        return 0

    speed = args.speed or 1
    delay = 1.0 / speed

    print(f"Replaying session: {args.session} (speed: {speed}x, Ctrl+C to stop)\n")
    import time

    try:
        for seq, command, output in entries:
            print(f"[{seq}] $ {command}")
            if output.strip():
                print(output)
            print()
            if seq < len(entries):
                time.sleep(delay)
    except KeyboardInterrupt:
        print("\nReplay interrupted.")
    return 0


def cmd_bookmark(args: argparse.Namespace) -> int:
    """Bookmark a command in a session."""
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM sessions WHERE name = ?", (args.session,)
    ).fetchone()
    if not row:
        print(f"Session '{args.session}' not found.", file=sys.stderr)
        conn.close()
        return 1

    session_id = row[0]
    result = conn.execute(
        "UPDATE entries SET bookmarked = 1 WHERE session_id = ? AND seq = ?",
        (session_id, args.command)
    )
    conn.commit()

    if result.rowcount == 0:
        print(f"Command #{args.command} not found in session '{args.session}'.", file=sys.stderr)
        conn.close()
        return 1

    conn.close()
    print(f"Bookmarked command #{args.command} in session '{args.session}'.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """List recorded sessions."""
    conn = get_db()

    if args.all:
        rows = conn.execute("""
            SELECT name, started_at, ended_at, command_count
            FROM sessions ORDER BY started_at DESC
        """).fetchall()
    else:
        rows = conn.execute("""
            SELECT name, started_at, ended_at, command_count
            FROM sessions WHERE ended_at IS NOT NULL ORDER BY started_at DESC
        """).fetchall()

    conn.close()

    if not rows:
        print("No sessions found.")
        return 0

    print(f"{'Session Name':<30} {'Started':<26} {'Commands':<10} {'Status'}")
    print("-" * 80)
    for name, started, ended, count in rows:
        status = "completed" if ended else "recording"
        print(f"{name:<30} {started:<26} {count:<10} {status}")
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    """Delete a session."""
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM sessions WHERE name = ?", (args.session,)
    ).fetchone()
    if not row:
        print(f"Session '{args.session}' not found.", file=sys.stderr)
        conn.close()
        return 1

    session_id = row[0]
    conn.execute("DELETE FROM entries WHERE session_id = ?", (session_id,))
    conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()

    print(f"Deleted session '{args.session}'.")
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    """Initialize termlog database."""
    conn = get_db()
    _init_db(conn)
    conn.close()
    print(f"Initialized database at {DB_PATH}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="termlog -- Terminal session recorder with full-text search",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"termlog {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_record = subparsers.add_parser("record", help="Record a terminal session")
    p_record.add_argument("--session", "-s", help="Session name")
    p_record.set_defaults(func=cmd_record)

    p_search = subparsers.add_parser("search", help="Search recorded sessions")
    p_search.add_argument("query", help="Search query")
    p_search.add_argument("--last", "-t", help="Time filter (e.g., 7d, 24h)")
    p_search.add_argument("--session", "-s", help="Filter by session name")
    p_search.add_argument("--limit", "-n", type=int, default=50, help="Result limit")
    p_search.set_defaults(func=cmd_search)

    p_replay = subparsers.add_parser("replay", help="Replay a recorded session")
    p_replay.add_argument("session", help="Session name")
    p_replay.add_argument("--speed", "-s", type=float, help="Playback speed multiplier")
    p_replay.set_defaults(func=cmd_replay)

    p_bookmark = subparsers.add_parser("bookmark", help="Bookmark a command")
    p_bookmark.add_argument("--session", "-s", required=True, help="Session name")
    p_bookmark.add_argument("--command", "-c", type=int, required=True, help="Command sequence number")
    p_bookmark.set_defaults(func=cmd_bookmark)

    p_list = subparsers.add_parser("list", help="List recorded sessions")
    p_list.add_argument("--all", "-a", action="store_true", help="Show all including recording")
    p_list.set_defaults(func=cmd_list)

    p_delete = subparsers.add_parser("delete", help="Delete a session")
    p_delete.add_argument("session", help="Session name")
    p_delete.set_defaults(func=cmd_delete)

    p_init = subparsers.add_parser("init", help="Initialize database")
    p_init.set_defaults(func=cmd_init)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
