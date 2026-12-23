"""Static checks for the liquid-glass look: artwork, overlay ownership, themes, shell
defaults, greeter, HTML pages, installer hooks and the installed-machine migration.
No build is needed; checks that need optional host tools skip when they are absent."""

from __future__ import annotations

import configparser
from html.parser import HTMLParser
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).parents[1]
RFS = ROOT / "os/rootfs"
BG = RFS / "usr/share/backgrounds/sai"

try:
    from PIL import Image, ImageStat
except ImportError:  # pragma: no cover - depends on host packages
    Image = None


def luminance(img) -> float:
    """Mean relative luminance (0..1) of an RGB image, from its mean sRGB values."""
    r, g, b = (v / 255 for v in ImageStat.Stat(img.convert("RGB")).mean)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@unittest.skipIf(Image is None, "Pillow not installed")
class WallpaperTests(unittest.TestCase):
    def test_default_is_bright_4k_glass(self):
        img = Image.open(BG / "default.png")
        self.assertGreaterEqual(img.width, 3840)
        self.assertGreater(luminance(img), 0.75)
        w, h = img.size
        self.assertGreater(luminance(img.crop((0, int(h * 0.9), w, h))), 0.80,
                           "the strip under the bottom panel must stay bright")

    def test_greeter_is_darker_behind_the_card(self):
        img = Image.open(BG / "greeter.png").convert("RGB")
        w, h = img.size
        centre = img.crop((int(w * .4), int(h * .4), int(w * .6), int(h * .6)))
        edge = img.crop((0, 0, int(w * .1), int(h * .1)))
        self.assertLess(luminance(centre), luminance(edge))

    def test_glass_source_is_recorded(self):
        src = ROOT / "brand/source/wallpaper-light-blue-glass-4k.png"
        self.assertTrue(src.is_file())
        import hashlib
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        self.assertIn(digest, (ROOT / "brand/source/SOURCES.md").read_text())


class OverlayOwnershipTests(unittest.TestCase):
    def test_iso_overlay_is_copied_root_owned(self):
        script = (ROOT / "builder/rootfs.sh").read_text()
        line = next(l for l in script.splitlines() if 'rsync -a' in l and '$src/' in l)
        self.assertIn("--chown=root:root", line)
        self.assertIn("Fgo-w", line)
        self.assertIn('stat -c %u', script)

    def test_overlay_ships_nothing_under_var(self):
        self.assertFalse((RFS / "var").exists())

    def test_overlay_has_no_restricted_directory(self):
        """The copy forces every directory to 755 root:root, which would flatten these."""
        for rel in ("etc/ssl/private", "etc/polkit-1", "etc/sudoers.d", "root", "tmp", "var"):
            self.assertFalse((RFS / rel).exists(), rel)
        self.assertIn("--exclude=__pycache__", (ROOT / "builder/rootfs.sh").read_text())


class BackgroundsTests(unittest.TestCase):
    XML = RFS / "usr/share/cinnamon-background-properties/sai.xml"

    def test_every_listed_wallpaper_exists(self):
        doc = xml.dom.minidom.parse(str(self.XML))
        files = [n.firstChild.data for n in doc.getElementsByTagName("filename")]
        self.assertIn("/usr/share/backgrounds/sai/default.png", files)
        for f in files:
            self.assertTrue((RFS / f.lstrip("/")).is_file(), f)
        self.assertEqual(len(doc.getElementsByTagName("name")), len(files))

    def test_preload_colour_is_light_and_set_in_dconf(self):
        dconf = (RFS / "etc/dconf/db/local.d/00-sai-desktop").read_text()
        for sec in ("org/cinnamon/desktop/background", "org/gnome/desktop/background"):
            body = dconf.split(f"[{sec}]", 1)[1].split("\n[", 1)[0]
            self.assertIn("primary-color='#EAF4FF'", body, sec)
        gschema = (RFS / "usr/share/glib-2.0/schemas/99_sai.gschema.override").read_text()
        self.assertNotRegex(gschema, r"(?m)^(primary|secondary)-color=")


