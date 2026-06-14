"""
Tests for the build-level site_authors cache in GitAuthorsPlugin.

Verifies:
* site_authors_summary is computed only once per build across multiple pages
* page_authors_summary is still computed for each individual page
* cache is cleared when on_config starts a new build
* fallback / exclude / _is_enabled early-return paths are unaffected
"""

from unittest.mock import MagicMock, patch

from mkdocs_git_authors_plugin.plugin import GitAuthorsPlugin


# ---------------------------------------------------------------------------
# Lightweight fakes
# ---------------------------------------------------------------------------


class FakeConfig:
    """Mimics the subset of GitAuthorsPluginConfig used by on_page_context."""

    def __init__(self):
        self.enabled = True
        self.enabled_on_serve = True
        self.exclude = []
        self.fallback_to_empty = False
        self.show_contribution = False
        self.show_line_count = False
        self.show_email_address = True
        self.href = "mailto:{email}"
        self.count_empty_lines = True
        self.ignore_commits = ""
        self.ignore_authors = []
        self.authorship_threshold_percent = 0
        self.sort_authors_by = "name"
        self.strict = True

    def __getitem__(self, key):
        return getattr(self, key)

    def __contains__(self, key):
        return hasattr(self, key)

    def get(self, key, default=None):
        return getattr(self, key, default)


class FakeFile:
    def __init__(self, src_path, abs_src_path=None):
        self.src_path = src_path
        self.abs_src_path = abs_src_path or src_path


class FakePage:
    def __init__(self, src_path):
        self.file = FakeFile(src_path, f"/abs/{src_path}")


class FakePageObj:
    """Stands in for the Page domain object returned by repo.page()."""

    def __init__(self):
        self._authors = []

    def get_authors(self):
        return self._authors


class FakeRepo:
    """Fake Repo that records how many times get_authors() is called."""

    def __init__(self):
        self.get_authors_call_count = 0
        self._authors = []
        self._pages = {}
        self._root = "/fake/root"

    def get_authors(self):
        self.get_authors_call_count += 1
        return self._authors

    def page(self, path):
        if path not in self._pages:
            self._pages[path] = FakePageObj()
        return self._pages[path]

    def set_config(self, config):
        pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_plugin():
    """Return a GitAuthorsPlugin wired up with fakes, ready for testing."""
    plugin = GitAuthorsPlugin()
    plugin.config = FakeConfig()

    fake_repo = FakeRepo()
    plugin._repo = fake_repo
    plugin._fallback = False
    plugin.is_serve = False
    # Simulate that on_config already ran (and cleared the cache)
    plugin._site_authors_summary_cache = None

    return plugin, fake_repo


def _call_on_page_context(plugin, page):
    """Convenience wrapper around on_page_context."""
    ctx = {}
    plugin.on_page_context(
        ctx,
        page=page,
        config=MagicMock(),
        nav=MagicMock(),
    )
    return ctx


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary")
def test_site_authors_summary_called_once(mock_site_summary, mock_page_summary):
    """
    Calling on_page_context for two different pages must invoke
    site_authors_summary exactly once while page_authors_summary
    is called once per page.

    Note: repo.get_authors() is also called inside on_page_context
    for the git_info dict (uncached), so its total count will be
    higher. The key assertion is that *site_authors_summary* (the
    expensive HTML formatter) is called only once.
    """
    mock_site_summary.return_value = "<ul>site authors</ul>"
    mock_page_summary.side_effect = lambda p, c: f"<span>page:{p}</span>"

    plugin, fake_repo = _make_plugin()

    page1 = FakePage("page1.md")
    page2 = FakePage("page2.md")

    _call_on_page_context(plugin, page1)
    _call_on_page_context(plugin, page2)

    # --- site-level summary: computed only once (the cache works) ---
    assert mock_site_summary.call_count == 1, (
        f"site_authors_summary should be called once, got {mock_site_summary.call_count}"
    )

    # --- page-level: computed for each page ---
    assert mock_page_summary.call_count == 2, (
        f"page_authors_summary should be called twice, got {mock_page_summary.call_count}"
    )


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary")
def test_cached_value_is_reused(mock_site_summary, mock_page_summary):
    """Both pages must receive the identical cached site_authors string."""
    mock_site_summary.return_value = "<ul>cached site authors</ul>"
    mock_page_summary.return_value = "<span>page</span>"

    plugin, _ = _make_plugin()

    ctx1 = _call_on_page_context(plugin, FakePage("a.md"))
    ctx2 = _call_on_page_context(plugin, FakePage("b.md"))

    assert ctx1["git_site_authors"] == "<ul>cached site authors</ul>"
    assert ctx2["git_site_authors"] == "<ul>cached site authors</ul>"


