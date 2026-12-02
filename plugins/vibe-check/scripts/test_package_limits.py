"""Size limit for the files the plugin folder ships.

The plugin directory review may hold a submission that carries a text file
larger than 256 KiB. Every tracked file under plugins/vibe-check is checked
against that limit; images are exempt. The tracked-file list comes from
`git ls-files`, so an untracked local file (an editor backup, a stray
`.DS_Store`) never counts.

    oversized(entries)   the pure checker: (path, size) pairs over the limit
    TestOversized        boundary cases: one byte over, exactly at, image
    TestLivePluginFolder the tracked plugin files, read from git

The manifest and the listing icon (Phase 71, D-13, D-14):

    png_problems(data)                  a square PNG, 512 to 2048 pixels,
                                        under 2 MB; no SVG or WebP
    manifest_problems(data, plugin_dir) version 2.16.0, `network.hosts`
                                        exactly ["api.github.com"], an
                                        `icon` path inside the plugin folder
                                        that names an existing file
    TestPng, TestManifest               boundary cases on in-memory data
    TestLiveManifest                    the real plugin.json and icon.png
"""

import json
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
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

MANIFEST = os.path.join(PLUGIN_ROOT, ".claude-plugin", "plugin.json")
RELEASE_VERSION = "2.16.0"
# The hosts the plugin's own commands reach: `gh pr view --json` and
# `gh pr diff` (observed with GH_DEBUG=api). Codex traffic is the separate
# Codex plugin's, described in README prose, not declared here.
NETWORK_HOSTS = ["api.github.com"]
ICON_REL = "./.claude-plugin/icon.png"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
ICON_MIN_PIXELS = 512
ICON_MAX_PIXELS = 2048
ICON_MAX_BYTES = 2 * 1024 * 1024   # the file must be under 2 MB


def oversized(entries):
    """Paths from (path, size) pairs whose size is above the limit and that
    are not images, in input order."""
    return [path for path, size in entries
            if size > MAX_TEXT_FILE_BYTES
            and not path.lower().endswith(IMAGE_EXTENSIONS)]


def png_problems(data):
    """Named problems for icon bytes: format, signature, IHDR, shape, pixel
    bounds and file size. Only the header is read; pixels are not decoded."""
    head = data[:256].lstrip()
    if head.startswith(b"<?xml") or head.startswith(b"<svg") \
            or b"<svg" in head:
        return ["SVG is not accepted"]
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ["WebP is not accepted"]
    if not data.startswith(PNG_SIGNATURE):
        return ["not a PNG signature"]
    problems = []
    if len(data) < 33 or data[12:16] != b"IHDR":
        problems.append("missing IHDR")
    else:
        width, height = struct.unpack(">II", data[16:24])
        if width != height:
            problems.append("not square: %dx%d" % (width, height))
        side = min(width, height)
        if side < ICON_MIN_PIXELS:
            problems.append("smaller than %d pixels" % ICON_MIN_PIXELS)
        if max(width, height) > ICON_MAX_PIXELS:
            problems.append("larger than %d pixels" % ICON_MAX_PIXELS)
    if len(data) >= ICON_MAX_BYTES:
        problems.append("2 MB or larger")
    return problems


def manifest_problems(data, plugin_dir):
    """Named problems for a parsed plugin.json: the release version, the
    network disclosure and the icon path (relative, inside `plugin_dir`,
    naming an existing file)."""
    problems = []
    if data.get("version") != RELEASE_VERSION:
        problems.append("version is not %s" % RELEASE_VERSION)
    network = data.get("network")
    if not isinstance(network, dict):
        problems.append("network missing")
    elif network.get("hosts") != NETWORK_HOSTS:
        problems.append("network.hosts is not exactly %s" % NETWORK_HOSTS)
    icon = data.get("icon")
    if not isinstance(icon, str) or not icon:
        problems.append("icon missing")
        return problems
    if os.path.isabs(icon):
        problems.append("icon path is absolute")
        return problems
    root = os.path.realpath(plugin_dir)
    target = os.path.realpath(os.path.join(root, icon))
    if os.path.commonpath([root, target]) != root:
        problems.append("icon path leaves the plugin folder")
        return problems
    if not os.path.isfile(target):
        problems.append("icon file absent")
    return problems


def _chunk(kind, body):
    return (struct.pack(">I", len(body)) + kind + body
            + struct.pack(">I", zlib.crc32(kind + body) & 0xffffffff))


