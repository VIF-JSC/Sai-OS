# Brand map and rename guide

This document lists **every place the brand appears** in the repository. To rename the OS
(for example `Sai` → another name), follow the checklist at the end; this file contains all
the information needed to do it completely.

The brand has **two layers** that change independently:

| Layer | Current value | Appears in |
|---|---|---|
| **Display name** | `Sai` | Boot menu, os-release, welcome page, installer completion window (`SaiOS`) |
| **Technical slug** | `sai` | File names, hostname, binaries (`sai-update`), the `/usr/share/sai` path |

Also: the ISO file `Sai-<version>-amd64.iso` and the volume label `SAI` (A-Z0-9_ only).

---

## 1. Display-name touchpoints

| File | Contents |
|---|---|
| `builder/env.sh` | `SAI_NAME="Sai"` (primary source of truth), `OUT_ISO`, `ISO_LABEL` |
| `builder/iso.sh` | Boot menu title (uses `$SAI_NAME`), the `Install Sai (Install to disk)` entry, the `grep "Install Sai"` guard, `set default="Start ..."` |
| `os/provision.d/10-identity.sh` | `PRETTY="Sai ${V}"`, `NAME="Sai"`, `DISTRIB_ID`, `/etc/issue`, GRUB_DISTRIBUTOR |
| `os/provision.d/80-debrand-deep.sh` | Replaces the visible "Linux Mint" in mint* apps + live-installer with `$SAI_NAME` |
| `os/provision.d/85-installer-brand.sh` | live-installer: blank logo.svg/welcome.svg, slideshow, `style.css` colors; replaces the stock reboot dialog with the glass completion window `usr/bin/sai-install-done`, passing it the title `${SAI_NAME}OS` (the only brand display) and the chosen language, with the stock dialog as fallback; bridges install progress into the slideshow; patches the language preselect to **en_US** (stops geoip from picking Vietnamese). Every patch needs its exact anchor in the shipped `main.py` and fails the build if one is missing |
| `os/rootfs/usr/share/sai/welcome/index.html` | Title, footer (no logo) |
| `os/rootfs/usr/share/sai/slideshow/index.html` | Installer slideshow (four slides, progress ring; no name or mark) |
| `os/rootfs/etc/apt/sources.list.d/sai.sources` | Comment |
| `README.md`, `LICENSE-BRAND.md`, `CREDITS.md` | Name in the documentation |
| `.github/workflows/build.yml` | Workflow name, `Sai-*.iso` glob |
| `.gitignore` | `Sai-*.iso` glob |

## 2. Slug touchpoints (file names and paths — renaming means renaming files)

| Group | Paths |
|---|---|
| Build CLI | `saibuild` (the file plus every reference in the Makefile, workflow, README) |
| Binaries in the OS | `os/rootfs/usr/bin/sai-update`, `sai-theme-apply`, `sai-first-run`, `sai-hello`, `sai-install-done`, `sai-install-launcher`, `usr/local/bin/sai-input-setup`; helpers in `usr/lib/sai/` (`sai_glass.py`, `sai-look-system`, `sai-look-migrate-user`, `fastfetch-wrapper`) |
| Welcome page | `os/rootfs/usr/share/sai/welcome/index.html` (opened in Firefox), menu entry `usr/share/applications/sai-welcome.desktop` |
| systemd | `os/rootfs/usr/lib/systemd/system/sai-update.{service,timer}` + the symlink under `etc/systemd/system/timers.target.wants/` |
| Autostart | `os/rootfs/etc/xdg/autostart/sai-{first-run,install-mode,theme,input-setup,look-migrate-user}.desktop`, `sai-fcitx5.sh` (profile.d); `etc/skel/Desktop/sai-welcome.desktop` (Desktop icon) |
| OS data | `os/rootfs/usr/share/sai/` (welcome, slideshow, migrations, icon-overrides, greeter CSS, `fastfetch-pqc.jsonc`), `usr/share/backgrounds/sai/`, `usr/share/cinnamon-background-properties/sai.xml`, `etc/sai/update.conf` |
| Icons | `os/rootfs/usr/share/pixmaps/sai-*.png`, `usr/share/icons/**/sai-logo*` (a neutral grid glyph despite the name), references in dconf and the Cinnamenu patch (`30-desktop.sh`) |
| Configuration | `os/rootfs/etc/dconf/db/local.d/00-sai-desktop`, `usr/share/glib-2.0/schemas/99_sai.gschema.override`, `etc/lightdm/slick-greeter.conf`, `etc/apt/sources.list.d/sai.sources`, `etc/xdg/flameshot/flameshot.ini` (no startup balloon) |
| Themes | `os/rootfs/usr/share/themes/Sai-Liquid-Glass-{Light,Dark}` (generated, see §3), the theme names in dconf, the gschema override, `slick-greeter.conf`, `sai-theme-apply` and `sai-look-system` |
| Plymouth | Theme directory and name in `os/provision.d/90-boot-splash.sh` (`/usr/share/plymouth/themes/sai/sai.plymouth`), **`/etc/plymouth/plymouthd.conf` with `Theme=sai`** (on LMDE this file overrides the symlink), initrd self-check via `lsinitramfs`; validation in `builder/rootfs.sh` |
| Live hostname/user | `hostname=sai username=sai` in `builder/iso.sh`; `echo sai > /etc/hostname` in `10-identity.sh` |
| Install mode | The `sai.install=1` token in `builder/iso.sh` + `os/rootfs/usr/bin/sai-install-launcher` |
| Brand assets | `brand/Sai_logo*`, `brand/Wallpaper 4K/sai_*.png` |
| Environment variables | The `SAI_` prefix (`SAI_NAME`, `SAI_VERSION`, `SAI_WPS`) in the builder, passed into provisioning by rootfs.sh |

