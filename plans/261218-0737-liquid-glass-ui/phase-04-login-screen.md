---
phase: 4
title: "Login screen: slick-greeter, centred card, darker-centre wallpaper"
status: completed
priority: P2
effort: "5h"
dependencies: [1, 2]
---

# Phase 4: Login screen: slick-greeter, centred card, darker-centre wallpaper

## Goal

Make the login screen match render 3: a centred glass card with the avatar, the user
name, and a password field with an arrow inside it, plus a thin top bar with the hostname
on the left and keyboard, clock and power on the right. Every piece of text must reach a
contrast of at least 4.5:1.

<!-- Red team: findings 1, 9 applied. Validation: greeter = slick-greeter + darker centre. -->

## Context

Facts from research report §1
(`plans/reports/261218-1634-researcher-greeter-installer-hooks.md`):

- **Version.** LMDE 7 ships Mint's `slick-greeter 2.2.6+gigi`. It has `content-align=center`,
  a blurred card, the avatar, the arrow inside the password entry, and the top bar.
- **Hard-coded card.** The card is drawn with Cairo: fill `rgba(.1,.1,.1,.55)`,
  radius 0.3 × grid. Its vertical position snaps to a 40 px grid. There is no language
  menu.
- **Top-bar keys.**
  - `show-quit`: session/power menu.
  - `show-power`: battery.
  - `show-keyboard`: keyboard layout.
  - `show-a11y`: accessibility (on-screen keyboard, high contrast, screen reader). These
    three features cannot be set from the conf file.
- **Conf file behaviour.** Any key the greeter handles that is missing from
  `/etc/lightdm/slick-greeter.conf` is reset to its default, so write every key we rely on.
  The conf file always beats the gschema, so do **not** mirror these keys into
  `99_sai.gschema.override`. The mirror would be state that can drift.
- **CSS hooks.** Selectors: `menubar.lightdm`, `entry.lightdm`, `button.lightdm`,
  `.option-button`. The greeter loads no CSS of its own. `~lightdm/.config/gtk-3.0/gtk.css`
  is applied at USER priority (800).
- **Measured contrast (red team).** The dark card over the bright wallpaper comes out at
  about `#777C81`. Both white and `#0F172A` text land near 4.2:1, which fails. Validation
  decided to keep slick-greeter, place it over `greeter.png` (phase 1: darker behind the
  card), and use the **Dark** theme variant (phase 2) so the labels are light.
- **Ownership.** Do not ship anything under `/var` through the overlay. Place files with
  `install -o lightdm -g lightdm`.

## Files to Create / Modify

- **Modify `os/rootfs/etc/lightdm/slick-greeter.conf`.** Write every key explicitly:
  - `content-align=center`
  - `background=/usr/share/backgrounds/sai/greeter.png`
  - `draw-grid=false`
  - `draw-user-backgrounds=false`
  - `show-hostname=true`
  - `show-clock=true`
  - `clock-format=%H:%M`
  - `show-keyboard=true`
  - `show-quit=true`
  - `show-power=true` (battery on laptops)
  - `show-a11y=true` (keep accessibility at login)
  - `theme-name=Sai-Liquid-Glass-Dark`
  - `icon-theme-name=Win11`
  - `cursor-theme-name=Bibata-Modern-Classic`
  - `font-name=Be Vietnam Pro 11`
- **Modify `os/rootfs/usr/share/glib-2.0/schemas/99_sai.gschema.override`.** Remove the
  `[x.dm.slick-greeter]` section, which duplicates the conf file. Keep a comment that
  points to the conf.
- **Create `os/rootfs/usr/share/sai/greeter/gtk.css`.**
  - `menubar.lightdm`: translucent navy `rgba(15,23,42,.55)` with `#F8FAFC` text, so it
    reads well over the bright top of the wallpaper.
  - `entry.lightdm`: `#2563EB` focus ring. Do not change its padding, because research
    found it breaks the arrow.
- **Modify `os/provision.d/20-appearance.sh`.** Add
  `install -D -o lightdm -g lightdm -m 0644 /usr/share/sai/greeter/gtk.css /var/lib/lightdm/.config/gtk-3.0/gtk.css`.
  Guard it with `getent passwd lightdm`, and read the home directory from that output
  instead of assuming the path.
- **Modify `tests/test_liquid_glass.py`.** Add `GreeterTests`:
  - the conf contains every key listed above, including `show-quit=true` and
    `show-a11y=true`;
  - no `os/rootfs/var/` tree exists;
  - the CSS sets no `padding` on `entry`;
  - the gschema override has no `x.dm.slick-greeter` section.

## Tasks & Steps

1. **Confirm the version.** In the build rootfs, check that `dpkg-query -W slick-greeter`
   reports 2.2.x and that `gsettings range x.dm.slick-greeter content-align` lists
   `center`. If it is 2.0.9, stop and replan: the card and avatar do not exist in that
   version.
2. **Write the conf, CSS and install step.** Remove the duplicate gschema section.
3. **Tune the darkening.** On the phase 8 VM at 1920×1080, adjust the `greeter.png`
   darkening from phase 1 until each of these reaches ≥ 4.5:1 against the composited
   card pixels in a capture (not against the wallpaper): the user name, the error text
   after a wrong password, and the top-bar labels.
4. **Write the tests.** Run `make test`.

## Verification

- `make test` passes.
- Phase 8 login capture: the card is centred; the top bar matches render 3; the contrast
  numbers are recorded in `parity-report.md`.
- Known Close items: a dark card where the render shows white, and a keyboard indicator
  where the render shows a language code.
- A wrong password followed by the right one logs in, and the error text is readable.
- The on-screen keyboard can be reached from the a11y menu.
- `/var/lib/lightdm` stays `lightdm:lightdm`.

## Risk Assessment

- **Darkening the background is not enough for 4.5:1.** Signal: the measured ratio stays
  below 4.5. Response: add a USER-priority CSS rule that sets the label colour to
  `#FFFFFF` with a text shadow, and increase the darkening. If it still fails, ask the
  user whether to switch to lightdm-gtk-greeter. That is a replan.
- **Rollback.** Revert the conf and the gschema change, and remove the install line.

## Implementation notes

Deviations from the text above, recorded during implementation:

- slick-greeter 2.2.2 paints its top bar itself (blurred background plus 55% dark grey), so CSS cannot restyle it. `greeter.png` instead darkens a top band (30% navy over the top 6%, fading over 5%) and the bar labels get a text shadow. On 21:9 screens the band is cropped off and only the shadow remains.
- Every greeter key is set in `slick-greeter.conf`, which overrides gschema for each key; the gschema section was removed so there is one source.
- The greeter shows no avatar, a dark card and a keyboard-layout indicator: recorded as Close items, as the greeter offers no switch for them.
- Added in phase 8: on machines with several accounts, the users other than the selected one are listed outside the card, straight on the wallpaper, in white forced by the greeter (about 2.0:1). The greeter CSS gives every name a slate chip close to the card colour (`grid > grid > label`; GTK gives the selected and the listed names the same CSS path, so the selected name gets a faint pill inside the card). The nearest listed name now measures 5.9:1. slick-greeter fades listed names by their distance from the selected one when it draws them, so the second and third neighbours measure 3.8:1 and 2.5:1; CSS cannot change that.
- The daily update moves slick-greeter from 2.2.2 to 2.2.6. The login screen measured identically on both.
