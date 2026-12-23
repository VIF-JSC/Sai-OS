---
phase: 5
title: "Welcome page and installer slideshow with real progress"
status: completed
priority: P2
effort: "1d"
dependencies: [1]
---

# Phase 5: Welcome page and installer slideshow with real progress

## Goal

- Rebuild `welcome/index.html` to match render 4.
- Rebuild `slideshow/index.html` to match render 5.
- Make the slideshow's progress ring follow the installer's real progress, through a
  fail-safe patch to live-installer.

<!-- Red team: findings 3, 4, 5, 14, 15 applied. Validation: PQC copy = accurate wording. -->

## Context

### What the two renders show

- **Render 4 (welcome page):**
  - The header "Welcome to Sai" and the subtitle "Your computer is ready — six essentials
    worth knowing."
  - A PQC pill reading **"Post-quantum TLS & SSH (ML-KEM-768 hybrid)"** (the accurate
    wording chosen in validation).
  - Six glass cards, each with a 20 px line icon and `kbd` keycaps: Start Button, Files =
    File Explorer, Typing Vietnamese, Screenshots, Task Manager, Prefer Vietnamese?
  - The footer "Automatic daily updates active • Need help? Contact your IT team." and
    "Sai OS — Enterprise Office Workstation".
- **Render 5 (installer slideshow):**
  - Two columns: an "INSTALLING" pill, the headline, the lead, and three feature rows.
    The PQC row reads **"Post-quantum ready"**.
  - A glass card with the progress ring, the status text, and the time left.
  - A Previous / dots / Next footer.

### Constraints

- `NoLogoTests` forbids `data:image`, so images must be inline `<svg>`. Icons are Lucide
  paths inlined in the page (ISC licence, credited in phase 8).
- The installer runs as **root** in a WebKit view that allows `file://` URL access. The
  slideshow therefore needs:
  - a CSP;
  - no remote URLs;
  - `textContent` (never `innerHTML`) for installer strings.

### How the installer reports progress

Checked against live-installer 2025.10.12; see research §3 and the red team findings.

- `@idle update_progress(self, percentage, pulse, done, message)` lives at main.py
  L1298-1313. It sets `self.done = done` only partway through, and the install thread
  spins on `while(not self.done)` (L1278). Any exception raised before that line hangs the
  installer at 100 %.
- The real call sequence, from `installer.py`:

  | Order | Percentage | Message / source |
  |---|---|---|
  | 1 | 50 | "Mounting partitions..." (L233) |
  | 2 | 25 | partitions (L426) |
  | 3 | 25, pulse | format (L473) |
  | 4 | 75 | mount (L499) |
  | 5 | 0→100 | copy, one call per file (L285-287); may end below 100 because the total comes from `df --inodes` |
  | 6 | 10, 20, 30, 40 | L292, L334, L353, L363 |
  | 7 | 50…80 | L622 |
  | 8 | pulses at 85, 90, 95 | |
  | 9 | 100, done | L745 |

- Messages are passed through `_()`. A Vietnamese install therefore sends translated text,
  so the stage must come from the untranslated msgid on the Python side.
- JavaScript sent before the page loads is dropped, so the bridge must resend its cached
  state when `load-changed` reaches `FINISHED`.
- Call the page with `evaluate_javascript(js, -1, None, None, None, None, None)`.
- main.py does not import `json`.

### Re-provisioning

The patch must be idempotent. A rootfs that has already been patched gets provisioned
again after an interrupted build, so each patch block checks for a sentinel comment such
as `# sai: progress-bridge`.

## Files to Create / Modify

- **Modify `os/rootfs/usr/share/sai/welcome/index.html`** (rewrite):
  - Tokens as CSS variables: `--sai-ink #0F172A`, `--sai-ink-muted #475569`,
    `--sai-primary #0F4FD6`, `--sai-focus #2563EB`.
  - Glass cards: `rgba(248,252,255,.93)` with `backdrop-filter: blur(22px) saturate(180%)`,
    a 1 px white border, an inset top highlight, and a 14–18 px radius.
  - Font: Be Vietnam Pro.
  - Layout: a 2×3 grid at ≥ 900 px, one column below that.
