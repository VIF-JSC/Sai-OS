#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Appearance: icon theme, cursor, font, and Mint defaults pointed at the Sai theme.
set -e
export DEBIAN_FRONTEND=noninteractive
APT=(apt-get -o DPkg::Lock::Timeout=600)

echo "[appearance] Installing download tools..."
"${APT[@]}" update -qq
"${APT[@]}" install -y --no-install-recommends \
    unzip wget curl git ca-certificates file xz-utils fontconfig cabextract python3 \
    python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-pango-1.0 gir1.2-gdkpixbuf-2.0  # sai-hello

fetch_zip() {  # fetch_zip <url> <extract dir>
    local url="$1" dest="$2" tmp
    tmp=$(mktemp /tmp/fetch-XXXX.zip)
    if wget -q -O "$tmp" "$url"; then
        unzip -qo "$tmp" -d "$dest"
        rm -f "$tmp"
        return 0
    fi
    rm -f "$tmp"
    echo "[appearance] WARNING: could not download $url" >&2
    return 1
}

# --- Icons: Win11 (Fluent / Windows 11 style, familiar to Windows users) ---
echo "[appearance] Win11 icon theme..."
if fetch_zip "https://github.com/yeyushengfan258/Win11-icon-theme/archive/refs/heads/main.zip" /tmp/win11icons; then
    (cd /tmp/win11icons/Win11-icon-theme-main && ./install.sh >/dev/null) || true
    rm -rf /tmp/win11icons
fi
# The theme's install.sh installs to /usr/share/icons/Win11* when run as root
[ -d /usr/share/icons/Win11 ] || echo "[appearance] WARNING: Win11 icons not installed" >&2

# Sai's Win11 icon overrides are copied in by sai-look-system (below), after this
# install: install.sh wipes the theme directory, so they cannot live in the overlay.

# --- Cursor: Bibata ---
echo "[appearance] Bibata cursor..."
if wget -q -O /tmp/bibata.tar.xz \
     "https://github.com/ful1e5/Bibata_Cursor/releases/download/v2.0.6/Bibata-Modern-Classic.tar.xz"; then
    tar -xf /tmp/bibata.tar.xz -C /usr/share/icons/
    rm -f /tmp/bibata.tar.xz
fi

# --- Font: Be Vietnam Pro ---
echo "[appearance] Be Vietnam Pro font..."
if fetch_zip "https://github.com/bettergui/BeVietnamPro/archive/refs/heads/master.zip" /tmp/bvp; then
    mkdir -p /usr/share/fonts/truetype/be-vietnam-pro
    find /tmp/bvp -name '*.ttf' -exec cp {} /usr/share/fonts/truetype/be-vietnam-pro/ \;
    rm -rf /tmp/bvp
fi
# Index every font, including Pacifico from the overlay (first-login greeting, sai-hello)
fc-cache -f >/dev/null || true

# --- Theme: Sai-Liquid-Glass-Light/-Dark ship in the overlay (/usr/share/themes) and
# import Mint-Y-Blue / Mint-Y-Dark-Blue from mint-themes; nothing to download here.
for f in /usr/share/themes/Mint-Y-Blue/gtk-3.0/gtk.css /usr/share/themes/Mint-Y-Blue/cinnamon/cinnamon.css \
         /usr/share/themes/Mint-Y-Dark-Blue/gtk-3.0/gtk.css /usr/share/themes/Mint-Y-Dark-Blue/cinnamon/cinnamon.css; do
    [ -f "$f" ] || echo "[appearance] WARNING: theme base missing: $f" >&2
done

# --- Mint's defaults → Sai theme/wallpaper, login-screen CSS, schema + dconf rebuild ---
/usr/lib/sai/sai-look-system

# Mint installer icon → neutral grid glyph (neither the Mint nor a Sai logo)
[ -f /usr/share/pixmaps/sai-logo.png ] && \
    cp -f /usr/share/pixmaps/sai-logo.png /usr/share/pixmaps/mintubiquity.png

# Make Nemo windows group correctly on the taskbar
if [ -f /usr/share/applications/nemo.desktop ] && \
   ! grep -q '^StartupWMClass=' /usr/share/applications/nemo.desktop; then
    echo 'StartupWMClass=Nemo' >> /usr/share/applications/nemo.desktop
fi

# --- Rebuild caches ---
gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
gtk-update-icon-cache -f /usr/share/icons/Win11 >/dev/null 2>&1 || true
glib-compile-schemas /usr/share/glib-2.0/schemas/ || true
dconf update || true

echo "[appearance] done."
