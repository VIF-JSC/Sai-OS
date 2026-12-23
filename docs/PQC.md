# Post-Quantum Cryptography (PQC) in Sai OS

Sai OS provides post-quantum cryptographic defaults out of the box on top of its **Debian 13 "Trixie"** (`OpenSSL 3.5+`) foundation, paired with the **`sai-pqc`** management suite (`sai-pqc`, `sai-pqcd`, `sai-pqc-gui`).

## 1. What Is Quantum-Safe vs. Classical Today

Sai OS cleanly separates **Key Exchange (Confidentiality)** from **Identity / Authentication (Signatures)** so users and administrators always know what is protected:

| Subsystem | Protection Today | Mechanism & Config Path |
|---|---|---|
| **TLS 1.3 (OpenSSL `libssl`)** | Hybrid PQC Key Exchange (`X25519MLKEM768` / NIST FIPS 203) | `/etc/ssl/openssl.conf.d/90-sai-pqc.conf` (explicit `/` tuple syntax mitigating `CVE-2026-2673`) |
| **Web Browsers (Firefox & Chromium)** | Hybrid PQC Key Exchange (`X25519MLKEM768`) | `/etc/firefox/policies/policies.json` and `/etc/chromium/policies/managed/90-sai-pqc.json` (`PostQuantumKeyAgreementEnabled: true`) |
| **OpenSSH Client & Server** | Hybrid PQC Key Exchange (`mlkem768x25519-sha256` with `sntrup761` fallback) | `/etc/ssh/ssh_config.d/90-sai-pqc.conf` & `/etc/ssh/sshd_config.d/90-sai-pqc.conf` |
| **OpenSSH Host & User Auth Keys** | Classical (`ssh-ed25519` / ECDSA / RSA) | Upstream OpenSSH does not yet standardize post-quantum host/user key types. |
| **Document & Release Signing** | Post-Quantum `ML-DSA-65` (NIST FIPS 204) | Detached `.saipqc.sig` envelopes signed/verified via Nemo right-click actions or `sai-pqc sign` / `verify`. |
| **Internal PKI (`*.sai.internal`)** | Post-Quantum `ML-DSA-65` Root CA & Leaf Certs | `sai-pqc ca init|issue|serve` (includes an embedded RFC 8555 ACME responder). |

## 2. Desktop GUI & File Manager Actions

Open **Menu → Administration → Post-Quantum Security** (*Bảo mật hậu lượng tử*, `sai-pqc-gui`) to:
- View per-subsystem readiness and run an offline `X25519MLKEM768` + `ML-DSA-65` loopback handshake check.
- Toggle **Middlebox Compatibility Mode** (`classical-compat`) if a legacy corporate firewall or Wi-Fi portal drops larger ~1.2 KB TLS `ClientHello` packets.
- Sign or verify any file directly from **Nemo** right-click actions (**Sign with ML-DSA-65 (Sai PQC)** / **Verify ML-DSA-65 Signature (Sai PQC)**), producing a detached `<filename>.saipqc.sig` metadata + signature file.
- Initialize an internal `ML-DSA-65` Certificate Authority and issue `*.sai.internal` certificates.

All privileged changes go over System D-Bus (`org.saios.Pqc1`) to `sai-pqcd` gated by **Polkit** (`org.saios.pqc.policy`), keeping snapshots in `/var/lib/sai/pqc/backups/` for one-click rollback.

## 3. Compliance Monitoring & Fleet Rollout

- **Daily Timer:** `sai-pqc-check.timer` triggers `sai-pqc check` daily and writes `/var/lib/sai/pqc-status.json`.
- **Fleet Migration:** Existing Sai OS installations receive PQC defaults idempotently via `/usr/share/sai/migrations/10-enable-pqc.sh` during `sai-update` (protected by Timeshift pre-update snapshots).
- **ISO Build Integration:** Build the `.deb` packages in the `sai-pqc` project (`bash packaging/deb/build-deb.sh`) and pass `SAI_PQC_DEB_DIR=/path/to/sai-pqc/dist` when running `sudo ./saibuild` so `os/provision.d/75-pqc.sh` installs `sai-pqc-core` and `sai-pqc-gui` into the rootfs.
