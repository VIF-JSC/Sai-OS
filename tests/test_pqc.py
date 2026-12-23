"""Static regression checks for Sai OS Post-Quantum Cryptography integration."""

from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
RFS = ROOT / "os/rootfs"


class PqcIntegrationTests(unittest.TestCase):
    def test_pqc_doc_present(self):
        doc = ROOT / "docs/PQC.md"
        self.assertTrue(doc.is_file())
        self.assertGreater(doc.stat().st_size, 200)

    def test_provisioner_and_migration_executable(self):
        for p in [
            ROOT / "os/provision.d/75-pqc.sh",
            RFS / "usr/share/sai/migrations/10-enable-pqc.sh",
        ]:
            self.assertTrue(p.is_file(), f"missing {p}")
            self.assertTrue(p.stat().st_mode & 0o111, f"{p.name} must be executable")

    def test_openssl_dropin_mitigates_cve_2026_2673(self):
        conf = (RFS / "etc/ssl/openssl.conf.d/90-sai-pqc.conf").read_text()
        self.assertIn("*X25519MLKEM768:", conf)
        self.assertIn(" / ?X25519:", conf)
        self.assertNotIn("DEFAULT", conf)

    def test_openssh_dropins_prioritize_mlkem(self):
        for rel in [
            "etc/ssh/ssh_config.d/90-sai-pqc.conf",
            "etc/ssh/sshd_config.d/90-sai-pqc.conf",
        ]:
            txt = (RFS / rel).read_text()
            self.assertIn("KexAlgorithms mlkem768x25519-sha256", txt)

    def test_firefox_policy_preserves_sai_defaults_and_enables_pqc(self):
        data = json.loads((RFS / "etc/firefox/policies/policies.json").read_text())
        policies = data["policies"]
        self.assertTrue(policies["PostQuantumKeyAgreementEnabled"])
        self.assertTrue(policies["DisableTelemetry"])
        self.assertEqual(policies["Homepage"]["URL"], "https://sai.internal/")

    def test_pqc_check_timer_enabled(self):
        link = RFS / "etc/systemd/system/timers.target.wants/sai-pqc-check.timer"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "/usr/lib/systemd/system/sai-pqc-check.timer")
        self.assertTrue((RFS / "usr/lib/systemd/system/sai-pqc-check.timer").is_file())

    def test_desktop_entry_and_nemo_actions_present(self):
        desktop = (RFS / "usr/share/applications/sai-pqc.desktop").read_text()
        self.assertIn("Name[vi]=", desktop)
        self.assertIn("Exec=/usr/bin/sai-pqc-gui", desktop)
        self.assertTrue((RFS / "usr/share/nemo/actions/sai-pqc-sign.nemo_action").is_file())
        self.assertTrue((RFS / "usr/share/nemo/actions/sai-pqc-verify.nemo_action").is_file())


if __name__ == "__main__":
    unittest.main()
