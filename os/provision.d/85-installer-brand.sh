#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Brand the live-installer: no logo anywhere; slideshow with real progress, colors, and
# the word "SaiOS" in the glass installation-complete window (sai-install-done), the only
# place the OS shows its name as a brand.
# (80-debrand-deep already replaced the "Linux Mint" text; this script handles the visuals.)
set -e

LI=/usr/share/live-installer
[ -d "$LI" ] || { echo "[installer-brand] $LI not found — skipping."; exit 0; }

FINISH_TEXT="${SAI_NAME:-Sai}OS"

# Installer header logo + welcome screen image: blank (transparent) in place of the
# Mint artwork. main.py loads both with GdkPixbuf, so they must stay valid SVGs.
BLANK='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16"/>'
echo "$BLANK" > "$LI/logo.svg"
echo "$BLANK" > "$LI/welcome.svg"
echo "[installer-brand] logo.svg + welcome.svg → blank (no logo)"

# Slideshow shown while files are copied: replace Mint's slides with the Sai page
# (self-contained, no dependency on the original l10n/jsonp set)
if [ -f /usr/share/sai/slideshow/index.html ]; then
    rm -rf "$LI/slideshow"
    mkdir -p "$LI/slideshow"
    cp /usr/share/sai/slideshow/index.html "$LI/slideshow/index.html"
    echo "[installer-brand] slideshow → Sai slides"
fi

# Wizard frame: Sai palette (brand blue #0F4FD6, dark #0A1226, accent #00D4FF).
# Selectors and the diagonal-stripe pattern are kept from the original; only the
# colors change (original: header grey #3f3f43, welcome black #2b2b2b, OEM blue #1575ca).
cat > "$LI/style.css" <<'CSS'
#TimezoneLabel {
  color: #efefef;
  background-color: #0A1226;
  border-radius: 4px;
}

.live-installer-welcome-oem-config {
  background-color: #0F4FD6;
  background-image: repeating-linear-gradient(-45deg, transparent, transparent 35px, rgba(255,255,255,.05) 35px, rgba(255,255,255,.05) 70px);
  color: #ffffff;
}

.live-installer-welcome {
  background-color: #0A1226;
  background-image: repeating-linear-gradient(-45deg, transparent, transparent 35px, rgba(0,212,255,.04) 35px, rgba(0,212,255,.04) 70px);
  color: #efefef;
}

.live-installer-header {
  color: #ffffff;
  background-color: #0F4FD6;
}

.live-installer-map {
  background-color: #16418F;
  background-image: repeating-linear-gradient(-45deg, transparent, transparent 35px, rgba(255,255,255,.05) 35px, rgba(255,255,255,.05) 70px);
}
CSS
echo "[installer-brand] style.css → Sai palette"

# Installer default language: geoip guesses from the IP address (in Vietnam it
# preselects Vietnamese and switches the UI), which contradicts the English-by-default
# policy. Patch: always preselect en_US; geoip still sets the TIMEZONE; the user can
# still pick Vietnamese from the list.
MAIN=/usr/lib/live-installer/main.py
if [ -f "$MAIN" ]; then
    python3 - "$MAIN" <<'PY'
import sys
path = sys.argv[1]
src = open(path).read()
old = """            if (ccode == self.cur_country_code and
                (not set_iter or
                 set_iter and lang == 'en' or  # prefer English, or
                 set_iter and lang == ccode.lower())):  # fuzzy: lang matching ccode (fr_FR, de_DE, es_ES, ...)
                set_iter = iter"""
new = """            if locale == "en_US":  # Sai: English by default; geoip only used for the timezone
                set_iter = iter"""
if new in src:
    print("[installer-brand] language preselect already applied")
elif old in src:
    open(path, "w").write(src.replace(old, new))
    print("[installer-brand] language preselect → en_US")
else:
    print("[installer-brand] WARNING: language selection block not matched — upstream code changed?")
PY
fi

# Final dialog: the glass "installation complete" window (/usr/bin/sai-install-done)
# replaces the stock question. The new show_reboot_dialog() has no @idle, so it runs in
# the install thread and the GTK main loop stays live behind the window. Exit 10 =
# restart, 11 = later; any other result (2 on any error) shows the stock dialog, kept
# unchanged as _sai_stock_reboot_dialog(). A rootfs provisioned with the older title
# patch ("SaiOS" as the question's title) is accepted too.
if [ -f "$MAIN" ]; then
    python3 - "$MAIN" "$FINISH_TEXT" <<'PY'
import re
import sys
path, title = sys.argv[1], sys.argv[2]
src = open(path).read()
MARK = "# sai: install-done"
if MARK in src:
    print("[installer-brand] finish window already applied")
    sys.exit(0)
STOCK = re.compile(
    r'    @idle\n'
    r'    def show_reboot_dialog\(self\):\n'
    r'(        reboot = QuestionDialog\((?:_\("Installation finished"\)|"[^"\n]*"), '
    r'_\("The installation is now complete\. Do you want to restart your computer to use the new system\?"\)\)\n'
    r'        if self\.showing_last_dialog:\n'
    r'            self\.showing_last_dialog = False\n'
    r'        if reboot:\n'
    r"            os\.system\('reboot'\)\n)")
found = STOCK.findall(src)
if len(found) != 1:
    print("[installer-brand] ERROR: show_reboot_dialog() not found in this live-installer "
          "version's main.py; update the finish-window patch.", file=sys.stderr)
    sys.exit(1)
