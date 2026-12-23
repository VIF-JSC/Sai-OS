#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Install sai-pqc packages (if staged or provided via URL) and enforce hybrid PQC defaults.
set -e
export DEBIAN_FRONTEND=noninteractive
APT=(apt-get -o DPkg::Lock::Timeout=600)

echo "[pqc] Ensuring OpenSSL drop-in inclusion..."
mkdir -p /etc/ssl/openssl.conf.d /var/lib/sai/pqc/backups
if [ -f /etc/ssl/openssl.cnf ] && ! grep -qF '.include /etc/ssl/openssl.conf.d' /etc/ssl/openssl.cnf; then
    printf '\n# BEGIN SAI-PQC\n.include /etc/ssl/openssl.conf.d\n# END SAI-PQC\n' >> /etc/ssl/openssl.cnf
fi

# Install staged local .deb artifacts from /tmp/sai-pqc-debs if supplied by builder/rootfs.sh
if compgen -G '/tmp/sai-pqc-debs/*.deb' >/dev/null; then
    echo "[pqc] Installing staged sai-pqc Debian packages..."
    "${APT[@]}" install -y /tmp/sai-pqc-debs/*.deb
    rm -rf /tmp/sai-pqc-debs
elif [ -n "${SAI_PQC_DEB_URL:-}" ]; then
    echo "[pqc] Downloading sai-pqc package from $SAI_PQC_DEB_URL..."
    TMP_DEB=/tmp/sai-pqc.deb
    if wget --tries=3 --timeout=60 -q -O "$TMP_DEB" "$SAI_PQC_DEB_URL" && file "$TMP_DEB" | grep -qi 'Debian binary package'; then
        "${APT[@]}" install -y "$TMP_DEB"
    else
        echo "[pqc] WARNING: Could not download $SAI_PQC_DEB_URL — retaining overlay configs only." >&2
    fi
    rm -f "$TMP_DEB"
else
    echo "[pqc] No staged sai-pqc .deb found (set SAI_PQC_DEB_DIR or SAI_PQC_DEB_URL to bundle binaries); overlay policies remain active."
fi

if command -v sai-pqc >/dev/null 2>&1; then
    sai-pqc apply --profile hybrid-default --offline-rootfs
fi

# Build-time verification assertions against OpenSSL 3.5+ (Debian 13 Trixie base)
echo "[pqc] Verifying OpenSSL ML-KEM / ML-DSA support..."
openssl list -tls-groups | grep -q 'X25519MLKEM768' || {
    echo "[pqc] ERROR: X25519MLKEM768 missing in OpenSSL TLS groups!" >&2
    exit 1
}
openssl list -signature-algorithms | grep -q 'ML-DSA-65' || {
    echo "[pqc] ERROR: ML-DSA-65 missing in OpenSSL signature algorithms!" >&2
    exit 1
}

if command -v ssh >/dev/null 2>&1; then
    ssh -Q kex | grep -q 'mlkem768x25519-sha256' || {
        echo "[pqc] ERROR: mlkem768x25519-sha256 missing in OpenSSH KEX!" >&2
        exit 1
    }
fi

test -f /etc/ssl/openssl.conf.d/90-sai-pqc.conf
test -f /etc/firefox/policies/policies.json
echo "[pqc] done."
