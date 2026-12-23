#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# 20-liquid-glass-look.sh — move an installed machine to the Liquid Glass look.
#
# The sai-desktop-look package installs the themes, wallpapers and other plain files,
# and keeps the files no package owns on an installed machine (dconf defaults, the
# login-screen config, the schema override) under /usr/share/sai/desktop-look/, so that
# an unattended upgrade never stops at a conffile prompt. This places them, backing up
# what it replaces under /var/lib/sai/backups/liquid-glass-look/, then runs the shared
# system step. Each user's own settings are moved on their next login by
# /usr/lib/sai/sai-look-migrate-user, which only changes values still at the old default.
set -e

LOOK=/usr/share/sai/desktop-look
BACKUP=/var/lib/sai/backups/liquid-glass-look

if [ ! -d "$LOOK" ]; then
    # A machine installed from an ISO that already has the look: nothing to place.
    echo "[liquid-glass-look] no $LOOK: already current"
    exit 0
fi

# place <file in $LOOK> <destination> <sha256 of the file earlier Sai builds shipped>
# The whole file is replaced: merging could keep old keys the new look depends on
# overriding. A copy that differs from what Sai shipped was edited on this machine, so
# say where its backup is. Site settings belong in their own file instead (for dconf,
# a second file in /etc/dconf/db/local.d/), which this never touches.
place() {
    local src="$LOOK/$1" dest="$2" shipped="$3"
    if [ -f "$dest" ] && ! cmp -s "$src" "$dest" && [ ! -e "$BACKUP/$1" ]; then
        mkdir -p "$BACKUP"
        cp -a "$dest" "$BACKUP/$1"
        if [ "$(sha256sum < "$dest" | cut -d' ' -f1)" != "$shipped" ]; then
            echo "[liquid-glass-look] WARNING: $dest had local changes; they are kept in $BACKUP/$1" >&2
        fi
    fi
    install -D -m 0644 "$src" "$dest"
}

place 00-sai-desktop /etc/dconf/db/local.d/00-sai-desktop \
    57e59f32bca43782c71983953ccfe427c5238cd208996ab39311642f30bea67f
place slick-greeter.conf /etc/lightdm/slick-greeter.conf \
    1fb4a3d139fe6af34344b4b52be01dd727f66808d43366145793d8a7c48e5a55
place 99_sai.gschema.override /usr/share/glib-2.0/schemas/99_sai.gschema.override \
    a7ca514c1e60b66cbff3c2b1c2398748ba3bd1fe374aaf875c27eb3e3d7801fd

# Cinnamon keeps each user's scaled wallpaper in ~/.cache/wallpaper and reuses it while
# the image is older than the cache. dpkg installs the new images with their build-time
# mtime, so without this every user keeps seeing the old wallpaper under the same name.
(cd /usr/share/backgrounds/sai && touch default.png default.jpg wallpaper.jpg greeter.png \
    sai-light.png sai-dark.png sai-wallpaper.png wallpaper2.png)

# The first-login greeting's font
fc-cache -f /usr/share/fonts/truetype/pacifico >/dev/null 2>&1 || true

if [ -x /usr/bin/fastfetch ]; then
    install -m 755 /usr/lib/sai/fastfetch-wrapper /usr/local/bin/fastfetch
fi

/usr/lib/sai/sai-look-system
echo "[liquid-glass-look] done; users move to the new look at their next login"
