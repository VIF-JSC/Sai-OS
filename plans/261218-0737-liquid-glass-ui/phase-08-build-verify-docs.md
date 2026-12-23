---
phase: 8
title: "Build, visual parity check and docs"
status: completed
priority: P1
effort: "1d"
dependencies: [1, 2, 3, 4, 5, 6, 7]
---

# Phase 8: Build, visual parity check and docs

## Goal

Build the image from a clean workspace and boot it. Capture every surface and compare it
side by side with preview renders 1–7. Fix each gap where it belongs. Repeat the check
after the daily update moves Cinnamon to 6.6.9. Then update the docs that describe the
look.

<!-- Red team: findings 2, 10, 15 applied. -->

## Context

- **Building on an existing workspace reuses stale state.** When a validated workspace
  exists, `make disk` and `make quick` only re-apply the overlay. They do not run
  `os/provision.d/` again (`saibuild:128-147`; `builder/rootfs.sh:124` checks the stamp
  file). Any change under `os/provision.d/` therefore needs a full provision. Use
  `sudo ./saibuild clean`, then `make iso` (which re-provisions), then `make disk`.
- **Installed machines run a newer Cinnamon.** They run `apt full-upgrade` daily, and the
  LMDE repo carries Cinnamon 6.6.9. Check this in the rootfs:
  `apt-cache policy cinnamon`.
- **Shellcheck.** `make test`'s shellcheck glob hides failures. CI uses an explicit file
  list (`.github/workflows/build.yml`), so run that list.

## Files to Create / Modify

- **Create:**
  - `plans/261218-0737-liquid-glass-ui/reports/parity/`, holding the captures and the
    side-by-side sheets.
  - `plans/261218-0737-liquid-glass-ui/reports/parity-report.md`.
- **Modify:**
  - `docs/REBRAND.md`:
    - the theme section covers the `Sai-Liquid-Glass-Light/-Dark` themes in the repo;
    - the wallpaper section covers `apply.py --glass-only`, `greeter.png` and `sai.xml`;
    - the installer section covers `sai-install-done` and the progress bridge;
    - the overlay section covers the root ownership.
  - `CREDITS.md`:
    - Lucide icons (ISC);
    - BlurCinnamon (pinned commit, licence);
    - the origin of the wallpaper.
  - `README.md` and `README.vi.md`: the lines about theme and look.
  - `.github/workflows/build.yml`: add the new shell scripts to the explicit shellcheck
    list. `tests/test_scripts.py` gets shell scripts only; the Python tools are covered
    by `py_compile` in `test_liquid_glass.py`.

## Tasks & Steps

1. Run `ak host gate -- make test`, then shellcheck with CI's file list.
2. **Run a clean build.** Do these in order, one at a time:
   - `sudo ./saibuild clean`
   - `ak host gate -- make iso`
   - `ak host gate -- make disk`

   Check that `etc/sai-release-stamp` is newer than every file in `os/provision.d/`.
   Check `stat` on `/etc/dconf` and `/usr/bin/sai-hello` in the rootfs: both must be
   `root:root`.
3. **Capture the desktop surfaces.** Boot the qcow2 at 1920×1080 in QEMU/KVM and capture:
   - the desktop with Cinnamenu open and a notification showing (render 1);
   - Nemo, Terminal and the calendar popup (render 2);
   - the login screen, including the contrast measurements from phase 4 (render 3);
   - the Welcome page (render 4);
   - the first-login greeting at about 2.3 s and at about 4.5 s (render 7);
   - Settings → Backgrounds (the Sai collection) and Language (Vietnamese available);
   - the `Sai-Liquid-Glass-Dark` theme applied to Nemo and the panel.
4. **Capture the installer surfaces.** Boot the ISO and run two installs into a scratch
   disk, one in English and one in Vietnamese. Capture:
   - the slideshow during the copy stage (render 5), noting that the ring never jumps;
   - the completion window (render 6), in both languages.

   Check that "Restart now" reboots and that "Later" leaves the live session running.
5. **Re-check after an upgrade.** On the installed VM, run `sudo sai-update`, which moves
   it to Cinnamon 6.6.9. Capture the existing user (taskbar window counts must stay off),
   then create a new user and capture renders 1–3 again.
6. **Run the migration test** from phase 7, step 3, with the deb built
   (`make deb-desktop`) from the freshly provisioned rootfs right after `make iso`.
7. **Write the parity report.** Build the side-by-side sheets and record one verdict per
   surface in `parity-report.md`:
   - **Match**: the layout, palette, type and glass treatment are the same.
   - **Close**: differences come only from named GTK, St or greeter limits.
   - **Gap**: must be fixed.
8. **Fix every Gap** in the files of the phase that owns it. If the fix touches
   `os/provision.d/`, repeat step 2 from `clean`. Capture again.
9. **Update the docs and credits**, then run `make test` again.
10. **Stop every QEMU process** this phase started.

## Verification

- `parity-report.md` lists every surface from steps 3–6 with a screenshot, and none is
  marked Gap. This holds on both 6.4 and 6.6.9.
- `make test` passes, and the CI shellcheck list is clean.
- `grep -rln "Cinnamon-Delight" os/ docs/REBRAND.md README*.md CREDITS.md` lists only
  the code that moves installed machines off the old theme (`usr/lib/sai/sai-look-system`,
  `usr/lib/sai/sai-look-migrate-user`, `usr/share/sai/migrations/20-liquid-glass-look.sh`)
  and nothing else.

## Risk Assessment

- **Software rendering in QEMU hides blur.** BlurCinnamon is off by default; enable it
  only on real hardware, check it there, and record the result in the report.
- **Long builds.** Always run them through `ak host gate`, and never run two at once.
- **6.6.9 breaks a theme selector.** Fix it in phase 2's CSS so that the same file works
  on both versions. Record which version needed the change.

## Implementation notes

Deviations from the text above, recorded during implementation:

- The results, with one verdict per surface, are in `reports/parity-report.md`. No surface is a Gap on 6.4.13 or 6.6.9.
- Five gaps were fixed in their owning files, and each was recaptured:
  - the Flameshot tray icon (phase 3);
  - the Flameshot login balloon (phase 3);
  - the chips behind user names outside the login card (phase 4);
  - the slideshow breakpoint (phase 5);
  - the admin password prompt at every login, from `usr/local/bin/sai-input-setup`, which now passes `--no-ask-password`. The desktop package now also ships this script. It belongs to no phase of this plan, but the prompt covered render 7.
- Step 5 ran on the cloud image (`make disk`), not on an ISO install. On an ISO install, `sai-update` outgrew the session's scratch quota twice.
- Step 6 re-ran on a simulated pre-change machine, because the original pre-change image had to be deleted for the same reason.
- Open for the project owner: the 3.83:1 and 2.49:1 contrast of the second and third users listed outside the login card. slick-greeter fades them when it draws them, so CSS cannot change it.
