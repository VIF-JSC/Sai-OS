---
phase: 7
title: "Migrate already-installed machines to the Liquid Glass look"
status: completed
priority: P2
effort: "1d"
dependencies: [1, 2, 3, 4]
---

# Phase 7: Migrate already-installed machines to the Liquid Glass look

## Goal

Bring machines that are already installed onto the new look by the same delivery path
that `sai-update` already uses: a package from the Sai repo plus a run-once migration.
The migration must never override a choice the user made.

<!-- Validation: extras "Migrate installed PCs" added. -->

## Context

- **How `sai-update` works.** It runs `apt full-upgrade`, then each
  `/usr/share/sai/migrations/NN-name.sh` once, as root, in filename order. Completed runs
  are recorded in `/var/lib/sai/migrations.done` (`os/rootfs/usr/bin/sai-update:9-19`).
  The README says "New migrations are shipped as packages (deb) from the Sai repo". The
  only existing migration is `10-enable-pqc.sh`.
- **The Sai repo is a placeholder.** `etc/apt/sources.list.d/sai.sources` has
  `Enabled: no`, and REBRAND §7 explains this. Until an operator sets the repo up,
  installed machines can only get the package by hand, with `apt install ./…deb`.
- **What has to reach an installed machine.**
  - Theme folders.
  - Wallpapers, including `greeter.png`.
  - `sai.xml`.
  - The updated dconf defaults (`00-sai-desktop`).
  - Skel spice JSON (new users only).
  - Fastfetch config and wrapper.
  - Greeter conf and CSS.
  - The pinned BlurCinnamon spice.
  - Welcome HTML.
  - `sai_glass.py` (for `sai-hello`).
  - The installer pieces are **not** needed, because live-installer only runs on the ISO.
- **Users who already exist.**
  - The system dconf defaults only apply to keys a user never changed.
  - Users who logged in before have per-user spice JSON. That JSON keeps the old pins,
    the old clock and the old Cinnamenu layout.
  - Some of them may have picked a theme on purpose.
  - Rule: change a per-user value only when it still equals the old Sai default.

## Files to Create / Modify

- **Create `builder/pkg-desktop.sh`.** It builds `sai-desktop-look_<version>_all.deb`
  with `dpkg-deb --root-owner-group`. It copies a fixed list of overlay paths, the ones
  in Context above, and `Depends: mint-themes, slick-greeter`.
  - The dconf file and the greeter conf are not owned by any package on installed
    machines, so they are installed under `/usr/share/sai/desktop-look/` and placed by
    the migration.
  - This avoids dpkg conffile prompts during unattended `full-upgrade`.
- **Modify `Makefile`.** Add a `deb-desktop` target and add it to `.PHONY`.
- **Create `os/rootfs/usr/share/sai/migrations/20-liquid-glass-look.sh`** (root,
  idempotent, `set -e`). It:
  - copies the new `00-sai-desktop` and runs `dconf update`;
  - places the greeter conf (backing up the old one under `/var/lib/sai/backups/`);
  - runs the same `install -o lightdm` step for the greeter CSS as phase 4;
  - repoints the `mint-artwork` override in the same way as `20-appearance.sh`, then runs
    `glib-compile-schemas`;
  - enables the per-user step below.
- **Create `os/rootfs/usr/lib/sai/sai-look-migrate-user`** and
  `os/rootfs/etc/xdg/autostart/sai-look-migrate-user.desktop`. This runs once per user
  at login, and stamps `~/.config/sai/look-migrated`.
  - For each key in `org.cinnamon.desktop.interface gtk-theme`,
    `org.cinnamon.theme name`, `org.cinnamon.desktop.wm.preferences theme` and the
    background `picture-uri`: if `gsettings get` still returns the old Sai default
    (Cinnamon-Delight or the old `default.png` URI in its user-db form), reset it with
    `gsettings reset` so the new system default applies.
  - In the `grouped-window-list` and `calendar` JSON under
    `~/.config/cinnamon/spices/`, update the value only if it still equals the old stock
    value (old pins or old format).
  - The Cinnamenu layout keys are left alone for existing users, because their menu may
    be customised. The plan accepts this as Close.
