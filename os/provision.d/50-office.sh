#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# WPS Office for Linux — an office suite familiar to users coming from Windows.
#
# WPS Office is freeware, closed-source software by Kingsoft and is NOT part of this
# repository. This script downloads the official .deb from the WPS CDN at build time
# and installs it unmodified. ISO users accept Kingsoft's EULA when they first open WPS.
#
# Options (environment variables at build time):
#   SAI_WPS=0          skip WPS and keep LMDE's LibreOffice (see 60-debloat.sh)
#   WPS_DEB_URL=...    use another .deb URL (newer builds from https://www.wps.com/office/linux/)
set -e
export DEBIAN_FRONTEND=noninteractive
APT=(apt-get -o DPkg::Lock::Timeout=600)

if [ "${SAI_WPS:-1}" != "1" ]; then
    echo "[office] SAI_WPS=0 — skipping WPS Office."
    exit 0
fi

# Public download link from the WPS for Linux page (international build, no URL signing).
WPS_DEB_URL="${WPS_DEB_URL:-https://wdl1.pcfg.cache.wpscdn.com/wpsdl/wpsoffice/download/linux/11723/wps-office_11.1.0.11723.XA_amd64.deb}"
DEB=/tmp/wps-office.deb

# WPS's postinst names its template folder after what it finds in /root: with neither
# 模板 nor Templates there, it creates /etc/skel/模板 and every new user gets a stray
# Chinese folder in Home. Give it the English folder to find, so its templates land
# in Templates (the XDG folder Nemo's "Create New Document" reads).
mkdir -p /root/Templates

# A rootfs provisioned before this fix still has the stray folder: move its templates
# into Templates (keeping any file already there) and drop the folder once empty.
relocate_stray_templates() {
    local d
    for d in /etc/skel /root; do
        [ -d "$d/模板" ] || continue
        mkdir -p "$d/Templates"
        find "$d/模板" -maxdepth 1 -type f -exec cp --update=none -t "$d/Templates" {} +
        find "$d/模板" -maxdepth 1 -type f -exec sh -c \
            'for f; do if cmp -s "$f" "$0/$(basename "$f")"; then rm -f "$f"; fi; done' "$d/Templates" {} +
        rmdir "$d/模板" 2>/dev/null || echo "[office] WARNING: $d/模板 is not empty, left in place" >&2
    done
}

if [ -d /opt/kingsoft/wps-office ]; then
    echo "[office] WPS already present in the rootfs — skipping."
    relocate_stray_templates
    exit 0
fi

echo "[office] Downloading WPS Office: $WPS_DEB_URL"
wget --tries=3 --timeout=60 -q -O "$DEB" "$WPS_DEB_URL" || true
if [ ! -s "$DEB" ] || ! file "$DEB" | grep -qi 'Debian binary package'; then
    echo "[office] WARNING: WPS download failed — the ISO will not include WPS Office." >&2
    rm -f "$DEB"
    exit 0
fi

# Do not fail the whole build over one externally downloaded package: warn and continue.
if ! "${APT[@]}" install -y "$DEB"; then
    "${APT[@]}" install -f -y || true
    if [ ! -d /opt/kingsoft/wps-office ]; then
        echo "[office] WARNING: WPS could not be installed on this base — skipping." >&2
    fi
fi
rm -f "$DEB"
relocate_stray_templates

echo "[office] done."
