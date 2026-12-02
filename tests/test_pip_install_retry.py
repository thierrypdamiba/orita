"""Task 2831. Kwaku-Ananse's fix: dawn-run (run 46834111369, job the-seam-oath)
failed a plain `pip install 'arcade-mcp-server>=1.17.0,<2.0.0'` with a
ResolutionImpossible error naming arcade-serve as having "no matching
distributions available" -- a transient PyPI index propagation lag right
after arcade-mcp-server 1.34.2 tightened its own arcade-serve bound, not a
real pin problem (the identical command, run fresh minutes later with no
code change, installed clean: arcade-mcp-server 1.34.2 + arcade-serve
3.8.0). tools/pip_install_retry.sh wraps every CI pip-install step in one
small backoff-and-retry loop instead of five bare commands each able to
drift out of sync with the fix. This proves the script's shape without
touching the network -- a real install belongs to CI's own live run.
"""
import os
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "tools", "pip_install_retry.sh")
WORKFLOWS_DIR = os.path.join(ROOT, ".github", "workflows")
_CALLING_WORKFLOWS = ["dawn-run.yml", "seam-scan.yml", "oracle-cadence.yml"]


class PipInstallRetryScriptCase(unittest.TestCase):
    def setUp(self):
        with open(SCRIPT) as f:
            self.body = f.read()

    def test_script_exists_and_is_executable(self):
        self.assertTrue(os.path.isfile(SCRIPT))
        self.assertTrue(os.access(SCRIPT, os.X_OK), "tools/pip_install_retry.sh must be chmod +x")

    def test_bash_syntax_is_valid(self):
        result = subprocess.run(["bash", "-n", SCRIPT], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_set_euo_pipefail(self):
        self.assertIn("set -euo pipefail", self.body)

    def test_retries_more_than_once(self):
        self.assertIn("max_attempts=3", self.body)

    def test_backs_off_between_attempts(self):
        self.assertIn("sleep", self.body)

    def test_never_runs_anything_destructive(self):
        for bad in ["rm -rf", "git push", "git commit", "git reset --hard"]:
            self.assertNotIn(bad, self.body)

    def test_rejects_no_arguments(self):
        result = subprocess.run(["bash", SCRIPT], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)

    def test_succeeds_immediately_on_a_true_passthrough(self):
        # Exercises the real control flow (loop, early exit on success) with
        # a stand-in command instead of hitting the network: a script that
        # always succeeds should return 0 without ever reaching the retry
        # branch (PATH-shadow `pip` with `true` for this one invocation).
        bin_dir = os.path.join(ROOT, "tests", "_fixtures_pip_install_retry_bin")
        os.makedirs(bin_dir, exist_ok=True)
        fake_pip = os.path.join(bin_dir, "pip")
        with open(fake_pip, "w") as f:
            f.write("#!/usr/bin/env bash\nexit 0\n")
        os.chmod(fake_pip, 0o755)
        try:
            env = dict(os.environ)
            env["PATH"] = bin_dir + os.pathsep + env["PATH"]
            result = subprocess.run(
                ["bash", SCRIPT, "anything"], capture_output=True, text=True, env=env, timeout=10
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("retrying in", result.stderr)
        finally:
            os.remove(fake_pip)
            os.rmdir(bin_dir)


class PipInstallRetryWiringCase(unittest.TestCase):
    def test_every_ci_pip_install_step_goes_through_the_script(self):
        for name in _CALLING_WORKFLOWS:
            path = os.path.join(WORKFLOWS_DIR, name)
            with open(path) as f:
                body = f.read()
            self.assertNotIn(
                "run: pip install",
                body,
                f"{name} calls pip install directly -- route it through "
                "tools/pip_install_retry.sh so a transient PyPI resolver "
                "flake doesn't fail the job outright",
            )
            self.assertIn(
                "tools/pip_install_retry.sh",
                body,
                f"{name} should install its pip dependencies via tools/pip_install_retry.sh",
            )


if __name__ == "__main__":
    unittest.main()
