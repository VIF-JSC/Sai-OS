---
phase: 6
title: "Glass installation-complete window"
status: completed
priority: P2
effort: "1d"
dependencies: [1]
---

# Phase 6: Glass installation-complete window

## Goal

When the install finishes, show render 6 instead of the stock QuestionDialog. Render 6 is
a centred liquid-glass window over the wallpaper, containing:

- a green glass check lens;
- the word "SaiOS" in glass text;
- two message lines;
- glass "Later" and "Restart now" buttons.

The window is shown in Vietnamese when the user installed in Vietnamese. Restarting
behaves exactly as it does today. If anything fails, the stock dialog appears instead.

<!-- Red team: findings 3, 6, 12, 13 applied (timeout rejected; minimal fallback kept). -->

## Context

### Design reference

- The design input is `reports/design-inputs/render6_glass.py` (a numpy/PIL prototype),
  with `preview-06-installer-complete.png` as its output.
- Port it to cairo only, so the OS does not gain numpy.

### Glass helpers to share with `sai-hello`

These live in `os/rootfs/usr/bin/sai-hello`:

| Helper | Where it is used |
|---|---|
| `load_backdrops` | lines 284, 300 |
| `to_surface` | line 81 |
| `word_layers` | lines 174, 280 |
| `glass_text` | lines 253, 261 |
| `band` | lines 144–150 |

They depend on `text_path` (line 93), on `FONT` (line 26) and on the `_WORDS` cache
(line 107). `word_layers` and `glass_text` therefore gain a `font=` keyword, because
"SaiOS" uses Be Vietnam Pro ExtraBold.

### Existing code that constrains the change

- **Imports.** `sai-hello` imports `gi` and `cairo` outside its `try` (lines 18–24 and
  350–358). The new module must be imported **inside** the `try`.
- **Module path.** Locate it relative to the script with
  `os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "lib", "sai")`, which
  resolves in both the repo and `/usr`. Fall back to `/usr/lib/sai`. Allow **no**
  override through environment variables, because the program runs as root.
- **Existing test.** `tests/test_configs.py:116-131` runs the repo copy of `sai-hello` and
  requires empty stderr.

### The installer's current dialog (main.py L1181-1187, 2025.10.12)

- `@idle def show_reboot_dialog(self)` shows a modal `QuestionDialog`, clears
  `showing_last_dialog`, and runs `os.system('reboot')` on Yes.
- The install thread calls it at L1284. It then waits on `showing_last_dialog`, followed by
  `Gtk.main_quit(); sys.exit(0)`.
- The next `@idle` after it is `pause_installation` at L1189.

### Environment

- The installer runs as root through sudo. `DISPLAY` and `XAUTHORITY` are inherited.

### Exit codes

Python exits with status 1 on any uncaught exception. "Later" therefore cannot be 1:

| Code | Meaning |
|---|---|
| **10** | restart |
| **11** | later |
| anything else | fall back to the stock dialog |

No timeout is used, because the user may leave the window open for as long as they like.

### Translations

The installer's `.mo` file has a Vietnamese translation only for the original long
sentence and for "Installation finished". `sai-install-done` therefore carries its own
English and Vietnamese strings and picks one set from `LANG`/`LANGUAGE`, which the
installer sets to the chosen language.

### Existing patch to replace

- `85-installer-brand.sh:89-104` rewrites the title. This phase replaces that patch.
- `tests/test_configs.py:86-90` tests the old patch.

## Files to Create / Modify

- **Create `os/rootfs/usr/lib/sai/sai_glass.py`.**
  - Move these helpers out of `sai-hello`: `load_backdrops`, `to_surface`, `text_path`,
    `word_layers` (with `font=`), `band` and `glass_text` (with `font=`), together with
    their caches.
  - Add `glass_panel(cr, x, y, w, h, r, blurred, tint=…, …)`. It draws the magnified
    backdrop in the rim band (refraction), a frost gradient, a top-left specular rim, a
    hairline, and a soft shadow.
  - Add `glass_lens(cr, cx, cy, r, …)`.
- **Modify `os/rootfs/usr/bin/sai-hello`.**
  - Import the module through the script-relative path, inside the `try`.
  - Keep `wallpaper_path()` and `FONT` in the script.
  - Its frames must stay pixel-identical.