- **Modify `tests/test_liquid_glass.py`.** Add `MigrationTests`:
  - the migration and user script pass `bash -n` and shellcheck;
  - the migration touches no file outside its allow-list;
  - the user script only changes a key whose current value is in the old-default list
    (checked by a fixture run against a temporary `XDG_CONFIG_HOME` with a fake
    `gsettings` on `PATH`);
  - the deb file list matches the Context list.
- **Modify `docs/REBRAND.md` §7.** Explain how to build the deb, publish it to the Sai
  repo or install it by hand, and how to check it with `sai-update list`.

## Tasks & Steps

1. Write `pkg-desktop.sh` and the Makefile target. Build the package through
   `ak host gate`, and inspect it with `dpkg-deb -c` (no `/var`, files `root:root`).
2. Write the migration and the user script, then their tests.
3. **Migration test (phase 8):**
   - Take a qcow2 built from the **pre-change** commit and create a user with one
     customised theme.
   - Install the deb and run `sai-update`.
   - Check that:
     - the default user now looks like render 1;
     - the customised key is unchanged;
     - a second `sai-update` run does nothing.

## Verification

- `make test` passes.
- The migration test in step 3 passes on a VM. Record the result in `parity-report.md`.

## Risk Assessment

- **The old-default list misses a form of the value**, for example a `file://` URI
  versus a plain path. A user then simply keeps the old look; no data is lost. Add the
  form and ship a later migration.
- **Unattended `full-upgrade` replaces the greeter conf while a user is logged in.** The
  greeter only reads it at the next login, so this is safe.
- **Rollback.** Install the old package version, then run `gsettings reset` again. The
  old greeter conf is restored from `/var/lib/sai/backups/`.

## Implementation notes

Deviations from the text above, recorded during implementation:

- Files no package owns on an installed machine (`00-sai-desktop`, `slick-greeter.conf`, `99_sai.gschema.override`) ship under `/usr/share/sai/desktop-look/` and the migration places them, so unattended upgrades never stop at a conffile prompt. On machines installed from the new ISO that directory does not exist and the migration only records itself as done.
- The system steps shared with the ISO build (Mint override seds, greeter CSS for lightdm, schema and dconf rebuild) moved into `usr/lib/sai/sai-look-system`, called by both `20-appearance.sh` and the migration; the fastfetch wrapper moved into `usr/lib/sai/fastfetch-wrapper` the same way.
- The migration touches the shipped wallpapers: Cinnamon reuses `~/.cache/wallpaper/` while the image is older than the cache, and dpkg installs the build-time mtime, so the old picture otherwise stays.
- The per-user step waits for Cinnamon's run state, then has Cinnamon reload what it changed (`ReloadXlet` for the window list, whose pins have no change callback; `updateSetting` for the clock), so the change shows in the running session. On a timeout it does not stamp and retries at the next login. It no longer resets the wallpaper key (same path, new image); the wallpaper is in the system dconf defaults instead.
- It also carries the window-count choice across Cinnamon 6.6's rename (`number-display` → `enable-window-count-badges`), recording the value on 6.4 and writing it back on the first 6.6 login.
- The package also ships the first-login greeting (`sai-first-run`, its autostart entry, `sai-hello`, the Pacifico font) and the welcome launchers, since machines installed from the old image have none of them.
- The migration warns (log only) when a replaced file differs from what earlier Sai builds shipped (sha256 of the v0.1 files, confirmed equal on a pre-change machine).
- The autostart entry has no `AutostartCondition`: cinnamon-session resolves that path against the config directory, so the stamp-based condition never matched; the script exits early on its own stamps.
