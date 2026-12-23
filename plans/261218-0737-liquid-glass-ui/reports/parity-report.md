# Liquid Glass UI: visual parity report

**Outcome.** No surface is marked Gap, on Cinnamon 6.4.13 (the ISO) or on 6.6.9 (after the daily update). Five surfaces are Match and five are Close. Each Close comes from a named GTK, St, greeter or live-installer limit, or from a choice made in validation.

Five gaps found during this phase were fixed. Each fix went into the files that own the surface, and each was recaptured.

One criterion is not fully met and needs a ruling from the project owner. All text on the login card reaches 4.5:1. On machines with three or more accounts, the second and third users listed outside the card measure 3.83:1 and 2.49:1. Slick-greeter fades them when it draws them, which CSS cannot change. See "Contrast" and "Open questions".

## How the captures were made

All captures come from QEMU/KVM at 1920×1080 with software rendering (llvmpipe). Every sheet in `parity/` puts the preview render, or the "before" state, on the left and the capture on the right.

The sheets come from three clean builds (`make clean`, `make iso`, `make disk`, `make deb-desktop`) and one overlay-only rebuild:

- **First clean build** (sheets dated 02:49): renders 1–4 and 7 on 6.4, the dark theme, Settings on 6.4, the migration from the old image, and the tray icon.
- **Second clean build** (sheets dated 04:31 and 05:15): renders 6 (both languages), the 6.6.9 sheets for renders 1 and 2, the existing user's taskbar, the greeter sheets, and the Flameshot balloon sheet.
- **Third clean build** (sheets dated 06:03): render 5, both languages.
- **Overlay-only rebuild** (`make disk` and `make deb-desktop`, after the `sai-input-setup` fix, which is not under `os/provision.d/`): `render-7-polkit-before-after.jpg`, `cinnamon-6.6-first-login.jpg`, `cinnamon-6.6-welcome.jpg` and `cinnamon-6.6-settings.jpg`.

None of the later fixes changes a surface captured in an earlier build: the fixes touched only the tray icon, Flameshot, the greeter name chips, the slideshow and the login-time input setup.

## Verdicts

| Surface | 6.4.13 | 6.6.9 | Sheets | Differences from the render |
|---|---|---|---|---|
| Render 1: desktop, Cinnamenu, notification | Close | Close | `render-1-desktop.jpg`, `render-1-notification.png`, `cinnamon-6.6-render-1.jpg` | See note 1. |
| Render 2: Files, Terminal, calendar | Close | Close | `render-2-apps-calendar.jpg`, `cinnamon-6.6-render-2.jpg` | See note 2. |
| Render 3: login screen | Close | Close | `render-3-login.jpg`, `render-3-login-four-users.jpg`, `render-3-other-user-before-after.jpg`, `iso-installed-greeter-vi.jpg` | See note 3. |
| Render 4: Welcome page | Close | Close | `render-4-welcome.jpg`, `cinnamon-6.6-welcome.jpg` | Shown in Firefox, so the browser's tab bar and URL bar frame the page. The render shows the page without browser chrome. |
| Render 5: installer slideshow | Close | n/a | `render-5-slideshow-en.jpg`, `render-5-slideshow-vi.jpg` | See note 4. |
| Render 6: installation complete | Close | n/a | `render-6-complete-en.jpg`, `render-6-complete-vi.jpg` | A fullscreen, undecorated window, with no titlebar (phase 6). |
| Render 7: first-login greeting | Match | Match | `render-7-greeting.jpg`, `cinnamon-6.6-first-login.jpg`, `render-7-polkit-before-after.jpg` | Match after this phase's fix. Before it, an admin password prompt covered the greeting at every login (fix 5). |
| Settings: Backgrounds and Languages | Match | Match | `settings-backgrounds-languages.jpg`, `cinnamon-6.6-settings.jpg` | The Sai collection is present and Vietnamese is available. The stock "Linux Mint" collection is listed first (pre-existing). |
| Dark theme on Files and the panel | Match | not re-run | `dark-variant.jpg` | |
| Migrated machine (old image, then package and `sai-update`) | Match | Match | `migration-old-image.jpg`, `cinnamon-6.6-existing-user-taskbar.jpg` | The new look arrives, and the user's taskbar window-count choice is kept across 6.6's key rename. |

