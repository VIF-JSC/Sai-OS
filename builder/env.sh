#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Sai build settings. Every value can be overridden via the environment.
# shellcheck disable=SC2034  # variables here are used by builder/*.sh after sourcing

# --- Product ---
SAI_VERSION="${SAI_VERSION:-1.0.0}"
SAI_NAME="Sai"

# --- Base ISO: LMDE (Linux Mint Debian Edition, Debian 13 Trixie) ---
BASE_VERSION="${BASE_VERSION:-7}"
BASE_EDITION="${BASE_EDITION:-cinnamon}"
BASE_ISO_FILE="lmde-${BASE_VERSION}-${BASE_EDITION}-64bit.iso"
BASE_ISO_URL="https://mirrors.kernel.org/linuxmint/debian/${BASE_ISO_FILE}"

# --- apt mirror inside the chroot (empty = keep deb.debian.org) ---
# Example for Vietnam: APT_MIRROR=http://mirror.bizflycloud.vn/debian
APT_MIRROR="${APT_MIRROR:-}"

# --- Optional components ---
SAI_WPS="${SAI_WPS:-1}"          # 0 = skip WPS Office (keep LMDE's LibreOffice)
WPS_DEB_URL="${WPS_DEB_URL:-}"   # alternative WPS .deb URL; empty = default in 50-office.sh
SAI_PQC_DEB_DIR="${SAI_PQC_DEB_DIR:-}"   # optional directory containing sai-pqc-*.deb packages
SAI_PQC_DEB_URL="${SAI_PQC_DEB_URL:-}"   # optional URL to download sai-pqc .deb at build time

# --- Working directories ---
WORK="${WORK:-./build}"
ISO_TREE="$WORK/iso-tree"            # ISO contents being edited
ROOTFS="$WORK/rootfs"                # filesystem being edited
CACHE_ROOTFS="$WORK/.cache/rootfs"   # pristine extraction, done once
CACHE_ISO="$WORK/.cache/iso-tree"

# --- Output ---
OUT_ISO="${OUT_ISO:-Sai-${SAI_VERSION}-amd64.iso}"
# ISO volume label: ISO 9660 allows only A-Z 0-9 _ (a hyphen triggers warnings)
ISO_LABEL="SAI"

# --- Cloud disk image (./saibuild disk) ---
# Virtual disk size; "auto" = provisioned rootfs + DISK_HEADROOM_GB, rounded up.
# The cloud flavor's disk must be at least this big; the root partition grows
# to fill a bigger disk on first boot (cloud-init growpart).
DISK_SIZE="${DISK_SIZE:-auto}"
DISK_HEADROOM_GB="${DISK_HEADROOM_GB:-4}"
# Space-separated output formats: qcow2 raw vhd vmdk
DISK_FORMATS="${DISK_FORMATS:-qcow2}"
DISK_BASENAME="${DISK_BASENAME:-Sai-${SAI_VERSION}-amd64-cloud}"
SAI_XRDP="${SAI_XRDP:-1}"        # 0 = no remote desktop (SSH + provider console only)

# --- squashfs compression: lz4 is fast for dev, xz is small for release ---
SQUASH_ARGS=(-comp lz4 -noappend)
use_release_compression() {
    SQUASH_ARGS=(-comp xz -b 1M -Xdict-size 100% -noappend)
}

# --- apt inside and outside the chroot ---
export DEBIAN_FRONTEND=noninteractive
APT=(apt-get -o DPkg::Lock::Timeout="${APT_LOCK_TIMEOUT:-600}")