## 3. Artwork and colors — no logo in the OS

**Sai ships no logo.** The S-and-star mark is kept only as design source in `brand/Logo/`
and `brand/Logo + Name/`; nothing in the ISO uses it. The only place the OS shows its name as a brand
is the plain text `SaiOS` as the title of the installer's completion window
(`sai-install-done`, started by the `85-installer-brand.sh` patch). The first-login greeting `os/rootfs/usr/bin/sai-hello`, run by
`sai-first-run` on an installed system only, shows just the word "Hello" in liquid glass. Ordinary text such as os-release, boot-menu entries and the
welcome page title still says `Sai`.

- `brand/neutral.py` (Pillow) generates the icons — a 2×2 app-grid glyph in every slot that
  used to hold the mark, including the Mint icon names we override (`start-here`,
  `linuxmint-logo-ring-symbolic`, `mintubiquity`) so the Mint logo never shows — and the plain
  navy GRUB/isolinux backgrounds.
- `brand/apply.py` takes the designer's wallpapers from `brand/tmp/` (not committed), crops
  out the logo baked into their bottom-right corner (keeps the left 78%), and renders the
  Plymouth spinner frames.
- Plymouth shows the spinner only (no `watermark.png`); fastfetch/neofetch run with no logo.
- `brand/apply.py --glass-only` rebuilds only the liquid-glass set from the committed
  source in `brand/source/` (see its `SOURCES.md`): `default.png` (3840×2160), its JPEG
  copies, and `greeter.png`, the same art darkened behind the login card and along the
  top bar. `usr/share/cinnamon-background-properties/sai.xml` lists the Sai wallpapers in
  Settings → Backgrounds.
- **Themes.** `brand/theme.py` writes `os/rootfs/usr/share/themes/Sai-Liquid-Glass-Light`
  and `-Dark` from the token templates in `brand/theme/*.css.in`. Each theme imports
  Mint-Y-Blue (or Mint-Y-Dark-Blue) from the `mint-themes` package and overrides only the
  glass surfaces, so edit the tokens or templates and rerun the script rather than editing
  the generated CSS. The login screen uses the Dark variant plus
  `usr/share/sai/greeter/gtk.css`, which `sai-look-system` installs into lightdm's home.
- **Overlay ownership.** `builder/rootfs.sh` copies `os/rootfs/` into the image as
  `root:root` with no group or other write bits, whoever owns the checkout, and the build
  validation fails if a system path is not root-owned.

Colors used outside `apply.py` (change by hand):
- `os/rootfs/usr/share/glib-2.0/schemas/99_sai.gschema.override` — `primary-color`/`secondary-color` (desktop fallback color)
- `os/rootfs/usr/share/sai/slideshow/index.html` — CSS `--sai-primary`, `--sai-ink`, `--sai-focus` and the glass tokens
- `os/rootfs/usr/share/sai/welcome/index.html` — the same `--sai-*` tokens
- `brand/theme.py` — the theme tokens (then rerun it)
- `os/rootfs/usr/lib/sai/sai_glass.py`, `usr/bin/sai-install-done` — glass tints of the first-login greeting and the completion window
- `os/provision.d/90-boot-splash.sh` — Plymouth background and progress-bar colors (`0x...` hex)
- `builder/iso.sh` — `color_highlight=cyan/black` (GRUB menu highlight)
- `os/provision.d/85-installer-brand.sh` — the live-installer `style.css` heredoc

