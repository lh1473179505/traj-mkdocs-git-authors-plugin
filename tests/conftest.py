"""Ensure local source package takes priority over other editable installs."""
import os
import sys

# Insert our src directory at the front of sys.path so that
# the local source is always imported regardless of which
# editable install is currently active.
_src = os.path.join(os.path.dirname(__file__), os.pardir, "src")
_src = os.path.normpath(os.path.abspath(_src))
if _src not in sys.path:
    sys.path.insert(0, _src)

# Purge any previously cached imports of the package so they
# get re-imported from the local source.
_to_remove = [k for k in sys.modules if k.startswith("mkdocs_git_authors_plugin")]
for k in _to_remove:
    del sys.modules[k]
