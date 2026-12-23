# Red team adjudication — 2026-12-18

There were four reviewers: the Security Adversary, the Failure Mode Analyst, the
Assumption Destroyer, and the Scope & Complexity Critic. Together they reported 37
findings. After removing duplicates, 15 remain. Every one of the 15 cites file:line
evidence, so none was rejected for lacking evidence.

| # | Finding (merged) | Severity | Reviewers | Disposition | Applied to |
|---|---|---|---|---|---|
| 1 | The ISO overlay is copied with `rsync -a` and no `--chown` (`builder/rootfs.sh:55`, compared with `disk.sh:128`). As a result, `/etc`, `/usr` and any new `/var` path are owned by the checkout user's uid, which becomes uid 1000, the first installed user. The phase 4 note that the overlay "is owned by root" is false. | Critical | Sec, FMA, AD, Scope | Accept | Phase 1 (new prerequisite task), Phase 4 |
| 2 | On a validated workspace, `make disk` and `make quick` only re-apply the overlay; the provisioners do not run (`saibuild:141-147`). The phase 7 parity loop would therefore capture stale code. | Critical | FMA, AD | Accept | Phase 7 |
| 3 | Anchors that fail hard make re-provisioning fail, because the patch has already removed its own anchor. | High | FMA, AD | Accept: add sentinel markers, and fail only when both the anchor and the sentinel are missing | Phases 5, 6 |
| 4 | An exception in the progress bridge stops `self.done = done` from running. The installer then hangs at 100 % (main.py L1278, L1306). | High | Sec, FMA | Accept: the bridge goes in its own method, inside `try/except`, called after the stock logic. Deduplicate the JavaScript call only. | Phase 5 |
| 5 | The real progress sequence is 50 → 25 → 25 (pulse) → 75 → copy → 10…40 → 50…80 → pulses → 100. Messages are translated, so JavaScript cannot infer the stage from them. | High | FMA, AD | Accept: Python classifies the stage from the untranslated msgid and passes it to the page. The test fixture uses the real sequence. | Phase 5 |
| 6 | Exit code 1 for "Later" collides with Python's crash exit code, and the imports sit outside the `try`. A crash therefore looks like "Later". | High | Sec, FMA, AD | Accept: 10 means restart, 11 means later, any other code falls back to the stock dialog. Imports move inside `try`. Two parts rejected: the **timeout** (a user may leave the window open as long as they like, so a timeout would trigger a false fallback), and the **Scope** suggestion to drop the fallback (it exists precisely for crashes, which Finding 6 shows are likely). The fallback stays minimal: it re-uses the original `@idle` dialog function under a new name. | Phase 6 |
| 7 | BlurCinnamon comes from the unpinned `master.zip` and runs inside the shell for every user. | High | Sec | Accept: pin the commit and sha256, and fail the build on mismatch. Default enablement is a user decision. | Phase 3 |
| 8 | The taskbar pins in dconf are dead state; grouped-window-list reads them from its spice JSON. The calendar schema is owned by the `cinnamon` package, so `full-upgrade` overwrites any patch to it. | High | AD, Scope, FMA | Accept: seed per-instance JSON under `/etc/skel/.config/cinnamon/spices/` (the precedent is `sound@cinnamon.org`), and delete the dead dconf section. | Phase 3 |
| 9 | On the bright wallpaper, slick-greeter's fixed dark card cannot reach 4.5:1 (about 4.2:1 measured). Also, `show-power` is the battery indicator; the power menu is `show-quit`. Turning off a11y removes the on-screen keyboard and screen reader at login. | High | FMA, Sec | Accept: measure contrast on the composited card, correct the keys, keep a11y on. The choice of greeter goes to the user. | Phase 4 |
| 10 | The daily `full-upgrade` moves machines to Cinnamon 6.6.9, but phase 7 tests only what the ISO ships (6.4). | High | FMA | Accept: phase 7 captures again after `apt full-upgrade` in the VM. | Phase 7 |
| 11 | The `primary-color` in `99_sai` is overridden by `mint-artwork.gschema.override`, which sorts later and sets it to `#000000`. | Medium | AD | Accept: set it in `00-sai-desktop`, where dconf wins. | Phase 1 |
| 12 | The shared `sai_glass` module: a hard-coded `/usr/lib/sai` path breaks the repo test. The plan also misses `text_path`, the `FONT`/`_WORDS` dependencies and a `font=` parameter, and must not allow env-controlled import paths for a root process. | Medium | Scope, Sec, FMA, AD | Accept: resolve the path relative to `realpath(__file__)`, with `/usr/lib/sai` as a fallback and no env overrides. Put the import inside `try`. | Phase 6 |
| 13 | The new install-done strings have no Vietnamese translation in live-installer's `.mo`, so Vietnamese installs regress to English. | Medium | FMA | Accept: `sai-install-done` carries its own en/vi strings, chosen from the installer's `LANG`. | Phase 6 |
| 14 | The PQC "Active" claim and the welcome pill: `-kem-algorithms` only shows that an algorithm is available, not that it is used. The repo uses `-tls-groups` plus the configured `Groups`, and a static HTML page cannot check anything live. | Medium | Sec | Accept: fastfetch reports "Configured" from the effective config. The exact wording goes to the user. | Phases 3, 5 |
| 15 | Smaller scope and contract fixes, all accepted. | Medium | Scope, Sec, AD | Accept | Phases 1, 2, 3, 5, 7 |

Details for row 15:

- **Phase 1:** add a glass-only entry point to `apply.py`, because the designer sources are absent. Drop the unused `sai-glass-light.png`. Make the test's width threshold follow the chosen source.
- **Phase 2:** move the `slick-greeter.conf` and `[x.dm.slick-greeter]` theme-name rename into phase 2. Remove the Cinnamon Delight row from `CREDITS.md`.
- **Phase 3:** drop the system-wide `/etc/xdg/fastfetch/config.jsonc`. Only `--pqc` uses a config.
- **Phase 5:** add a CSP to the slideshow, require `textContent` for text, and ban remote URLs in the tests.
- **Phase 7:** keep the Python scripts out of `test_scripts.SCRIPTS`. Run shellcheck with CI's explicit file list.
- **Line references:** the title patch is at `85-installer-brand.sh:89-104`. `00-sai-desktop` is not a consumer of `default.png`.
- **Design inputs:** the prototype has been copied to `reports/design-inputs/` (done).

Result: 15 accepted (one with two parts rejected, as noted in row 6) and 0 rejected
outright. Severity: 2 Critical, 8 High, 5 Medium.