"n/a" means the surface exists only on the live ISO, which ships 6.4.13.

**Notes to the table**

1. **Render 1.**
   - The window corners are square at the bottom.
   - The glass is CSS only, because blur is off by default.
   - The menu is 800×560 with an icon category list.
   - The tray holds a different set of icons.
   - The open window is the stock System Settings, not the render's page, and it shows faintly through the menu.
   - Both sheets show the menu searching for "sai", not the all-apps grid. The 6.6.9 sheet has no Settings window and no notification.
2. **Render 2.**
   - Win11 icons replace the render's icon set.
   - Files shows its menubar, toolbar and full sidebar.
   - The terminal opens at the default size.
   - The calendar popup is laid out differently.
   - On 6.6.9 the calendar's "No Events" icon is drawn differently; nothing else changes.
3. **Render 3.**
   - The card is dark glass, and the greeter shows a keyboard indicator where the render shows a language code; both were chosen in validation.
   - There is no avatar and no subtitle.
   - The greeter paints its own top bar, so a darkened band in `greeter.png` stands in for the render's; on 21:9 screens that band is cropped away.
   - Users listed outside the card fade with their distance from the selected user (see "Contrast").
4. **Render 5.**
   - Two columns inside the installer window.
   - live-installer's own titlebar and blue progress bar stay.
   - The slide text is English in both languages (phase 5 design).
   - The ring card's time-left line is localised. The copy-stage label stays "Copying files..." in Vietnamese, because live-installer's Vietnamese translation lacks that string.

## Installer runs

- **Slideshow ring.** In both installs the ring only moved forward and followed the installer's own stages:
  - English: 8, 24, 67, 84 and 98 %;
  - Vietnamese: 5, 10, 24, 58, 77, 84, 91 and 98 %.
- **Rebuild after the slideshow fix.** Both installs were repeated on the third build. They show the two-column layout, with every row clear of the footer:
  - English: 10, 71 and 86 %;
  - Vietnamese: 10, 72 and 88 %.
- **Completion window.** "Later" closed the installer and kept the live session. "Restart now" rebooted into the installed system and showed the greeter ("Mật khẩu", us layout).
- **First login of the Vietnamese install.** On the second build it opened with the admin password prompt over a black screen (`iso-install-vi-first-login.jpg`); that is the bug fixed by fix 5. On the third build the first login reached a Vietnamese desktop and the Welcome page with no fallback mode and no Flameshot balloon, but it still ran the old `sai-input-setup`. The fix was verified on the cloud image instead (fix 5), not on an ISO install.
- **Live-session screensaver.** It locked the completion window after about 13 minutes, which is expected.

## Contrast

All values are WCAG ratios measured on screen captures.

**Login card.** Phase 4's exact measurements are the criterion values, and all reach 4.5:1:

| Text | Phase 4 (exact) | Phase 8 (coarse) |
|---|---|---|
| User name | 6.35 | 10.19 (with the chip) |
| Host | 5.70 | 5.52 |
| Clock | 6.32 | 6.31–6.36 |
| Keyboard indicator | 6.13 | 5.77 |
| Password placeholder | 4.86 | 4.49–4.62 |

- **Coarse column.** Phase 8's boxes are a cross-version sanity check only: they include the entry border, which pulls the ratio down, and they measured identically on slick-greeter 2.2.2 and 2.2.6. The placeholder's CSS has not changed since phase 4, because the chip rule only matches labels.

**Users listed outside the card**, with four accounts (`render-3-login-four-users.jpg`):

| Name | Before the fix | After the fix |
|---|---|---|
| Nearest | about 2.0 | 5.88 |
| Second | | 3.83 |
| Third | | 2.49 |

- **Why the far names stay low.** Slick-greeter draws each listed entry at an opacity of `1 − position/5` (`greeter-list.vala`, `move_entry`), at paint time, so CSS cannot change it.
- **Result.** The second and third listed names do not meet 4.5:1, and a ruling is pending (Open questions, item 1).

## Gaps found and fixed in this phase

