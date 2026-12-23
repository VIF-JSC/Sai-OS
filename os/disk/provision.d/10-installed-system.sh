#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Turn the live rootfs into an installed system — the same steps LMDE's
# live-installer performs after copying the files to disk.
set -e
export DEBIAN_FRONTEND=noninteractive
APT=(apt-get -o DPkg::Lock::Timeout=600)

echo "[installed] Removing live-session packages..."
if [ -s /tmp/live-packages-remove ]; then
    mapfile -t pkgs < <(tr -s ' \t' '\n' < /tmp/live-packages-remove | grep -v '^$')
else
    pkgs=(live-boot live-boot-initramfs-tools live-config live-config-systemd
          live-tools live-installer mint-live-session)
fi
# Keep only names dpkg knows, so a package dropped by the debloat step does not abort apt
installed=()
for p in "${pkgs[@]}"; do
    dpkg -s "$p" >/dev/null 2>&1 && installed+=("$p")
done
[ ${#installed[@]} -gt 0 ] && "${APT[@]}" purge -y "${installed[@]}"
"${APT[@]}" autoremove --purge -y
rm -f /tmp/live-packages-remove

echo "[installed] Removing live leftovers..."
rm -rf /etc/live /lib/live /usr/lib/live /etc/casper* /lib/casper /usr/lib/casper /usr/share/casper
# The "Install Sai" launcher only makes sense in the live session
rm -f /etc/xdg/autostart/sai-install-mode.desktop \
      /usr/share/applications/live-installer.desktop \
      /etc/skel/Desktop/live-installer.desktop

# Root has no password; logins go through the cloud-init user + sudo
passwd -dl root >/dev/null

# Show the user list on the LightDM greeter (the installer does the same)
[ -f /etc/lightdm/lightdm.conf ] && \
    sed -i -r 's/^#?(greeter-hide-users)\s*=.*/\1=false/' /etc/lightdm/lightdm.conf

echo "[installed] done."
