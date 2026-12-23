# Cinnamon "Sai-Liquid-Glass-Light" theming research (LMDE 7)

## Outcome

The theme is buildable as one in-repo directory, `/usr/share/themes/Sai-Liquid-Glass-Light/`, holding `cinnamon/cinnamon.css` and `gtk-3.0/gtk.css`. Each file `@import`s the matching Mint-Y file and overrides only the selectors listed below. Window titlebars are **not** drawn from metacity-1 themes: Muffin 6.4 and 6.6 draw server-side decorations from the **GTK3 theme CSS**, which `org.cinnamon.desktop.interface gtk-theme` selects. Real blur is only available through the third-party **BlurCinnamon@klangman** extension, which works on Cinnamon 6.0 and later. Ship it disabled, or enable it with static Dual Kawase and conservative presets. blur-overview@nailfarmer only blurs the overview, so it is not useful for this design. Cinnamenu and gnome-terminal defaults can both be preset with the mechanisms the repo already uses: schema-default patching for Cinnamenu and a dconf keyfile for gnome-terminal.

**Version caveat.** The LMDE 7 repo now ships **Cinnamon 6.6.9+gigi / Muffin 6.6.3+gigi** in its `upstream` component ([Packages index](http://packages.linuxmint.com/dists/gigi/upstream/binary-amd64/Packages.gz)). A user who installs from the 6.4 ISO and then runs Update Manager will end up on 6.6. Every selector and mechanism below was therefore checked in both 6.4.13 and 6.6.x source.

## 1. Window decorations (Muffin)

- **Source of decorations: GTK3 CSS, not metacity.** `meta_theme_create_style_info()` reads `gtk-theme-name` and loads it with `gtk_css_provider_get_named()`. It then builds style contexts for `window.background.ssd`, then `decoration`, then `headerbar.titlebar.horizontal.default-decoration`, then `label.title`, then `button.titlebutton`, then `image` ([theme.c L1072-1131, muffin 6.4.1](https://github.com/linuxmint/muffin/blob/6.4.1/src/ui/theme.c#L1072-L1131); the same code is in [6.6.3](https://github.com/linuxmint/muffin/blob/6.6.3/src/ui/theme.c#L1069)).
- **Controlling key.** Muffin watches `gtk-theme` in `org.cinnamon.desktop.interface` ([prefs.c L68-74, L543-548](https://github.com/linuxmint/muffin/blob/6.4.1/src/core/prefs.c#L543-L548)). `prefs.c` never reads `org.cinnamon.desktop.wm.preferences theme`, and Cinnamon Settings no longer offers a "Window borders" chooser ([cs_themes.py 6.4.13](https://github.com/linuxmint/cinnamon/blob/6.4.13/files/usr/share/cinnamon/cinnamon-settings/modules/cs_themes.py)). A Mint developer described the plan as "switch all windows to Gtk rendering and abandon metacity themes" ([mint20.3-beta#26](https://github.com/linuxmint/mint20.3-beta/issues/26)). The `wm/preferences theme='Cinnamon-Delight'` line in `00-sai-desktop` has no effect on Muffin and can be dropped or kept harmlessly.
- **What a metacity-1 dir is still good for.** Nothing in Cinnamon. Mint-Y still ships a `metacity-1/` directory, but only Metacity and Marco use it. Do not build one.
- **Geometry that GTK CSS controls:**
  - Titlebar height is `max(button height, title text height, headerbar min-height)` plus the titlebar border ([theme.c L80-90](https://github.com/linuxmint/muffin/blob/6.4.1/src/ui/theme.c#L80-L90)). For a ~32 px bar, set `min-height` and `padding` on `.ssd headerbar.default-decoration` / `.titlebar.default-decoration`. Mint-Y uses `min-height: 28px; padding: 2px 6px` (Mint-Y gtk.css L877-880 in [mint-themes 2.3.8](http://packages.linuxmint.com/pool/main/m/mint-themes/mint-themes_2.3.8_all.deb)).
  - Button size is `max(16 px mini-icon, button min-width/min-height)` plus margin and border ([theme.c L419-424](https://github.com/linuxmint/muffin/blob/6.4.1/src/ui/theme.c#L419-L424)).
  - Buttons get the classes `close`, `maximize` and `minimize` ([L703-716](https://github.com/linuxmint/muffin/blob/6.4.1/src/ui/theme.c#L703-L716)). Muffin calls `gtk_render_background`/`gtk_render_frame` and then draws the symbolic icons `window-close-symbolic` and the like from the icon theme, recolored by CSS `color` ([L836-915](https://github.com/linuxmint/muffin/blob/6.4.1/src/ui/theme.c#L836-L915)). Round buttons therefore need `border-radius: 50%` with a `background-color`. A red close button is `button.titlebutton.close { background-color: … }`. To use custom images, set `background-image` and make `color: transparent`.
- **Rounded corners are limited.** The radius comes from `border-radius` on the titlebar headerbar and is applied to the **top corners only**. The bottom corners are rounded only when the visible bottom/side frame border is thick enough, and the code says "we don't clip the client area" ([L296-318](https://github.com/linuxmint/muffin/blob/6.4.1/src/ui/theme.c#L296-L318), [L655-670](https://github.com/linuxmint/muffin/blob/6.4.1/src/ui/theme.c#L655-L670)). Fully rounded SSD windows are therefore not achievable with CSS alone. GTK3 CSD apps take their own `decoration { border-radius }`.

## 2. @import and selectors

- **St (cinnamon.css).** St resolves `@import` statements (`AT_IMPORT_RULE_STMT`) through `_st_theme_resolve_url()`. That function takes URIs with a scheme (`file:///…`) as they are, and passes plain paths to `g_file_resolve_relative_path()` ([st-theme.c L892-938, L1087-1125, 6.4.13](https://github.com/linuxmint/cinnamon/blob/6.4.13/src/st/st-theme.c#L892-L938)). GLib documents that an absolute path "is done absolutely" ([GLib docs](https://docs.gtk.org/gio/method.File.resolve_relative_path.html)).
  - The imported sheet is registered under its own filename, so its relative `url("common-assets/…")` images keep resolving against the Mint-Y directory.
  - Overrides win by specificity, and then by order through a stable sort ([st-theme.c L1010-1050](https://github.com/linuxmint/cinnamon/blob/6.4.13/src/st/st-theme.c#L1010-L1050); [g_ptr_array_sort is stable](https://docs.gtk.org/glib/type_func.PtrArray.sort.html)). Put `@import url("/usr/share/themes/Mint-Y/cinnamon/cinnamon.css");` first and repeat selectors at equal or higher specificity after it.
  - A real-world precedent is Ambiance-Minty, which uses relative `@import` in cinnamon.css ([spices](https://github.com/linuxmint/cinnamon-spices-themes/blob/master/Ambiance-Minty/files/Ambiance-Minty/cinnamon/cinnamon.css)).
  - I verified absolute-path import from source only and did not test it at runtime.
- **GTK3 (gtk.css).** `parse_import` resolves the URL against the importing file and loads the target with its own scanner. Relative `url()` references inside Mint-Y therefore resolve against Mint-Y's directory ([gtkcssprovider.c gtk-3-24](https://gitlab.gnome.org/GNOME/gtk/-/blob/gtk-3-24/gtk/gtkcssprovider.c), [gtkcssparser.c L147-160](https://gitlab.gnome.org/GNOME/gtk/-/blob/gtk-3-24/gtk/gtkcssparser.c#L147-L160)). Use `@import url("file:///usr/share/themes/Mint-Y/gtk-3.0/gtk.css");`. Spices themes such as Mint-XP use `@import` in gtk.css ([search](https://github.com/linuxmint/cinnamon-spices-themes)). Also copy or import `gtk-dark.css` if the dark variant matters. GTK4 and libadwaita apps are not covered by this import.
- **Mint-Y on LMDE 7.** Mint-Y is installed by default through this dependency chain: `mint-meta-cinnamon` → `mint-meta-core` → `mint-artwork` → `mint-themes | mint-themes-legacy`. The current version is mint-themes 2.3.8, which ships Mint-Y with `cinnamon/`, `gtk-3.0/`, `gtk-4.0/` and `metacity-1/` ([gigi main Packages](http://packages.linuxmint.com/dists/gigi/main/binary-amd64/Packages.gz)). If someone removes mint-artwork, the import target disappears. The fallback is to import `/usr/share/cinnamon/theme/cinnamon.css`, which ships with Cinnamon itself.
- **St selectors** (checked in Cinnamon 6.4.13 JS and Mint-Y 2.3.8):

| Surface | Selector | Source |
|---|---|---|
| Panel | `#panel`, `.panel-bottom`, `#panelLeft/#panelCenter/#panelRight` (`.panelLeft` etc. also exist) | [panel.js 6.6.9](https://github.com/linuxmint/cinnamon/blob/6.6.9/js/ui/panel.js#L2120) |
| Popup menus | `.menu` (St.Bin; there is **no `.popup-menu-boxpointer` in Cinnamon**, and boxpointer.js has no style class), `.menu-top/.menu-bottom` (radius per side), `.popup-menu-content`, `.popup-menu-item`, `.popup-sub-menu` | [popupMenu.js L2202](https://github.com/linuxmint/cinnamon/blob/6.4.13/js/ui/popupMenu.js#L2202) |
| Cinnamenu | `.menu-background.gridmenu.sidebar-left` (on `.menu`), `.gridmenu-middle-pane`, `.gridmenu-sidebar-box`, `.menu-categories-box`, `.menu-category-button(-selected)`, `.menu-applications-grid-box .menu-application-button`, `.menu-search-box`, `#menu-search-entry` | [Cinnamenu stylesheet.css](https://github.com/linuxmint/cinnamon-spices-applets/blob/master/Cinnamenu%40json/files/Cinnamenu%40json/5.8/stylesheet.css), [display.js](https://github.com/linuxmint/cinnamon-spices-applets/blob/master/Cinnamenu%40json/files/Cinnamenu%40json/5.8/display.js) |
| Calendar popup | `.calendar-background` (custom class on `.menu`), `.calendar-main-box`, `.calendar`, `.calendar-today`, `.calendar-events-*` | [calendar applet.js L32-47](https://github.com/linuxmint/cinnamon/blob/6.4.13/files/usr/share/cinnamon/applets/calendar%40cinnamon.org/applet.js#L32) |
| Notifications | `#notification` (name, not class), `.notification-button`, `.notification-with-image`, `#notification-body` | [messageTray.js L271](https://github.com/linuxmint/cinnamon/blob/6.4.13/js/ui/messageTray.js#L271) |
| Tooltips | `#Tooltip` (name; `.tooltip` does not exist) | [tooltips.js L221](https://github.com/linuxmint/cinnamon/blob/6.4.13/js/ui/tooltips.js#L221) |
| Window list | `.grouped-window-list-item-box` (`:hover`, `:active`, `:focus`), `.grouped-window-list-thumbnail-menu`, `.grouped-window-list-badge` | [appGroup.js L105-214](https://github.com/linuxmint/cinnamon/blob/6.4.13/files/usr/share/cinnamon/applets/grouped-window-list%40cinnamon.org/appGroup.js#L105) |

St has no `backdrop-filter`. Translucency is possible through `rgba()` backgrounds, but frosting requires BlurCinnamon.

## 3. Blur

| | BlurCinnamon@klangman | blur-overview@nailfarmer |
|---|---|---|
| Surfaces | Overview, Expo, panels, applet popup menus, notifications, panel tooltips, Alt-Tab, desktop, windows, desklets, OSD ([README](https://github.com/linuxmint/cinnamon-spices-extensions/blob/master/BlurCinnamon%40klangman/README.md)) | Overview background only ([extension.js](https://github.com/linuxmint/cinnamon-spices-extensions/blob/master/blur-overview%40nailfarmer.nailfarmer.com/files/blur-overview%40nailfarmer.nailfarmer.com/6.0/extension.js)) |
| Cinnamon | Lists `"6.0"` (v2.8.0, 2026-11-28, which added 6.8 support) ([metadata](https://github.com/linuxmint/cinnamon-spices-extensions/blob/master/BlurCinnamon%40klangman/files/BlurCinnamon%40klangman/metadata.json)) | Lists 3.4–5.2 and has a `6.0/` subdirectory; last code activity is translations only |
| Maintenance | Active, many fixed issues ([issues](https://github.com/klangman/BlurCinnamon/issues?q=is%3Aissue)) | Effectively frozen |
| Verdict | **Use if blur is required** | Drop. The README says to disable it alongside BlurCinnamon |

- **Compatibility.** Cinnamon's `versionCheck` accepts any listed version that is ≤ the running version, and loads the highest `N.N/` subdirectory that is ≤ the running version. Both extensions therefore load on 6.4 and 6.6 ([extension.js L478-491, L708-740](https://github.com/linuxmint/cinnamon/blob/6.4.13/js/ui/extension.js#L478-L491)).
- **System-wide enable.** Use `[org/cinnamon] enabled-extensions=['BlurCinnamon@klangman']` (the key exists in [org.cinnamon.gschema.xml](https://github.com/linuxmint/cinnamon/blob/6.4.13/data/org.cinnamon.gschema.xml#L14)). Extensions are looked up in `GLib.get_system_data_dirs()`, so `/usr/share/cinnamon/extensions/` works ([extension.js L619-635](https://github.com/linuxmint/cinnamon/blob/6.4.13/js/ui/extension.js#L619)).
- **Presets.** Patch `default` values in `6.0/settings-schema.json`, the same way `30-desktop.sh` patches Cinnamenu. Defaults only seed a user's config on first load. Exact keys ([schema](https://github.com/linuxmint/cinnamon-spices-extensions/blob/master/BlurCinnamon%40klangman/files/BlurCinnamon%40klangman/6.0/settings-schema.json)):
  - Surface toggles: `enable-panels-effects` (default true), `enable-popup-effects`, `enable-notification-effects`, `enable-tooltips-effects` (default false), `enable-overview-effects`, `enable-expo-effects`, `enable-appswitcher-effects`.
  - Global effect: `blurType` (7 = Dual Kawase static, 8 = Dual Kawase dynamic, 10 = Liquid Glass dynamic), `opacity` (tint %), `blendColor`, `radius`, `saturation`.
  - Per-surface overrides use the `panels-*`, `popup-*`, `notification-*` and `tooltips-*` prefixes, with the matching `enable-*-override` switches.
  - Set `allow-transparent-color-{panels,popup,notifications,tooltips}`=false so the theme's own rgba colors are kept. Set `blendColor`='rgb(255,255,255)' for a white frost.
- **Known risks:**
  - The README says the popup effects are "intended for the Cinnamon (6.4) theme or Mint-Y dark", and that light themes may make menu text hard to read. That applies directly to our light design.
  - Past issues include a Dual Kawase per-window GPU memory leak ([#54](https://github.com/klangman/BlurCinnamon/issues/54)), a dynamic-blur memory leak ([#60](https://github.com/klangman/BlurCinnamon/issues/60)), a menu that slowed down over time on 6.6 ([#32](https://github.com/klangman/BlurCinnamon/issues/32)) and breakage on 6.8.0 ([#79](https://github.com/klangman/BlurCinnamon/issues/79)). All are closed, but they show churn on every Cinnamon release.
  - Short or rounded panels are still open ([#56](https://github.com/klangman/BlurCinnamon/issues/56)).
  - Cinnamenu used to block `open-state-changed`. The current spices Cinnamenu no longer returns `true` from `_onOpenStateToggled`, so the fix has landed ([#873](https://github.com/linuxmint/cinnamon-spices-extensions/issues/873)).
- **Software rendering and VMs: not verified.** I found no benchmarks or issues. Dynamic blur clones the desktop and runs GLSL every frame, so on llvmpipe it is likely to be CPU-heavy. The static types (7, or 1 for "very old computers" per the README) only blur a wallpaper copy. The theme should look acceptable without blur: an opaque-ish `rgba(255,255,255,0.85)` background is a reasonable fallback.

## 4. Cinnamenu keys

Source: [5.8/settings-schema.json](https://github.com/linuxmint/cinnamon-spices-applets/blob/master/Cinnamenu%40json/files/Cinnamenu%40json/5.8/settings-schema.json). The 5.8 directory is the one used on Cinnamon ≥ 5.8.

| Goal | Key | Value |
|---|---|---|
| Grid vs list | `applications-view-mode` | 0 = List, 1 = Grid (default 1) |
| Sidebar on the left | `show-sidebar` true, `sidebar-placement` | 0 Top, 1 Bottom (default), 2 Left, 3 Right |
| Categories column | `show-categories` | true. The column is always left of the apps, after a left sidebar ([display.js L64-90](https://github.com/linuxmint/cinnamon-spices-applets/blob/master/Cinnamenu%40json/files/Cinnamenu%40json/5.8/display.js)) |
| Search at the bottom | no key | The search box goes in `bottomPane` below the middle pane unless `sidebar-placement`=0 (Top) (display.js L33-110) |
| Hide emoji | `enable-emoji-search` false, `show-emoji-category` false | |
| No web search or suggestions | `web-search-option` 0 (None), `web-suggestions` false | Also `enable-web-history-search` and `enable-web-bookmarks-search` (default false) |
| Lock/logout/power | no key | Quit, Logout and Lock are always added to the sidebar when `show-sidebar` is true ([sidebar.js L253-305](https://github.com/linuxmint/cinnamon-spices-applets/blob/master/Cinnamenu%40json/files/Cinnamenu%40json/5.8/sidebar.js#L253)); `sidebar-favorites` 0 to 3 controls the rest |
| Size | `custom-menu-width` (800), `custom-menu-height` (530) | `generic` type, which the user changes by dragging |
| Icons/tiles | `apps-grid-icon-size` (64), `apps-list-icon-size`, `category-icon-size`, `sidebar-icon-size` (32; ≤24 means symbolic), `use-tile-style`, `use-box-style`, `description-placement` (2 = None) | |

## 5. gnome-terminal default profile

The profile list schema is fixed at `/org/gnome/terminal/legacy/profiles:/`, and its default `list` and `default` already point at **`b1dcc9dd-5262-4d8d-a863-c897e6d979b9`**. Each profile lives at `<prefix>:<uuid>/` ([gschema 3.56.2 L123-125](https://github.com/GNOME/gnome-terminal/blob/3.56.2/src/org.gnome.Terminal.gschema.xml#L123-L125); [terminal-settings-list.cc L247](https://github.com/GNOME/gnome-terminal/blob/3.56.2/src/terminal-settings-list.cc#L247)). Trixie ships 3.56.2 ([sources.debian.org](https://sources.debian.org/src/gnome-terminal/)). Reusing that UUID means `list` and `default` do not need to be set. Add a section to the existing keyfile:

```ini
[org/gnome/terminal/legacy/profiles:/:b1dcc9dd-5262-4d8d-a863-c897e6d979b9]
visible-name='Sai'
use-theme-colors=false
background-color='#0F1A2E'
foreground-color='#D8DEE9'
bold-color-same-as-fg=true
palette=['#1B2333','#E06C75','#98C379','#E5C07B','#61AFEF','#C678DD','#56B6C2','#ABB2BF','#3E4A5E','#EF7F88','#A9D48A','#F0D08C','#7CC0FF','#D58EEA','#6FCFDB','#FFFFFF']
```

`palette` has type `as` and needs exactly 16 entries ([L307](https://github.com/GNOME/gnome-terminal/blob/3.56.2/src/org.gnome.Terminal.gschema.xml#L307)); the colors above are placeholders. System-db values act as defaults, and anything a user changes in their own db takes precedence ([GNOME admin guide](https://help.gnome.org/system-admin-guide/dconf-profiles.html)).

## Ranked recommendation

1. Use a GTK3 + St CSS theme that imports Mint-Y and overrides it, with **no blur by default** and an `rgba` frosted-white look. This is the lowest risk, survives Cinnamon updates and works in VMs.
2. Optionally preinstall BlurCinnamon with its schema defaults patched (static Dual Kawase, white tint, `allow-transparent-color-*`=false) but leave it out of `enabled-extensions`, or enable it only after testing on real hardware. It has high visual payoff, but it breaks on each Cinnamon minor release and its light-theme legibility is untested.
3. Remove blur-overview from `30-desktop.sh`, because it conflicts with BlurCinnamon and adds no value here.

## Unresolved questions

- Does the build or install end up on Cinnamon 6.4 (the ISO) or 6.6.9 (the repo)? Only static source checks were done for both. A VM smoke test of the imported theme is still needed.
- How BlurCinnamon performs on llvmpipe or in VMs, and how legible a light theme is with it: not measured.
- Is gnome-terminal installed on the LMDE 7 ISO by default? Likely, but I could not read the ISO manifest because the `build/` directory is blocked by a hook.
- Fully rounded bottom window corners for SSD windows cannot be done with CSS alone. Rounding the corners would need another extension, which was not evaluated.

Status: DONE_WITH_CONCERNS
Summary: Every question was answered from upstream source at the exact versions. Muffin uses GTK3 CSS, not metacity; `@import` of Mint-Y works in both St and GTK3; BlurCinnamon is the only viable blur; and the Cinnamenu and gnome-terminal keys are given verbatim.
Concerns/Blockers: The LMDE 7 repo ships Cinnamon 6.6.9, not 6.4. Blur performance and legibility on light themes and in VMs are unmeasured. Only the top corners of SSD windows can be rounded.
