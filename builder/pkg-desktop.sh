#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build sai-desktop-look_<version>_all.deb: the Liquid Glass look for machines installed
# before it. Publish it to the Sai repo (or install it by hand with apt install ./…deb);
# sai-update then runs its migration, 20-liquid-glass-look.sh.
#
#   bash builder/pkg-desktop.sh      (make deb-desktop)  →  dist/sai-desktop-look_*.deb
#
# Plain files come from the overlay (os/rootfs). The two downloaded spices come from the
# provisioned rootfs (sudo ./saibuild provision), so the package carries exactly what the
# ISO ships: the pinned BlurCinnamon with Sai's preset and Cinnamenu with Sai's layout.
# Files no package owns on an installed machine (dconf defaults, the login-screen config,
# the schema override) go to /usr/share/sai/desktop-look/ for the migration to place, so
# an unattended upgrade never stops at a conffile prompt.
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=builder/env.sh
. builder/env.sh

SRC=os/rootfs
PKG=sai-desktop-look
VERSION="${PKG_VERSION:-$SAI_VERSION}"
OUT_DIR="${OUT_DIR:-dist}"

# Overlay paths shipped as they are (directories are copied whole)
FILES=(
    usr/share/themes/Sai-Liquid-Glass-Light
    usr/share/themes/Sai-Liquid-Glass-Dark
    usr/share/backgrounds/sai/default.png
    usr/share/backgrounds/sai/default.jpg
    usr/share/backgrounds/sai/wallpaper.jpg
    usr/share/backgrounds/sai/greeter.png
    usr/share/backgrounds/sai/sai-light.png
    usr/share/backgrounds/sai/sai-dark.png
    usr/share/backgrounds/sai/sai-wallpaper.png
    usr/share/backgrounds/sai/wallpaper2.png
    usr/share/cinnamon-background-properties/sai.xml
    etc/skel/.config/cinnamon/spices/grouped-window-list@cinnamon.org/1.json
    etc/skel/.config/cinnamon/spices/calendar@cinnamon.org/7.json
    etc/xdg/autostart/sai-look-migrate-user.desktop
    etc/xdg/autostart/sai-first-run.desktop
    etc/xdg/flameshot/flameshot.ini
    etc/skel/Desktop/sai-welcome.desktop
    usr/share/applications/sai-welcome.desktop
    usr/share/fonts/truetype/pacifico
    usr/share/sai/fastfetch-pqc.jsonc
    usr/share/sai/greeter/gtk.css
    usr/share/sai/icon-overrides
    usr/share/sai/welcome/index.html
    usr/share/sai/migrations/20-liquid-glass-look.sh
    usr/bin/sai-hello
    usr/bin/sai-first-run
    usr/bin/sai-theme-apply
    usr/local/bin/sai-input-setup
    usr/lib/sai/sai_glass.py
    usr/lib/sai/fastfetch-wrapper
    usr/lib/sai/sai-look-system
    usr/lib/sai/sai-look-migrate-user
)
# Overlay files placed by the migration: <overlay path>:<name in /usr/share/sai/desktop-look>
PAYLOAD=(
    etc/dconf/db/local.d/00-sai-desktop:00-sai-desktop
    etc/lightdm/slick-greeter.conf:slick-greeter.conf
    usr/share/glib-2.0/schemas/99_sai.gschema.override:99_sai.gschema.override
)
# Spices taken from the provisioned rootfs
SPICES=(
    usr/share/cinnamon/extensions/BlurCinnamon@klangman
    usr/share/cinnamon/applets/Cinnamenu@json
)

die() { echo "[pkg-desktop] ERROR: $*" >&2; exit 1; }

STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT

copy() {  # copy <source> <path in package>
    [ -e "$1" ] || die "missing $1"
    mkdir -p "$STAGE/$(dirname "$2")"
    cp -a "$1" "$STAGE/$2"
}

for f in "${FILES[@]}"; do copy "$SRC/$f" "$f"; done
for p in "${PAYLOAD[@]}"; do copy "$SRC/${p%%:*}" "usr/share/sai/desktop-look/${p##*:}"; done
for s in "${SPICES[@]}"; do
    [ -d "$ROOTFS/$s" ] || die "missing $ROOTFS/$s — provision the rootfs first (sudo ./saibuild provision)"
    copy "$ROOTFS/$s" "$s"
done

# Clean modes: directories 755, executables 755, everything else 644
find "$STAGE" -name __pycache__ -prune -exec rm -rf {} +
find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f -perm /111 -exec chmod 755 {} +
find "$STAGE" -type f ! -perm /111 -exec chmod 644 {} +

mkdir -p "$STAGE/DEBIAN"
cat > "$STAGE/DEBIAN/control" <<EOF
Package: $PKG
Version: $VERSION
Architecture: all
Maintainer: $SAI_NAME maintainers <root@localhost>
Depends: mint-themes, slick-greeter, python3-gi-cairo, gir1.2-gtk-3.0
Section: misc
Priority: optional
Description: Sai Liquid Glass desktop look
 Themes, wallpapers, login screen, welcome page and taskbar defaults of the Sai
 Liquid Glass look, with the sai-update migration (20-liquid-glass-look.sh) that
 moves an installed machine and its users to it without overriding their choices.
EOF

mkdir -p "$OUT_DIR"
OUT="$OUT_DIR/${PKG}_${VERSION}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$STAGE" "$OUT" >/dev/null
echo "[pkg-desktop] $OUT"