**File → usage table** (replacing a file with the same name and size requires no code change):

| File | Size | Used in |
|---|---|---|
| `brand/Logo/*`, `brand/Logo + Name/*`, `brand/Sai_logo*.png` | 512×512 | Design source only — not shipped |
| `os/rootfs/usr/share/icons/hicolor/*/apps,places/sai-logo*.png` | 16→512 | Grid glyph: start menu, system icons |
| `os/rootfs/usr/share/sai/icon-overrides/**/sai-logo-symbolic.svg` | vector | Monochrome grid glyph (menu, panel) |
| `os/rootfs/usr/share/pixmaps/sai-*.png` | 512×512 | Grid glyph: start menu button (Cinnamenu) |
| `os/rootfs/usr/share/backgrounds/sai/sai-dark.png`, `sai-light.png` | 3840×2160 | Wallpapers |
| `os/rootfs/usr/share/backgrounds/sai/default.png` | 3840×2160 | Default desktop, lock screen, `sai-hello` (liquid glass, from `brand/source/`) |
| `os/rootfs/usr/share/backgrounds/sai/greeter.png` | 3840×2160 | Login screen: the same art, darker behind the centred card |
| `brand/Wallpaper 4K/sai_*.png` (4 variants) | 3840×2160 | Extra wallpapers |
| `brand/boot-splash.png` | 640×640 | GRUB + isolinux background (plain gradient) |
| `brand/splash.png`, `backgrounds/sai/splash.png` | 640×480 | Plain gradient (spare) |
| `backgrounds/sai/animation-00*.png` (36), `throbber-00*.png` (30) | 240×240 | Boot animation |

Official colors: primary `#2D8CFF` · dark `#0F4FD6` · navy `#0A1226` · accent `#00D4FF` ·
light background `#F6F8FC` · text `#1E293B` · symbolic `#bebebe` · GRUB `white/black`, highlight `cyan/black`.

## 4. Do NOT change (technical and legal identifiers)

| Item | Reason |
|---|---|
| `ID_LIKE="debian linuxmint"`, `VERSION_CODENAME=gigi`, `DEBIAN_CODENAME=trixie` (in `10-identity.sh`) | System tools look these up; changing them breaks apt and drivers |
| The `/etc/linuxmint/info` path | mintinstall/mintupdate read this path; its contents already carry the Sai brand |
| Package names `mintinstall`, `mint-artwork`, ... and Mint `.desktop` IDs (e.g. `mintinstall.desktop` in the old pin list of `sai-look-migrate-user`) | Real Mint application IDs |
| `/usr/share/doc/*/copyright` in the ISO | Must be preserved under the GPL — **never sed these** |
| Plain `linuxmint` strings in code (paths, imports, URLs) | Technical, not displayed |

Visible debranding of the mint* apps is done at build time by `80-debrand-deep.sh`, which
replaces only the exact phrase `"Linux Mint"` in UI text files, following `$SAI_NAME`.

## 5. Rename checklist (in order)

Assuming `Sai`/`sai` → `NewName`/`newname`:

1. **File contents** — replace in this order (specific first, generic last):
   - Slug compounds: `saibuild`→`newnamebuild`, `sai-update`→`newname-update`, `sai-logo`, `sai-theme-apply`, `sai-first-run`, `sai-welcome` (+ the `.config/sai-welcome-seen` stamp), `sai-input-setup`, `sai-fcitx5`, `sai-lockup`, `sai-release-stamp`, `sai-dark/light/wallpaper`, `00-sai-desktop`, `99_sai.gschema`, `sai.plymouth`, `sai.sources`, `sai.internal`
   - Paths: `backgrounds/sai`, `share/sai`, `etc/sai`, `themes/sai`, `lib/sai`
   - Boot parameters: `username=sai`, `hostname=sai`
   - Variables: `SAI_` → `NEWNAME_` (env.sh, iso.sh, rootfs.sh, workflow, provisioning)
   - Display: `Sai` → `NewName` (including "Install Sai" and "Start Sai")
   - Remaining standalone words: `\bsai\b` → `newname`
2. **Rename files and directories** containing `sai`/`Sai` (recursive, depth-first). With a
   Python `os.walk`, prune with `dirs[:] = [d for d in dirs if d != ".git"]`; filtering with
   `".git" in path` would skip `.github/`.
3. **Artwork**: place the new wallpapers in `brand/tmp/` and run `brand/apply.py` (adjust the
   crop if their logo sits elsewhere), then `brand/neutral.py`. The completion-window title follows
   `SAI_NAME` automatically.