1. **Flameshot tray icon.**
   - **Problem:** Win11 draws status icons white for dark panels, so Flameshot's tray icon was almost invisible on the light panel.
   - **Fix:** `usr/share/sai/icon-overrides/Win11/status/{16,22,24}/flameshot.svg` redraws the icon in the panel ink.
   - **Evidence:** `tray-flameshot-before-after.png`.
2. **Flameshot balloon.**
   - **Problem:** Flameshot showed a stock yellow "Hello, I'm here!" balloon at every login.
   - **Fix:** `etc/xdg/flameshot/flameshot.ini` sets `showStartupLaunchMessage=false` as the system default. The desktop package ships it.
   - **Evidence:** no captured frame in about 12 s after login showed the balloon (`first-login-no-balloon.jpg`).
3. **Users listed outside the login card.**
   - **Problem:** the greeter drew them white on the wallpaper, at about 2.0:1.
   - **Fix:** the greeter CSS gives every name a slate chip.
   - **Evidence:** `render-3-other-user-before-after.jpg`.
4. **Installer slideshow.**
   - **Problem:** live-installer's window is fixed at 752 px wide, so the slideshow always gets about 752×448. The 759 px breakpoint put every real install in the stacked fallback, and the last row of each slide was hidden under the footer by 3 to 24 px. Phase 5 had checked the page only at 1280×720 and 1920×1080.
   - **Fix:** the breakpoint is now 699 px, and the stacked fallback scrolls its stage.
   - **Evidence:**
     - At 752×448 in headless Chromium with Be Vietnam Pro, every slide is at least 34 px clear at the top and 41 px above the footer.
     - A new test fails on the old breakpoint.
     - Both installs were recaptured.
5. **Admin password prompt at every login.**
   - **Problem:** `usr/local/bin/sai-input-setup` (unchanged since v0.1) runs `systemctl enable --now fcitx5-lotus-server@$USER.service` at each login. Enabling a system unit needs root, so polkit showed its admin password dialog over the greeting for about 25 s, on 6.4 and 6.6.9 alike.
   - **Fix:** the call now passes `--no-ask-password`. The live session's polkit allows the call without asking, so it still enables the unit there, which is what the script was written for. On installed machines it fails quietly, and the unit stays disabled, as it was before whenever the prompt was dismissed. The desktop package now ships the script, so migrated machines get the fix.
   - **Evidence:**
     - A new user's first login shows no prompt and logs no polkit request, on 6.4.13 and again after `sai-update` on 6.6.9 (`render-7-polkit-before-after.jpg`, `cinnamon-6.6-first-login.jpg`).
     - With the unit disabled, Telex converts "tieengs vieetj" to "tiếng việt" in Firefox and in the terminal.
     - The Cinnamenu search field does not convert, but that is the same with the unit enabled, so the unit plays no part in it.

## Other checks

- **Clean build (step 2).**
  - On the final image, `/etc/dconf`, `/usr/bin/sai-hello`, `/usr/share/sai` and `default.png` are `root:root`, and nothing under the Sai theme, wallpaper or data paths has another owner.
  - `etc/sai-release-stamp` (2026-12-18T20:34Z) is newer than the newest file in `os/provision.d/` (2026-12-18T17:43Z).
  - Build validation fails the build on a system path that is not root-owned.
- **Tests and shellcheck.** `make test` passes (3 skipped), and CI's explicit shellcheck list is clean.
- **`Cinnamon-Delight` references.** `grep -rln "Cinnamon-Delight" os/ docs/REBRAND.md README*.md CREDITS.md` lists only `usr/lib/sai/sai-look-system` and `usr/lib/sai/sai-look-migrate-user`, two of the three allowed helpers that move installed machines off the old theme.
- **Migration test with the rebuilt package.**
  - The test simulated a pre-change machine by removing `flameshot.ini` and the lightdm `gtk.css`.
  - `dpkg -i` with the rebuilt package returned 0, and so did `sai-update`.
  - The machine moved to Cinnamon 6.6.9 and slick-greeter 2.2.6, and migrations 10 and 20 were recorded.
  - Both files came back with the right owners.
