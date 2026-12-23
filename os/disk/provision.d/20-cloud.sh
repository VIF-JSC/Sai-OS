#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Cloud guest: cloud-init (SSH key, hostname, network, disk growth), SSH,
# guest agent, UEFI GRUB modules, firewall openings.
set -e
export DEBIAN_FRONTEND=noninteractive
APT=(apt-get -o DPkg::Lock::Timeout=600)

if [ -n "${APT_MIRROR:-}" ]; then
    sed -i "s|https\?://deb.debian.org/debian|$APT_MIRROR|g" \
        /etc/apt/sources.list /etc/apt/sources.list.d/*.list 2>/dev/null || true
fi

echo "[cloud] Installing cloud guest packages..."
"${APT[@]}" update
# grub-efi-amd64-bin sits next to grub-pc (no conflict): BIOS + UEFI from one image
"${APT[@]}" install -y \
    cloud-init cloud-guest-utils qemu-guest-agent openssh-server \
    grub-pc grub-efi-amd64-bin

# cloud-init enables its own units on install
systemctl enable ssh.service sai-grub-boot-device.service >/dev/null

# NetworkManager owns the interfaces (cloud-init renders to it), so ifupdown's
# networking.service has nothing to do — and it closes a boot ordering cycle:
#   cloud-init-network → networking → network-pre → dkms → basic → sysinit → cloud-init-network
# systemd then drops a random job from the cycle, often cloud-init-network,
# and the VM comes up without the SSH key from the cloud panel.
systemctl disable networking.service >/dev/null 2>&1 || true

# Firewall: ufw stays on (70-security.sh) but SSH must get through. Toggle
# ENABLED off while editing so ufw writes the rule files without touching the
# build host's netfilter tables.
echo "[cloud] Opening SSH in ufw..."
sed -i 's/^ENABLED=.*/ENABLED=no/' /etc/ufw/ufw.conf
ufw allow 22/tcp comment 'SSH' >/dev/null
sed -i 's/^ENABLED=.*/ENABLED=yes/' /etc/ufw/ufw.conf
grep -q -- '--dport 22 ' /etc/ufw/user.rules || { echo "[cloud] ERROR: ufw SSH rule missing" >&2; exit 1; }

echo "[cloud] done."
