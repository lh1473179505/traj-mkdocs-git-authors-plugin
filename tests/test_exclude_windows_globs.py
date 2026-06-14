"""
Test that Windows-style backslash globs match correctly
when os.sep is not a forward slash.
"""
import os

from mkdocs_git_authors_plugin.exclude import exclude


def test_windows_backslash_glob_matches(monkeypatch):
    """A glob using backslash separators should match a forward-slash src_path on Windows."""
    # Simulate Windows path separator
    monkeypatch.setattr(os, "sep", "\\")

    # src_path uses forward slashes (as mkdocs typically provides)
    src_path = "a/b/foo.md"

    # Windows-style glob: backslash between path segments
    assert exclude(src_path, ["a\\b\\*.md"]) is True


def test_windows_nested_backslash_glob(monkeypatch):
    """A deeper nested Windows-style glob should also match."""
    monkeypatch.setattr(os, "sep", "\\")

    src_path = "drafts/sub/bar.md"

    assert exclude(src_path, ["drafts\\sub\\*.md"]) is True


def test_windows_backslash_glob_no_match(monkeypatch):
    """Non-matching Windows-style glob should return False."""
    monkeypatch.setattr(os, "sep", "\\")

    src_path = "a/b/foo.md"

    assert exclude(src_path, ["x\\y\\*.md"]) is False


def test_forward_slash_glob_still_matches_on_windows(monkeypatch):
    """A normal forward-slash glob must continue to work even on Windows."""
    monkeypatch.setattr(os, "sep", "\\")

    src_path = "a/b/foo.md"

    assert exclude(src_path, ["a/b/*.md"]) is True


def test_forward_slash_glob_on_posix():
    """Forward-slash glob on a POSIX-like system (os.sep == '/')."""
    # This test runs without monkeypatching os.sep, assuming the CI / dev
    # environment is POSIX.  It verifies the original code path is untouched.
    src_path = "a/b/foo.md"

    assert exclude(src_path, ["a/b/*.md"]) is True
