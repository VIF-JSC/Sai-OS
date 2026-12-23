# Greeter + live-installer hook research (Sai OS on LMDE 7)

Date: 2026-12-18. Scope: read-only. Sources were downloaded and grepped in the scratchpad; line numbers refer to the exact files named.

## Outcome

1. **Keep slick-greeter.** LMDE 7 ships Mint's own `slick-greeter 2.2.6+gigi`, not Debian's 2.0.9. It already has most of design (a): the key `content-align=center`, a blurred rounded "glass" card, the user avatar, a password entry with a built-in arrow, and a top bar with the hostname on the left and keyboard layout, clock, and power on the right. Two things are hardcoded and cannot be themed: the card's fill and corner radius, and the vertical position (middle of the screen, snapped to a 40 px grid). There is no language menu, only the keyboard-layout indicator. lightdm-gtk-greeter is a worse fit because its layout is compiled into the binary (a user dropdown and a "Log In" button, with no arrow inside the entry).
2. **Installer progress.** Patch `update_progress()` in main.py. It already runs on the GTK main thread through the `@idle` decorator, so it can call `self.slideshow_browser.evaluate_javascript(...)` directly. I tested this on WebKit2GTK 2.52, the same version as trixie. JavaScript sent before the page finishes loading is **silently dropped**, so cache the last state and send it again on `load-changed`. The percentage restarts in each phase (copying files goes 0→100, then finishing goes 10→100), so the page must turn it into one rising overall number.
3. **Finish dialog.** In the LMDE 7 version (2025.10.12), `show_reboot_dialog` is an `@idle` function that runs a modal `QuestionDialog` and calls `os.system('reboot')` when the user answers Yes. Replace the whole function with a version **without `@idle`** that calls `subprocess.call(["/usr/bin/sai-install-done"]) == 0`. It then runs in the install thread, so the GTK main loop never blocks. The installer runs as **root via sudo**, on the live user's X11 display.

**Version warning.** Upstream master (`2026.12.14.1`) has already rewritten `show_reboot_dialog`, `dialogs.py` and the error hooks. Write the patch against **2025.10.12**, which is the version in the LMDE `gigi` repo. Make the build fail, not just warn, if the anchor text is not found.

## 1. slick-greeter (LMDE 7: 2.2.6+gigi; Debian trixie: 2.0.9-1)