NEW = """    def show_reboot_dialog(self):  # sai: install-done
        # The installer window hides while the glass window is up, so it cannot be
        # closed behind it; it comes back only for the stock dialog.
        GLib.idle_add(self.window.hide)
        try:
            rc = subprocess.call(["/usr/bin/sai-install-done", "--title", %r,
                                  "--lang", str(self.setup.language or "")])
        except Exception:
            rc = -1
        if rc == 10:
            self.showing_last_dialog = False
            os.system('reboot')
        elif rc == 11:
            self.showing_last_dialog = False
        else:
            GLib.idle_add(self.window.show)
            self._sai_stock_reboot_dialog()  # clears showing_last_dialog itself

    @idle
    def _sai_stock_reboot_dialog(self):
""" % title
src = STOCK.sub(lambda m: NEW + m.group(1), src)
open(path, "w").write(src)
print("[installer-brand] finish dialog → sai-install-done (title %s)" % title)
PY
fi

# Installer progress → slideshow. The stock progress bar stays as it is; after it updates,
# each branch of update_progress() also hands the state to the slideshow page's
# window.saiProgress(), which turns the installer's per-stage percentages into one rising
# total. Re-provisioning a rootfs that already has the patch leaves main.py unchanged.
if [ -f "$MAIN" ]; then
    dpkg-query -W live-installer 2>/dev/null | sed 's/^/[installer-brand] /' || true
    python3 - "$MAIN" <<'PY'
import sys
path = sys.argv[1]
src = open(path).read()
MARK = "# sai: progress-bridge"
if MARK in src:
    print("[installer-brand] progress bridge already applied")
    sys.exit(0)

STOCK = """    @idle
    def update_progress(self, percentage, pulse, done, message):
        if(pulse):
            self.builder.get_object("label_install_progress").set_label(message)
            self.do_progress_pulse(message)
            return
        if(done):
            self.should_pulse = False
            self.done = done
            self.builder.get_object("progressbar").set_fraction(1)
            self.builder.get_object("label_install_progress").set_label(message)
            return
        self.should_pulse = False
        fraction = float(percentage) / float(100)
        self.builder.get_object("progressbar").set_fraction(fraction)
        self.builder.get_object("label_install_progress").set_label(message)
"""
PATCHED = """    @idle
    def update_progress(self, percentage, pulse, done, message):
        if(pulse):
            self.builder.get_object("label_install_progress").set_label(message)
            self.do_progress_pulse(message)
            self._sai_bridge(percentage, pulse, done, message)
            return
        if(done):
            self.should_pulse = False
            self.done = done
            self.builder.get_object("progressbar").set_fraction(1)
            self.builder.get_object("label_install_progress").set_label(message)
            self._sai_bridge(percentage, pulse, done, message)
            return
        self.should_pulse = False
        fraction = float(percentage) / float(100)
        self.builder.get_object("progressbar").set_fraction(fraction)
        self.builder.get_object("label_install_progress").set_label(message)
        self._sai_bridge(percentage, pulse, done, message)

    # sai: progress-bridge
    # Runs on the GTK main thread (update_progress is @idle). Never raises: a failure here
    # must not stop the stock progress logic or the installer.
    def _sai_bridge(self, percentage, pulse, done, message):
        try:
            # Messages arrive translated, so compare with the translated msgid.
            if message == _("Copying files..."):
                self._sai_copy_seen = True
                stage = "copy"
            elif getattr(self, "_sai_copy_seen", False):
                stage = "finish"
            else:
                stage = "prep"
            state = (stage, percentage, bool(pulse), bool(done), message)
            if state == getattr(self, "_sai_state", None):
                return  # the copy reports once per file; send only changes
            self._sai_state = state
            self._sai_send()
        except Exception as e:
            print("sai bridge:", e)

    def _sai_send(self):
        view = getattr(self, "slideshow_browser", None)
        state = getattr(self, "_sai_state", None)
        if view is None or state is None:
            return
        js = "window.saiProgress && window.saiProgress(%s);" % ", ".join(json.dumps(v) for v in state)
        view.evaluate_javascript(js, -1, None, None, None, None, None)

    # JavaScript sent before the page has loaded is dropped: resend the last state.
    def _sai_on_load_changed(self, view, event):
        try:
            if event == WebKit2.LoadEvent.FINISHED:
                self._sai_send()
        except Exception as e:
            print("sai bridge:", e)
"""
VIEW = "                self.slideshow_browser = WebKit2.WebView()\n"
VIEW_PATCHED = VIEW + "                self.slideshow_browser.connect(\"load-changed\", self._sai_on_load_changed)  # sai: progress-bridge\n"
IMPORT = "import gettext\nimport os\n"
IMPORT_PATCHED = "import gettext\nimport json  # sai: progress-bridge\nimport os\n"

missing = [name for name, text in (("update_progress", STOCK), ("slideshow view", VIEW), ("imports", IMPORT))
           if src.count(text) != 1]
if missing:
    print("[installer-brand] ERROR: progress bridge anchors not found: %s. Re-read this "
          "live-installer version's main.py and update the patch." % ", ".join(missing), file=sys.stderr)
    sys.exit(1)
src = src.replace(STOCK, PATCHED).replace(VIEW, VIEW_PATCHED).replace(IMPORT, IMPORT_PATCHED)
open(path, "w").write(src)
print("[installer-brand] progress bridge → slideshow")
PY
fi

echo "[installer-brand] done."
