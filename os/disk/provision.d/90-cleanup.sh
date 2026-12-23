#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Make the image generic: every VM created from it must get its own identity.
set -e
export DEBIAN_FRONTEND=noninteractive

echo "[cleanup] Regenerating the initramfs without live-boot..."
update-initramfs -u -k all

echo "[cleanup] Removing per-machine identity..."
# Empty (not missing) machine-id: systemd generates a fresh one on first boot
: > /etc/machine-id
mkdir -p /var/lib/dbus && ln -sf /etc/machine-id /var/lib/dbus/machine-id
rm -f /etc/ssh/ssh_host_*
cloud-init clean --logs >/dev/null 2>&1 || true
rm -rf /var/lib/cloud/*
rm -rf /var/log/journal/* /var/lib/systemd/random-seed
find /var/log -type f \( -name '*.log' -o -name '*.gz' -o -name '*.[0-9]' \) -delete
echo sai > /etc/hostname

apt-get -o DPkg::Lock::Timeout=600 clean
rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*
echo "[cleanup] done."