- **Modify `os/rootfs/usr/share/sai/slideshow/index.html`** (rewrite):
  - Add a CSP: `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self'">`.
  - Two columns that stack below 760 px; three slides.
  - Previous/Next buttons, dots, arrow keys, and auto-advance every 12 s.
  - Define `window.saiProgress(stage, percentage, pulse, done, message)`, where `stage` is
    one of `prep`, `copy` or `finish`.
    - Map each stage into one total that never decreases: prep 0–5 %, copy 5–80 %,
      finish 80–100 %.
    - Write the status text with `textContent`.
    - Show the time left only during the copy stage once its fraction is at least 0.05,
      computed as elapsed × (1 − f) / f and shown as "About N minutes left" or "Less than
      a minute left".
    - On a pulse, show a shimmer. On done, show 100 % and "Finishing…".
    - Before the first call, show an indeterminate ring with "Preparing…".
- **Modify `os/provision.d/85-installer-brand.sh`** (Python string patch):
  - Log `dpkg-query -W live-installer`.
  - **Sentinel check.** If `# sai: progress-bridge` is already in main.py, print "already
    applied" and continue. Fail the build (`sys.exit(1)`) only when both the sentinel and
    the anchor are missing.
  - Add `import json`.
  - Add a new method `_sai_bridge(self, percentage, pulse, done, message)`:
    - wrap the whole body in `try/except Exception as e: print("sai bridge:", e)`;
    - get the view with `getattr(self, "slideshow_browser", None)`;
    - classify the stage: `copy` when `message == _("Copying files...")`, otherwise `prep`
      until copying has been seen, then `finish`;
    - skip the call when `(stage, percentage, pulse, done, message)` has not changed;
    - otherwise run `evaluate_javascript(...)` with every value passed through
      `json.dumps`.
  - Call `self._sai_bridge(...)` as the **last** statement in each branch of
    `update_progress`, after `self.done = done` and the stock widget updates. The stock
    logic is never skipped.
  - After `self.slideshow_browser = WebKit2.WebView()`, connect `load-changed` so the
    cached state is resent on `FINISHED`.
- **Modify `tests/test_liquid_glass.py`.** Add `HtmlPagesTests`:
  - Both pages parse, with balanced `div`, `section` and `svg` elements.
  - Neither page contains emoji codepoints, `http://` or `https://` URLs, external
    `src=`/`href=` values, or `innerHTML`.
  - The slideshow has the CSP and defines `saiProgress`.
  - The installer script has the sentinel, the `try/except`, the call after
    `self.done = done`, and `evaluate_javascript`.
  - When `node` is available, replay the real sequence from the table above (Vietnamese
    messages included) through `saiProgress`. Assert that the total never decreases, ends
    at 100, and stays between 5 and 80 during the copy.

## Tasks & Steps

1. **Welcome page.** Rewrite it, keeping the current tips' substance.
2. **Slideshow page.** Rewrite it with the stage mapping and the fallbacks.
3. **Bridge patch.**
   - Write the patch.
   - Apply it twice to a copy of the 2025.10.12 main.py. Check that the second run prints
     "already applied" and that the file is byte-identical.
   - Compile the patched copy with `python3 -m py_compile`.
4. **Tests.** Write them and run `make test`.

## Verification

- `make test` passes, including the idempotency and replay checks.
- Firefox at 1920×1080 and 1280×720: the pages match renders 4 and 5, nothing overflows,
  and the console shows no CSP violations.
- In phase 8's real install, both English and Vietnamese:
  - the ring rises steadily and never jumps to 80 % early;
  - the installer reaches its completion window.

## Risk Assessment

- **The ISO ships a different live-installer version.** The anchor then fails the build.
  Re-read that version's `update_progress` and fix the anchor; no replan is needed.
- **WebKitGTK renders `backdrop-filter` flat.** The cards are 0.93 opaque, so this is
  acceptable.
- **Rollback.** Revert the HTML. Removing the bridge block restores stock behaviour,
  because the bridge only adds a call after the stock logic.

## Implementation notes

Deviations from the text above, recorded during implementation:

- The slideshow has **four** slides, not three, because render 5 shows four dots.
- The slideshow localises its own status strings (English and Vietnamese, from the locale passed in the URL hash), since the installer sends the raw stage only.
- Installer state sent before the page finishes loading is dropped by WebKit, so the bridge resends the last state on `load-changed` FINISHED.
- Added in phase 8: live-installer's window is fixed at 752 px wide, so the slideshow always gets about 752×448. The narrow breakpoint was 759 px, so real installs showed the stacked layout with the last row under the footer. The breakpoint is now 699 px: the installer shows render 5's two columns, with every slide at least 34 px clear at both ends (measured in headless Chromium with Be Vietnam Pro). The stacked fallback scrolls its stage instead of hiding rows.
