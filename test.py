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
        self.assertEqual(m.pop("schema"), 3)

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

    def store(self, scope, key, body, *tags):
        spec = ["knowledge", key, "VERIFIED", "fixture", body, "--signal", "explicit"]
        for tag in tags:
            spec.extend(["--tag", tag])
        preview = json.loads(self.cli(*scope, "propose", *spec))
        self.cli(*scope, "reflect", *spec, "--approved", preview["preview"])
        return preview

    def test_routes(self):
        shared = ["--shared"]
        project = ["--scope", "beta"]
        self.store(
            ["--scope", "alpha"], "npc", "Private mesh dimensions", "3d-modeling"
        )
        self.store(project, "skin", "Local costume", "3d-modeling")
        self.store(["--scope", "global"], "format", "Always include mesh statistics")
        self.store(shared, "shading", "Check mesh normals")
        self.store(shared, "physics", "Collision budget", "game-development")
        self.store(shared, "stocks", "Unrelated forecast", "finance")
        self.store(shared, "photos", "Input lighting", "image-generation")
        out = self.cli(*project, "recall", "画像から３Ｄゲームを作る")
        for t in ["Local costume", "Check mesh", "Collision budget", "Input lighting"]:
            self.assertIn(t, out)
        for t in ["Private mesh", "forecast", "statistics"]:
            self.assertNotIn(t, out)
        out = self.cli(*project, "recall", "Unity")
        self.assertIn("Collision budget", out)
        self.assertNotIn("Local costume", out)
        self.assertNotIn("Check mesh", out)
        out = self.cli(*project, "recall", "mesh")
        self.assertIn("statistics", out)
        self.assertNotIn("Private mesh", out)
        self.assertNotIn("Collision budget", out)
        self.assertNotIn("Check mesh", self.cli(*project, "recall"))
        self.assertNotIn(
            "Check mesh", self.cli(*project, "recall", "Blender", "--strict")
        )
        self.assertNotIn(
            "Check mesh", self.cli(*project, "recall", "mesh", "--tag", "finance")
        )

    def test_consent_tags(self):
        spec = [*self.args, "--tag", "rendering"]
        receipt = json.loads(self.cli("--shared", "propose", *spec))["preview"]
        self.cli(
            "--shared",
            "reflect",
            *spec,
            "--tag",
            "finance",
            "--approved",
            receipt,
            fail=True
        )
        self.cli("reflect", *spec, "--approved", receipt, fail=True)
        self.cli("--shared", "propose", *self.args, fail=True)
        self.cli("--shared", "propose", *self.args, "--tag", "../bad", fail=True)
        self.cli("--shared", "reflect", *spec, "--approved", receipt)
        self.assertIn("short summaries", self.cli("recall", "--tag", "rendering"))

    def test_priorities_and_working_memory(self):
        note = self.store(["--shared"], "combo", "Blender game asset checklist")
        self.assertEqual(note["domains"], ["3d-modeling", "game-development"])
        self.store(["--shared"], "uv", "Inspect seams", "3d-modeling")
        self.assertIn(
            "Inspect seams",
            self.cli(
                "recall", "--focus", "seams", "--tag", "3d-modeling", "--limit", "1"
            ),
        )
        self.assertNotIn(
            "Inspect seams",
            self.cli("recall", "--tag", "3d-modeling", "--budget", "10"),
        )
        self.assertIn("checklist", self.cli("recall", "ゲーム"))
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.cli("recall", "--focus", "Blender")
        self.assertEqual(
            before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        )
        self.assertNotIn("Inspect seams", (self.root / ".headers-v3.json").read_text())

    def test_legacy_v2(self):
        self.save(*self.args)
        p = next((self.root / "preferences").glob("*.md"))
        header, body = p.read_text().split("\n", 1)
        m = json.loads(header[5:-4])
        m["schema"] = 2
        del m["domains"]
        p.write_text("<!-- " + json.dumps(m) + " -->\n" + body)
        self.assertIn("summaries", self.cli("recall", "summaries"))
        self.assertNotIn(
            "summaries", self.cli("--scope", "other", "recall", "summaries")
        )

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
