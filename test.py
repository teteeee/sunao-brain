"""Offline tests in a disposable home. No real Codex history or live model."""

import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

src = Path(__file__).resolve().parent


class BrainTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.env = dict(os.environ, HOME=str(self.home))
        self.root = self.home / ".codex" / "sunao-brain"
        self.agents = self.root.parent / "AGENTS.md"
        self.agents.parent.mkdir()
        self.agents.write_text("Original instructions\n")
        self.install()
        self.args = [
            "preferences",
            "format",
            "VERIFIED",
            "user",
            "Use short summaries",
            "--signal",
            "preference",
        ]

    def install(self, *args):
        subprocess.run(
            [sys.executable, src / "install.py", *args],
            env=self.env,
            check=True,
            capture_output=True,
        )

    def cli(self, *args, fail=False):
        p = subprocess.run(
            [self.root / "brain", *args],
            cwd=self.home,
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode != 0, fail, p.stderr)
        return p.stdout

    def preview(self, *args):
        return json.loads(self.cli("propose", *args))["preview"]

    def save(self, *args):
        receipt = self.preview(*args)
        self.cli("reflect", *args, "--approved", receipt)

    def test_install(self):
        before = self.agents.read_bytes()
        self.install()
        self.assertEqual(before, self.agents.read_bytes())
        self.assertEqual(before.count(b"sunao-brain:start"), 1)
        self.install("--disable")
        self.assertNotIn("sunao-brain:start", self.agents.read_text())
        self.assertTrue(self.agents.read_text().startswith("Original instructions"))

    def test_no_consent(self):
        receipt = self.preview(*self.args)
        self.cli("reflect", *self.args, fail=True)
        changed = self.args.copy()
        changed[4] = "Long summaries"
        self.cli("reflect", *changed, "--approved", receipt, fail=True)
        self.cli(
            "--scope", "global", "reflect", *self.args, "--approved", receipt, fail=True
        )
        self.assertFalse((self.root / "preferences").exists())
        self.assertNotIn("summaries", self.cli("recall"))

    def test_policy(self):
        for signal in ["one-off", "temporary", "sensitive", "inferred", "repeated"]:
            self.assertIn("SKIP", self.cli("propose", *self.args[:-1], signal))
        for signal in [
            "decision",
            "principle",
            "preference",
            "correction",
            "explicit",
            "repeated",
        ]:
            self.assertIn(
                "ASK", self.cli("propose", *self.args[:-1], signal, "--count", "2")
            )
        self.cli(
            "propose",
            *self.args[:4],
            "password=example",
            "--signal",
            "explicit",
            fail=True
        )

    def test_updates(self):
        self.save(*self.args)
        self.assertIn("SKIP", self.cli("propose", *self.args))
        self.assertNotIn("summaries", self.cli("--scope", "other", "recall"))
        updated = self.args.copy() + ["--replace"]
        updated[4] = "Use concise tables"
        receipt = self.preview(*updated)
        self.save(*updated)
        version = self.cli("history", "preferences", "format").split()[0]
        self.cli("archive", "preferences", "format")
        self.cli("reflect", *updated, "--approved", receipt, fail=True)
        self.cli("restore", "preferences", "format", version)
        self.assertIn("short summaries", self.cli("recall"))

    def test_versions(self):
        self.save(*self.args)
        p = next((self.root / "preferences").glob("*.md"))
        header, body = p.read_text().split("\n", 1)
        m = json.loads(header[5:-4])
        self.assertEqual(m.pop("schema"), 2)

        def write():
            p.write_text("<!-- " + json.dumps(m) + " -->\n" + body)

        write()
        self.assertIn("summaries", self.cli("recall"))
        m["expires"] = "2000-01-01"
        write()
        self.assertNotIn("summaries", self.cli("recall"))
        self.assertIn("EXPIRED", self.cli("meditate"))
        m["schema"] = 999
        write()
        self.cli("recall", fail=True)

    def test_history(self):
        sessions = self.root.parent / "sessions"
        sessions.mkdir()
        (sessions / "demo.jsonl").write_text(
            "\n".join(
                json.dumps(
                    dict(
                        type="response_item",
                        payload=dict(role=role, content=[dict(text=text)]),
                    )
                )
                for role, text in [
                    ("user", "毎回テスト"),
                    ("assistant", "毎回失敗"),
                    ("user", "毎回password"),
                ]
            )
        )
        out = self.cli("ruminate", "毎回")
        self.assertIn("毎回テスト", out)
        self.assertNotIn("失敗", out)
        self.assertNotIn("password", out)


if __name__ == "__main__":
    unittest.main()
