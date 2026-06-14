"""
Tests for robust Repo initialization fallback in GitAuthorsPlugin.on_config.

Verifies that non-GitCommandError exceptions (e.g. FileNotFoundError when
the git executable is missing) are handled correctly according to the
fallback_to_empty configuration.
"""

from unittest.mock import patch

import pytest
from mkdocs.config.defaults import MkDocsConfig

import mkdocs_git_authors_plugin.plugin as plugin_module
from mkdocs_git_authors_plugin.plugin import GitAuthorsPlugin


def _repo_raises_fnf(*args, **kwargs):
    raise FileNotFoundError("git executable not found")


def _repo_raises_runtime(*args, **kwargs):
    raise RuntimeError("unexpected git failure")


def _make_plugin(fallback_to_empty: bool) -> GitAuthorsPlugin:
    """Create a GitAuthorsPlugin with the given fallback_to_empty setting."""
    plugin = GitAuthorsPlugin()
    plugin.load_config({})
    plugin.config.fallback_to_empty = fallback_to_empty
    return plugin


def _make_mkdocs_config() -> MkDocsConfig:
    """Return a minimal MkDocsConfig with a docs_dir key."""
    cfg = MkDocsConfig("mkdocs.yml")
    cfg.load_dict({"docs_dir": ".", "site_name": "test"})
    cfg.validate()
    return cfg


class TestRepoInitFallback:
    """Repo init raises FileNotFoundError (git not found)."""

    def test_fallback_to_empty_true_no_exception(self, monkeypatch):
        """When fallback_to_empty=True, on_config must not raise and _fallback must be True."""
        monkeypatch.setattr(plugin_module, "Repo", _repo_raises_fnf)

        plugin = _make_plugin(fallback_to_empty=True)
        config = _make_mkdocs_config()

        # Should not raise
        plugin.on_config(config)

        assert plugin._fallback is True
        assert plugin._repo is None

    def test_fallback_to_empty_false_raises(self, monkeypatch):
        """When fallback_to_empty=False, on_config must re-raise the exception."""
        monkeypatch.setattr(plugin_module, "Repo", _repo_raises_fnf)

        plugin = _make_plugin(fallback_to_empty=False)
        config = _make_mkdocs_config()

        with pytest.raises(FileNotFoundError, match="git executable not found"):
            plugin.on_config(config)

    def test_fallback_warning_contains_exception_type(self, monkeypatch):
        """Warning log must contain 'Repo init failed' and the exception type name."""
        monkeypatch.setattr(plugin_module, "Repo", _repo_raises_fnf)

        plugin = _make_plugin(fallback_to_empty=True)
        config = _make_mkdocs_config()

        with patch.object(plugin_module.logger, "warning") as mock_warn:
            plugin.on_config(config)

        mock_warn.assert_called_once()
        fmt_string = mock_warn.call_args[0][0]
        fmt_args = mock_warn.call_args[0][1:]
        msg = fmt_string % fmt_args
        assert "Repo init failed" in msg
        assert "FileNotFoundError" in msg

    def test_debug_log_on_first_failure(self, monkeypatch):
        """First failure should produce a debug log mentioning retry in docs_dir."""
        monkeypatch.setattr(plugin_module, "Repo", _repo_raises_fnf)

        plugin = _make_plugin(fallback_to_empty=True)
        config = _make_mkdocs_config()

        with patch.object(plugin_module.logger, "debug") as mock_debug:
            plugin.on_config(config)

        mock_debug.assert_called()
        found = False
        for call in mock_debug.call_args_list:
            fmt_string = call[0][0]
            fmt_args = call[0][1:]
            msg = fmt_string % fmt_args
            if "retrying in docs_dir" in msg and "FileNotFoundError" in msg:
                found = True
                break
        assert found, f"Expected debug log with 'retrying in docs_dir' and 'FileNotFoundError'"

    def test_runtime_error_also_caught(self, monkeypatch):
        """Other runtime exceptions (not just FileNotFoundError) should be caught too."""
        monkeypatch.setattr(plugin_module, "Repo", _repo_raises_runtime)

        plugin = _make_plugin(fallback_to_empty=True)
        config = _make_mkdocs_config()

        plugin.on_config(config)

        assert plugin._fallback is True
        assert plugin._repo is None
