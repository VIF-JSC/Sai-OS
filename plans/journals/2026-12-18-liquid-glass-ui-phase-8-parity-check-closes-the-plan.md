---
title: "Liquid Glass UI: phase 8 parity check closes the plan"
date: 2026-12-18
summary: "Parity check on Cinnamon 6.4.13 and 6.6.9 found five gaps; all fixed, none left; one contrast ruling open"
---

# Liquid Glass UI: phase 8 parity check closes the plan

## What happened

Phase 8 built the image from clean three times and compared every surface with preview renders 1–7, on Cinnamon 6.4.13 (the ISO) and 6.6.9 (after `sai-update`). The results are in `plans/261218-0737-liquid-glass-ui/reports/parity-report.md`. No surface ended as a Gap.

Five gaps were found and fixed:

- **Flameshot tray icon.** Win11 draws status icons white, so the icon vanished on the light panel. Panel-ink SVG overrides fixed it.
- **Flameshot login balloon.** Flameshot greeted at every login. `/etc/xdg/flameshot/flameshot.ini` now sets `showStartupLaunchMessage=false`.
- **Greeter user names.** Users listed outside the card were white on the wallpaper, at about 2.0:1. Slate chips raised the nearest to 5.88:1.
- **Installer slideshow.** live-installer's window is fixed at 752 px wide, so the 759 px breakpoint always picked the stacked fallback, and rows were hidden under the footer. Phase 5 had tested only at 1280×720 and 1920×1080. The breakpoint is now 699 px, and the two-column layout fits with at least 34 px to spare. Headless checks are only trustworthy with Be Vietnam Pro loaded and a viewport that really is 448 px tall: headless Chromium's `--window-size` includes 87 px of chrome.
- **Admin password prompt at every login.** It came from `sai-input-setup`, which runs `systemctl enable --now fcitx5-lotus-server@$USER`. The call now passes `--no-ask-password`. Telex was confirmed working in Firefox and the terminal with the server disabled.

## Decisions

- The ISO-install upgrade check did not fit the scratch quota, twice: guest I/O errors, then the 21 GB guard. It ran on the cloud image instead, and the report lists what that does not cover.
- One llvmpipe SIGSEGV in Cinnamon in QEMU did not recur, so it is recorded as a software-rendering artefact.
- kongming said no-go on the first report draft, because render 7 was marked Match while sheets showed the polkit prompt over it. Fixing the prompt was the recommended route.

## Next steps

- The project owner should rule on the 3.83:1 and 2.49:1 contrast of the second and third listed users. Slick-greeter fades them at paint time, so CSS cannot fix it.
- Decide whether to enable the Lotus server at account creation.
- Decide whether to stop the installer preselecting the vn keyboard layout.
- Check BlurCinnamon, 1366×768 and 21:9 screens on real hardware.

> Historical work record — not durable authority. Prefer docs/specs/ADRs for current decisions.
