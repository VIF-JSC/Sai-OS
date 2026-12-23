# Sai OS — Comprehensive UI/UX Audit & Makeup Preparation Report

**Date:** 2026-12-18  
**Target Image:** `Sai-1.0.0-amd64-cloud.qcow2` (Debian 13 *Trixie* / LMDE 7 *Gigi*, Cinnamon 6.4.13, Muffin X11, 1920×1080)  
**Design Framework:** `ak-ui-ux-pro-max` (Priority 1–10 UX/UI Rules + Design System Intelligence)  
**Scope:** Non-destructive live QEMU/KVM inspection (34 captured 1920×1080 screenshots) + static inspection of `docs/demo/` ISO/installer captures and `os/rootfs/` UI sources.

---

## 1. Executive Summary

Sai OS already has a strong functional foundation—familiar Windows-like Cinnamon layout, `Be Vietnam Pro` typography, `Win11` icons, `Bibata-Modern-Classic` cursor, and custom `Welcome` / `Slideshow` HTML surfaces. However, visual inspection of the running OS reveals **high-impact visual friction** that prevents it from feeling like a cohesive, enterprise-grade flagship product:

1. **Theme & Contrast Mismatch (Critical):** `Cinnamon-Delight` renders a translucent light-grey frosted taskbar, start menu (`Cinnamenu`), and notification toasts over a deep navy/cyan wallpaper (`#0A1226` / `#0F4FD6`). Background text and wallpaper elements bleed through, hurting WCAG AA readability (especially in `Cinnamenu` and the bottom-right systray).
2. **Wallpaper Safe-Area Collisions (High):** On both the desktop (`default.png`) and the ISO GRUB splash (`splash.png`), the `SAI OS` wordmark sits in the bottom safe-zone and is sliced/obscured by the 48 px bottom panel and GRUB hint text.
3. **Upstream Mint & Generic Defaults Leak Through (High):** `System Settings → Backgrounds` still shows only the *Linux Mint* wallpaper collection (Sai's 4K wallpapers are not registered), `Font Selection` leaves `Ubuntu Regular` / `Sans Regular` on Desktop/Document roles, `Language Settings` lacks `vi_VN.utf8` in the cloud image, and `sai-pqc-gui` is absent when built without staged `.deb` artifacts.
4. **Onboarding HTML Polish Gaps (Medium):** `welcome/index.html` uses raw OS emojis (`🟦`, `📁`, `⌨️`, `📸`, `📊`, `🌐`) instead of crisp vector SVGs, and `slideshow/index.html` lacks illustrations, dark-mode parity, and clear navigation affordances.

---

## 2. Screenshot Catalog (34 Fresh Captures @ 1920×1080)

### 2.1 Boot & Authentication (`screenshots/01-boot-auth/`)
| File | Surface | Key Observation |
|---|---|---|
| [02-login-slick-greeter.png](screenshots/01-boot-auth/02-login-slick-greeter.png) | LightDM Slick Greeter | Login card pinned far-left (`sai-os` top-left); generic Cinnamon mountain badge; low-contrast `Password` input without focus ring or visibility toggle. |
| [03-lock-screen.png](screenshots/01-boot-auth/03-lock-screen.png) | Cinnamon Screensaver | Clean `08:56` / `Friday, December 18` typography; `SAI OS` wordmark sits cleanly in bottom-right when no panel is present. |

### 2.2 Desktop Shell & Panel (`screenshots/02-desktop-shell/`)
| File | Surface | Key Observation |
|---|---|---|
| [01-first-login-welcome.png](screenshots/02-desktop-shell/01-first-login-welcome.png) | First-login desktop | `Files` + `Welcome to Sai` desktop icons; frosted light-grey bottom panel slices the `SAI OS` wallpaper wordmark in half. |
| [02-desktop-clean-default.png](screenshots/02-desktop-shell/02-desktop-clean-default.png) | Desktop + open apps | Shows window chrome (`Cinnamon-Delight` light titlebars) and panel contrast against `default.png`. |
| [03-desktop-light-wallpaper.png](screenshots/02-desktop-shell/03-desktop-light-wallpaper.png) | Light wallpaper (`sai-light.png`) | Light panel harmonizes much better with `sai-light.png`, though `SAI OS` wordmark still touches the top edge of the panel. |
| [04-desktop-right-click-menu.png](screenshots/02-desktop-shell/04-desktop-right-click-menu.png) | Desktop context menu | Standard Cinnamon desktop menu; clean spacing. |
| [05-panel-clock-calendar-popup.png](screenshots/02-desktop-shell/05-panel-clock-calendar-popup.png) | Clock / Calendar popover | Translucent lavender-grey popover (`No Events`) lets `SAI OS` wallpaper text bleed behind `Date and Time Settings`. |
| [06-panel-notification-toast.png](screenshots/02-desktop-shell/06-panel-notification-toast.png) | Notification toast (`notify-send`) | Semi-transparent grey toast with dim symbolic icon and low contrast against dark wallpaper. |
| [07-panel-notifications-tray.png](screenshots/02-desktop-shell/07-panel-notifications-tray.png) | Notifications applet | Clicking tray area overlapped with calendar zone; systray icons (`16px`) are cramped over wallpaper text. |
| [08-desktop-multitasking-windows.png](screenshots/02-desktop-shell/08-desktop-multitasking-windows.png) | Multi-window multitasking | Grouped taskbar badges (`2` on Firefox), active state indicators, and `:minimize,maximize,close` window buttons. |

### 2.3 Start Menu / Cinnamenu (`screenshots/03-start-menu-cinnamenu/`)
| File | Surface | Key Observation |
|---|---|---|
| [01-cinnamenu-all-apps.png](screenshots/03-start-menu-cinnamenu/01-cinnamenu-all-apps.png) | All Applications | Translucent background causes underlying window text (`System Settings`, `Home`) to bleed directly through app labels. |
| [02-cinnamenu-search.png](screenshots/03-start-menu-cinnamenu/02-cinnamenu-search.png) | Search (`sai`) | Yellow tooltip (`#fef6b3`) clashes with cool blue/grey palette; `Emoji` country flags appear in app search results. |
| [03-cinnamenu-office.png](screenshots/03-start-menu-cinnamenu/03-cinnamenu-office.png) | Internet / Apps view | Clean `Win11` icons, but category sidebar contrast suffers over dark backgrounds. |
| [04-cinnamenu-administration.png](screenshots/03-start-menu-cinnamenu/04-cinnamenu-administration.png) | WPS Office category | Shows `WPS 2019`, `WPS PDF`, `WPS Presentation`, `WPS Spreadsheets`, `WPS Writer` grouped cleanly. |

### 2.4 Core Applications (`screenshots/04-core-apps/`)
| File | Surface | Key Observation |
|---|---|---|
| [01-nemo-home.png](screenshots/04-core-apps/01-nemo-home.png) | Nemo File Manager | Crisp `Win11` folder icons; stray `模板` Chinese folder (created by WPS/locale) appears next to `Templates`. |
| [02-nemo-templates-and-context.png](screenshots/04-core-apps/02-nemo-templates-and-context.png) | Nemo context menu | Clean `Create New Document` submenu + `Open in Terminal` / `Open as Root`. |
| [04-terminal-fastfetch.png](screenshots/04-core-apps/04-terminal-fastfetch.png) | GNOME Terminal + `fastfetch` | Custom `SAI OS` ASCII logo + star; OpenSSL `X25519MLKEM768` verified active; uses `DejaVu Sans Mono 10`. |
| [05-firefox-welcome-top.png](screenshots/04-core-apps/05-firefox-welcome-top.png) | Welcome to Sai (top) | Clean 2×3 card grid, but uses 6 raw emojis instead of SVG icons and has wide empty vertical space below. |
| [06-firefox-welcome-bottom.png](screenshots/04-core-apps/06-firefox-welcome-bottom.png) | Welcome to Sai (bottom) | Fits in 1080p viewport without scrolling; footer lacks IT/support or PQC status link. |
| [07-firefox-newtab.png](screenshots/04-core-apps/07-firefox-newtab.png) | Firefox New Tab | Standard Firefox New Tab with `Sai` bookmarks folder in toolbar. |
| [08-office-app.png](screenshots/04-core-apps/08-office-app.png) | WPS Office first-run | Kingsoft EULA modal appears on first launch with missing spaces (`License agreementandPrivacy Policy`). |
| [09-system-monitor-processes.png](screenshots/04-core-apps/09-system-monitor-processes.png) | System Monitor (Processes) | Clean tabular alignment; generic GTK light styling. |
| [10-system-monitor-resources.png](screenshots/04-core-apps/10-system-monitor-resources.png) | System Monitor (Resources) | CPU/Memory/Network/Disk charts legible; standard GNOME palette. |
| [11-software-manager.png](screenshots/04-core-apps/11-software-manager.png) | Software Manager (`mintinstall`) | Clean card grid (`Loading, please wait` during initial cache fetch). |

### 2.5 System Settings (`screenshots/05-system-settings/`)
| File | Surface | Key Observation |
|---|---|---|
| [01-settings-overview.png](screenshots/05-system-settings/01-settings-overview.png) | System Settings | Clean Win11 icon grid; `Be Vietnam Pro` renders crisply. |
| [02-settings-themes.png](screenshots/05-system-settings/02-settings-themes.png) | Themes | `Bibata-Modern-Classic` + `Cinnamon-Delight` + `Win11` + `Cinnamon-Delight`. |
| [03-settings-backgrounds.png](screenshots/05-system-settings/03-settings-backgrounds.png) | Backgrounds | **Only `Linux Mint` collection is listed**; Sai wallpapers (`sai-dark.png`, `sai-light.png`) are missing from the UI picker. |
| [04-settings-fonts.png](screenshots/05-system-settings/04-settings-fonts.png) | Font Selection | `Desktop font` = `Ubuntu Regular 10`, `Document font` = `Sans Regular 10` (inconsistent with `Be Vietnam Pro`). |
| [05-settings-languages.png](screenshots/05-system-settings/05-settings-languages.png) | Language Settings (`mintlocale`) | Shows only `English, United States` (`1 language installed`); `vi_VN.utf8` missing in cloud image. |
| [06-settings-panel.png](screenshots/05-system-settings/06-settings-panel.png) | Panel Settings | Confirms `Panel height: 48`, `Left Zone: 32px / 20px symbolic`. |

### 2.6 Installer & HTML Slideshow (`screenshots/06-installer-and-html/` + `docs/demo/`)
| File | Surface | Key Observation |
|---|---|---|
| [01-slideshow-slide1.png](screenshots/06-installer-and-html/01-slideshow-slide1.png) – [04-slideshow-slide4.png](screenshots/06-installer-and-html/04-slideshow-slide4.png) | Installer Slideshow HTML | Clean typography & pill badges, but left-locked (`max-width: 540px`), text-only (no visuals), and no Prev/Next controls. |
| [01-grub-iso.png](../demo/01-khoi-dong/01-grub-iso.png) | ISO GRUB Boot Menu | Bottom help text overlaps `SAI OS` wordmark on `splash.png`. |
| [01-installer-welcome.png](../demo/06-cau-hinh-ban-dau/01-installer-welcome.png) & [06-installer-disk.png](../demo/06-cau-hinh-ban-dau/06-installer-disk.png) | Live Installer | Strong Sai navy/blue header & stripes, but `Let's go!` button is stark white with flat contrast and `zram0` appeared in earlier tests. |

---

## 3. Evidence-Backed Audit Findings (by `ak-ui-ux-pro-max` Priority)

### P1 — Accessibility & Contrast (CRITICAL)
1. **Translucent Cinnamon Shell Surfaces Fail Contrast (`03-start-menu-cinnamenu/01..04`, `02-desktop-shell/05..06`)**
   - **Evidence:** `Cinnamon-Delight` uses low-opacity light surfaces (`~/.themes` / `/usr/share/themes/Cinnamon-Delight/cinnamon/cinnamon.css` installed by `os/provision.d/20-appearance.sh`). Over dark terminal/wallpaper, dark text dims; over white windows, background text bleeds through.
   - **Fix:** Patch or override `Cinnamon-Delight` (`cinnamon.css`)—or ship a `Sai-Dark` / `Sai-Light` Cinnamon theme overlay—with **high-opacity surfaces (`>= 0.90` alpha)**, crisp 1 px subtle borders (`rgba(255,255,255,0.10)` dark / `rgba(15,23,42,0.10)` light), and guaranteed **≥ 4.5:1** text contrast.
2. **Systray & Clock Readability Over Wallpaper (`02-desktop-shell/01`, `02`)**
   - **Evidence:** In `os/rootfs/etc/dconf/db/local.d/00-sai-desktop`, the 48 px bottom panel sits directly over the bright white `SAI OS` wordmark in `/usr/share/backgrounds/sai/default.png`.
   - **Fix:** Move/re-compose the wallpaper wordmark above the 48 px bottom safe-area (`y <= 1000` on 1080p) **and** make the bottom panel opaque/high-opacity dark navy (`#0A1226` @ 92%) for the dark default theme so white/cyan panel text & icons always achieve ≥ 7:1 contrast.
3. **Slick Greeter Login Card (`01-boot-auth/02-login-slick-greeter.png`, `os/rootfs/etc/lightdm/slick-greeter.conf`)**
   - **Evidence:** Left-aligned card, dim `Password` placeholder, no focus ring, generic Cinnamon emblem.
   - **Fix:** Configure `slick-greeter.conf` with a centered or clean balanced layout, Sai logo/avatar, and higher-contrast input border/focus highlight.

### P4 — Style Selection, Brand Consistency & Anti-Patterns (HIGH)
4. **Emoji Icons in `Welcome to Sai` (`04-core-apps/05-firefox-welcome-top.png`, `os/rootfs/usr/share/sai/welcome/index.html`)**
   - **Rule Violated:** `ak-ui-ux-pro-max` §4 `no-emoji-icons` ("Use SVG icons, not emojis").
   - **Fix:** Replace `🟦 📁 ⌨️ 📸 📊 🌐` with inline, uniform-stroke 20×20 Lucide/Heroicon SVGs tinted with Sai brand blue (`#0F4FD6` / `#2D8CFF`) inside soft tinted icon badges.
5. **Wallpaper Collection Missing from Settings (`05-system-settings/03-settings-backgrounds.png`)**
   - **Evidence:** `os/provision.d/20-appearance.sh` copies `sai-dark.png`, `sai-light.png`, `default.png`, `wallpaper2.png` to `/usr/share/backgrounds/sai/`, but never writes `/usr/share/cinnamon-background-properties/sai.xml` (nor hides/deprioritizes `linuxmint.xml`).
   - **Fix:** Add `/usr/share/cinnamon-background-properties/sai.xml` registering all Sai 4K dark & light wallpapers so users can switch between Dark and Light Sai themes cleanly.
6. **Cinnamenu Search Clutter & Yellow Tooltip (`03-start-menu-cinnamenu/02-cinnamenu-search.png`)**
   - **Evidence:** Searching `sai` displays `Emoji` country flags and `Google` web search fallback alongside `Welcome to Sai`, plus a dated pale-yellow GTK tooltip.
   - **Fix:** Disable emoji/web search providers in `Cinnamenu@json` defaults (`os/provision.d/30-desktop.sh`) and style tooltips in `Cinnamon-Delight` to match the Sai dark/light surface tokens.

### P5 — Layout, Framing & Safe-Area Collisions (HIGH)
7. **Wallpaper & GRUB Wordmark Safe-Area (`brand/apply.py`, `02-desktop-shell/01`, `docs/demo/01-khoi-dong/01-grub-iso.png`)**
   - **Evidence:** `default.png` places `SAI OS` at the very bottom-right edge, colliding with the 48 px panel; `splash.png` places `SAI OS` under GRUB's bottom key-hint lines.
   - **Fix:** In `brand/apply.py`, add bottom safe-area padding (`+80px` on desktop wallpapers, `+70px` on 640×480 GRUB splash) or move the lockup to the upper-right/center-safe zone.
8. **Panel Icon Scale Balance (`os/rootfs/etc/dconf/db/local.d/00-sai-desktop`, `05-system-settings/06-settings-panel.png`)**
   - **Evidence:** Start button (`sai-logo.png`) renders small (`20px` symbolic / `32px` colored) inside the 48 px panel, while center taskbar icons look much larger.
   - **Fix:** Set `left` zone icon size to `32px`–`36px` consistently and use a crisp padding-balanced `sai-logo` SVG/PNG.

### P6 — Typography & Color System (MEDIUM)
9. **Mixed System Fonts (`05-system-settings/04-settings-fonts.png`)**
   - **Evidence:** `Desktop font` = `Ubuntu Regular 10`, `Document font` = `Sans Regular 10`, `Monospace` = `DejaVu Sans Mono 10`, while UI/Titlebar use `Be Vietnam Pro`.
   - **Fix:** Pin `org.cinnamon.desktop.interface document-font-name` and `org.nemo.desktop font` to `Be Vietnam Pro 10` in `00-sai-desktop` and `sai-theme-apply`, and consider `JetBrains Mono` or `Noto Sans Mono` for terminal clarity.
10. **Vietnamese Locale & WPS Stray Folder (`05-system-settings/05-settings-languages.png`, `04-core-apps/01-nemo-home.png`)**
    - **Evidence:** `locale -a` only shows `en_US.utf8` in the cloud image, and WPS Office created `~/模板`.
    - **Fix:** Ensure `vi_VN.UTF-8` is preserved in `/etc/locale.gen` + `locale-gen` after installer/cloud steps, and suppress/clean WPS's `~/模板` creation on English/Vietnamese locales.

---

## 4. `ak-ui-ux-pro-max` Design System Foundation for Sai OS

Combining Sai's official brand identity (`brand/apply.py`) with `ak-ui-ux-pro-max` recommendations (Enterprise Security Blue + High-Contrast Dark/Light Surfaces):

| Token | Dark Mode (Default) | Light Mode | Usage |
|---|---|---|---|
| `--sai-bg-canvas` | `#0A1226` (Deep Navy) | `#F6F8FC` (Cool Slate Paper) | Wallpaper base, Welcome/Slideshow bg |
| `--sai-bg-surface` | `rgba(13, 23, 46, 0.92)` | `rgba(255, 255, 255, 0.94)` | Panel, Cinnamenu, Popovers, Cards |
| `--sai-bg-elevated` | `#132242` | `#FFFFFF` | Modals, active menu items, cards |
| `--sai-border` | `rgba(148, 163, 184, 0.18)` | `#DBE4F0` | 1 px hairline borders & dividers |
| `--sai-primary` | `#2D8CFF` | `#0F4FD6` | Primary CTAs, active tabs, focus rings |
| `--sai-accent` | `#00D4FF` | `#0284C7` | Subtle highlights, progress bars, PQC badges |
| `--sai-text-primary` | `#F8FAFC` (≥ 14:1) | `#0F172A` (≥ 15:1) | Headings, body, window titles |
| `--sai-text-muted` | `#94A3B8` (≥ 5.8:1) | `#475569` (≥ 7.0:1) | Subtitles, timestamps, helper text |
| `--sai-font-sans` | `Be Vietnam Pro` | `Be Vietnam Pro` | UI, Desktop, Document, HTML |
| `--sai-radius` | `10px` (windows/cards), `8px` (buttons) | `10px` / `8px` | Consistent corner geometry |

---

## 5. Prioritized UI Makeup Roadmap

### Phase 1 — Quick Wins (HTML, Fonts, Backgrounds, Panel Config)
1. **Overhaul `os/rootfs/usr/share/sai/welcome/index.html`:** Replace all 6 emojis with crisp Lucide SVGs, add dark-mode (`prefers-color-scheme: dark` matching `#0A1226`), refine card spacing/hover states, and add a PQC / Keyboard Shortcuts quick reference.
2. **Overhaul `os/rootfs/usr/share/sai/slideshow/index.html`:** Center/balance layout with vector illustrations per slide, explicit Prev/Next buttons, keyboard arrow support, and dark-mode parity.
3. **Register Sai Wallpapers:** Add `/usr/share/cinnamon-background-properties/sai.xml` in `os/rootfs/` so `Settings → Backgrounds` shows a dedicated **Sai** collection (`sai-dark`, `sai-light`, `default`, `wallpaper2`).
4. **Unify Fonts & Cinnamenu Search:** Pin `Be Vietnam Pro` across Desktop/Document/UI in `00-sai-desktop` & `sai-theme-apply`; disable Emoji/Web search clutter in `Cinnamenu@json`.

### Phase 2 — Wallpaper & Boot Safe-Area Composition
5. **Update `brand/apply.py`:** Lift the `SAI OS` wordmark above the 48 px bottom panel safe-zone in `default.png` / `sai-dark.png` / `sai-light.png`, and lift it above the GRUB hint lines in `splash.png`.

### Phase 3 — Core Cinnamon Shell & Greeter Makeup
6. **Sai Cinnamon Shell Theme Overlay (`os/provision.d/20-appearance.sh`):** Apply a Sai CSS override on top of `Cinnamon-Delight` (or pair dark panel/menu `#0A1226` @ 92% with crisp light/dark GTK windows) to eliminate bleed-through, style tooltips/notifications/calendar consistently, and add `#2D8CFF` focus/active indicators.
7. **Slick Greeter Polish (`os/rootfs/etc/lightdm/slick-greeter.conf`):** Center/refine the login card, add Sai branding badge, and ensure clean contrast.
8. **Locale & First-Run Polish:** Ensure `vi_VN.UTF-8` survives cloud/installer provisioning and clean up WPS's `~/模板` directory creation.