def make_png(width, height, total_bytes=None):
    """A minimal RGBA PNG of `width` x `height`; with `total_bytes`, padded
    with one ancillary chunk to exactly that length."""
    raw = (b"\x00" + b"\x00" * (4 * width)) * height
    head = PNG_SIGNATURE + _chunk(
        b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    body = _chunk(b"IDAT", zlib.compress(raw, 1))
    end = _chunk(b"IEND", b"")
    data = head + body + end
    if total_bytes is not None:
        pad = total_bytes - len(data) - 12
        assert pad >= 0, "PNG already larger than %d bytes" % total_bytes
        data = head + body + _chunk(b"zzPd", b"\x00" * pad) + end
        assert len(data) == total_bytes
    return data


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


class TestPng(unittest.TestCase):

    def test_square_png_at_each_allowed_size_is_clean(self):
        for side in (512, 1024, 2048):
            with self.subTest(side=side):
                self.assertEqual(png_problems(make_png(side, side)), [])

    def test_pixel_bounds(self):
        self.assertEqual(png_problems(make_png(511, 511)),
                         ["smaller than 512 pixels"])
        self.assertEqual(png_problems(make_png(2049, 2049)),
                         ["larger than 2048 pixels"])

    def test_not_square(self):
        self.assertIn("not square: 1024x1023",
                      png_problems(make_png(1024, 1023)))

    def test_size_boundary(self):
        self.assertEqual(png_problems(make_png(512, 512, ICON_MAX_BYTES - 1)),
                         [])
        self.assertEqual(png_problems(make_png(512, 512, ICON_MAX_BYTES)),
                         ["2 MB or larger"])

    def test_bad_signature_and_missing_ihdr(self):
        data = make_png(512, 512)
        self.assertEqual(png_problems(b"\x00" + data[1:]),
                         ["not a PNG signature"])
        self.assertEqual(png_problems(data[:12] + b"IHDX" + data[16:]),
                         ["missing IHDR"])
        self.assertEqual(png_problems(PNG_SIGNATURE), ["missing IHDR"])

    def test_svg_and_webp_are_refused(self):
        self.assertEqual(png_problems(
            b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg"/>'),
            ["SVG is not accepted"])
        self.assertEqual(png_problems(b'<svg width="512"></svg>'),
                         ["SVG is not accepted"])
        self.assertEqual(png_problems(b"RIFF\x00\x00\x00\x00WEBPVP8 "),
                         ["WebP is not accepted"])


class TestManifest(unittest.TestCase):

    def setUp(self):
        self.plugin_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.plugin_dir)
        os.mkdir(os.path.join(self.plugin_dir, ".claude-plugin"))
        with open(os.path.join(self.plugin_dir, ".claude-plugin", "icon.png"),
                  "wb") as fh:
            fh.write(make_png(512, 512))

    def target(self, **changes):
        data = {"name": "vibe-check", "version": RELEASE_VERSION,
                "icon": ICON_REL, "network": {"hosts": list(NETWORK_HOSTS)}}
        data.update(changes)
        return data

    def problems(self, data):
        return manifest_problems(data, self.plugin_dir)

    def test_target_manifest_is_clean(self):
        self.assertEqual(self.problems(self.target()), [])

    def test_version_not_2_16_0(self):
        self.assertIn("version is not 2.16.0",
                      self.problems(self.target(version="2.15.0")))

    def test_network_missing(self):
        data = self.target()
        del data["network"]
        self.assertIn("network missing", self.problems(data))

    def test_hosts_not_exact(self):
        expected = "network.hosts is not exactly ['api.github.com']"
        for hosts in ([], ["api.github.com", "api.openai.com"],
                      ["https://api.github.com"], ["github.com"]):
            with self.subTest(hosts=hosts):
                self.assertIn(expected, self.problems(
                    self.target(network={"hosts": hosts})))

    def test_openai_host_added_mutant(self):
        data = self.target()
        data["network"]["hosts"].append("api.openai.com")
        self.assertIn("network.hosts is not exactly ['api.github.com']",
                      self.problems(data))

    def test_icon_missing_absolute_outside_absent(self):
        data = self.target()
        del data["icon"]
        self.assertIn("icon missing", self.problems(data))
        self.assertIn("icon path is absolute", self.problems(
            self.target(icon=os.path.join(self.plugin_dir, ".claude-plugin",
                                          "icon.png"))))
        self.assertIn("icon path leaves the plugin folder", self.problems(
            self.target(icon="../icon.png")))
        self.assertIn("icon file absent", self.problems(
            self.target(icon="./.claude-plugin/missing.png")))


class TestLiveManifest(unittest.TestCase):

    def manifest(self):
        with open(MANIFEST, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def test_live_manifest_has_no_problems(self):
        self.assertEqual(manifest_problems(self.manifest(), PLUGIN_ROOT), [])

    def test_live_icon_is_a_valid_png(self):
        icon = self.manifest().get("icon")
        self.assertEqual(icon, ICON_REL)
        with open(os.path.join(PLUGIN_ROOT, icon), "rb") as fh:
            self.assertEqual(png_problems(fh.read()), [])


if __name__ == "__main__":
    unittest.main()
