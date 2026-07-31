#!/usr/bin/env python3
"""TDD test suite to verify connection and integrity of the GitHub eletest001 repository."""

import os
import subprocess
import unittest


class TestGitHubConnection(unittest.TestCase):
  """Test cases for verifying local and remote Git connection to eletest001."""

  def setUp(self):
    self.repo_dir = "/usr/local/google/home/jackyt/eleproject/eletest001"
    self.target_url_fragment = "github.com/codewaring/eletest001"

  def test_01_directory_exists_and_is_git_repo(self):
    """Test that the repo directory exists and contains a valid .git folder."""
    self.assertTrue(
        os.path.isdir(self.repo_dir),
        f"Directory {self.repo_dir} does not exist.",
    )
    git_dir = os.path.join(self.repo_dir, ".git")
    self.assertTrue(
        os.path.isdir(git_dir),
        f"Not a git repository: {self.repo_dir}",
    )

  def test_02_remote_origin_url(self):
    """Test that origin remote URL points to github.com/codewaring/eletest001."""
    result = subprocess.run(
        ["git", "-C", self.repo_dir, "remote", "get-url", "origin"],
        capture_output=True,
        text=True,
        check=False,
    )
    self.assertEqual(
        result.returncode,
        0,
        f"Failed to get origin URL: {result.stderr}",
    )
    url = result.stdout.strip()
    self.assertIn(
        self.target_url_fragment,
        url,
        (
            f"Remote origin URL '{url}' does not match target"
            f" '{self.target_url_fragment}'"
        ),
    )

  def test_03_remote_connectivity_and_refs(self):
    """Test network connectivity to GitHub repo by checking remote refs using git ls-remote."""
    result = subprocess.run(
        [
            "git",
            "-C",
            self.repo_dir,
            "ls-remote",
            "--exit-code",
            "origin",
            "HEAD",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    self.assertEqual(
        result.returncode,
        0,
        f"Failed to connect to GitHub remote 'origin': {result.stderr}",
    )
    self.assertIn(
        "HEAD",
        result.stdout,
        "Could not fetch HEAD ref from remote origin.",
    )


if __name__ == "__main__":
  unittest.main(verbosity=2)
