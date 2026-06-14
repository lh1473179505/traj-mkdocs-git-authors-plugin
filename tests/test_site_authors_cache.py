"""
Tests for site_authors_summary caching in on_page_context.

Verifies that:
- site_authors_summary is computed only once across multiple page contexts (cached)
- page_authors_summary is still computed per-page (not cached)
- Cache is cleared on each new build (on_config)
"""

from unittest.mock import MagicMock, patch

from mkdocs_git_authors_plugin.plugin import GitAuthorsPlugin


def _make_plugin():
    """Create a plugin instance with mocked internals ready for on_page_context."""
    plugin = GitAuthorsPlugin()

    # Mock config attributes accessed by _is_enabled and on_page_context
    plugin.config = MagicMock()
    plugin.config.enabled = True
    plugin.config.enabled_on_serve = True
    plugin.config.exclude = []

    plugin._fallback = False

    # Mock repo
    mock_repo = MagicMock()
    mock_repo.get_authors.return_value = ["author_a", "author_b"]

    mock_page_obj = MagicMock()
    mock_page_obj.get_authors.return_value = ["author_a"]
    mock_repo.page.return_value = mock_page_obj

    plugin._repo = mock_repo
    return plugin, mock_repo


def _make_page(src_path, abs_src_path):
    """Create a mock page object."""
    page = MagicMock()
    page.file.src_path = src_path
    page.file.abs_src_path = abs_src_path
    return page


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors", return_value=[])
@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary", return_value="<page>")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary", return_value="<site>")
def test_site_authors_summary_cached_across_pages(
    mock_site_summary, mock_page_summary, mock_page_authors
):
    """site_authors_summary should be called only once for two different pages."""
    plugin, mock_repo = _make_plugin()

    page1 = _make_page("page1.md", "/docs/page1.md")
    page2 = _make_page("page2.md", "/docs/page2.md")

    nav = MagicMock()
    config = MagicMock()

    ctx1 = plugin.on_page_context({}, page=page1, config=config, nav=nav)
    ctx2 = plugin.on_page_context({}, page=page2, config=config, nav=nav)

    # site_authors_summary called only once (cached on second call)
    assert mock_site_summary.call_count == 1

    # page_authors_summary called once per page
    assert mock_page_summary.call_count == 2

    # Both contexts get the cached site_authors value
    assert ctx1["git_site_authors"] == "<site>"
    assert ctx2["git_site_authors"] == "<site>"

    # page_authors are still per-page
    assert ctx1["git_page_authors"] == "<page>"
    assert ctx2["git_page_authors"] == "<page>"


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors", return_value=[])
@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary", return_value="<page>")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary", return_value="<site>")
def test_cache_cleared_on_new_build(
    mock_site_summary, mock_page_summary, mock_page_authors
):
    """Cache should be invalidated when on_config starts a new build."""
    plugin, mock_repo = _make_plugin()

    page1 = _make_page("page1.md", "/docs/page1.md")
    nav = MagicMock()
    config = MagicMock()

    # First build - populates cache
    plugin.on_page_context({}, page=page1, config=config, nav=nav)
    assert mock_site_summary.call_count == 1

    # Simulate a new build: on_config clears cache
    # We need to mock on_config enough to not fail
    plugin.config.authorship_threshold_percent = 50
    with patch("mkdocs_git_authors_plugin.plugin.Repo") as MockRepo:
        MockRepo.return_value = mock_repo
        mock_repo.set_config = MagicMock()
        with patch("mkdocs_git_authors_plugin.plugin.raise_ci_warnings"):
            plugin.on_config(MagicMock())

    # After on_config, cache should be cleared
    assert plugin._site_authors_summary_cache is None

    # Second build - should recompute
    plugin.on_page_context({}, page=page1, config=config, nav=nav)
    assert mock_site_summary.call_count == 2


@patch("mkdocs_git_authors_plugin.plugin.util.page_authors", return_value=[])
@patch("mkdocs_git_authors_plugin.plugin.util.page_authors_summary")
@patch("mkdocs_git_authors_plugin.plugin.util.site_authors_summary", return_value="<site>")
def test_page_authors_computed_per_page(
    mock_site_summary, mock_page_summary, mock_page_authors
):
    """page_authors_summary receives different page objects for each page."""
    plugin, mock_repo = _make_plugin()

    # Return different values per page to verify independence
    mock_page_summary.side_effect = ["<page1_authors>", "<page2_authors>"]

    page1 = _make_page("page1.md", "/docs/page1.md")
    page2 = _make_page("page2.md", "/docs/page2.md")
    nav = MagicMock()
    config = MagicMock()

    ctx1 = plugin.on_page_context({}, page=page1, config=config, nav=nav)
    ctx2 = plugin.on_page_context({}, page=page2, config=config, nav=nav)

    assert ctx1["git_page_authors"] == "<page1_authors>"
    assert ctx2["git_page_authors"] == "<page2_authors>"
    assert ctx1["git_site_authors"] == ctx2["git_site_authors"] == "<site>"
