---
title: "Liquid Glass UI plan, red team exposes overlay ownership bug"
date: 2026-12-18
summary: 8-phase plan for the liquid-glass look; red team found 15 issues including a pre-existing root-ownership bug in the ISO overlay
---

# Liquid Glass UI plan, red team exposes overlay ownership bug

## What happened

Planned the work to turn the liquid-glass preview deck (renders 1 to 7) into the real
Sai OS look. The plan is in `plans/261218-0737-liquid-glass-ui/`.

Four red-team reviewers raised 37 findings, which merged into 15. All 15 were accepted.
Two parts of them were rejected: a timeout on the completion window, and removing the
stock-dialog fallback.

The overlay ownership finding is a bug that already exists. `builder/rootfs.sh:55`
copies the overlay with `rsync -a` and no `--chown`, so image files under `/etc` and
`/usr` keep the uid of the checkout user. On an installed machine that uid becomes 1000,
the first user. If the plan had shipped `/var/lib/lightdm` through the overlay, the same
user would also have owned `/var/lib`. The disk path in `disk.sh:128` already uses
`--chown=root:root`.

On a validated workspace, `make disk` and `make quick` only re-apply the overlay and
never re-run `os/provision.d`. The parity checks therefore have to start from
`saibuild clean`.

The main.py patches that stop the build when an anchor is missing would fail on a
second provisioning pass, so each patch now checks for its own sentinel first.

Exit code 1 for "Later" is the same as Python's crash code. The window now exits with
10 for restart and 11 for later, and any other code falls back to the stock dialog.

The real installer progress sequence starts 50, 25, 25, 75, then the copy, and its
messages are translated. Python now classifies the stage itself and passes it to the
page.

Three settings would never have applied. Taskbar pins in dconf are dead state. The
calendar schema is overwritten whenever the package upgrades. The mint-artwork override
takes precedence over 99_sai for the background colour.

## Decision

Validation settled five things:

- Keep slick-greeter, with a darker-centre `greeter.png` and the Dark theme, so login
  text reaches 4.5:1 contrast.
- Install BlurCinnamon pinned to a commit, but off by default.
- Regenerate the wallpaper at 4K.
- Use accurate PQC wording.
- Add all four extras: the Backgrounds XML, the vi_VN locale, a dark theme, and
  migration of installed PCs (new phase 7).

The plan now has 8 phases and an effort estimate of 9 days.

## Next steps

The user chooses how to hand off. Implementation would start with `/ak-cook` on
`plan.md`. The ownership fix in phase 1 goes first, because it corrects images that are
already shipping.

> Historical work record — not durable authority. Prefer docs/specs/ADRs for current decisions.