@patch("mkdocs_git_authors_plugin.plugin.raise_ci_warnings")
@patch("mkdocs_git_authors_plugin.plugin.Repo")
@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary")
def test_cache_cleared_by_on_config(
    mock_site_summary, mock_page_summary, mock_repo_cls, mock_ci_warn
):
    """
    After on_config runs, the cache must be reset so the next
    on_page_context recomputes site_authors_summary.
    """
    mock_site_summary.return_value = "<ul>site</ul>"
    mock_page_summary.return_value = "<span>page</span>"

    plugin, original_fake_repo = _make_plugin()

    # First build: populate cache
    _call_on_page_context(plugin, FakePage("a.md"))
    assert mock_site_summary.call_count == 1

    # Simulate a new build starting.
    # on_config will try to create a real Repo; we let it succeed
    # with a mock, then re-install our FakeRepo so on_page_context
    # can continue to work.
    new_fake_repo = FakeRepo()
    mock_repo_cls.return_value = new_fake_repo

    plugin.on_config(MagicMock())

    # After on_config, cache must be empty
    assert plugin._site_authors_summary_cache is None

    # Restore our fake repo for the next page call
    plugin._repo = original_fake_repo

    # Next page call should recompute (cache was cleared)
    _call_on_page_context(plugin, FakePage("b.md"))
    assert mock_site_summary.call_count == 2, (
        "site_authors_summary should be called again after on_config reset the cache"
    )


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary")
def test_fallback_skips_caching(mock_site_summary, mock_page_summary):
    """When _fallback is True, on_page_context returns early without computing."""
    plugin, _ = _make_plugin()
    plugin._fallback = True

    ctx = _call_on_page_context(plugin, FakePage("a.md"))

    mock_site_summary.assert_not_called()
    mock_page_summary.assert_not_called()
    assert "git_site_authors" not in ctx


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary")
def test_disabled_plugin_skips_caching(mock_site_summary, mock_page_summary):
    """When plugin is disabled, on_page_context returns early."""
    plugin, _ = _make_plugin()
    plugin.config.enabled = False

    ctx = _call_on_page_context(plugin, FakePage("a.md"))

    mock_site_summary.assert_not_called()
    mock_page_summary.assert_not_called()
    assert "git_site_authors" not in ctx


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary")
def test_excluded_page_skips_caching(mock_site_summary, mock_page_summary):
    """Excluded pages must not trigger site_authors computation."""
    plugin, _ = _make_plugin()
    plugin.config.exclude = ["secret.md"]

    ctx = _call_on_page_context(plugin, FakePage("secret.md"))

    mock_site_summary.assert_not_called()
    mock_page_summary.assert_not_called()
    assert "git_site_authors" not in ctx


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary")
def test_three_pages_still_one_site_call(mock_site_summary, mock_page_summary):
    """Stress test: three pages must still result in exactly one site summary call."""
    mock_site_summary.return_value = "<ul>site</ul>"
    mock_page_summary.return_value = "<span>page</span>"

    plugin, fake_repo = _make_plugin()

    for name in ("alpha.md", "beta.md", "gamma.md"):
        _call_on_page_context(plugin, FakePage(name))

    # site_authors_summary called exactly once, cached for all 3 pages
    assert mock_site_summary.call_count == 1
    # page_authors_summary called once per page
    assert mock_page_summary.call_count == 3
