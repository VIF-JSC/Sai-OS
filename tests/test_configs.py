"""Syntax checks for config files + CLI smoke tests (no build required)."""

from __future__ import annotations

import configparser
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
RFS = ROOT / "os/rootfs"


def parse_ini(path: Path):
    cfg = configparser.RawConfigParser(strict=False)
    cfg.read_string(path.read_text())
    return cfg


class ConfigSyntaxTests(unittest.TestCase):
    def test_dconf_and_gschema_parse(self):
        for p in [RFS / "etc/dconf/db/local.d/00-sai-desktop",
                  RFS / "usr/share/glib-2.0/schemas/99_sai.gschema.override"]:
            with self.subTest(file=p.name):
                parse_ini(p)

    def test_desktop_entries_parse_and_have_exec(self):
        for p in RFS.rglob("*.desktop"):
            with self.subTest(file=str(p.relative_to(RFS))):
                cfg = parse_ini(p)
                self.assertIn("Desktop Entry", cfg)
                self.assertTrue(cfg.get("Desktop Entry", "Exec"))
                self.assertTrue(cfg.get("Desktop Entry", "Type"))

    def test_systemd_units_parse(self):
        for p in (RFS / "usr/lib/systemd/system").glob("sai-*"):
            with self.subTest(file=p.name):
                cfg = parse_ini(p)
                self.assertIn("Unit", cfg)

    def test_json_files_valid(self):
        for p in RFS.rglob("*.json"):
            with self.subTest(file=str(p.relative_to(RFS))):
                json.loads(p.read_text())

    def test_wallpaper_references_exist(self):
        """Every backgrounds/sai/*.png path referenced in config must exist."""
        import re
        refs = set()
        for p in [RFS / "usr/share/glib-2.0/schemas/99_sai.gschema.override",
                  RFS / "etc/lightdm/slick-greeter.conf",
                  RFS / "usr/bin/sai-theme-apply"]:
            refs |= set(re.findall(r"/usr/share/backgrounds/sai/[\w.-]+", p.read_text()))
        self.assertTrue(refs)
        for r in refs:
            self.assertTrue((RFS / r.lstrip("/")).is_file(), f"missing file: {r}")



class NoLogoTests(unittest.TestCase):
    """The OS ships no logo; the only brand display is "SaiOS" in the installer's last dialog."""

    def test_no_logo_files_shipped(self):
        for rel in ("usr/share/backgrounds/sai/watermark.png",
                    "usr/share/backgrounds/sai/plymouth-logo.png",
                    "usr/share/pixmaps/sai-lockup.png",
                    "usr/share/pixmaps/sai-logo-full.png",
                    "usr/share/sai/ascii-logo.txt",
                    "usr/share/sai/ascii-logo-color.ansi"):
            self.assertFalse((RFS / rel).exists(), rel)

    def test_icons_are_the_neutral_glyph(self):
        """Icon SVGs must be the vector grid from brand/neutral.py, not an embedded raster mark."""
        svgs = [p for p in RFS.rglob("*.svg")
                if p.stem in ("sai-logo", "sai-logo-symbolic", "linuxmint-logo-ring-symbolic")]
        self.assertTrue(svgs)
        for p in svgs:
            with self.subTest(file=str(p.relative_to(RFS))):
                self.assertNotIn("<image", p.read_text())

    def test_html_pages_embed_no_image(self):
        for rel in ("usr/share/sai/welcome/index.html", "usr/share/sai/slideshow/index.html"):
            self.assertNotIn("data:image", (RFS / rel).read_text(), rel)

    def test_installer_shows_name_only_in_final_window(self):
        script = (ROOT / "os/provision.d/85-installer-brand.sh").read_text()
        self.assertIn('FINISH_TEXT="${SAI_NAME:-Sai}OS"', script)
        self.assertIn('python3 - "$MAIN" "$FINISH_TEXT"', script)
        self.assertIn('subprocess.call(["/usr/bin/sai-install-done", "--title", %r,', script)
        self.assertIn("if rc == 10:", script)
        self.assertIn("elif rc == 11:", script)
        self.assertIn("self._sai_stock_reboot_dialog()", script)
        self.assertIn("def _sai_stock_reboot_dialog(self):", script)
        self.assertNotIn("brand-mark", (RFS / "usr/share/sai/slideshow/index.html").read_text())


class FirstBootGreetingTests(unittest.TestCase):
    """First login on an installed system shows the liquid-glass "Hello" greeting."""

    HELLO = RFS / "usr/bin/sai-hello"
    FIRST_RUN = RFS / "usr/bin/sai-first-run"

    def test_greeting_script_is_executable_python(self):
        self.assertTrue(self.HELLO.stat().st_mode & 0o111)
        compile(self.HELLO.read_text(), str(self.HELLO), "exec")
        self.assertIn('FINAL = ("Hello"', self.HELLO.read_text())   # the greeting is only "Hello"
        self.assertIn("WORDS = []", self.HELLO.read_text())

    def test_first_run_shows_greeting_only_after_install(self):
        script = self.FIRST_RUN.read_text()
        self.assertIn("/usr/bin/sai-hello", script)
        self.assertIn("boot=(live|casper)", script)          # not in the live session
        self.assertLess(script.index("sai-hello"), script.index("exec firefox"))

    def test_greeting_dependencies_installed(self):
        script = (ROOT / "os/provision.d/20-appearance.sh").read_text()
        for pkg in ("python3-gi-cairo", "gir1.2-gtk-3.0", "gir1.2-pango-1.0"):
            self.assertIn(pkg, script)

    def test_renders_a_frame_headless(self):
        try:
            import gi  # noqa: F401
            gi.require_version("PangoCairo", "1.0")
            from gi.repository import PangoCairo  # noqa: F401
            import cairo
            PangoCairo.create_layout(cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)))
        except Exception as e:  # pragma: no cover - depends on host packages
            self.skipTest(f"python3-gi-cairo not available: {e}")
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "f.png"
            proc = subprocess.run(["python3", str(self.HELLO), "--frame", "2.3", str(out), "320", "180"],
                                  capture_output=True, text=True)
            self.assertEqual(proc.stderr, "")
            self.assertTrue(out.is_file() and out.stat().st_size > 1000)

class CliSmokeTests(unittest.TestCase):
    def test_saibuild_help_runs_without_root(self):
        proc = subprocess.run(["bash", str(ROOT / "saibuild"), "help"],
                              capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("saibuild", proc.stdout)
        for cmd in ("unpack", "provision", "pack", "quick", "clean"):
            self.assertIn(cmd, proc.stdout)

    def test_saibuild_rejects_unknown_flag(self):
        proc = subprocess.run(["bash", str(ROOT / "saibuild"), "--nonsense"],
                              capture_output=True, text=True, cwd=ROOT)
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
