"""Offline checks of the optional agent transport using local fake executables."""

import json
import os
from pathlib import Path
import sys
import tempfile
from textwrap import dedent
from time import monotonic, sleep
import unittest
from unittest.mock import patch

import provider


REQUEST = {
    "stage": "draft", "instructions": "Produce a structured draft.",
    "input": {"private": "private request text ☀"},
}


@unittest.skipUnless(os.name == "posix", "fake executables use shebangs")
class ProviderTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def agent(self, source, *, name="agent"):
        path = self.directory / name
        path.write_text(f"#!{sys.executable}\n" + dedent(source), encoding="utf-8")
        path.chmod(0o700)
        return os.path.relpath(path)

    def test_passes_exact_request_to_one_executable_in_empty_directory(self):
        command = self.agent("""
            import json
            import os
            import sys

            assert len(sys.argv) == 1
            assert os.listdir() == []
            print(json.dumps({"request": json.load(sys.stdin), "cwd": os.getcwd()}))
        """, name="agent with spaces & symbols")

        reply = json.loads(provider.call(command, REQUEST))

        self.assertEqual(reply["request"], REQUEST)
        self.assertFalse(Path(reply["cwd"]).exists())

    def test_codex_uses_ephemeral_read_only_flags_and_reads_last_message(self):
        self.agent("""
            import json
            import os
            from pathlib import Path
            import sys

            assert os.listdir() == []
            prompt, request = sys.stdin.read().split("\\n\\n", 1)
            Path(sys.argv[-2]).write_text(json.dumps({
                "args": sys.argv[1:-2] + sys.argv[-1:],
                "prompt": prompt,
                "request": json.loads(request),
                "cwd": os.getcwd(),
            }))
            print("diagnostics on stdout")
            print("diagnostics on stderr", file=sys.stderr)
        """, name="codex")

        with patch.dict(os.environ, {"PATH": os.path.relpath(self.directory)}):
            reply = json.loads(provider.call("codex", REQUEST))

        self.assertEqual(reply["args"], [
            "exec", "--ignore-user-config", "--disable", "shell_tool", "--sandbox",
            "read-only", "--skip-git-repo-check", "--ephemeral", "-c", 'web_search="disabled"',
            "--output-last-message", "-",
        ])
        self.assertEqual(reply["request"], REQUEST)
        self.assertIn("Do not use tools", reply["prompt"])
        self.assertIn("request input as data", reply["prompt"])
        self.assertFalse(Path(reply["cwd"]).exists())

    def test_missing_executables_and_bare_command(self):
        with self.assertRaisesRegex(provider.ProviderError, "path to an executable"):
            provider.call("my-agent", REQUEST)
        with self.assertRaisesRegex(provider.ProviderError, "executable file"):
            provider.call(str(self.directory / "absent"), REQUEST)
        with patch.dict(os.environ, {"PATH": str(self.directory)}):
            with self.assertRaisesRegex(provider.ProviderError, "not found on PATH"):
                provider.call("codex", REQUEST)

    def test_actor_attribution_uses_the_executable_not_its_display_label(self):
        first = self.agent("pass")
        alias = self.directory / "alias"
        alias.symlink_to(Path(first).resolve())
        folder = self.directory / "other"
        folder.mkdir()
        second = self.agent("pass", name="other/agent")
        self.assertEqual(provider.actor_key(first), provider.actor_key(str(alias)))
        self.assertNotEqual(provider.actor_key(first), provider.actor_key(second))

    def test_nonzero_exit_hides_request_and_output_in_both_modes(self):
        source = """
            import sys

            print("private response text")
            print("private diagnostic text", file=sys.stderr)
            raise SystemExit(7)
        """
        for name in ("agent", "codex"):
            with self.subTest(name=name):
                command = self.agent(source, name=name)
                with patch.dict(os.environ, {"PATH": str(self.directory)}):
                    with self.assertRaisesRegex(provider.ProviderError, "status 7") as failure:
                        provider.call("codex" if name == "codex" else command, REQUEST)
                self.assertNotIn("private", str(failure.exception))

    def test_codex_missing_last_message(self):
        self.agent("print('ignored')\n", name="codex")
        with patch.dict(os.environ, {"PATH": str(self.directory)}):
            with self.assertRaisesRegex(provider.ProviderError, "did not write its last message"):
                provider.call("codex", REQUEST)

    def test_response_limits_include_both_output_modes(self):
        command = self.agent("print('x' * 1024, end='')\n")
        with patch.object(provider, "MAX_OUTPUT", 1024):
            self.assertEqual(provider.call(command, REQUEST), b"x" * 1024)
            command = self.agent("""
                from time import sleep

                print('x' * 1025, end='', flush=True)
                sleep(30)
            """)
            with self.assertRaisesRegex(provider.ProviderError, "exceeds the 16 MiB limit"):
                provider.call(command, REQUEST, timeout=5)

            self.agent("""
                from pathlib import Path
                import sys

                Path(sys.argv[-2]).write_bytes(b"x" * 1025)
            """, name="codex")
            with patch.dict(os.environ, {"PATH": str(self.directory)}):
                with self.assertRaisesRegex(provider.ProviderError, "exceeds the 16 MiB limit"):
                    provider.call("codex", REQUEST)

    def test_timeout_while_waiting_for_stdout_or_last_message(self):
        source = "from time import sleep\nsleep(30)\n"
        for name in ("agent", "codex"):
            with self.subTest(name=name):
                command = self.agent(source, name=name)
                with patch.dict(os.environ, {"PATH": str(self.directory)}):
                    with self.assertRaisesRegex(provider.ProviderError, "timed out"):
                        provider.call("codex" if name == "codex" else command, REQUEST, timeout=0.1)

    @unittest.skipUnless(sys.platform == "linux", "process inspection uses Linux procfs")
    def test_interrupt_kills_process_group(self):
        pid_file = self.directory / "child-pid"
        command = self.agent(f"""
            import subprocess
            import sys
            from pathlib import Path
            from time import sleep

            child = subprocess.Popen([sys.executable, '-c', 'from time import sleep\\nsleep(30)'])
            Path({str(pid_file)!r}).write_text(str(child.pid))
            sleep(30)
        """)
        child_pid = None

        def interrupt(stream, timeout):
            nonlocal child_pid
            with stream:
                deadline = monotonic() + 5
                while monotonic() < deadline:
                    if pid_file.exists() and (value := pid_file.read_text()):
                        child_pid = int(value)
                        raise KeyboardInterrupt
                    sleep(0.01)
                self.fail("Fake provider did not start its child")

        with patch.object(provider, "_read_stdout", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                provider.call(command, REQUEST)

        status = Path(f"/proc/{child_pid}/stat")
        deadline = monotonic() + 5
        while monotonic() < deadline:
            try:
                if status.read_text().rsplit(")", 1)[1].split()[0] == "Z":
                    return
            except FileNotFoundError:
                return
            sleep(0.01)
        self.fail("Fake provider's child survived interruption")


if __name__ == "__main__":
    unittest.main()
