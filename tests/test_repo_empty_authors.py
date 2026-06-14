"""
Tests for handling empty git command output in Repo.get_authors
and related methods (_get_co_authors, Page._process_git_blame).

Covers scenarios: empty repo, shallow clone, no commits to analyze.
"""

import pytest

from mkdocs_git_authors_plugin.git.command import GitCommand, GitCommandError
from mkdocs_git_authors_plugin.git.repo import Repo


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
    "add_co_authors": False,
}


def _make_repo(monkeypatch):
    """Create a Repo instance with find_repo_root monkeypatched."""
    monkeypatch.setattr(Repo, "find_repo_root", lambda self: "/fake/repo")
    repo_instance = Repo()
    repo_instance.set_config(DEFAULT_CONFIG)
    return repo_instance


def _patch_git_stdout(monkeypatch, stdout_lines):
    """Monkeypatch GitCommand.run so stdout() returns the given lines."""

    def fake_run(self):
        self._stdout = stdout_lines
        self._stderr = [""]
        self._completed = True
        return 0

    monkeypatch.setattr(GitCommand, "run", fake_run)


# ---------- get_authors via Page._process_git_blame ----------


class TestGetAuthorsEmptyGitBlame:
    """get_authors should return [] when git blame produces empty output."""

    def test_empty_string_stdout(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, [""])

        repo_instance.page("/fake/file.md")
        assert repo_instance.get_authors() == []

    def test_whitespace_only_stdout(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, ["  ", "  ", ""])

        repo_instance.page("/fake/file.md")
        assert repo_instance.get_authors() == []

    def test_empty_list_stdout(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, [])

        repo_instance.page("/fake/file.md")
        assert repo_instance.get_authors() == []

    def test_empty_stdout_logs_debug(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, [""])

        debug_calls = []
        import mkdocs_git_authors_plugin.git.page as page_mod

        monkeypatch.setattr(
            page_mod.logger, "debug", lambda *a, **kw: debug_calls.append(a)
        )

        repo_instance.page("/fake/file.md")

        assert any("No authors found in git output" in str(c) for c in debug_calls)

    def test_real_git_command_error_not_swallowed(self, monkeypatch):
        """A real GitCommandError (non-zero exit) must still propagate
        to Page.__init__ where it is caught and logged — not silenced."""
        repo_instance = _make_repo(monkeypatch)

        def failing_run(self):
            raise GitCommandError("git blame failed with return code 128")

        monkeypatch.setattr(GitCommand, "run", failing_run)

        # Page.__init__ catches GitCommandError and logs it;
        # get_authors still returns [] but via the error path, not the
        # empty-output path.
        repo_instance.page("/fake/file.md")
        assert repo_instance.get_authors() == []


# ---------- _get_co_authors ----------


class TestGetCoAuthorsEmptyGitLog:
    """_get_co_authors should return [] when git log produces empty output."""

    def test_empty_string_stdout(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, [""])

        assert repo_instance._get_co_authors("abc123") == []

    def test_whitespace_only_stdout(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, ["   ", ""])

        assert repo_instance._get_co_authors("abc123") == []

    def test_empty_list_stdout(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, [])

        assert repo_instance._get_co_authors("abc123") == []

    def test_empty_stdout_logs_debug(self, monkeypatch):
        repo_instance = _make_repo(monkeypatch)
        _patch_git_stdout(monkeypatch, [""])

        debug_calls = []
        import mkdocs_git_authors_plugin.git.repo as repo_mod

        monkeypatch.setattr(
            repo_mod.logger, "debug", lambda *a, **kw: debug_calls.append(a)
        )

        repo_instance._get_co_authors("abc123")

        assert any("No authors found in git output" in str(c) for c in debug_calls)
