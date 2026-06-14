"""
Tests for handling empty git command output in Repo.get_authors() and
related methods.

Covers:
- Empty repository (no commits → git blame/log produce empty stdout)
- Shallow clone anomalies (git command succeeds but no blame data)
- Files with no blameable commits
- Authors with empty/whitespace-only names are filtered out
- Real GitCommandError is NOT swallowed
"""

import subprocess
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from mkdocs_git_authors_plugin.git.repo import Repo
from mkdocs_git_authors_plugin.git.command import GitCommand, GitCommandError


DEFAULT_CONFIG = {
    "show_contribution": False,
    "show_line_count": False,
    "show_email_address": True,
    "href": "mailto:{email}",
    "count_empty_lines": True,
    "fallback_to_empty": False,
    "exclude": [],
    "ignore_commits": "",
    "ignore_authors": [],
    "enabled": True,
    "enabled_on_serve": True,
    "sort_authors_by": "name",
    "authorship_threshold_percent": 0,
    "strict": True,
    "add_co_authors": True,
}


def _make_completed_process(args, stdout=b"", stderr=b"", returncode=0):
    """Build a subprocess.CompletedProcess with raw bytes output."""
    return subprocess.CompletedProcess(
        args=args,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


# ---------------------------------------------------------------------------
# GitCommand-level: empty stdout produces an empty list, not ['']
# ---------------------------------------------------------------------------


class TestGitCommandEmptyStdout:
    """Verify that GitCommand correctly handles empty/whitespace stdout."""

    def test_empty_stdout_produces_empty_list(self):
        """Git command succeeds with empty stdout → stdout() returns []."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process([], stdout=b"")
            cmd = GitCommand("log", ["-1", "abc123"])
            cmd.run()
            assert cmd.stdout() == []

    def test_whitespace_only_stdout_produces_empty_list(self):
        """Git command succeeds with whitespace-only stdout → stdout() returns []."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process(
                [], stdout=b"\n\n  \n"
            )
            cmd = GitCommand("log", ["-1", "abc123"])
            cmd.run()
            assert cmd.stdout() == []

    def test_non_zero_return_still_raises(self):
        """A failing git command must still raise GitCommandError."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process(
                [], stdout=b"", stderr=b"fatal: error", returncode=128
            )
            cmd = GitCommand("log", ["-1", "abc123"])
            with pytest.raises(GitCommandError):
                cmd.run()


# ---------------------------------------------------------------------------
# Repo.get_authors(): empty / whitespace-only authors
# ---------------------------------------------------------------------------


class TestRepoGetAuthorsEmpty:
    """Verify Repo.get_authors() handles empty and invalid author data."""

    def test_get_authors_returns_empty_list_when_no_authors(self):
        """No authors collected → get_authors() returns []."""
        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)
        assert repo.get_authors() == []

    def test_get_authors_filters_empty_name(self):
        """An author registered with an empty name is filtered out."""
        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)
        repo.author("", "empty@example.com")
        assert repo.get_authors() == []

    def test_get_authors_filters_whitespace_only_name(self):
        """An author registered with a whitespace-only name is filtered out."""
        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)
        repo.author("   ", "whitespace@example.com")
        assert repo.get_authors() == []

    def test_get_authors_keeps_valid_authors(self):
        """Authors with real names pass through unchanged."""
        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)
        repo.author("Alice", "alice@example.com")
        repo.author("Bob", "bob@example.com")

        result = repo.get_authors()
        assert len(result) == 2
        names = [a.name() for a in result]
        assert "Alice" in names
        assert "Bob" in names

    def test_get_authors_mixed_valid_and_invalid(self):
        """Only valid-name authors are returned; empty-name ones are dropped."""
        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)
        repo.author("Alice", "alice@example.com")
        repo.author("", "empty@example.com")
        repo.author("  ", "ws@example.com")

        result = repo.get_authors()
        assert len(result) == 1
        assert result[0].name() == "Alice"


# ---------------------------------------------------------------------------
# Repo._get_co_authors(): empty git log output
# ---------------------------------------------------------------------------


class TestGetCoAuthorsEmpty:
    """Verify _get_co_authors handles empty git log stdout."""

    def test_empty_git_log_returns_empty_list(self):
        """git log succeeds with empty stdout → _get_co_authors returns []."""
        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process([], stdout=b"")
            result = repo._get_co_authors("abc123def456")

        assert result == []

    def test_real_git_error_is_not_swallowed(self):
        """A failing git log must propagate GitCommandError."""
        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process(
                [], stderr=b"fatal: bad object abc123", returncode=128
            )
            with pytest.raises(GitCommandError):
                repo._get_co_authors("abc123")


# ---------------------------------------------------------------------------
# Page._process_git_blame(): empty git blame output
# ---------------------------------------------------------------------------


class TestPageProcessBlameEmpty:
    """Verify Page._process_git_blame handles empty git blame stdout."""

    def test_empty_git_blame_produces_no_authors(self):
        """git blame succeeds with empty stdout → page has no authors."""
        from mkdocs_git_authors_plugin.git.page import Page

        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process([], stdout=b"")
            page = Page(repo, Path("/fake/index.md"), strict=False)

        assert page.get_authors() == []
        assert page.total_lines() == 0

    def test_empty_git_blame_strict_mode_no_crash(self):
        """Even in strict mode, empty blame output must not crash."""
        from mkdocs_git_authors_plugin.git.page import Page

        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process([], stdout=b"")
            page = Page(repo, Path("/fake/index.md"), strict=True)

        assert page.get_authors() == []

    def test_git_blame_failure_still_raises(self):
        """A failing git blame must still raise GitCommandError (caught by Page)."""
        from mkdocs_git_authors_plugin.git.page import Page

        repo = Repo()
        repo.set_config(DEFAULT_CONFIG)

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = _make_completed_process(
                [], stderr=b"fatal: no such path", returncode=128
            )
            # Page.__init__ catches GitCommandError and logs a warning;
            # the page is still created but with no authors.
            page = Page(repo, Path("/fake/missing.md"), strict=False)

        assert page.get_authors() == []
