---
title: "Implement the Liquid Glass preview in Sai OS"
description: "Ship the light-blue liquid-glass look shown in the preview deck (renders 1–7) as Sai OS's real desktop, login, welcome, installer and first-login surfaces, and migrate installed machines."
status: completed
priority: P1
effort: 9d
branch: main
tags: [feature, frontend, theme, installer]
blockedBy: []
blocks: []
created: 2026-12-18
---

# Implement the Liquid Glass preview in Sai OS

## Overview

This plan makes the light-blue liquid-glass look from the preview deck
(https://claude.ai/artifact/2jq7UxErafgoFPnQveQ4B7) the real look of Sai OS. Render 7,
the first-login "Hello", already exists in the repo as `sai-hello`, so this plan only
re-checks it on a real boot.

### Scope challenge

**Existing pieces this plan reuses:**

- `sai-hello`'s glass renderer;
- the Cinnamenu schema patcher in `30-desktop.sh`;
- the main.py patch pattern in `85-installer-brand.sh`;
- the `default.png` pointer;
- Mint-Y as the import base;
- the `sai-update` migration channel.

**Scope:** what was requested, plus the four extras chosen during validation.

**Mode:** HOLD SCOPE.

**Size:** 8 phases and about 35 files. Each phase owns one subsystem: ownership and
artwork, the CSS themes, shell defaults, the greeter, the HTML pages, the installer
window, the migration, and verification.

### Research and review records

- `plans/reports/261218-1634-researcher-cinnamon-glass-theming.md`
- `plans/reports/261218-1634-researcher-greeter-installer-hooks.md`
- `reports/red-team-adjudication.md`

## Phases

| # | Phase | Status |
|---|-------|--------|
| 1 | [Safe overlay ownership, 4K glass wallpaper and defaults](./phase-01-wallpaper-and-defaults.md) | Completed |
| 2 | [In-repo themes Sai-Liquid-Glass-Light and -Dark](./phase-02-glass-theme.md) | Completed |
| 3 | [Panel, menu, calendar, blur, terminal, Home folder and vi_VN](./phase-03-shell-and-apps.md) | Completed |
| 4 | [Login screen: slick-greeter, centred card, darker-centre wallpaper](./phase-04-login-screen.md) | Completed |
| 5 | [Welcome page and installer slideshow with real progress](./phase-05-welcome-and-slideshow.md) | Completed |
| 6 | [Glass installation-complete window](./phase-06-installer-complete-window.md) | Completed |
| 7 | [Migrate already-installed machines](./phase-07-migrate-installed-machines.md) | Completed |
| 8 | [Build, visual parity check and docs](./phase-08-build-verify-docs.md) | Completed |

**Dependencies:**

- Phase 1 comes first, because the ownership fix protects every phase after it.
- Phase 2 must land before phases 3 and 4.
- Phases 5 and 6 depend only on phase 1.
- Phase 7 needs phases 1–4.
- Phase 8 comes last.

## Success Criteria

- A fresh install looks like renders 1–7 at 1920×1080. This holds on the Cinnamon
  version on the ISO (6.4) and after the daily update (6.6.9). Each surface is marked
  Match or Close in `reports/parity-report.md`, and none is marked Gap.
- These differences are known and accepted as **Close**:
  - square bottom window corners;
  - a dark glass login card where the render shows a white one (slick-greeter, chosen
    in validation);
  - a keyboard indicator where the render shows a language code;
  - CSS-only glass, because blur is installed but off by default.
- Every piece of text on the login screen measures at least 4.5:1 contrast against the
  composited card.
- The slideshow ring follows real progress in both English and Vietnamese installs.
- In the installer completion window, "Restart now" reboots and "Later" does not. If
  the window crashes, the installer falls back to the stock dialog.
- Image files are owned by `root:root`. Nothing in the overlay ships under `/var`.
- An installed machine that receives the package and runs `sai-update` gets the new
  look, and any theme its user chose is kept.
- `make test` passes, and no `Cinnamon-Delight` reference remains.

## Red Team Review

Four reviewers looked at the plan. After merging duplicates there were 15 findings:
2 Critical, 8 High and 5 Medium. All 15 were accepted. Two parts were rejected:

- a timeout on the completion window, because the user may leave it open for as long as
  they like;
- dropping the stock-dialog fallback, because crashes are a real risk.

The details are in `reports/red-team-adjudication.md`. Each phase file marks what
changed with a `<!-- Red team: … -->` comment.

The most important changes:

- **Root-owned overlay** (phase 1). This fixes an ownership bug that is already in the
  build today.
- **A clean build before the visual check** (phase 8).
- **Installer patches that can be re-run safely** (phases 5 and 6). Each patch is
  idempotent, the progress bridge is fail-safe, and Python sends the install stage.
- **Exit codes 10 and 11** for the completion window (phase 6).
- **Per-user spice JSON** in place of package-owned schemas or dead dconf keys
  (phase 3).
- **Background colour set in dconf** (phase 1).
- **A pinned BlurCinnamon** (phase 3).
- **Truthful PQC wording** (phases 3 and 5).

## Validation Log

### Session 1 — 2026-12-18

| Question | Decision | Applied to |
|---|---|---|
| Apply the red-team findings? | Apply all | All phases |
| Login screen approach | Keep slick-greeter, with a darker-centre `greeter.png` and the Dark theme so that text passes 4.5:1. The card stays dark glass. | Phases 1, 2, 4 |
| Background blur | Install BlurCinnamon pinned, off by default | Phase 3 |
| Wallpaper source | Regenerate the artwork at 4K, and the user approves the candidate | Phase 1 |
| PQC wording | Use accurate wording: "Post-quantum TLS & SSH (ML-KEM-768 hybrid)" and "Post-quantum ready"; fastfetch reports "Configured" from a live check | Phases 3, 5 |
| Extras | Add all four: wallpapers in Settings, the vi_VN locale, migrating installed PCs, and a dark theme variant | Phases 1, 2, 3, 7 |

These items remain out of scope: moving the GRUB help text to a safe area, and changing
the Sai repo from placeholder to live (that is operator work, described in REBRAND §7).

<!-- slug: liquid-glass-ui -->
