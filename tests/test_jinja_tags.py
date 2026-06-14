"""
Tests for the _replace_jinja_authors private helper on GitAuthorsPlugin.
"""

import pytest

from mkdocs_git_authors_plugin.plugin import GitAuthorsPlugin


@pytest.fixture
def plugin():
    """Return a bare GitAuthorsPlugin instance (no config needed for this helper)."""
    return GitAuthorsPlugin()


# ---------------------------------------------------------------------------
# Replacement works with various whitespace / casing combinations
# ---------------------------------------------------------------------------

class TestReplaceJinjaAuthors:
    """Cover _replace_jinja_authors for GIT_SITE_AUTHORS placeholders."""

    def test_exact_lowercase(self, plugin):
        html = "<p>{{ git_site_authors }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == "<p>REPLACED</p>"

    def test_uppercase(self, plugin):
        html = "<p>{{ GIT_SITE_AUTHORS }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == "<p>REPLACED</p>"

    def test_mixed_case(self, plugin):
        html = "<p>{{ Git_Site_Authors }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == "<p>REPLACED</p>"

    def test_no_whitespace(self, plugin):
        html = "<p>{{git_site_authors}}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == "<p>REPLACED</p>"

    def test_extra_whitespace(self, plugin):
        html = "<p>{{   git_site_authors   }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == "<p>REPLACED</p>"

    def test_tabs_and_spaces(self, plugin):
        html = "<p>{{\t git_site_authors \t}}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == "<p>REPLACED</p>"

    def test_multiple_occurrences(self, plugin):
        html = "{{ git_site_authors }} and {{ GIT_SITE_AUTHORS }}"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "X")
        assert result == "X and X"

    def test_replacement_with_html(self, plugin):
        html = "<div>{{ git_site_authors }}</div>"
        replacement = "<ul><li>Alice</li></ul>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", replacement)
        assert result == "<div><ul><li>Alice</li></ul></div>"

    def test_empty_replacement(self, plugin):
        html = "before {{ git_site_authors }} after"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "")
        assert result == "before  after"

    # -------------------------------------------------------------------
    # Non-matching content must be left untouched
    # -------------------------------------------------------------------

    def test_no_match_returns_html_unchanged(self, plugin):
        html = "<p>No placeholder here.</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == html

    def test_different_placeholder_not_affected(self, plugin):
        html = "<p>{{ git_page_authors }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == html

    def test_partial_name_not_matched(self, plugin):
        html = "<p>{{ git_site_auth }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == html

    def test_missing_braces_not_matched(self, plugin):
        html = "<p>git_site_authors</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "REPLACED")
        assert result == html

    def test_surrounding_content_preserved(self, plugin):
        html = "<h1>Title</h1><p>{{ git_site_authors }}</p><footer>end</footer>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "BODY")
        assert result == "<h1>Title</h1><p>BODY</p><footer>end</footer>"
