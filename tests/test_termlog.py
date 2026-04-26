"""Unit tests for termlog core functionality."""
import datetime
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import termlog


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        original_db_path = termlog.DB_PATH
        termlog.DB_PATH = db_path
        yield db_path
        termlog.DB_PATH = original_db_path


class TestDatabaseInit:
    """Tests for database initialization."""

    def test_init_db_creates_tables(self, temp_db):
        """Test that init_db creates all required tables."""
        conn = termlog.get_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table'
            ORDER BY name
        """)
        tables = [row[0] for row in cursor.fetchall()]

        assert "sessions" in tables
        assert "entries" in tables
        assert "entries_fts" in tables
        conn.close()


class TestSearch:
    """Tests for search command."""

    def test_search_requires_query(self, temp_db):
        """Test that search fails without query."""
        args = termlog.argparse.Namespace(query=None, last=None, session=None, limit=50)
        result = termlog.cmd_search(args)
        assert result == 1

    def test_search_empty_results(self, temp_db):
        """Test search returns empty for non-existent query."""
        args = termlog.argparse.Namespace(
            query="nonexistent_query_xyz",
            last=None,
            session=None,
            limit=50
        )
        result = termlog.cmd_search(args)
        assert result == 0


class TestList:
    """Tests for list command."""

    def test_list_empty(self, temp_db):
        """Test list with no sessions."""
        args = termlog.argparse.Namespace(all=False)
        result = termlog.cmd_list(args)
        assert result == 0


class TestDelete:
    """Tests for delete command."""

    def test_delete_nonexistent_session(self, temp_db):
        """Test delete fails for non-existent session."""
        args = termlog.argparse.Namespace(session="nonexistent")
        result = termlog.cmd_delete(args)
        assert result == 1

    def test_delete_existing_session(self, temp_db):
        """Test delete removes session."""
        conn = termlog.get_db()
        conn.execute(
            "INSERT INTO sessions (name, started_at) VALUES (?, ?)",
            ("to-delete", datetime.datetime.now().isoformat())
        )
        conn.commit()
        conn.close()

        args = termlog.argparse.Namespace(session="to-delete")
        result = termlog.cmd_delete(args)
        assert result == 0

        conn = termlog.get_db()
        session = conn.execute(
            "SELECT * FROM sessions WHERE name = ?", ("to-delete",)
        ).fetchone()
        assert session is None
        conn.close()


class TestBookmark:
    """Tests for bookmark command."""

    def test_bookmark_nonexistent_session(self, temp_db):
        """Test bookmark fails for non-existent session."""
        args = termlog.argparse.Namespace(session="nonexistent", command=1)
        result = termlog.cmd_bookmark(args)
        assert result == 1

    def test_bookmark_nonexistent_command(self, temp_db):
        """Test bookmark fails for non-existent command."""
        conn = termlog.get_db()
        conn.execute(
            "INSERT INTO sessions (name, started_at) VALUES (?, ?)",
            ("test-session", datetime.datetime.now().isoformat())
        )
        conn.commit()
        conn.close()

        args = termlog.argparse.Namespace(session="test-session", command=999)
        result = termlog.cmd_bookmark(args)
        assert result == 1


class TestInit:
    """Tests for init command."""

    def test_init_creates_database(self, temp_db):
        """Test init command initializes database."""
        if termlog.DB_PATH.exists():
            termlog.DB_PATH.unlink()
        args = termlog.argparse.Namespace()
        result = termlog.cmd_init(args)
        assert result == 0
        assert termlog.DB_PATH.exists()


class TestReplay:
    """Tests for replay command."""

    def test_replay_nonexistent_session(self, temp_db):
        """Test replay fails for non-existent session."""
        args = termlog.argparse.Namespace(session="nonexistent", speed=None)
        result = termlog.cmd_replay(args)
        assert result == 1
