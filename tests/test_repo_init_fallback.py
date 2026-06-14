"""
Tests for robust Repo initialisation fallback in GitAuthorsPlugin.on_config.

When Repo() raises *any* exception (not only GitCommandError), the plugin
should gracefully fall back instead of crashing the build.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from mkdocs_git_authors_plugin import plugin as plugin_module
from mkdocs_git_authors_plugin.plugin import GitAuthorsPlugin


def _make_plugin(fallback_to_empty: bool) -> GitAuthorsPlugin:
    """Create a plugin instance with the minimal config needed for on_config."""
    p = GitAuthorsPlugin()
    p.config = SimpleNamespace(
        enabled=True,
        enabled_on_serve=True,
        fallback_to_empty=fallback_to_empty,
        authorship_threshold_percent=0,
        exclude=None,
    )
    return p


class TestRepoInitFallback:
    """Verify that on_config handles arbitrary exceptions from Repo()."""

    def test_fallback_on_file_not_found_error(self, monkeypatch):
        """
        When Repo raises FileNotFoundError (e.g. git binary missing),
        on_config should NOT raise and _fallback should be True
        if fallback_to_empty is True.
        """
        monkeypatch.setattr(
            plugin_module,
            "Repo",
            MagicMock(side_effect=FileNotFoundError("git not found")),
        )

        p = _make_plugin(fallback_to_empty=True)
        config = {"docs_dir": "."}

        # Must not raise
        p.on_config(config)

        assert p._fallback is True
        assert p._repo is None

    def test_fallback_on_generic_exception(self, monkeypatch):
        """
        Any other RuntimeError from Repo should also be caught and
        result in a graceful fallback.
        """
        monkeypatch.setattr(
            plugin_module,
            "Repo",
            MagicMock(side_effect=RuntimeError("unexpected failure")),
        )

        p = _make_plugin(fallback_to_empty=True)
        config = {"docs_dir": "."}

        p.on_config(config)

        assert p._fallback is True
        assert p._repo is None

    def test_reraise_when_fallback_disabled(self, monkeypatch):
        """
        When fallback_to_empty is False and Repo raises, the original
        exception must propagate.
        """
        monkeypatch.setattr(
            plugin_module,
            "Repo",
            MagicMock(side_effect=FileNotFoundError("git not found")),
        )

        p = _make_plugin(fallback_to_empty=False)
        config = {"docs_dir": "."}

        with pytest.raises(FileNotFoundError, match="git not found"):
            p.on_config(config)

    def test_first_attempt_fails_second_succeeds(self, monkeypatch):
        """
        If the first Repo() call fails but the second (inside docs_dir)
        succeeds, _fallback should remain False and _repo should be set.
        """
        fake_repo = MagicMock()
        call_count = {"n": 0}

        def side_effect():
            call_count["n"] += 1
            if call_count["n"] == 1:
                raise FileNotFoundError("git not found")
            return fake_repo

        monkeypatch.setattr(plugin_module, "Repo", MagicMock(side_effect=side_effect))
        # Patch raise_ci_warnings so it doesn't interfere
        monkeypatch.setattr(plugin_module, "raise_ci_warnings", MagicMock())

        p = _make_plugin(fallback_to_empty=True)
        config = {"docs_dir": "."}

        p.on_config(config)

        assert p._fallback is False
        assert p._repo is fake_repo