- **Create `os/rootfs/usr/bin/sai-install-done`** (GTK3):
  - **Imports.** All imports go inside `main()`, wrapped in `try/except BaseException`
    that exits with 2.
  - **Window.** Full-screen and undecorated over `/usr/share/backgrounds/sai/default.png`.
    It uses a fixed path and never calls `gsettings`.
  - **Contents.** A `Gtk.Overlay` holding a `DrawingArea` (panel, lens, "SaiOS" and the
    message lines) plus real `Gtk.Button`s. The buttons are styled as glass pills by an
    application-priority `CssProvider`, so focus and accessibility work.
  - **Keys.** Enter = restart (exit 10); Esc = later (exit 11).
  - **Strings.** Built-in English and Vietnamese strings, chosen by locale.
  - **Options.** The only argument is `--title` (`FINISH_TEXT`). `--frame OUT W H [--lang vi]`
    renders a headless frame for tests and previews.
- **Modify `os/provision.d/85-installer-brand.sh`.**
  - Delete the title-rewrite patch at L89-104.
  - **Sentinel.** If `# sai: install-done` is already in main.py, skip the patch. Fail
    only when both the sentinel and the anchor are missing.
  - **Rename the old function.** Turn the original `@idle def show_reboot_dialog` into
    `@idle def _sai_stock_reboot_dialog`, unchanged. This is the minimal fallback: it is
    still the stock code on the main loop.
  - **Insert the new function** before it, with no `@idle` decorator, so it runs in the
    install thread:

    ```python
    def show_reboot_dialog(self):  # sai: install-done
        try:
            rc = subprocess.call(["/usr/bin/sai-install-done", "--title", "<FINISH_TEXT>"])
        except Exception:
            rc = -1
        if rc == 10:
            self.showing_last_dialog = False
            os.system('reboot')
        elif rc == 11:
            self.showing_last_dialog = False
        else:
            self._sai_stock_reboot_dialog()  # clears showing_last_dialog itself
    ```

- **Modify `builder/rootfs.sh`.** Add `test -x /usr/bin/sai-install-done` and
  `test -f /usr/lib/sai/sai_glass.py`.
- **Modify `tests/test_configs.py`.** The final-dialog test should assert the
  `sai-install-done` call, the 10/11 mapping, the stock fallback, and `FINISH_TEXT`.
- **Modify `tests/test_liquid_glass.py`.** Add `InstallDoneTests`:
  - The script compiles.
  - `--frame` renders in both English and Vietnamese.
  - With the module path made unreadable in a temporary copy, the program exits 2, not 1.
  - The patch is idempotent when applied twice to a 2025.10.12 main.py copy, and the
    result passes `py_compile`.
  - `sai-hello` frames are unchanged, comparing before and after in the same run.
- **Do not change `tests/test_scripts.py`.** It runs `bash -n` on shell scripts only.

## Tasks & Steps

1. **Extract `sai_glass.py`.** Render `sai-hello --frame 2.3` before and after the
   extraction with `SAI_HELLO_WALLPAPER` set to a committed fixture
   (`tests/fixtures/wall-small.png`). The two frames must be identical pixels.
2. **Implement `glass_panel` and `glass_lens`.** Compare them side by side with
   `reports/design-inputs/preview-06-installer-complete.png`.
3. **Write `sai-install-done`.**
4. **Write and test the patch** (idempotency and compile checks).
5. **Run the tests and builder checks.** `make test` must pass.

## Verification

- `make test` passes.
- The `--frame` output is equivalent to render 6. Put the side-by-side image in the
  phase report.
- Under Xvfb: Enter exits 10, Esc exits 11, and a forced import error exits 2.
- In phase 8's real installs (English and Vietnamese):
  - the window shows in the right language;
  - the installer stays responsive behind it;
  - "Restart now" reboots;
  - "Later" leaves the live session running.

## Risk Assessment

- **A root GTK process without a session bus ignores the theme.**
  - The window draws its own look, and its CSS provider has application priority.
  - Signal: grey stock buttons.
  - Response: raise the provider priority.
- **A different live-installer version is installed.** The anchor fails the build.
  Adjust the anchor; no replan is needed.
- **Rollback.** Remove the patch block. The stock dialog returns.

## Implementation notes

Deviations from the text above, recorded during implementation:

- The installer passes the chosen language with `--lang` instead of the environment: live-installer only installs a gettext translation and never sets `LANG`.
- The completion window has no fake titlebar or window controls (a Close item against render 6); it is a fullscreen, undecorated window over the wallpaper.
- Safety added after review: the installer window hides while the completion window is up (and returns for the stock fallback), buttons ignore activation for 700 ms after the window maps, and both glass launchers set `sys.dont_write_bytecode`.
- `sai-hello`'s rendering after moving the shared code into `sai_glass.py` is checked against a reference frame (`tests/fixtures/sai-hello-frame-2.3.png`) instead of against git, since `sai-hello` was not yet committed.
- The patch targets live-installer 2025.10.12. Upstream 2026.12.14.1 rewrites `show_reboot_dialog` with a callback, so the anchor will not match there and the build fails loudly; revisit at the next base bump.
