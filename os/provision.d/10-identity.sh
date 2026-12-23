#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# System identity: os-release, hostname, locale, and debranding of Mint files.
# Runs inside the chroot. Variables from the builder: SAI_VERSION, BASE_VERSION, BASE_EDITION.
set -e
export DEBIAN_FRONTEND=noninteractive

V="${SAI_VERSION:-1.0.0}"
EDITION="${BASE_EDITION:-cinnamon}"
PRETTY="Sai ${V}"

echo "[identity] ${PRETTY} (base: LMDE ${BASE_VERSION:-7} / Debian 13)"

# --- Language: English by default, Vietnamese generated so users can switch ---
# Debian lists Vietnamese as "# vi_VN UTF-8" (no .UTF-8 suffix), so uncommenting a
# "vi_VN.UTF-8 UTF-8" line never matched and Vietnamese was never generated. Add the
# explicit vi_VN.UTF-8 entry instead: it yields the vi_VN.utf8 locale that LANG and
# Language Settings use, and live-installer copies this file to the installed system.
sed -i -e 's/^# *\(en_US.UTF-8 UTF-8\)/\1/' /etc/locale.gen
grep -qx 'vi_VN.UTF-8 UTF-8' /etc/locale.gen || echo 'vi_VN.UTF-8 UTF-8' >> /etc/locale.gen
locale-gen >/dev/null
locale -a | grep -qx 'vi_VN.utf8' || { echo "[identity] ERROR: vi_VN.UTF-8 locale was not generated" >&2; exit 1; }
printf 'LANG=en_US.UTF-8\n' > /etc/default/locale

# --- Timezone: Vietnam ---
ln -snf /usr/share/zoneinfo/Asia/Ho_Chi_Minh /etc/localtime
echo Asia/Ho_Chi_Minh > /etc/timezone
dpkg-reconfigure -f noninteractive tzdata >/dev/null 2>&1 || true

# --- OS identification ---
# VERSION_CODENAME keeps the LMDE codename (gigi) and DEBIAN_CODENAME (trixie):
# Mint tools and apt look these up; unknown values break them.
tee /etc/os-release > /usr/lib/os-release <<EOF
NAME="Sai"
PRETTY_NAME="${PRETTY}"
VERSION="${V}"
VERSION_ID="${V}"
ID=sai
ID_LIKE="debian linuxmint"
VERSION_CODENAME=gigi
DEBIAN_CODENAME=trixie
HOME_URL="https://sai.internal/"
SUPPORT_URL="https://sai.internal/"
BUG_REPORT_URL="https://sai.internal/"
EOF

cat > /etc/lsb-release <<EOF
DISTRIB_ID=Sai
DISTRIB_RELEASE=${V}
DISTRIB_CODENAME=gigi
DISTRIB_DESCRIPTION="${PRETTY}"
EOF

# Read by Mint tools (mintinstall, mintupdate, live-installer, adjust-grub-title)
mkdir -p /etc/linuxmint
cat > /etc/linuxmint/info <<EOF
RELEASE=${V}
CODENAME=gigi
EDITION="${EDITION^}"
DESCRIPTION="${PRETTY}"
DESKTOP=Gnome
TOOLKIT=GTK
NEW_FEATURES_URL=https://sai.internal/
RELEASE_NOTES_URL=https://sai.internal/
USER_GUIDE_URL=https://sai.internal/
GRUB_TITLE=${PRETTY}
EOF

# --- Hostname + login banner ---
echo sai > /etc/hostname
sed -i 's/\bmint\b/sai/g' /etc/hosts
printf 'Sai %s \\n \\l\n' "$V" > /etc/issue
printf 'Sai %s\n' "$V" > /etc/issue.net

# --- Live session ---
for f in /etc/casper.conf /etc/live.conf; do
    [ -f "$f" ] || continue
    sed -i -e 's/Linux Mint/Sai/g' \
           -e 's/^\(export HOST=\).*/\1sai/' \
           -e 's/^\(export USERNAME=\).*/\1sai/' "$f"
done
id mint >/dev/null 2>&1 && usermod -c "Sai" mint || true

# --- Debrand the remaining Mint references ---
[ -f /etc/default/grub ] && \
    sed -i 's/^GRUB_DISTRIBUTOR=.*/GRUB_DISTRIBUTOR="Sai"/' /etc/default/grub
[ -f /etc/default/grub.d/50_linuxmint.cfg ] && \
    sed -i 's/^GRUB_DISTRIBUTOR=.*/GRUB_DISTRIBUTOR="Sai"/' /etc/default/grub.d/50_linuxmint.cfg

for f in /usr/share/applications/live-installer.desktop \
         /usr/share/applications/calamares.desktop \
         /etc/skel/Desktop/ubiquity.desktop; do
    [ -f "$f" ] && sed -i 's/Linux Mint/Sai/g' "$f"
done

find /usr/share/plymouth -type f \( -name '*.plymouth' -o -name '*.script' \) \
    -exec sed -i 's/Linux Mint/Sai/g' {} + 2>/dev/null || true
find /usr/share/distro-info -name '*.csv' \
    -exec sed -i 's/Linux Mint/Sai/g; s/linuxmint/sai/g' {} + 2>/dev/null || true
find /etc/skel /root -maxdepth 2 -type f \( -name '.bashrc' -o -name '.profile' \) \
    -exec sed -i 's/\bmint\b/sai/g' {} + 2>/dev/null || true
rm -f /etc/skel/.config/dconf/user

# --- neofetch/fastfetch: no logo at all ---
# Sai ships no logo. Without these wrappers both tools would draw the Debian/Mint
# logo they detect from ID_LIKE.
mkdir -p /usr/local/bin
if [ -x /usr/bin/fastfetch ]; then
    install -m 755 /usr/lib/sai/fastfetch-wrapper /usr/local/bin/fastfetch   # adds --pqc
fi
if [ -x /usr/bin/neofetch ]; then
    cat > /usr/local/bin/neofetch <<'EOF'
#!/bin/sh
exec /usr/bin/neofetch --off "$@"
EOF
    chmod 755 /usr/local/bin/neofetch
fi

echo "[identity] done."