def load_theme_module():
    spec = importlib.util.spec_from_file_location("sai_theme", ROOT / "brand/theme.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ThemeTests(unittest.TestCase):
    THEMES = RFS / "usr/share/themes"
    VARIANTS = {"Sai-Liquid-Glass-Light": "Mint-Y-Blue", "Sai-Liquid-Glass-Dark": "Mint-Y-Dark-Blue"}

    def test_generated_files_are_up_to_date(self):
        theme = load_theme_module()
        stale = [str(p.relative_to(ROOT)) for p, text in theme.text_files().items()
                 if not p.is_file() or p.read_text() != text]
        self.assertEqual(stale, [], "run: python3 brand/theme.py")

    def test_css_imports_its_mint_base_first_and_balances(self):
        for name, base in self.VARIANTS.items():
            for layer, css in (("gtk-3.0", "gtk.css"), ("gtk-4.0", "gtk.css"), ("cinnamon", "cinnamon.css")):
                with self.subTest(theme=name, layer=layer):
                    text = (self.THEMES / name / layer / css).read_text()
                    body = re.sub(r"/\*.*?\*/", "", text, flags=re.S).strip()
                    self.assertTrue(body.startswith(
                        f'@import url("file:///usr/share/themes/{base}/{layer}/'), body[:80])
                    self.assertEqual(body.count("{"), body.count("}"))
                    self.assertNotIn("@@", text)

    def test_index_theme_names(self):
        for name in self.VARIANTS:
            cfg = (self.THEMES / name / "index.theme").read_text()
            self.assertIn(f"Name={name}\n", cfg)
            self.assertIn(f"GtkTheme={name}\n", cfg)
            self.assertIn("IconTheme=Win11\n", cfg)
            self.assertTrue((self.THEMES / name / "cinnamon/thumbnail.png").is_file())
        self.assertFalse(any((self.THEMES / n / "metacity-1").exists() for n in self.VARIANTS))

    # Only the code that moves installed machines off the old theme may name it.
    MIGRATION_FILES = {"usr/lib/sai/sai-look-system", "usr/lib/sai/sai-look-migrate-user",
                       "usr/share/sai/migrations/20-liquid-glass-look.sh"}

    def test_no_cinnamon_delight_left(self):
        paths = [p for p in (RFS).rglob("*") if p.is_file() and p.suffix not in (".png", ".jpg", ".ttf", ".svg")
                 and str(p.relative_to(RFS)) not in self.MIGRATION_FILES]
        paths += list((ROOT / "os/provision.d").glob("*.sh"))
        paths += [ROOT / "CREDITS.md", ROOT / "README.md", ROOT / "README.vi.md", ROOT / "docs/REBRAND.md"]
        for p in paths:
            text = p.read_bytes().decode("utf-8", "ignore")
            self.assertNotIn("Cinnamon-Delight", text, str(p.relative_to(ROOT)))
            self.assertNotIn("Cinnamon Delight", text, str(p.relative_to(ROOT)))

    def test_default_theme_is_glass_light(self):
        dconf = (RFS / "etc/dconf/db/local.d/00-sai-desktop").read_text()
        self.assertIn("[org/cinnamon/theme]\nname='Sai-Liquid-Glass-Light'", dconf)
        self.assertIn("gtk-theme='Sai-Liquid-Glass-Light'", dconf)
        apply = (RFS / "usr/bin/sai-theme-apply").read_text()
        self.assertIn("org.cinnamon.theme name 'Sai-Liquid-Glass-Light'", apply)

    def test_token_pairs_reach_wcag_aa(self):
        theme = load_theme_module()
        for name, text, layers, ratio in theme.contrast_report():
            with self.subTest(theme=name, text=text, on="+".join(layers)):
                self.assertGreaterEqual(ratio, 4.5)


class ShellDefaultsTests(unittest.TestCase):
    DESKTOP = ROOT / "os/provision.d/30-desktop.sh"
    SKEL = RFS / "etc/skel/.config/cinnamon/spices"
    DCONF = RFS / "etc/dconf/db/local.d/00-sai-desktop"

    def test_cinnamenu_layout_keys(self):
        script = self.DESKTOP.read_text()
        for key in ("applications-view-mode", "show-sidebar", "sidebar-placement", "show-categories",
                    "enable-emoji-search", "show-emoji-category", "web-search-option",
                    "web-suggestions", "custom-menu-width", "custom-menu-height",
                    "apps-grid-icon-size", "use-tile-style", "description-placement"):
            self.assertIn(f'"{key}":', script, key)
        self.assertIn("WARNING: Cinnamenu has no", script)

    def test_blur_is_pinned_and_off(self):
        script = self.DESKTOP.read_text()
        self.assertNotIn("blur-overview", script)
        line = re.search(r"add_spice_pinned cinnamon-spices-extensions BlurCinnamon@klangman[^\n]*\n"
                         r"\s*([0-9a-f]{40}) \\\n\s*([0-9a-f]{64})", script)
        self.assertIsNotNone(line, "BlurCinnamon must be pinned to a commit and a sha256")
        self.assertIn("hash mismatch", script)
        self.assertNotIn("BlurCinnamon", self.DCONF.read_text(), "blur stays off by default")

    def test_skel_spice_seeds(self):
        pins = json.loads((self.SKEL / "grouped-window-list@cinnamon.org/1.json").read_text())
        self.assertEqual(pins["__md5__"], "", "an empty checksum makes Cinnamon merge into the live schema")
        self.assertEqual(pins["pinned-apps"]["value"],
                         ["firefox.desktop", "libreoffice-writer.desktop", "nemo.desktop",
                          "cinnamon-settings.desktop", "org.gnome.Terminal.desktop"])
        # Cinnamon 6.4 (the ISO) calls the window count "number-display"; 6.6 renamed it.
        # Each version keeps the key its schema knows and drops the other.
        self.assertFalse(pins["number-display"]["value"])
        self.assertFalse(pins["enable-window-count-badges"]["value"])
        cal = json.loads((self.SKEL / "calendar@cinnamon.org/7.json").read_text())
        self.assertTrue(cal["use-custom-format"]["value"])
        self.assertEqual(cal["custom-format"]["value"], "%a %b %e, %H:%M")
        # instance ids must match the panel layout in dconf
        self.assertIn("grouped-window-list@cinnamon.org:1", self.DCONF.read_text())
        self.assertIn("calendar@cinnamon.org:7", self.DCONF.read_text())
        self.assertFalse((RFS / "usr/share/cinnamon/applets/grouped-window-list@cinnamon.org").exists(),
                         "do not overwrite package-owned applet schemas")

    def test_dconf_terminal_profile(self):
        cfg = configparser.RawConfigParser(strict=False)
        cfg.read_string(self.DCONF.read_text())
        self.assertNotIn("org/cinnamon/applets/grouped-window-list", cfg.sections())
        prof = cfg["org/gnome/terminal/legacy/profiles:/:b1dcc9dd-5262-4d8d-a863-c897e6d979b9"]
        self.assertEqual(prof["use-theme-colors"], "false")
        self.assertEqual(len(re.findall(r"'#[0-9A-Fa-f]{6}'", prof["palette"])), 16)
        self.assertEqual(cfg["org/gnome/terminal/legacy"]["theme-variant"], "'dark'")

    def test_fastfetch_pqc_config_and_wrapper(self):
        text = (RFS / "usr/share/sai/fastfetch-pqc.jsonc").read_text()
        cfg = json.loads(re.sub(r"(?m)^\s*//.*$", "", text))
        kinds = [m if isinstance(m, str) else m["type"] for m in cfg["modules"]]
        for kind in ("os", "de", "theme", "font", "locale", "command"):
            self.assertIn(kind, kinds)
        self.assertFalse((RFS / "etc/xdg/fastfetch").exists(), "plain fastfetch stays stock")
        identity = (ROOT / "os/provision.d/10-identity.sh").read_text()
        self.assertIn("install -m 755 /usr/lib/sai/fastfetch-wrapper /usr/local/bin/fastfetch", identity)
        wrapper = (RFS / "usr/lib/sai/fastfetch-wrapper").read_text()
        self.assertIn('"--pqc" ]; then set -- "$@" -c /usr/share/sai/fastfetch-pqc.jsonc', wrapper)
        self.assertIn("exec /usr/bin/fastfetch --logo none", wrapper)
        for p in [RFS / "usr/share/sai/welcome/index.html", RFS / "usr/share/sai/slideshow/index.html",
                  RFS / "usr/share/sai/fastfetch-pqc.jsonc"]:
            self.assertNotIn("(Active)", p.read_text(), p.name)

    @unittest.skipUnless(shutil.which("openssl"), "openssl not installed")
    def test_fastfetch_pqc_status_reads_effective_policy(self):
        text = (RFS / "usr/share/sai/fastfetch-pqc.jsonc").read_text()
        cfg = json.loads(re.sub(r"(?m)^\s*//.*$", "", text))
        cmd = next(m["text"] for m in cfg["modules"] if isinstance(m, dict))
        groups = subprocess.run(["openssl", "list", "-tls-groups"], capture_output=True, text=True).stdout
        if "X25519MLKEM768" not in groups:
            self.skipTest("host OpenSSL lacks X25519MLKEM768")
        conf = (RFS / "etc/ssl/openssl.conf.d/90-sai-pqc.conf").read_text()
        with tempfile.TemporaryDirectory() as d:
            for body, want in ((conf, "X25519MLKEM768 (Configured)"),
                               (conf.replace("*X25519MLKEM768:", "").replace("?X25519:", "*X25519:"),
                                "Not configured")):
                f = Path(d) / "pqc.conf"
                f.write_text(body)
                out = subprocess.run(["sh", "-c", cmd.replace("/etc/ssl/openssl.conf.d/90-sai-pqc.conf", str(f))],
                                     capture_output=True, text=True).stdout.strip()
                self.assertEqual(out, want)

    def test_vietnamese_locale_is_generated(self):
        identity = (ROOT / "os/provision.d/10-identity.sh").read_text()
        self.assertIn("echo 'vi_VN.UTF-8 UTF-8' >> /etc/locale.gen", identity)
        self.assertIn("grep -qx 'vi_VN.utf8'", identity)


class GreeterTests(unittest.TestCase):
    CONF = RFS / "etc/lightdm/slick-greeter.conf"
    CSS = RFS / "usr/share/sai/greeter/gtk.css"
    KEYS = {
        "content-align": "center",
        "background": "/usr/share/backgrounds/sai/greeter.png",
        "draw-grid": "false",
        "draw-user-backgrounds": "false",
        "show-hostname": "true",
        "show-clock": "true",
        "clock-format": "%H:%M",
        "show-keyboard": "true",
        "show-quit": "true",
        "show-power": "true",
        "show-a11y": "true",
        "theme-name": "Sai-Liquid-Glass-Dark",
        "icon-theme-name": "Win11",
        "cursor-theme-name": "Bibata-Modern-Classic",
        "font-name": "Be Vietnam Pro 11",
    }

    def test_conf_sets_every_key(self):
        cfg = configparser.RawConfigParser(interpolation=None)
        cfg.read_string(self.CONF.read_text())
        for key, value in self.KEYS.items():
            self.assertEqual(cfg["Greeter"].get(key), value, key)
        self.assertTrue((RFS / "usr/share/themes/Sai-Liquid-Glass-Dark/gtk-3.0/gtk.css").is_file())
        self.assertTrue((RFS / "usr/share/backgrounds/sai/greeter.png").is_file())

    def test_other_users_are_readable(self):
        # Names outside the card sit on the wallpaper; a slate chip keeps white text legible.
        css = self.CSS.read_text()
        rule = re.search(r"grid > grid > label \{([^}]*)\}", css)
        self.assertIsNotNone(rule)
        self.assertIn("background-color: rgba(51, 65, 85, 0.9)", rule.group(1))

    def test_greeter_art_darkens_behind_top_bar(self):
        from PIL import Image, ImageStat
        bg = RFS / "usr/share/backgrounds/sai"
        def top(name):
            im = Image.open(bg / name).convert("L")
            return ImageStat.Stat(im.crop((0, 0, im.width, im.height * 3 // 100))).mean[0]
        # the greeter paints its bar as this art under 55 % near-black; white labels need
        # the art there at or below about 200 to keep 4.5:1
        self.assertLess(top("greeter.png"), 200)
        self.assertLess(top("greeter.png"), top("default.png") - 30)

    def test_gschema_does_not_mirror_greeter(self):
        text = (RFS / "usr/share/glib-2.0/schemas/99_sai.gschema.override").read_text()
        self.assertNotIn("[x.dm.slick-greeter]", text)

    def test_no_var_tree_in_overlay(self):
        self.assertFalse((RFS / "var").exists())

    def test_css_leaves_entry_padding_alone(self):
        css = re.sub(r"/\*.*?\*/", "", self.CSS.read_text(), flags=re.S)
        for selector, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
            if "entry" in selector:
                self.assertNotIn("padding", body, selector.strip())
        self.assertIn("menubar.lightdm", css)

    def test_css_installed_for_lightdm_user(self):
        self.assertIn("/usr/lib/sai/sai-look-system", (ROOT / "os/provision.d/20-appearance.sh").read_text())
        script = (RFS / "usr/lib/sai/sai-look-system").read_text()
        self.assertIn("getent passwd lightdm | cut -d: -f6", script)
        self.assertIn('install -D -o lightdm -g lightdm -m 0644 /usr/share/sai/greeter/gtk.css', script)
        self.assertIn('"$LIGHTDM_HOME/.config/gtk-3.0/gtk.css"', script)


class _TagCounter(HTMLParser):
    VOID = {"meta", "br", "img", "input", "link", "path", "rect", "circle", "line", "polyline"}

    def __init__(self):
        super().__init__()
        self.opened, self.closed, self.scripts, self._script = {}, {}, {}, None

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        self.opened[tag] = self.opened.get(tag, 0) + 1
        if tag == "script":
            self._script = dict(attrs).get("id", "")
            self.scripts[self._script] = ""

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        self.closed[tag] = self.closed.get(tag, 0) + 1
        if tag == "script":
            self._script = None

    def handle_data(self, data):
        if self._script is not None:
            self.scripts[self._script] += data


class HtmlPagesTests(unittest.TestCase):
    WELCOME = RFS / "usr/share/sai/welcome/index.html"
    SLIDES = RFS / "usr/share/sai/slideshow/index.html"
    INSTALLER = ROOT / "os/provision.d/85-installer-brand.sh"
    EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u231A\u231B\u23E9-\u23FA]")

    def parse(self, path):
        counter = _TagCounter()
        counter.feed(path.read_text())
        counter.close()
        return counter

    def test_pages_parse_and_balance(self):
        for page in (self.WELCOME, self.SLIDES):
            counter = self.parse(page)
            for tag in ("div", "section", "svg"):
                self.assertEqual(counter.opened.get(tag, 0), counter.closed.get(tag, 0), f"{page.parent.name} <{tag}>")
            self.assertGreater(counter.opened.get("svg", 0), 0)

    def test_pages_are_self_contained(self):
        for page in (self.WELCOME, self.SLIDES):
            text = page.read_text()
            self.assertIsNone(self.EMOJI.search(text), page.parent.name)
            self.assertNotIn("http://", text)
            self.assertNotIn("https://", text)
            self.assertIsNone(re.search(r"\b(src|href)\s*=", text), page.parent.name)
            self.assertNotIn("innerHTML", text)

    def test_welcome_copy(self):
        text = self.WELCOME.read_text()
        self.assertIn("Post-quantum TLS &amp; SSH (ML-KEM-768 hybrid)", text)
        self.assertEqual(text.count('class="card"'), 6)

    def test_installer_gets_the_two_column_slideshow(self):
        # live-installer's window is fixed at 752 px wide, so the stacked fallback must start
        # below that width; the fallback scrolls instead of hiding rows under the footer.
        html = self.SLIDES.read_text()
        widths = [int(w) for w in re.findall(r"@media \(max-width: (\d+)px\)", html)]
        self.assertTrue(widths)
        self.assertTrue(all(w < 752 for w in widths), widths)
        narrow = html.split("@media (max-width: ")[1].split("\n    }")[0]
        self.assertIn("overflow-y: auto", narrow.split(".stage")[1].split("}")[0])

    def test_slideshow_has_csp_and_progress_hook(self):
        text = self.SLIDES.read_text()
        self.assertIn('http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                      'style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; img-src \'self\'"', text)
        self.assertIn("window.saiProgress = function", text)
        self.assertIn("Post-quantum ready", text)
        self.assertIn("textContent", text)

    def bridge_source(self):
        script = self.INSTALLER.read_text()
        blocks = re.findall(r"python3 - \"\$MAIN\"[^\n]*<<'PY'\n(.*?)\nPY\n", script, re.S)
        return [b for b in blocks if "sai: progress-bridge" in b][0]

    def test_bridge_patch_is_fail_safe(self):
        src = self.bridge_source()
        patched = re.search(r'PATCHED = """(.*?)"""', src, re.S).group(1)
        self.assertIn('if MARK in src:', src)
        self.assertIn("sys.exit(1)", src)
        self.assertIn("except Exception as e:", patched)
        self.assertIn("evaluate_javascript(js, -1, None, None, None, None, None)", patched)
        self.assertIn('load-changed\\", self._sai_on_load_changed)  # sai: progress-bridge', src)
        done = patched.index("self.done = done")
        self.assertLess(done, patched.index("self._sai_bridge(", done))
        # each stock branch ends with the bridge call
        update = patched.split("    # sai: progress-bridge")[0]
        self.assertEqual(update.count("self._sai_bridge(percentage, pulse, done, message)"), 3)

    def test_bridge_patch_applies_once(self):
        src = self.bridge_source()
        stock = textwrap.dedent(re.search(r'STOCK = """(.*?)"""', src, re.S).group(1))
        main = ("import gettext\nimport os\n\nclass X:\n"
                "    def go(self):\n                self.slideshow_browser = WebKit2.WebView()\n\n"
                + textwrap.indent(stock, "    "))
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "main.py"
            target.write_text(main)
            runs = []
            for _ in range(2):
                runs.append(subprocess.run([sys.executable, "-I", "-c", src, str(target)],
                                           capture_output=True, text=True))
                self.assertEqual(runs[-1].returncode, 0, runs[-1].stderr)
            once = target.read_text()
            self.assertIn("already applied", runs[1].stdout)
            self.assertEqual(once.count("def _sai_bridge"), 1)
            compile(once, "main.py", "exec")
            target.write_text("import gettext\nimport os\n")
            broken = subprocess.run([sys.executable, "-I", "-c", src, str(target)], capture_output=True, text=True)
            self.assertEqual(broken.returncode, 1)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_progress_replay_rises_monotonically(self):
        src = self.bridge_source()
        patched = re.search(r'PATCHED = """(.*?)"""', src, re.S).group(1)
        methods = textwrap.dedent("    # sai: progress-bridge" + patched.split("    # sai: progress-bridge", 1)[1])
        model = self.parse(self.SLIDES).scripts["sai-progress-model"]

        for lang, tr in (("en", {}), ("vi", {
                "Mounting partitions...": "Đang gắn kết phân vùng...",
                "Creating partitions": "Đang tạo phân vùng",
                "Formatting partitions": "Đang định dạng phân vùng",
                "Copying files...": "Đang sao chép tệp...",
                "Entering the system...": "Đang vào hệ thống...",
                "Installation finished": "Đã cài đặt xong"})):
            _ = lambda m, tr=tr: tr.get(m, m)
            sent = []

            class View:
                def evaluate_javascript(self, js, *args):
                    sent.append(js)

            ns = {"_": _, "json": json}
            exec(methods, ns)
            installer = type("Installer", (), {k: ns[k] for k in ("_sai_bridge", "_sai_send")})()
            installer.slideshow_browser = View()

            calls = [(50, False, False, _("Mounting partitions...")), (25, False, False, _("Creating partitions")),
                     (25, True, False, _("Formatting partitions")), (75, False, False, "Mounting /dev/vda2")]
            calls += [(p, False, False, _("Copying files...")) for p in range(0, 98) for _rep in range(3)]
            calls += [(p, False, False, "Step %d" % p) for p in (10, 20, 30, 40, 50, 60, 70, 80)]
            calls += [(p, True, False, "Step %d" % p) for p in (85, 90, 95)]
            calls += [(100, False, True, _("Installation finished"))]
            for call in calls:
                installer._sai_bridge(*call)
            self.assertLess(len(sent), 140, "unchanged states must not be resent")

            js = model + """
var update = saiProgressModel(%s), now = 0, out = [];
window.saiProgress = function (stage, pct, pulse, done, msg) {
    now += 4000; var s = update(stage, pct, pulse, done, msg, now);
    out.push([stage, s.total, s.status, s.eta]);
};
""" % json.dumps("vi_VN" if lang == "vi" else "en_US") + "\n".join(sent) + "\nconsole.log(JSON.stringify(out));"
            with tempfile.TemporaryDirectory() as d:
                f = Path(d) / "replay.js"
                f.write_text("var window = globalThis;\n" + js)
                res = subprocess.run(["node", str(f)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            out = json.loads(res.stdout)
            totals = [o[1] for o in out]
            self.assertEqual(totals, sorted(totals), lang)
            self.assertEqual(totals[-1], 100, lang)
            self.assertEqual(out[-1][2], "Đang hoàn tất…" if lang == "vi" else "Finishing…")
            copy = [o for o in out if o[0] == "copy"]
            self.assertTrue(copy, lang)
            for stage, total, status, eta in copy:
                self.assertTrue(5 <= total <= 80, (lang, total))
                self.assertEqual(status, _("Copying files..."))
            self.assertTrue(any(o[3] for o in copy), lang)
            self.assertTrue(all(("phút" in o[3]) == (lang == "vi") for o in copy if o[3]), lang)
            self.assertTrue(all(o[1] >= 80 for o in out if o[0] == "finish"), lang)
            self.assertTrue(all(o[1] <= 5 for o in out if o[0] == "prep"), lang)


def _gi_cairo_available():
    try:
        import gi
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import PangoCairo
        import cairo
        PangoCairo.create_layout(cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)))
        return True
    except Exception:
        return False


class InstallDoneTests(unittest.TestCase):
    DONE = RFS / "usr/bin/sai-install-done"
    GLASS = RFS / "usr/lib/sai/sai_glass.py"
    HELLO = RFS / "usr/bin/sai-hello"
    INSTALLER = ROOT / "os/provision.d/85-installer-brand.sh"

    def test_scripts_compile(self):
        for path in (self.DONE, self.GLASS, self.HELLO):
            compile(path.read_text(), str(path), "exec")
        self.assertTrue(self.DONE.stat().st_mode & 0o111)

    def run_tree(self, glass_source=None, unreadable=False):
        """Run a copy of sai-install-done next to a copy (or replacement) of sai_glass.py."""
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "bin").mkdir()
            (Path(d) / "lib/sai").mkdir(parents=True)
            shutil.copy(self.DONE, Path(d) / "bin/sai-install-done")
            module = Path(d) / "lib/sai/sai_glass.py"
            module.write_text(glass_source if glass_source is not None else self.GLASS.read_text())
            if unreadable:
                module.chmod(0)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", DISPLAY="")
            proc = subprocess.run([sys.executable, str(Path(d) / "bin/sai-install-done")],
                                  capture_output=True, text=True, env=env, timeout=60)
            module.chmod(0o644)
            return proc

    def test_broken_module_falls_back_with_status_2(self):
        proc = self.run_tree(glass_source='raise ImportError("broken on purpose")\n')
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("broken on purpose", proc.stderr)

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root can read any file")
    def test_unreadable_module_falls_back_with_status_2(self):
        proc = self.run_tree(unreadable=True)
        self.assertEqual(proc.returncode, 2, proc.stderr)

    def test_strings_and_language_choice(self):
        import importlib.machinery
        loader = importlib.machinery.SourceFileLoader("sai_install_done", str(self.DONE))
        mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
        loader.exec_module(mod)
        self.assertEqual(set(mod.STRINGS["en"]), set(mod.STRINGS["vi"]))
        self.assertEqual(mod.pick_language("vi_VN"), "vi")
        self.assertEqual(mod.pick_language("en_US"), "en")
        self.assertEqual((mod.RESTART, mod.LATER, mod.FAILED), (10, 11, 2))
        self.assertEqual(mod.parse_args(["--title", "SaiOS", "--lang", "vi_VN"])["lang"], "vi_VN")
        with self.assertRaises(ValueError):
            mod.parse_args(["--timeout", "5"])

    @unittest.skipUnless(_gi_cairo_available(), "python3-gi-cairo not installed")
    def test_frame_renders_in_both_languages(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            for lang in ("en_US", "vi_VN"):
                out = Path(d) / f"{lang}.png"
                proc = subprocess.run([sys.executable, str(self.DONE), "--frame", str(out), "960", "540",
                                       "--lang", lang], capture_output=True, text=True, timeout=120)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(Image.open(out).size, (960, 540))

    @unittest.skipUnless(_gi_cairo_available(), "python3-gi-cairo not installed")
    def test_hello_frame_matches_reference(self):
        """sai-hello's frame at 2.3 s, rendered before its helpers moved to sai_glass.py
        (on the target OS, with the fixture wallpaper). Other hosts' font rasterisers may
        differ slightly, hence the small tolerance."""
        from PIL import Image, ImageChops, ImageStat
        env = dict(os.environ, SAI_HELLO_WALLPAPER=str(ROOT / "tests/fixtures/wall-small.png"))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "frame.png"
            proc = subprocess.run([sys.executable, str(self.HELLO), "--frame", "2.3", str(out), "320", "180"],
                                  capture_output=True, text=True, env=env)
            self.assertEqual(proc.stderr, "")
            ref = Image.open(ROOT / "tests/fixtures/sai-hello-frame-2.3.png").convert("RGBA")
            diff = ImageChops.difference(Image.open(out).convert("RGBA"), ref)
            self.assertLess(max(ImageStat.Stat(diff).mean), 1.0)

    def patch_source(self):
        script = self.INSTALLER.read_text()
        blocks = re.findall(r"python3 - \"\$MAIN\" \"\$FINISH_TEXT\"[^\n]*<<'PY'\n(.*?)\nPY\n", script, re.S)
        return [b for b in blocks if "sai: install-done" in b][0]

    def test_finish_patch_is_idempotent(self):
        stock = ("import os\nimport subprocess\n\nclass X:\n"
                 "    @idle\n"
                 "    def show_reboot_dialog(self):\n"
                 '        reboot = QuestionDialog(_("Installation finished"), _("The installation is now complete. '
                 'Do you want to restart your computer to use the new system?"))\n'
                 "        if self.showing_last_dialog:\n"
                 "            self.showing_last_dialog = False\n"
                 "        if reboot:\n"
                 "            os.system('reboot')\n\n"
                 "    @idle\n    def pause_installation(self):\n        pass\n")
        titled = stock.replace('QuestionDialog(_("Installation finished"), ', 'QuestionDialog("SaiOS", ')
        src = self.patch_source()
        with tempfile.TemporaryDirectory() as d:
            for variant in (stock, titled):
                target = Path(d) / "main.py"
                target.write_text(variant)
                outs = [subprocess.run([sys.executable, "-I", "-c", src, str(target), "SaiOS"],
                                       capture_output=True, text=True) for _ in range(2)]
                self.assertEqual([o.returncode for o in outs], [0, 0], outs[0].stderr)
                self.assertIn("already applied", outs[1].stdout)
                patched = target.read_text()
                compile(patched, "main.py", "exec")
                self.assertEqual(patched.count("def show_reboot_dialog(self):  # sai: install-done"), 1)
                self.assertIn("    @idle\n    def _sai_stock_reboot_dialog(self):\n        reboot = QuestionDialog(", patched)
                new = patched[patched.index("def show_reboot_dialog"):patched.index("def _sai_stock_reboot_dialog")]
                self.assertNotIn("@idle\n    def show_reboot_dialog", patched)
                self.assertIn("rc == 10", new)
                self.assertIn("'SaiOS'", new)
            target.write_text("import os\n")
            missing = subprocess.run([sys.executable, "-I", "-c", src, str(target), "SaiOS"],
                                     capture_output=True, text=True)
            self.assertEqual(missing.returncode, 1)


FAKE_GSETTINGS = """#!/usr/bin/env python3
import json, os, sys
db = os.environ["FAKE_GSETTINGS_DB"]
state = json.load(open(db))
cmd, schema, key = sys.argv[1:4]
name = schema + " " + key
if cmd == "get":
    print(state["values"].get(name, "'system-default'"))
elif cmd == "reset":
    state["values"].pop(name, None)
    state["resets"].append(name)
    json.dump(state, open(db, "w"))
else:
    sys.exit(1)
"""


class TrayIconTests(unittest.TestCase):
    # Win11 draws its status icons white for dark panels; the Sai panel is light, so the
    # tray icons of apps Sai ships are overridden in the panel ink.
    def test_flameshot_tray_icon_is_dark(self):
        for size in (16, 22, 24):
            svg = (RFS / f"usr/share/sai/icon-overrides/Win11/status/{size}/flameshot.svg").read_text()
            self.assertNotIn("#f2f2f2", svg.lower())
            self.assertIn("color:#1e293b", svg)
        system = (RFS / "usr/lib/sai/sai-look-system").read_text()
        self.assertIn("cp -a --no-preserve=ownership /usr/share/sai/icon-overrides/Win11/. /usr/share/icons/Win11/", system)

    def test_flameshot_does_not_greet_at_login(self):
        # Flameshot shows a stock yellow balloon on every start unless told not to.
        ini = (RFS / "etc/xdg/flameshot/flameshot.ini").read_text()
        self.assertIn("[General]\nshowStartupLaunchMessage=false", ini)

    def test_input_setup_never_prompts_at_login(self):
        # Enabling the per-user Lotus unit needs root; without this flag polkit shows an
        # admin password dialog over the first-login greeting.
        setup = (RFS / "usr/local/bin/sai-input-setup").read_text()
        for line in setup.splitlines():
            if "systemctl" in line and " enable" in line:
                self.assertIn("--no-ask-password", line)


class MigrationTests(unittest.TestCase):
    MIGRATION = RFS / "usr/share/sai/migrations/20-liquid-glass-look.sh"
    SYSTEM = RFS / "usr/lib/sai/sai-look-system"
    USER = RFS / "usr/lib/sai/sai-look-migrate-user"
    PKG = ROOT / "builder/pkg-desktop.sh"
    SCRIPTS = (MIGRATION, SYSTEM, USER, PKG, RFS / "usr/lib/sai/fastfetch-wrapper")

    def test_scripts_parse_and_pass_shellcheck(self):
        for script in self.SCRIPTS:
            self.assertTrue(script.stat().st_mode & 0o111, script.name)
            proc = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        if shutil.which("shellcheck"):
            proc = subprocess.run(["shellcheck", "-S", "warning", "-x", *map(str, self.SCRIPTS)],
                                  capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_migration_touches_only_its_files(self):
        allowed = ("/usr/share/sai/desktop-look", "/var/lib/sai/backups/liquid-glass-look",
                   "/etc/dconf/db/local.d/00-sai-desktop", "/etc/lightdm/slick-greeter.conf",
                   "/usr/share/glib-2.0/schemas/", "/usr/bin/fastfetch", "/usr/local/bin/fastfetch",
                   "/usr/lib/sai/", "/etc/lightdm/lightdm-gtk-greeter.conf.d/99_linuxmint.conf",
                   "/usr/share/backgrounds/", "/usr/share/sai/greeter/gtk.css", "/.config/gtk-3.0",
                   "/usr/share/fonts/truetype/pacifico", "/dev/null", "/usr/share/sai/icon-overrides/Win11",
                   "/usr/share/icons/Win11")
        for script in (self.MIGRATION, self.SYSTEM):
            code = "\n".join(l for l in script.read_text().splitlines() if not l.lstrip().startswith("#"))
            for path in re.findall(r"(?<![\w$}.])(/[A-Za-z0-9_.@/-]+)", code):
                self.assertTrue(path.startswith(allowed), f"{script.name}: {path}")
        self.assertIn("/usr/lib/sai/sai-look-system", self.MIGRATION.read_text())
        self.assertIn('[ ! -d "$LOOK" ]', self.MIGRATION.read_text())   # fresh installs: no-op
        self.assertIn("touch default.png", self.MIGRATION.read_text())

    FAKE_GDBUS = """#!/bin/sh
case "$*" in
    introspect*) exit 0 ;;
    *GetRunState*) echo "(${FAKE_RUN_STATE:-2},)"; exit 0 ;;
esac
printf "%s\\n" "$*" >> "$HOME/gdbus.log"
"""

    def run_user_script(self, home, state, schema_keys=("number-display",), run_state="2"):
        bindir = home / "bin"
        bindir.mkdir(exist_ok=True)
        for name, body in (("gsettings", FAKE_GSETTINGS), ("gdbus", self.FAKE_GDBUS)):
            (bindir / name).write_text(body)
            (bindir / name).chmod(0o755)
        db = home / "gsettings.json"
        db.write_text(json.dumps(state))
        schema = home / "gwl-schema.json"
        schema.write_text(json.dumps({k: {"type": "checkbox", "default": True} for k in schema_keys}))
        script = home / "sai-look-migrate-user"
        script.write_text(self.USER.read_text().replace("/etc/skel/", str(RFS / "etc/skel") + "/"))
        env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / "config"),
                   PATH=f"{bindir}:{os.environ['PATH']}", FAKE_GSETTINGS_DB=str(db),
                   SAI_GWL_SCHEMA=str(schema), SAI_APPS_DIR=str(home / "apps"), FAKE_RUN_STATE=run_state, SAI_WAIT_SECONDS="1")
        proc = subprocess.run(["bash", str(script)], capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(db.read_text())

    def calls(self, home):
        log = home / "gdbus.log"
        calls = log.read_text().splitlines() if log.exists() else []
        log.unlink(missing_ok=True)
        return calls

    def make_user(self, home, pins, number_display=True):
        spices = home / "config/cinnamon/spices"
        (spices / "grouped-window-list@cinnamon.org").mkdir(parents=True)
        (spices / "calendar@cinnamon.org").mkdir(parents=True)
        gwl = {"__md5__": "x", "pinned-apps": {"type": "generic", "value": pins},
               "number-display": {"type": "checkbox", "value": number_display}}
        (spices / "grouped-window-list@cinnamon.org/1.json").write_text(json.dumps(gwl))
        cal = {"use-custom-format": {"value": False}, "custom-format": {"value": "%A, %B %e, %H:%M"},
               "custom-tooltip-format": {"value": "%A, %B %e, %H:%M"}}
        (spices / "calendar@cinnamon.org/7.json").write_text(json.dumps(cal))
        return spices

    def test_user_step_changes_only_old_defaults(self):
        old_pins = ["firefox.desktop", "wps-office-prometheus.desktop", "mintinstall.desktop",
                    "cinnamon-settings.desktop"]
        custom_pins = ["firefox.desktop", "code.desktop"]
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            spices = self.make_user(home, old_pins)
            gwl = json.loads((spices / "grouped-window-list@cinnamon.org/1.json").read_text())
            gwl["pinned-apps"]["value"] = custom_pins
            (spices / "grouped-window-list@cinnamon.org/9.json").write_text(json.dumps(gwl))

            wallpaper = "'file:///usr/share/backgrounds/sai/default.png'"
            state = {"resets": [], "values": {
                "org.cinnamon.theme name": "'Cinnamon-Delight'",
                "org.cinnamon.desktop.interface gtk-theme": "'Mint-Y-Dark-Aqua'",       # chosen by the user
                "org.cinnamon.desktop.wm.preferences theme": "'Cinnamon-Delight'",
                "org.cinnamon.desktop.background picture-uri": wallpaper,   # same file, new image
            }}
            after = self.run_user_script(home, state)
            self.assertEqual(sorted(after["resets"]), sorted([
                "org.cinnamon.theme name", "org.cinnamon.desktop.wm.preferences theme"]))
            self.assertEqual(after["values"]["org.cinnamon.desktop.interface gtk-theme"], "'Mint-Y-Dark-Aqua'")
            self.assertEqual(after["values"]["org.cinnamon.desktop.background picture-uri"], wallpaper)

            skel = json.loads((RFS / "etc/skel/.config/cinnamon/spices/grouped-window-list@cinnamon.org/1.json").read_text())
            migrated = json.loads((spices / "grouped-window-list@cinnamon.org/1.json").read_text())
            self.assertEqual(migrated["pinned-apps"]["value"], skel["pinned-apps"]["value"])
            self.assertTrue(migrated["number-display"]["value"], "only the pins change")
            kept = json.loads((spices / "grouped-window-list@cinnamon.org/9.json").read_text())
            self.assertEqual(kept["pinned-apps"]["value"], custom_pins)
            clock = json.loads((spices / "calendar@cinnamon.org/7.json").read_text())
            self.assertTrue(clock["use-custom-format"]["value"])
            self.assertEqual(clock["custom-format"]["value"], "%a %b %e, %H:%M")
            self.assertTrue((home / "config/sai/look-migrated").is_file())
            reloads = self.calls(home)
            self.assertEqual(len(reloads), 2, reloads)   # the two rewritten files, not the custom one
            self.assertIn("org.Cinnamon.ReloadXlet grouped-window-list@cinnamon.org APPLET", reloads[0])
            self.assertIn("org.Cinnamon.updateSetting calendar@cinnamon.org 7 use-custom-format", reloads[1])

            # next login: the look part is stamped and does not run again
            state = {"resets": [], "values": {"org.cinnamon.theme name": "'Cinnamon-Delight'"}}
            again = self.run_user_script(home, state)
            self.assertEqual(again["resets"], [])
            self.assertEqual(self.calls(home), [])

    def test_user_step_keeps_the_installed_office_suite(self):
        wps, writer = "wps-office-prometheus.desktop", "libreoffice-writer.desktop"
        for old, installed, expected in ((wps, True, wps), (wps, False, writer), (writer, False, writer)):
            with self.subTest(old=old, installed=installed), tempfile.TemporaryDirectory() as d:
                home = Path(d)
                spices = self.make_user(home, ["firefox.desktop", old, "mintinstall.desktop",
                                               "cinnamon-settings.desktop"])
                (home / "apps").mkdir()
                if installed:
                    (home / "apps" / wps).touch()
                self.run_user_script(home, {"resets": [], "values": {}})
                gwl = json.loads((spices / "grouped-window-list@cinnamon.org/1.json").read_text())
                self.assertEqual(gwl["pinned-apps"]["value"],
                                 ["firefox.desktop", expected, "nemo.desktop",
                                  "cinnamon-settings.desktop", "org.gnome.Terminal.desktop"])

    def test_user_step_waits_for_cinnamon(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            spices = self.make_user(home, ["nemo.desktop", "firefox.desktop", "org.gnome.Terminal.desktop"])
            state = {"resets": [], "values": {"org.cinnamon.theme name": "'Cinnamon-Delight'"}}
            after = self.run_user_script(home, state, run_state="1")   # still starting up
            self.assertEqual(after["resets"], [])
            self.assertFalse((home / "config/sai").exists(), "nothing stamped: retried next login")
            gwl = json.loads((spices / "grouped-window-list@cinnamon.org/1.json").read_text())
            self.assertEqual(gwl["pinned-apps"]["value"][0], "nemo.desktop")

    def test_window_count_choice_survives_the_cinnamon_upgrade(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            spices = self.make_user(home, ["firefox.desktop"], number_display=False)
            self.run_user_script(home, {"resets": [], "values": {}})            # on Cinnamon 6.4
            self.assertEqual(json.loads((home / "config/sai/number-display").read_text()), False)
            self.assertFalse((home / "config/sai/window-count-carried").exists())
            self.calls(home)

            # Cinnamon 6.6 loads the applet: the old key is dropped, the new one defaults on
            path = spices / "grouped-window-list@cinnamon.org/1.json"
            gwl = json.loads(path.read_text())
            del gwl["number-display"]
            gwl["enable-window-count-badges"] = {"type": "checkbox", "value": True}
            path.write_text(json.dumps(gwl))
            self.run_user_script(home, {"resets": [], "values": {}}, schema_keys=("enable-window-count-badges",))
            self.assertFalse(json.loads(path.read_text())["enable-window-count-badges"]["value"])
            self.assertTrue((home / "config/sai/window-count-carried").is_file())
            self.assertEqual(self.calls(home), [
                "call --session --dest org.Cinnamon --object-path /org/Cinnamon --method "
                "org.Cinnamon.updateSetting grouped-window-list@cinnamon.org 1 enable-window-count-badges false"])

            # a user who turns the badges back on afterwards keeps that
            gwl = json.loads(path.read_text())
            gwl["enable-window-count-badges"]["value"] = True
            path.write_text(json.dumps(gwl))
            self.run_user_script(home, {"resets": [], "values": {}}, schema_keys=("enable-window-count-badges",))
            self.assertTrue(json.loads(path.read_text())["enable-window-count-badges"]["value"])

    def test_package_covers_the_backgrounds_collection(self):
        xml = (RFS / "usr/share/cinnamon-background-properties/sai.xml").read_text()
        pkg = self.PKG.read_text()
        migration = self.MIGRATION.read_text()
        for name in sorted(set(re.findall(r"backgrounds/sai/([\w.-]+)", xml))):
            self.assertIn(f"usr/share/backgrounds/sai/{name}", pkg)
            self.assertIn(name, migration)   # touched, so cached copies are redrawn

    def test_package_ships_the_look(self):
        text = self.PKG.read_text()
        arrays = {name: re.findall(r"^\s+(\S+)$", body, re.M)
                  for name, body in re.findall(r"^(\w+)=\(\n(.*?)\n\)", text, re.S | re.M)}
        self.assertEqual(set(arrays["FILES"]), {
            "usr/share/themes/Sai-Liquid-Glass-Light", "usr/share/themes/Sai-Liquid-Glass-Dark",
            "usr/share/backgrounds/sai/default.png", "usr/share/backgrounds/sai/default.jpg",
            "usr/share/backgrounds/sai/wallpaper.jpg", "usr/share/backgrounds/sai/greeter.png",
            "usr/share/backgrounds/sai/sai-light.png", "usr/share/backgrounds/sai/sai-dark.png",
            "usr/share/backgrounds/sai/sai-wallpaper.png", "usr/share/backgrounds/sai/wallpaper2.png",
            "etc/xdg/autostart/sai-first-run.desktop", "etc/skel/Desktop/sai-welcome.desktop",
            "etc/xdg/flameshot/flameshot.ini",
            "usr/share/applications/sai-welcome.desktop", "usr/share/fonts/truetype/pacifico",
            "usr/bin/sai-first-run", "usr/share/sai/icon-overrides",
            "usr/share/cinnamon-background-properties/sai.xml",
            "etc/skel/.config/cinnamon/spices/grouped-window-list@cinnamon.org/1.json",
            "etc/skel/.config/cinnamon/spices/calendar@cinnamon.org/7.json",
            "etc/xdg/autostart/sai-look-migrate-user.desktop",
            "usr/share/sai/fastfetch-pqc.jsonc", "usr/share/sai/greeter/gtk.css",
            "usr/share/sai/welcome/index.html", "usr/share/sai/migrations/20-liquid-glass-look.sh",
            "usr/bin/sai-hello", "usr/bin/sai-theme-apply", "usr/local/bin/sai-input-setup", "usr/lib/sai/sai_glass.py",
            "usr/lib/sai/fastfetch-wrapper", "usr/lib/sai/sai-look-system", "usr/lib/sai/sai-look-migrate-user"})
        for path in arrays["FILES"]:
            self.assertTrue((RFS / path).exists(), path)
        self.assertEqual(sorted(p.split(":")[1] for p in arrays["PAYLOAD"]),
                         ["00-sai-desktop", "99_sai.gschema.override", "slick-greeter.conf"])
        self.assertIn("usr/share/cinnamon/extensions/BlurCinnamon@klangman", arrays["SPICES"])
        self.assertIn("--root-owner-group", text)
        self.assertNotIn("var/", " ".join(arrays["FILES"]))
        migration = self.MIGRATION.read_text()
        for name in ("00-sai-desktop", "slick-greeter.conf", "99_sai.gschema.override"):
            self.assertIn(f"place {name} ", migration)
        makefile = (ROOT / "Makefile").read_text()
        self.assertIn("deb-desktop:", makefile)
        self.assertRegex(makefile, r"\.PHONY:.*\bdeb-desktop\b")


if __name__ == "__main__":
    unittest.main()
