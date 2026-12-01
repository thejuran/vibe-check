"""Size limit for the files the plugin folder ships.

The plugin directory review may hold a submission that carries a text file
larger than 256 KiB. Every tracked file under plugins/vibe-check is checked
against that limit; images are exempt. The tracked-file list comes from
`git ls-files`, so an untracked local file (an editor backup, a stray
`.DS_Store`) never counts.

    oversized(entries)   the pure checker: (path, size) pairs over the limit
    TestOversized        boundary cases: one byte over, exactly at, image
    TestLivePluginFolder the tracked plugin files, read from git
"""

import os
import subprocess
import sys
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

PLUGIN_ROOT = os.path.dirname(SCRIPTS_DIR)
REPO_ROOT = os.path.dirname(os.path.dirname(PLUGIN_ROOT))
PLUGIN_REL = "plugins/vibe-check"

MAX_TEXT_FILE_BYTES = 262144
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".ico")
GIT_TIMEOUT_SECONDS = 30


def oversized(entries):
    """Paths from (path, size) pairs whose size is above the limit and that
    are not images, in input order."""
    return [path for path, size in entries
            if size > MAX_TEXT_FILE_BYTES
            and not path.lower().endswith(IMAGE_EXTENSIONS)]


def _git_env():
    """os.environ without inherited `GIT_*` variables (a hook or a linked
    worktree may set GIT_DIR or GIT_INDEX_FILE)."""
    env = dict(os.environ)
    for key in list(env):
        if key.startswith("GIT_"):
            del env[key]
    return env


def tracked_plugin_files():
    """(repo-relative path, size in bytes) for every tracked file under the
    plugin folder."""
    out = subprocess.run(
        ["git", "-C", REPO_ROOT, "ls-files", "-z", "--", PLUGIN_REL],
        check=True, capture_output=True, timeout=GIT_TIMEOUT_SECONDS,
        env=_git_env()).stdout
    paths = [p.decode("utf-8", "surrogateescape") for p in out.split(b"\0") if p]
    return [(p, os.path.getsize(os.path.join(REPO_ROOT, p))) for p in paths]


class TestOversized(unittest.TestCase):

    def test_one_byte_over_the_limit_is_reported(self):
        self.assertEqual(oversized([("plugins/vibe-check/a.py", 262145)]),
                         ["plugins/vibe-check/a.py"])

    def test_exactly_the_limit_is_not_reported(self):
        self.assertEqual(oversized([("plugins/vibe-check/a.py", 262144)]), [])

    def test_an_image_of_any_size_is_not_reported(self):
        self.assertEqual(oversized([("plugins/vibe-check/a.png", 10 ** 9),
                                    ("plugins/vibe-check/b.JPG", 10 ** 9)]), [])

    def test_only_the_oversized_entries_are_reported(self):
        self.assertEqual(oversized([("a.md", 10), ("b.md", 262145),
                                    ("c.svg", 262145), ("d.json", 300000)]),
                         ["b.md", "d.json"])


class TestLivePluginFolder(unittest.TestCase):

    def test_tracked_listing_is_not_empty(self):
        entries = tracked_plugin_files()
        self.assertTrue(entries, "git ls-files listed no plugin files")
        self.assertIn(PLUGIN_REL + "/.claude-plugin/plugin.json",
                      [p for p, _ in entries])

    def test_no_tracked_text_file_is_over_the_limit(self):
        self.assertEqual(oversized(tracked_plugin_files()), [])


if __name__ == "__main__":
    unittest.main()
