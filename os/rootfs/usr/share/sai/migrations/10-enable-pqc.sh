#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# 10-enable-pqc.sh — Idempotently apply Sai hybrid PQC defaults on existing fleets.
set -e

mkdir -p /etc/ssl/openssl.conf.d /var/lib/sai/pqc/backups

if [ -f /etc/ssl/openssl.cnf ] && ! grep -qF '.include /etc/ssl/openssl.conf.d' /etc/ssl/openssl.cnf; then
    printf '\n# BEGIN SAI-PQC\n.include /etc/ssl/openssl.conf.d\n# END SAI-PQC\n' >> /etc/ssl/openssl.cnf
fi

if command -v sai-pqc >/dev/null 2>&1; then
    sai-pqc apply --profile hybrid-default
fi

if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
    systemctl daemon-reload >/dev/null 2>&1 || true
    systemctl enable --now sai-pqc-check.timer >/dev/null 2>&1 || true
fi