4. **Verify**: `make test` plus a repo-wide grep for the old brand (excluding `.git`).
5. **ISO volume label** (`ISO_LABEL`): `A-Z 0-9 _` only, no hyphens or spaces.
6. Update this file for the new brand.

## 6. Known remaining Mint traces (accepted or to be handled later)

| Trace | Visibility | Note |
|---|---|---|
| `.mo` translations of mint* apps (with the UI in Vietnamese a few strings still say "Linux Mint") | Low | `.mo` files are binary; fixing them means editing the `.po` sources and recompiling |
| F1 help text in the BIOS boot menu (gfxboot) | Very low | Inside the `isolinux/bootlogo` cpio archive; requires unpacking and repacking |
| Help links in mint* apps pointing to linuxmint.com | Low | Can be sed-replaced with your support page once you have one |
| Icons of `mintinstall`/`mintupdate` | Very low | Generic bag/shield icons, no Mint text |
| Comment in `/etc/apt/sources.list.d/official-package-repositories.list` | Not displayed | Technical, kept |

## 7. Placeholder values to replace for a real deployment

The repository ships **placeholder** values so anyone can build. For your own deployment, replace:

| Placeholder | Where | Replace with |
|---|---|---|
| `https://sai.internal/` | `os/provision.d/10-identity.sh` (HOME_URL, SUPPORT_URL, BUG_REPORT_URL, the `*_URL` keys in `/etc/linuxmint/info`), `os/rootfs/etc/firefox/policies/policies.json` (Homepage, ManagedBookmarks) | Your home page, intranet or project site |
| `https://ota.sai.internal/apt`, `Enabled: no` | `os/rootfs/etc/apt/sources.list.d/sai.sources` | Your APT repository (aptly/reprepro); put the public key at `usr/share/keyrings/sai-archive-keyring.gpg` (the `Signed-By` target, not present yet) and set `Enabled: yes`. Migration workflow: `os/rootfs/usr/share/sai/migrations/README.md` |
| "Contact the IT team" | `os/rootfs/usr/share/sai/welcome/index.html` (footer), `slideshow/index.html` (Maintenance slide) | Support email, extension, ticket link or GitHub Issues |
| Firefox bookmark folder and title in `policies.json` | `os/rootfs/etc/firefox/policies/policies.json` | Your bookmark names |
| Empty templates | `os/rootfs/etc/skel/Templates/` | Your document templates (.docx/.xlsx) |

Quick search: `grep -rn 'sai.internal' . --exclude-dir=.git`.

### Moving installed machines to a new look

Machines installed from an older ISO get a new look through a package, not a reinstall.
`make deb-desktop` (which runs [`builder/pkg-desktop.sh`](../builder/pkg-desktop.sh)) builds
`dist/sai-desktop-look_<SAI_VERSION>_all.deb` from the overlay, plus the two downloaded
spices from a provisioned rootfs, so run `sudo ./saibuild provision` (or a full build) first.
The script's file lists say exactly what ships.

1. Install the package once on each machine. `sai-update` only upgrades packages that
   are already installed, so publishing it is not enough. With your APT repository set
   up (see the `sai.sources` row above): `sudo apt install sai-desktop-look`. Without it:
   `sudo apt install ./sai-desktop-look_<version>_all.deb`. Later versions then arrive
   with the daily update. Do not remove the package afterwards: removing it deletes the
   themes and wallpapers it installed.
2. The next `sai-update` run (daily timer, or `sudo sai-update` now) runs the package's
   migration, `20-liquid-glass-look.sh`, once. It replaces the dconf defaults, login-screen
   config and schema override, keeping the replaced files under
   `/var/lib/sai/backups/liquid-glass-look/`, and logs a `WARNING` to
   `/var/log/sai-update.log` when a replaced file had been edited on that machine. Keep
   site settings in a file of their own (for dconf, a second file in
   `/etc/dconf/db/local.d/`) so a look update never replaces them.
3. Each user's own settings move at their next login
   ([`sai-look-migrate-user`](../os/rootfs/usr/lib/sai/sai-look-migrate-user)). Only values
   still at an old Sai or stock default change: the theme, taskbar pins and clock format.
   A theme or pin set a user chose stays.

Check a machine with `sudo sai-update list` (`[done] 20-liquid-glass-look.sh`) and
`cat /var/log/sai-update.log`. On machines installed from an ISO that already has the
look, the migration finds nothing to place and only records itself as done.

Unattended installation is not supported: LMDE's live-installer has no ubiquity-style preseed.
The boot menu only offers a direct path into the interactive installer; large-scale deployment
would require `live-installer-expert-mode` or scripting its answer file.
