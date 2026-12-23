---
phase: 2
title: "In-repo themes Sai-Liquid-Glass-Light and -Dark (GTK3/4 + Cinnamon shell)"
status: completed
priority: P1
effort: "3d"
dependencies: [1]
---

# Phase 2: In-repo themes Sai-Liquid-Glass-Light and -Dark

## Goal

Replace the downloaded Cinnamon-Delight theme with two themes that live in this repo:

- **`Sai-Liquid-Glass-Light`** (the default). Windows, the panel, menus, popups, notifications and tooltips get the look of renders 1–2:
  - white frosted surfaces;
  - 32 px titlebars;
  - round window buttons, with the close button tinted red;
  - `#0F4FD6` / `#2563EB` accents;
  - dark navy tooltips.
- **`Sai-Liquid-Glass-Dark`**, a companion variant. The login screen (phase 4) also uses it.

<!-- Red team: finding 15 (rename sequencing, CREDITS) applied. Validation: extras "Dark theme variant" added. -->

## Context

Source: research report `plans/reports/261218-1634-researcher-cinnamon-glass-theming.md`.

- **Titlebars.** Muffin draws titlebars from the GTK3 theme (`org.cinnamon.desktop.interface gtk-theme`). It does not use metacity-1, so do not build a `metacity-1/` folder.
  - Titlebar height is the largest of the button height, the title text and the headerbar `min-height`, plus the border.
  - Round buttons: `border-radius: 50%` with a background colour, styled through `button.titlebutton.close` and its siblings.
- **Rounded corners.** CSS can only round the top window corners, because Muffin does not clip the client area. Square bottom corners are a known **Close** item, not a Gap.
- **Imports.** Both layers import Mint-Y-Blue and override it:
  - St: `@import url("/usr/share/themes/Mint-Y-Blue/cinnamon/cinnamon.css");`
  - GTK3: `@import url("file:///usr/share/themes/Mint-Y-Blue/gtk-3.0/gtk.css");`
  - The dark variant imports `Mint-Y-Dark-Blue` in the same way.
  - `mint-themes` 2.3.8 provides both and is installed by default.
- **Shell selectors:**

  | Element | Selector |
  |---|---|
  | Panel | `#panel`, `.panel-bottom` |
  | Menus | `.menu`, `.popup-menu-content`, `.popup-menu-item` |
  | Cinnamenu | `.menu-background.gridmenu.sidebar-left`, `.menu-application-button`, `.menu-category-button(-selected)`, `#menu-search-entry` |
  | Calendar | `.calendar-background`, `.calendar-today` |
  | Notifications | `#notification`, `.notification-button` |
  | Tooltips | `#Tooltip` |
  | Taskbar | `.grouped-window-list-item-box` with `:hover`, `:active` and `:focus` |

- **Cinnamon version.** The ISO ships Cinnamon 6.4. The daily `full-upgrade` moves installed machines to 6.6.9 from the LMDE repo. Phase 8 tests both versions.
- **Design tokens** (from the design note):
  - Ink `#0F172A`; muted ink `#475569`.
  - Panel: `linear-gradient(180deg, rgba(246,251,255,.88), rgba(230,243,255,.84))` with a 1 px top line in `rgba(255,255,255,.92)`.
  - Glass: `rgba(248,252,255,.93)` → `rgba(235,246,255,.90)`, radius 14–18 px.
  - Tooltip: `rgba(15,23,42,.92)` with `#F8FAFC` text.
  - The dark variant mirrors these on navy glass (`rgba(15,23,42,.86)`) with `#E2E8F0` ink.
- **Every place that names `Cinnamon-Delight` today:**

  | File | Lines | Notes |
  |---|---|---|
  | `00-sai-desktop` | 20, 23, 31, 35, 41 | |
  | `99_sai.gschema.override` | 7, 33, 41 | Line 7 is the greeter section |
  | `sai-theme-apply` | 13–14 | |
  | `slick-greeter.conf` | 5 | |
  | `20-appearance.sh` | 60–78, 84, 94 | 60–78 is the download block |
  | `README.md` / `README.vi.md` | 41 | |
  | `CREDITS.md` | 11 | |

## Files to Create / Modify