- The versions come from the Mint `gigi` Packages index (`pool/backport/s/slick-greeter/slick-greeter_2.2.6+gigi_amd64.deb`) and from `https://sources.debian.org/api/src/slick-greeter/`, which lists 2.0.9-1 for trixie. Avatars arrived in 2.2.0 ("Add user's avatar (#263)") and the blur in 2.2.2 ("Add blur effect", #268), according to `debian/changelog` at tag 2.2.6. **Debian's 2.0.9 has neither.** I checked that 2.0.9's `dash-box.vala` has no blur.
- The LMDE deb selects itself as the greeter through `/usr/share/lightdm/lightdm.conf.d/90-slick-greeter.conf`, which contains `[Seat:*] greeter-session=slick-greeter` (verified from the deb contents).
- **All configuration keys** (`data/x.dm.slick-greeter.gschema.xml` at tag 2.2.6): background, background-color, stretch-background-across-monitors, draw-user-backgrounds, draw-grid, show-hostname, show-keyboard, show-a11y, show-power, show-clock, show-quit, logo, other-monitors-logo, theme-name, icon-theme-name, cursor-theme-name, cursor-theme-size, font-name, xft-antialias, xft-dpi, xft-hintstyle, xft-rgba, onscreen-keyboard, high-contrast, screen-reader, play-ready-sound, hidden-users, group-filter, enable-hidpi, activate-numlock, only-on-monitor, clock-format, onscreen-keyboard-layout, and **content-align (left|center|right, default left)** (gschema L154-161).
- **Gotcha in how the config file is applied** (`src/settings.vala` L113-235). For each key it handles, `/etc/lightdm/slick-greeter.conf` overrides dconf. Any handled key that is **missing** from the file is reset with `gsettings.reset(key)`, which falls back to the schema default plus vendor overrides such as `99_sai.gschema.override`. `content-align` can be set in the conf file (L141). The keys onscreen-keyboard, high-contrast and screen-reader cannot.
- **Centering:** `src/main-window.vala` L105-123 sets `x_align=0.5` for `center` and adds `margin_right = grid_size` to leave room for the back button. Vertical placement is `box_y = ((32 + height)/40 - 3)/2 * 40 - 32` (`src/greeter-list.vala` L119-129), which is roughly the middle of the screen, rounded to the grid. Other users are listed above and below the card (`n_above = n_below = 4`, L110-111). Hide unwanted accounts with `hidden-users`.
- **The card is drawn with Cairo, not CSS.** `src/dash-box.vala` L249-321 draws a blurred rounded rectangle with radius `0.3*grid_size`, fill `rgba(0.1,0.1,0.1,0.55)` and border `rgba(0.4,0.4,0.4,0.4)`. Neither is configurable. The entry arrow is `arrow_right.svg`, drawn by `src/dash-entry.vala` L61-66 and L114-125.
- **Top bar** (`src/menubar.vala` L183-273). The bar packs right to left (`PackDirection.RTL`). From the right edge the items are: session/power menu (`show-quit`), clock (`clock-format`), battery (`show-power`), keyboard layout (`show-keyboard`), a11y (`show-a11y`), then hostname (`show-hostname`). The hostname has `right_justified = true`, which under RTL puts it at the far left. I inferred this from the code and did not confirm it with a screenshot.
- **CSS hooks.** No widget calls `set_css_name`, so the node names are the GTK base types: `window`, `menubar`, `menuitem`, `entry`, `button`, `combobox`. The style class `.lightdm` is added to the main window, background, menubar box and menubar, the user list, flat buttons, prompt items and the shutdown dialog (`slick-greeter.vala` L169-174, plus the `add_style_class` call sites). The other classes are `.option-button` (session button, `prompt-box.vala` L241), `.lightdm-combo` (L618-619), and `.toggle-button` / `.selected` (`toggle-box.vala` L86-93). Useful selectors are `menubar.lightdm`, `entry.lightdm`, `button.lightdm`, `.option-button`.
- **Where custom CSS can go.** slick-greeter loads no CSS file of its own; its only `CssProvider`s are inline padding rules at APPLICATION priority (600). The options are a dedicated greeter GTK theme (`theme-name`), which loads at THEME priority 200 and loses to those inline rules, or `/var/lib/lightdm/.config/gtk-3.0/gtk.css`. GTK loads the latter at USER priority 800 (https://docs.gtk.org/gtk3/const.STYLE_PROVIDER_PRIORITY_USER.html), and Debian sets the `lightdm` user's home to `/var/lib/lightdm` (lightdm.postinst L17). USER-priority CSS can break the entry's arrow padding (`dash-entry.vala` L81), and the entry font is set with `override_font` (L73).

## 2. lightdm-gtk-greeter (Debian trixie main: 2.0.9-1)

- It is in trixie **main** at 2.0.9-1 (sources.debian.org API). It is **not** in the LMDE `gigi` repo, and the LMDE ISO probably does not include it (not verified).
- **LMDE does ship its config.** `mint-artwork 1.9.3` (gigi main) installs `/etc/lightdm/lightdm-gtk-greeter.conf.d/99_linuxmint.conf` containing `indicators=~host;~spacer;~clock;~spacer;~session;~a11y;~language;~power`, `position = 50%,center 50%,center`, `default-user-image = #avatar-default`, `user-background = false`, `theme-name=Mint-X`. Sai already rewrites this file with sed (`os/provision.d/20-appearance.sh:90-96`).
- **Keys** (`data/lightdm-gtk-greeter.conf` L7-57, `src/greeterconfiguration.h` L18-51):
  - `position = x y`, default `50% 50%`; the `50%,center` form sets the anchor.
  - `indicators` is a `;`-separated list taken from `~a11y ~language ~session ~power ~clock ~host ~spacer ~layout ~separator`, plus `~~text`. Without it the default is `~spacer;~spacer;~host;~spacer;~session;~a11y;~clock;~power` (`lightdm-gtk-greeter.c` L115-116).
  - `default-user-image` takes a path or `#icon-name`.
  - Also `theme-name`, `user-background` (default true), `hide-user-image` (default false), `round-user-image`, `panel-position`, `clock-format`.
  - Config is read from `{data dirs, config dirs}/lightdm/lightdm-gtk-greeter.conf.d/*.conf`, then `/etc/lightdm/lightdm-gtk-greeter.conf`. Later files win (`greeterconfiguration.c` L25-89).
- **What the indicators look like.** `~host` is a non-interactive menu item labelled `lightdm_get_hostname()` (L3316-3318). `~spacer` is an empty menu item with `hexpand` (L1617-1622), so `~host;~spacer;~language;~clock;~power` gives hostname at the left and language code, clock and shutdown icon at the right. `~language` shows the language code (L1132-1153). `~power` uses the `system-shutdown-symbolic` icon (L3273).
- **CSS.**
  - Glade IDs (`src/lightdm-gtk-greeter.glade`): `#panel_window`, `#menubar`, `#login_window`, `#login_box`, `#content_frame`, `#user_image`, `#user_image_border`, `#user_combobox`, `#username_entry`, `#password_entry`, `#greeter_infobar`, `#buttonbox_frame`, `#login_button`, `#cancel_button`, `#power_window`.
  - Panel classes: `.panel-item`, `.panel-item-indicator`, `.panel-item-spacer`, `.panel-item-separator`, `.panel-item-text`, `.panel-item-hovered` (L246-254).
  - `data/sample-lightdm-gtk-greeter.css` uses pre-3.20 syntax (`.menuitem`, `GtkComboBox .button`) and has to be rewritten with node names.
  - The layout is compiled into the binary, so the design's centered name label and arrow-in-entry cannot be reproduced without patching C code.
- **Switching LightDM to it.** Install `lightdm-gtk-greeter`, then add `/etc/lightdm/lightdm.conf.d/90-sai.conf` containing `[Seat:*]` and `greeter-session=lightdm-gtk-greeter`. LightDM reads `/usr/share/…/lightdm.conf.d`, then `/etc/xdg/…`, then `/etc/lightdm/lightdm.conf.d`, then `lightdm.conf`, and later files win (canonical/lightdm `common/configuration.c` L171-203). That order lets the `/etc` file override Mint's `/usr/share/lightdm/lightdm.conf.d/90-slick-greeter.conf`.

## 3. live-installer: slideshow view and progress path

The quotes below come from **2025.10.12** (`packages.linuxmint.com/pool/main/l/live-installer/live-installer_2025.10.12_all.deb`, `/usr/lib/live-installer/main.py`). The master equivalents are given in brackets: master main.py L1420-1427, L1681-1695, L101-103 (`GLib.idle_add`).

- **The view** (L1086-1097) is created on the main thread when the user clicks Install, right after the install thread starts:
  `self.do_install()` → `self.slideshow_browser = WebKit2.WebView()` → `s.set_allow_file_access_from_file_urls(True)` → `self.slideshow_browser.load_uri("file:////usr/share/live-installer/slideshow/index.html#locale=%s" % self.setup.language)` → added to `scrolled_slideshow`.
  Callbacks queued with idle run only after this click handler returns, so `slideshow_browser` exists by the time `update_progress` runs. A `getattr` guard is still cheap.
- **Marshalling** (L56-60): `def idle(func): def wrapper(*args, **kwargs): GObject.idle_add(func, *args, **kwargs)`. The engine thread is started by `@asynchronous def do_install` (L1226, a daemon `threading.Thread`, L47-54). It calls `self.installer.set_progress_hook(self.update_progress)` (L1243), and `installer.py` then calls `self.update_progress(percentage, pulse, done, message)` from that thread.
- **The handler** (L1298-1313): `@idle def update_progress(self, percentage, pulse, done, message):`
  - pulse: set the label, then `do_progress_pulse`, then return
  - done: `self.done = done`, `set_fraction(1)`, then return
  - otherwise: `fraction = float(percentage) / float(100)`, then `progressbar.set_fraction(fraction)` and `label_install_progress.set_label(message)`
- **Where the percentage comes from** (`installer.py`):
  - L233: 50 "Mounting partitions..."
  - L426 and L473: 25 for creating and formatting partitions (formatting pulses)
  - L499: 75 "Mounting …"
  - L280-287: rsync copy, called once **per file**, with `percentage = int(num_copied/num_files*100)` and message `_("Copying files...")`, where `num_files` is the inode count from `df --inodes`
  - L292 onward (`finish_installation`): 10 "Entering the system...", then 20 through 95, with pulse at 85, 90 and 95; then L745 sends `(100, False, True, _("Installation finished"))`
  - The ring therefore has to map phases into one total, for example copy = 5-80 % and finish = 80-100 %. Doing this in the page's JS keeps the Python patch to one line.
- **Calling JS safely.** `run_javascript` has been deprecated since 2.40. Use `evaluate_javascript(script, length, world_name=None, source_uri=None, cancellable=None, callback=None, user_data=None)` (https://webkitgtk.org/reference/webkit2gtk/stable/method.WebView.evaluate_javascript.html). Debian trixie has webkit2gtk 2.52.6. I tested the pattern below under Xvfb with WebKit2 4.1 2.52, using a thread → `GLib.idle_add` → `evaluate_javascript` → page function. All 21 updates arrived, including a JSON-escaped `…` and `"`. The one call made before the page loaded was dropped without any error.
  ```python
  js = "window.saiProgress && window.saiProgress(%d, %s, %s, %s)" % (
      percentage, json.dumps(bool(pulse)), json.dumps(bool(done)), json.dumps(message))
  self.slideshow_browser.evaluate_javascript(js, -1, None, None, None, None, None)
  ```
  - Escape the message with `json.dumps`, because it is a translated string.
  - Skip the call when `(percentage, message)` has not changed; otherwise rsync triggers one JS call per file (hundreds of thousands).
  - Keep the last state and send it again from `connect('load-changed', …)` when it reaches `WebKit2.LoadEvent.FINISHED`.
  - Add `import json` (main.py imports `subprocess` at L11, but not `json`).
  - The GTK `progressbar` and `label_install_progress` (interface.ui L1898 and L1911) stay visible under the webview. Hide them if the ring replaces them.

## 4. The "Installation finished" dialog, and the user/display the installer runs as

- **The 2025.10.12 code** (main.py L1181-1187):
  ```python
      @idle
      def show_reboot_dialog(self):
          reboot = QuestionDialog(_("Installation finished"), _("The installation is now complete. Do you want to restart your computer to use the new system?"))
          if self.showing_last_dialog:
              self.showing_last_dialog = False
          if reboot:
              os.system('reboot')
  ```
  - `QuestionDialog` (dialogs.py) returns True for YES/APPLY/OK/ACCEPT after `self.run()`. Yes runs `os.system('reboot')`. No just closes the dialog.
  - The caller is the install thread (L1277-1292): `while(not self.done): sleep`, then `self.showing_last_dialog = True`, then `self.show_reboot_dialog()` (L1284), then `while(self.showing_last_dialog): time.sleep(0.1)`, then `Gtk.main_quit(); sys.exit(0)`.
- **Replacement.** Swap the block from `    @idle\n    def show_reboot_dialog(self):` up to the next `\n\n    @idle` for this:
  ```python
      def show_reboot_dialog(self):  # runs in the install thread; GTK main loop stays live
          reboot = subprocess.call(["/usr/bin/sai-install-done"]) == 0
          self.showing_last_dialog = False
          if reboot:
              os.system('reboot')
  ```
  Leaving `@idle` in place would block the main loop for as long as the external window stays open, and the frozen installer could trigger Muffin's "not responding" prompt.
  - The existing title patch in `os/provision.d/85-installer-brand.sh` (L94-107, which rewrites the `QuestionDialog(_("Installation finished")…` string) must be removed or run after this one. Otherwise it only prints a WARNING.
- **Master differs** (L1569-1575): `@idle def show_reboot_dialog(self): def on_answer(reboot): ... QuestionDialog(..., callback=on_answer)`, where the dialog is non-modal and has a callback. The same replacement body works, but the anchor text is different.
- **The OEM path** (L1222) runs `os.system("reboot")` unconditionally and is unaffected.
- **User and display.**
  - `/usr/bin/live-installer` exits unless `id -u` is 0 ("must be run with sudo"). It sets `WEBKIT_DISABLE_COMPOSITING_MODE=1` and runs `python3 -tt -OO main.py`, so `__debug__` is False.
  - The desktop entry is `Exec=sudo /usr/bin/live-installer`, and Sai's `os/rootfs/usr/bin/sai-install-launcher:11-13` calls it the same way (`gtk-launch live-installer`, falling back to `sudo live-installer`).
  - sudo keeps `DISPLAY`, `XAUTHORITY` and `XDG_CURRENT_DESKTOP` by default (sudo `plugins/sudoers/env.c` L219-232). So `sai-install-done` inherits root and the live user's Cinnamon/X11 display, and can open a GTK window directly. Its exit code (0 means restart now) is the whole contract.

## Trade-offs

| Option | Fit to design (a) | Effort | Risk |
|---|---|---|---|
| slick-greeter 2.2.6 with `content-align=center` and CSS | High: card, avatar, arrow and top bar are built in. The card colour and radius are fixed. There is no language menu. | Config plus a small CSS file | Low. It is Mint's default and is maintained. |
| lightdm-gtk-greeter 2.0.9 | Medium: free CSS, `~language`, any position. The dropdown and "Log In" button layout is compiled in. | Package, conf and full CSS rewrite | Medium. It is a second greeter Mint's `lightdm-settings` does not manage. |
| Fork slick-greeter to change the Cairo card | Exact | Requires a C/Vala build pipeline | High maintenance |

Recommendation: first slick-greeter, then lightdm-gtk-greeter only if a language menu at login is mandatory. Do not fork.

## Unresolved questions

- The exact `live-installer` and `slick-greeter` versions **inside the LMDE 7 ISO** are not confirmed. A hook blocked reading `build/.cache/rootfs`, and `builder/rootfs.sh` only runs `apt-get install` from a list, never a full upgrade. Run `dpkg -s live-installer slick-greeter` in the cached rootfs before writing anchors.
- I did not take screenshots, so the slick-greeter hostname-left placement and the look of the blur are inferred from source.
- The source for `live-installer.desktop`, which `gtk-launch` uses, was not found in the live-installer deb; only `debian-installer-launcher.desktop` is there.
- Whether a root GTK process picks up the Sai theme through system dconf defaults when no session bus is available was not tested.

Status: DONE_WITH_CONCERNS
Summary: Every question has an answer backed by quotes and line numbers. Patch anchors target live-installer 2025.10.12 (gigi repo), and the thread → idle_add → evaluate_javascript path was tested on WebKit 2.52.
Concerns/Blockers: The installed versions inside the LMDE 7 ISO and build cache could not be read, because a hook blocked `build/`. Upstream master's finish-dialog code differs from 2025.10.12.
