#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Remote desktop over RDP (xrdp) so the Cinnamon desktop is usable on a VM
# with no monitor. Windows "Remote Desktop Connection" works as the client.
# SAI_XRDP=0 skips this step.
set -e
export DEBIAN_FRONTEND=noninteractive
APT=(apt-get -o DPkg::Lock::Timeout=600)

if [ "${SAI_XRDP:-1}" != "1" ]; then
    echo "[rdp] SAI_XRDP=0 — skipping remote desktop."
    exit 0
fi

echo "[rdp] Installing xrdp..."
"${APT[@]}" install -y xrdp xorgxrdp
adduser xrdp ssl-cert >/dev/null
systemctl enable xrdp.service >/dev/null

# Never offer a root desktop session
sed -i 's/^AllowRootLogin=.*/AllowRootLogin=false/' /etc/xrdp/sesman.ini

# xrdp runs /etc/X11/Xsession → x-session-manager, which is cinnamon-session.
# Stop colord from asking for an admin password on every RDP login.
mkdir -p /etc/polkit-1/rules.d
cat > /etc/polkit-1/rules.d/45-sai-xrdp-colord.rules <<'RULES'
// Sai: no password prompt for color-profile devices created by xrdp sessions
polkit.addRule(function(action, subject) {
    if (action.id.indexOf("org.freedesktop.color-manager.") == 0) {
        return polkit.Result.YES;
    }
});
RULES

echo "[rdp] Opening RDP (3389) in ufw..."
sed -i 's/^ENABLED=.*/ENABLED=no/' /etc/ufw/ufw.conf
ufw allow 3389/tcp comment 'RDP' >/dev/null
sed -i 's/^ENABLED=.*/ENABLED=yes/' /etc/ufw/ufw.conf
grep -q -- '--dport 3389 ' /etc/ufw/user.rules || { echo "[rdp] ERROR: ufw RDP rule missing" >&2; exit 1; }

echo "[rdp] done."
