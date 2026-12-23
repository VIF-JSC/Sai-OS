---
phase: 3
title: "Panel, menu, calendar, blur, terminal, Home folder and vi_VN locale"
status: completed
priority: P2
effort: "1.5d"
dependencies: [2]
---

# Phase 3: Panel, menu, calendar, blur, terminal, Home folder and vi_VN locale

## Goal

Make the shell and the bundled apps behave like renders 1–2:

- Cinnamenu layout;
- taskbar pins;
- clock format;
- pinned BlurCinnamon, installed but off by default;
- a navy terminal;
- a `fastfetch --pqc` line that tells the truth;
- no stray `模板` folder in Home;
- a working `vi_VN` locale.

<!-- Red team: findings 7, 8, 14, 15 applied. Validation: blur = install, off by default; PQC copy = accurate wording; extras "vi_VN locale" added. -->

## Context

- **Research.** Report `plans/reports/261218-1634-researcher-cinnamon-glass-theming.md` §3–5 has the Cinnamenu keys, the BlurCinnamon keys and the gnome-terminal profile path.
- **Taskbar pins.** grouped-window-list reads `pinned-apps` from its spice JSON, not from GSettings. The `[org/cinnamon/applets/grouped-window-list]` section in `00-sai-desktop:43-47` is dead state.
- **Calendar.** `calendar@cinnamon.org` belongs to the `cinnamon` package. Its `settings-schema.json` is replaced on every upgrade, and `sai-update` runs `full-upgrade` daily. Seed per-user state through `/etc/skel/.config/cinnamon/spices/<uuid>/<instance>.json`. The precedent is `etc/skel/.config/cinnamon/spices/sound@cinnamon.org/`. Instance ids come from `enabled-applets` in `00-sai-desktop:14`: grouped-window-list is 1, calendar is 7.
- **Cinnamenu.** It is a spice and no package owns it, so patching its schema in `30-desktop.sh` is safe and is already the pattern.
- **Spice downloads.** `add_spice` downloads the unpinned `master.zip` (`30-desktop.sh:131-136`). BlurCinnamon runs inside the shell, so it must be pinned to a commit and its sha256 checked.
- **PQC wiring.** The repo checks PQC with `openssl list -tls-groups` (`75-pqc.sh:38`). The effective `Groups` value lives in `/etc/ssl/openssl.conf.d/90-sai-pqc.conf:10`, which sai-pqcd may rewrite.
- **Locale.** `10-identity.sh:15-16` already generates `vi_VN.UTF-8` in the live rootfs, yet the UI audit found only en_US on the cloud image and on installed systems. The root cause is not known yet.
- **fastfetch.** The wrapper is at `10-identity.sh:322-326`: `exec /usr/bin/fastfetch --logo none "$@"`.

## Files to Create / Modify

- **Modify `os/provision.d/30-desktop.sh`.**
  - Extend the Cinnamenu patcher. Set each key only if it exists in the schema, and print a WARNING when one is missing:

    | Key | Value |
    |---|---|
    | `applications-view-mode` | 1 |
    | `show-sidebar` | true |
    | `sidebar-placement` | 2 |
    | `show-categories` | true |
    | `enable-emoji-search` | false |
    | `show-emoji-category` | false |
    | `web-search-option` | 0 |
    | `web-suggestions` | false |
    | `custom-menu-width` / `-height` | measured from render 1 |
    | `apps-grid-icon-size` | 48 |
    | `use-tile-style` | true |
    | `description-placement` | 2 |

  - Remove `blur-overview@nailfarmer`.
  - Add `add_spice_pinned <repo> <uuid> <dest> <commit> <sha256>`. It downloads `archive/<commit>.zip`, verifies the sha256, and fails the build on a mismatch.
  - Use it for BlurCinnamon with patched defaults:
    - `enable-panels-effects`, `enable-popup-effects` and `enable-notification-effects` set to true;
    - `blurType` set to 7;
    - `blendColor` set to `rgb(255,255,255)`;
    - `allow-transparent-color-*` set to false.
  - Do not add BlurCinnamon to `enabled-extensions`. It stays off by default, as decided in validation.
- **Create the skel spice files.**
  - `os/rootfs/etc/skel/.config/cinnamon/spices/grouped-window-list@cinnamon.org/1.json`: `pinned-apps` = firefox, wps-office-prometheus, nemo, cinnamon-settings, org.gnome.Terminal.
  - `os/rootfs/etc/skel/.config/cinnamon/spices/calendar@cinnamon.org/7.json`: `use-custom-format` = true, `custom-format` = `%a %b %e, %H:%M`.
  - Copy the full key/value structure of each applet's schema, as the sound precedent does.
- **Modify `os/rootfs/etc/dconf/db/local.d/00-sai-desktop`.**
  - Delete the dead `grouped-window-list` section.
  - Add a gnome-terminal profile at `[org/gnome/terminal/legacy/profiles:/:b1dcc9dd-5262-4d8d-a863-c897e6d979b9]` with `use-theme-colors=false`. Take the navy background, foreground and the 16-colour palette from render 2, and set `visible-name='Sai'`.
