import os
import hashlib
import unittest

class TestBackupIntegrity(unittest.TestCase):
    """Test suite to verify local and git backup artifact integrity."""

    def setUp(self):
        self.repo_sdd_path = "/usr/local/google/home/jackyt/eleproject/eletest001/SDD.md"
        self.local_backup_path = "/usr/local/google/home/jackyt/eleproject/sdd/backups/20260730_sdd_v18_release/SDD_v18_backup.md"
        self.local_v18_backup_path = "/usr/local/google/home/jackyt/eleproject/sdd/backups/20260730_sdd_v18_release/Enterprise_Agentic_Solution_Design_Document_MVP1_V18_backup.md"

    def calculate_sha256(self, filepath):
        hasher = hashlib.sha256()
        with open(filepath, 'rb') as f:
            buf = f.read()
            hasher.update(buf)
        return hasher.hexdigest()

    def test_repo_sdd_exists_and_valid(self):
        """Verify SDD.md in repository exists and is non-empty."""
        self.assertTrue(os.path.exists(self.repo_sdd_path), f"Repo SDD missing: {self.repo_sdd_path}")
        size = os.path.getsize(self.repo_sdd_path)
        self.assertGreater(size, 15000, f"SDD.md size too small: {size} bytes")

    def test_local_backups_exist_and_match_hash(self):
        """Verify local backup files exist and match repo SDD.md SHA256 checksum exactly."""
        self.assertTrue(os.path.exists(self.local_backup_path), f"Backup missing: {self.local_backup_path}")
        self.assertTrue(os.path.exists(self.local_v18_backup_path), f"Backup missing: {self.local_v18_backup_path}")

        repo_hash = self.calculate_sha256(self.repo_sdd_path)
        backup_hash = self.calculate_sha256(self.local_backup_path)
        v18_backup_hash = self.calculate_sha256(self.local_v18_backup_path)

        self.assertEqual(repo_hash, backup_hash, f"Hash mismatch between repo SDD and backup: {repo_hash} != {backup_hash}")
        self.assertEqual(repo_hash, v18_backup_hash, f"Hash mismatch between repo SDD and V18 backup: {repo_hash} != {v18_backup_hash}")

    def test_sdd_metadata_content(self):
        """Verify SDD.md contains V18.0 title and key section headers."""
        with open(self.repo_sdd_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("Version 18.0", content)
        self.assertIn("Gemini Enterprise A2A Integration", content)
        self.assertIn("Check-Policy-First", content)

if __name__ == "__main__":
    unittest.main()