- **Existing user after the upgrade.** The user had window counts off on 6.4. After the upgrade the badges stayed off, and a Files button with two windows showed no badge.
- **New user on 6.6.9.**
  - Renders 1, 2, 4 and 7 were captured.
  - fastfetch shows Cinnamon 6.6.9, Sai-Liquid-Glass-Light and the X25519MLKEM768 key exchange.

## Deviations from the phase text

- **Theme base.** The themes build on Mint-Y-Blue and Mint-Y-Dark-Blue (phase 2).
- **Slide count.** The slideshow has four slides, not three (phase 5).
- **Completion window.** It gets the language from `--lang` and has no titlebar (phase 6).
- **Step 5 ran on the cloud image (`make disk`), not on an ISO install.**
  - On an ISO install, `sai-update` grew the disk past this session's scratch quota twice: the first time the guest got I/O errors, and on the retry the 21 GB guard stopped the VM.
  - What the cloud image does not cover:
    - a user created by live-installer;
    - the installer's package removals;
    - the vi_VN locale during the upgrade;
    - the installer's ESP layout.
- **Step 6 re-ran on a simulated pre-change machine.** The original pre-change image was deleted for the same quota reason. It had already passed phase 7's migration test with the earlier package.
- **Slick-greeter version.** The daily update moves slick-greeter from 2.2.2 to 2.2.6. The login screen measured the same on both.
- **Scope.** Fix 5 changes a file from outside this plan's phases (`sai-input-setup`). It was needed because the prompt covered render 7 at every login.

## Hardware checks still to do

- **BlurCinnamon.** QEMU's software rendering cannot show blur. On real hardware, turn the extension on and watch for 10 minutes for visible lag or memory growth (phase 3's criterion).
- **1366×768 and 21:9 screens.** Not captured.
  - On 21:9 the greeter's darkened top band is cropped away and only the text shadow remains.
  - The installer slideshow is unaffected, because the installer window is the same size on every screen.

## Pre-existing issues found (not fixed here)

- **Vietnamese keyboard preselected.** Choosing Vietnamese in live-installer preselects the xkb "Vietnamese" layout. Its number row types letters and tone marks, so passwords are then rejected as containing invalid characters.
- **Untranslated installer strings.** live-installer's Vietnamese translation lacks "Copying files..." and "Check that everything is correct".
- **Lotus server never enabled on installed machines.** Upstream's instructions enable `fcitx5-lotus-server@<user>` once per user with sudo. Sai never does this for installed users; before fix 5 it happened only if a user typed an admin password into the prompt.
  - Telex worked without it in every app tested here.
  - The Cinnamenu search field does not convert Telex, with or without the server.
- **Dead `AutostartCondition` entries.** The older `sai-first-run` and `sai-theme` autostart entries use an `AutostartCondition` that never matches.
- **Backgrounds order.** Settings → Backgrounds lists the stock "Linux Mint" collection before Sai's.
- **Cinnamenu source.** Cinnamenu is still downloaded from an unpinned `master`.
- **Makefile shellcheck.** The `make test` shellcheck step hides failures and also runs on the Python scripts.
- **One Cinnamon crash in QEMU.**
  - **What happened:** one first login on an ISO install crashed Cinnamon about 3 s into the session (SIGSEGV in an llvmpipe thread in `libgallium-25.0.7-2.so`), and Cinnamon restarted in fallback mode.
  - **Recurrence:** none, either on the next install's first login or on any other login in this phase.
  - **Likely cause:** Mesa's software renderer on a machine without a GPU, not the theme.
  - **Action:** watch for it on hardware without a GPU.

## Open questions

1. **Login contrast for listed users.** Should every user listed on the login screen meet 4.5:1? Only the nearest does today (5.88:1); the second and third measure 3.83:1 and 2.49:1.
   - Meeting it for all would need a patched slick-greeter or a different greeter.
   - An untested option: extend `greeter.png`'s dark centre below the card, so the faded chips blend toward dark.
2. **Lotus server.** Should the per-user Lotus server be enabled at account creation, for example by a root-side hook or a polkit rule limited to that unit? Nothing in this phase needed it, but upstream expects it.
3. **Installer keyboard.** Should the installer stop preselecting the Vietnamese keyboard layout when Vietnamese is chosen as the language?