- **Create, for each variant `V` in `Light` and `Dark`,** under `os/rootfs/usr/share/themes/Sai-Liquid-Glass-V/`:
  - `index.theme`, with `IconTheme=Win11`.
  - `gtk-3.0/gtk.css`. It imports Mint-Y (or Mint-Y-Dark), then overrides:
    - `@define-color` for accents and selection;
    - the SSD titlebar (`.titlebar.default-decoration` / `headerbar.default-decoration`): 32 px, a glass gradient, 12 px top radius;
    - `button.titlebutton`: 24 px circles; `.close` in `#FDE2E2`, with a `#DC2626` glyph on hover;
    - entries: 10 px radius and a `#2563EB` focus ring;
    - the selected pill in the Nemo sidebar;
    - tooltips and popovers.
  - `gtk-4.0/gtk.css`. It imports Mint-Y gtk-4.0 and overrides accents only. libadwaita apps are unaffected.
  - `cinnamon/cinnamon.css`. It imports Mint-Y, then overrides:
    - the panel: glass, ink text, 48 px;
    - `.menu` glass at 0.93;
    - Cinnamenu tiles: hover `rgba(37,99,235,.08)`, and a pill for the selected category;
    - the calendar: today as a `#0F4FD6` circle;
    - the `#notification` card: glass, 16 px radius;
    - `#Tooltip`;
    - the taskbar active indicator: a 3 px `#2563EB` bar, plus its hover state.
  - `cinnamon/thumbnail.png`.
- **Modify `os/provision.d/20-appearance.sh`.**
  - Delete the Cinnamon-Delight and Delight-Icons download block. Those icons are unused, because the icon theme is Win11.
  - Point the `mint-artwork` and `lightdm-gtk-greeter` sed rewrites at `Sai-Liquid-Glass-Light`.
- **Modify the files that name the theme.** In `00-sai-desktop`, `99_sai.gschema.override` (including the `[x.dm.slick-greeter]` `theme-name`), `sai-theme-apply` and `slick-greeter.conf` (`theme-name`), change Cinnamon-Delight to `Sai-Liquid-Glass-Light`. Phase 4 then switches the greeter to `-Dark`.
- **Modify `CREDITS.md`.** Remove the Cinnamon Delight row and add a Mint-Y base row (mint-themes, GPL-3.0).
- **Modify `builder/rootfs.sh` validation.** Add `test -f` for:
  - Mint-Y `gtk-3.0/gtk.css` and `cinnamon/cinnamon.css`;
  - Mint-Y-Dark `gtk-3.0/gtk.css`;
  - both Sai theme `cinnamon.css` files.
- **Modify `tests/test_liquid_glass.py`.** Add `ThemeTests`:
  - each CSS file starts with its Mint-Y import and has balanced braces;
  - `index.theme` names are correct;
  - no `Cinnamon-Delight` remains in `os/`, `CREDITS.md` or `README*.md`;
  - each declared ink/surface token pair reaches at least 4.5:1, computed with the WCAG formula.

## Tasks & Steps

1. **Sample target colours.** Take them from renders 1–2 in `reports/design-inputs/` and save the token table in the phase report.
2. **Build the light `gtk.css`.** Iterate in Xephyr with `DISPLAY=:2 GTK_THEME=Sai-Liquid-Glass-Light nemo`, and likewise for `gnome-terminal` and `cinnamon-settings`.
3. **Build the light `cinnamon.css`.** Iterate in the phase 8 VM: `gsettings set org.cinnamon.theme name …`, then `cinnamon --replace`.
4. **Derive the dark variant** from the light files, swapping tokens only (DRY). Check it the same way.
5. **Rename every reference, then write the tests.** Run `make test`.
6. **Check contrast.** Panel text and menu labels must reach at least 4.5:1 against the worst surface pixel, captured over the wallpaper, for both variants.

## Verification

- `make test` passes.
- Xephyr captures show 32 px titlebars, round buttons and a red-tinted close button, in both variants.
- Phase 8 captures match renders 1–2 for the panel, menu, calendar, notification and tooltip. The only Close item is square bottom corners.

## Risk Assessment

- **Mint-Y is removed or renamed.**
  - Signal: builder validation fails.
  - Response: switch the import to `/usr/share/cinnamon/theme/cinnamon.css` and to Adwaita `gtk-contained.css`. This is one line per file.
- **The absolute `@import` does not work at runtime.** Research verified it only from source.
  - Signal: step 3 shows the default look.
  - Response: `20-appearance.sh` copies Mint-Y's CSS next to ours and imports it with a relative path.
- **Cinnamon 6.6 changes selectors.** Phase 8 re-captures after `full-upgrade`, and any fix goes here.
- **Rollback.** Point the keys back at Mint-Y. The theme folders are self-contained.

## Implementation notes

Deviations from the text above, recorded during implementation:

- Both themes import **Mint-Y-Blue** and **Mint-Y-Dark-Blue** (not Mint-Y / Mint-Y-Dark): the blue variants carry the accent the renders use. The St theme imports `/usr/share/themes/Mint-Y-Blue/cinnamon/cinnamon.css` and GTK3 imports `file:///usr/share/themes/Mint-Y-Blue/gtk-3.0/gtk.css`.
- Themes are generated by `brand/theme.py` from `brand/theme/*.css.in` token templates rather than hand-written CSS.
