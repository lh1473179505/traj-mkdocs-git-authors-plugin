"""
Tests for exclude() with Windows-style globs.

Uses monkeypatch to simulate os.sep == '\\' so the
Windows normalization branch is exercised on any platform.
"""
import os

from mkdocs_git_authors_plugin.exclude import exclude


def test_windows_glob_backslash_matches(monkeypatch):
    """Windows-style glob with backslashes should match a forward-slash src_path."""
    monkeypatch.setattr(os, "sep", "\\")
    assert exclude("a/b/foo.md", ["a\\b\\*"]) is True


def test_windows_glob_drafts_backslash(monkeypatch):
    """drafts\\* glob on Windows should match drafts/subfile.md."""
    monkeypatch.setattr(os, "sep", "\\")
    assert exclude("drafts/readme.md", ["drafts\\*"]) is True


def test_forward_slash_glob_still_works(monkeypatch):
    """Forward-slash globs must keep working when os.sep is backslash."""
    monkeypatch.setattr(os, "sep", "\\")
    assert exclude("a/b/foo.md", ["a/b/*"]) is True


def test_forward_slash_glob_on_unix():
    """Normal forward-slash globs work on Unix (os.sep == '/')."""
    assert exclude("a/b/foo.md", ["a/b/*"]) is True


def test_no_match_returns_false(monkeypatch):
    """Non-matching glob returns False."""
    monkeypatch.setattr(os, "sep", "\\")
    assert exclude("a/b/foo.md", ["x/y/*"]) is False