- **Create `os/rootfs/usr/share/sai/fastfetch-pqc.jsonc`.** It shows OS, DE, Theme, Font, Locale and a `command` module titled "PQC key exchange". The command prints `X25519MLKEM768 (Configured)` only when both of these hold:
  - the effective `Groups` line lists it first;
  - `openssl list -tls-groups` contains it.

  Otherwise it prints "Not configured". Do not add a system-wide `/etc/xdg/fastfetch` config, because plain `fastfetch` must stay unchanged.
- **Modify `os/provision.d/10-identity.sh`.** In the fastfetch wrapper, `--pqc` maps to `-c /usr/share/sai/fastfetch-pqc.jsonc`. Every other argument passes through unchanged.
- **Fix the `模板` folder.** Modify whichever file owns its root cause (found in step 1).
- **Fix the `vi_VN` locale.** Modify whichever file owns its root cause (found in step 2).
- **Modify `tests/test_liquid_glass.py`.** Add `ShellDefaultsTests`, which checks that:
  - `30-desktop.sh` has every Cinnamenu key;
  - `blur-overview` is gone;
  - BlurCinnamon is pinned with a sha256 and is not listed in `enabled-extensions`;
  - the skel JSON files parse and hold the expected values;
  - the dconf file parses and the palette has 16 entries;
  - the fastfetch JSONC parses once comments are stripped;
  - the wrapper handles `--pqc`;
  - no `(Active)` string remains.

## Tasks & Steps

1. **Find the root cause of `模板` before fixing it.**
   - On the phase 8 VM, run WPS once as a new user.
   - Find what creates `~/模板`: WPS's template path, or `xdg-user-dirs`.
   - Fix it at the source with a WPS config default in `/etc/skel` or a user-dirs setting.
   - Remove the folder after the fact only as a last resort, and only when it is empty.
2. **Find the root cause of the missing `vi_VN` before fixing it.**
   - Compare `/etc/locale.gen` in the live rootfs, the installed target and the qcow2 image.
   - Find which step drops `vi_VN`: live-installer writing the target's `locale.gen`, or `builder/disk.sh` taking a different path.
   - Fix it there, for example with a target `locale.gen` patch in `85-installer-brand.sh` or a step in disk.sh.
   - Confirm that Language Settings lists Vietnamese.
3. **Pick the BlurCinnamon commit.** Use the newest commit that lists 6.0+, record its SHA-256, and wire `add_spice_pinned`.
4. **Write the skel JSON, dconf, fastfetch config and wrapper changes.** Then write the tests and run `make test`.

## Verification

- `make test` passes.
- In the phase 8 VM, on both Cinnamon 6.4 and 6.6.9 (after `full-upgrade`):
  - the menu matches render 1: sidebar on the left, grid, search at the bottom, no emoji or web results;
  - the taskbar pins match render 1;
  - the clock reads `Fri Dec 18, 09:05`, including for a user created after the upgrade;
  - `fastfetch --pqc` prints `X25519MLKEM768 (Configured)`, and plain `fastfetch` is unchanged;
  - the terminal is navy;
  - Home has no `模板` after WPS's first run;
  - Vietnamese can be selected;
  - BlurCinnamon appears in Extensions and is off. When switched on, it causes no visible lag or memory growth over 10 minutes on hardware.

## Risk Assessment

- **Cinnamenu or applet keys are renamed upstream.** The patcher warns and the phase 8 capture shows the gap. Fix the key name; no replan is needed.
- **The skel JSON format differs between 6.4 and 6.6.** Signal: the defaults are ignored after the upgrade. Response: use a JSON that holds only the overridden keys plus `__md5__`, following whatever Cinnamon writes.
- **Unpinning Software Manager is a behaviour change.** It follows render 1, and the app is still in the menu.
- **Rollback.** Revert `30-desktop.sh`, the skel and dconf files, and the fastfetch files.

## Implementation notes

Deviations from the text above, recorded during implementation:

- Cinnamenu layout: `sidebar-placement` 1, `use-tile-style` false, menu 800 × 560, written into the applet's schema defaults.
- BlurCinnamon is verified by a SHA-256 over the sorted file tree of the extension at the pinned commit, not over GitHub's zip (the zip is not byte-stable).
- Taskbar pins and the clock format live in `/etc/skel/.config/cinnamon/spices/` JSON (with an empty `__md5__` so Cinnamon merges them), not in dconf: Cinnamon reads applet settings only from those files. The package-owned grouped-window-list schema is no longer overridden in the overlay.
- The skel window-list seed sets both `number-display` (Cinnamon 6.4) and `enable-window-count-badges` (6.6 renamed it); each version keeps the key its schema knows. A 6.4 user's choice is dropped when Cinnamon itself upgrades to 6.6 (no upstream migration), so badges come back for users created before that upgrade.
- Phase 7's per-user step now records the 6.4 `number-display` choice and writes it back as `enable-window-count-badges` after the upgrade, so the note above no longer applies; phase 8 verified it on Cinnamon 6.6.9.
- Added in phase 8: Win11 draws its tray icons white for dark panels, which made Flameshot's tray icon nearly invisible on the light panel. `usr/share/sai/icon-overrides/Win11/status/{16,22,24}/flameshot.svg` redraws it in the panel ink. `etc/xdg/flameshot/flameshot.ini` turns off Flameshot's stock yellow "Hello, I'm here!" balloon, which appeared at every login; as a system default it reaches every user, old and new.
