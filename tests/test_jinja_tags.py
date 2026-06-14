"""
Tests for GitAuthorsPlugin._replace_jinja_authors helper.
"""

import pytest

from mkdocs_git_authors_plugin.plugin import GitAuthorsPlugin


@pytest.fixture
def plugin():
    return GitAuthorsPlugin()


class TestReplaceJinjaAuthors:
    """Direct unit tests for _replace_jinja_authors."""

    def test_basic_replacement(self, plugin):
        html = "<p>{{ git_site_authors }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Alice</p>"

    def test_uppercase(self, plugin):
        html = "<p>{{ GIT_SITE_AUTHORS }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Alice</p>"

    def test_mixed_case(self, plugin):
        html = "<p>{{ Git_Site_Authors }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Alice</p>"

    def test_extra_whitespace(self, plugin):
        html = "<p>{{   git_site_authors   }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Alice</p>"

    def test_mixed_case_with_extra_whitespace(self, plugin):
        html = "<p>{{  GIT_SITE_AUTHORS  }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Alice</p>"

    def test_no_whitespace(self, plugin):
        html = "<p>{{git_site_authors}}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Alice</p>"

    def test_non_matching_text_unchanged(self, plugin):
        html = "<p>Hello World</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Hello World</p>"

    def test_other_placeholder_unchanged(self, plugin):
        html = "<p>{{ git_page_authors }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>{{ git_page_authors }}</p>"

    def test_multiple_occurrences(self, plugin):
        html = "<p>{{ git_site_authors }}</p><div>{{ GIT_SITE_AUTHORS }}</div>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "Alice")
        assert result == "<p>Alice</p><div>Alice</div>"

    def test_empty_replacement(self, plugin):
        html = "<p>{{ git_site_authors }}</p>"
        result = plugin._replace_jinja_authors(html, "git_site_authors", "")
        assert result == "<p></p>"

    def test_page_authors_placeholder(self, plugin):
        html = "<p>{{  GIT_PAGE_AUTHORS  }}</p>"
        result = plugin._replace_jinja_authors(html, "git_page_authors", "Bob")
        assert result == "<p>Bob</p>"
