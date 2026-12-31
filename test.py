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
        self.assertEqual(m.pop("schema"), 4)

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
        self.store(
            ["--scope", "alpha"], "npc", "Private mesh dimensions", "3d-modeling"
        )
        self.store(["--scope", "beta"], "skin", "Local mesh costume", "3d-modeling")
        self.store(["--personal"], "format", "Always include mesh statistics")
        self.store(["--shared"], "shading", "Check mesh normals", "3d-modeling")
        out = self.cli("--scope", "beta", "recall", "mesh")
        self.assertIn("Local mesh", out)
        self.assertIn("statistics", out)
        self.assertNotIn("Private mesh", out)
        self.assertNotIn("Check mesh", out)
        self.assertIn(
            "Check mesh",
            self.cli("--scope", "beta", "recall", "mesh", "--tag", "3d-modeling"),
        )
        self.assertNotIn(
            "Check mesh", self.cli("recall", "collision", "--tag", "3d-modeling")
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
        note = self.store(
            ["--shared"],
            "combo",
            "Blender game asset checklist",
            "3d-modeling",
            "game-development",
        )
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
        self.assertIn(
            "checklist", self.cli("recall", "game", "--tag", "game-development")
        )
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.cli("recall", "--focus", "Blender")
        self.assertEqual(
            before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        )
        self.assertTrue((self.root / ".search-v4.sqlite").exists())

    def universal(self, key, body, *attrs):
        spec = [
            "knowledge",
            key,
            "VERIFIED",
            "fixture",
            body,
            "--summary",
            key,
            "--signal",
            "explicit",
        ]
        for attr in attrs:
            spec.extend(["--facet", attr])
        token = json.loads(self.cli("--universal", "propose", *spec))["preview"]
        self.cli("--universal", "reflect", *spec, "--approved", token)

    def test_cases(self):
        cases = json.loads((src / "cases.json").read_text())
        for note in cases["notes"]:
            self.universal(*note)
        for label, query, expected in cases["queries"]:
            with self.subTest(label=label):
                results = self.cli("--scope", "other", "find", *query)
                self.assertEqual(
                    [json.loads(r)["summary"] for r in results.splitlines()[1:]],
                    expected,
                )
        self.assertNotIn(
            "mobile", self.cli("find", "スマホ", "--expand", "軽量化", "--strict")
        )

    def test_stages(self):
        self.save(*self.args, "--summary", "Format choice")
        out = self.cli("find", "summaries")
        self.assertNotIn("short summaries", out)
        item = json.loads(out.splitlines()[1])
        uid = item["id"]
        self.assertEqual(item["layer"], "project")
        self.cli("--scope", "elsewhere", "show", uid, fail=True)
        self.assertIn("short summaries", self.cli("show", uid))
        self.assertNotIn("source", self.cli("show", uid))
        self.assertIn("source", self.cli("show", uid, "--evidence"))
        self.cli("index")
        self.assertEqual(out, self.cli("find", "summaries"))
        self.save(*self.args[:4], "New layout", "--signal", "decision", "--replace")
        self.cli("show", uid, fail=True)

    def test_exclusive_and_atomic_consent(self):
        self.cli("--session", "propose", *self.args, fail=True)
        self.cli("--personal", "--universal", "propose", *self.args, fail=True)
        self.cli("--scope", "alpha", "--personal", "propose", *self.args, fail=True)
        self.cli("--universal", "propose", *self.args, fail=True)
        self.cli("propose", *self.args, "--facet", "unknown=foo", fail=True)
        spec = self.args + ["--facet", "subject=reports", "--summary", "Format"]
        token = self.preview(*spec)
        for args in [spec + ["--facet", "action=publish"], spec[:-1] + ["Changed"]]:
            self.cli("reflect", *args, "--approved", token, fail=True)
        self.assertNotIn("summaries", self.cli("--session", "recall"))
        self.assertFalse((self.root / "preferences").exists())

    def test_facets_and_feedback(self):
        self.universal("alpha", "Print draft", "tool=press", "purpose=proof")
        self.universal("beta", "Print final", "tool=press", "purpose=delivery")
        out = self.cli("find", "--facet", "tool=press", "--facet", "purpose=proof")
        self.assertIn("alpha", out)
        self.assertNotIn("beta", out)
        first = json.loads(self.cli("find", "print").splitlines()[1])["id"]
        self.cli("feedback", first, "irrelevant")
        self.cli("index")
        self.assertNotEqual(
            first, json.loads(self.cli("find", "print").splitlines()[1])["id"]
        )
        self.cli("feedback", first, "neutral")
        self.assertEqual(
            first, json.loads(self.cli("find", "print").splitlines()[1])["id"]
        )

    def test_legacy_v3(self):
        self.store(["--shared"], "mesh", "Check normals", "3d-modeling")
        p = next((self.root / "knowledge").glob("*.md"))
        header, body = p.read_text().split("\n", 1)
        m = json.loads(header[5:-4])
        m["schema"] = 3
        for key in ("layer", "facets", "legacy_tag_gate", "summary"):
            del m[key]
        p.write_text("<!-- " + json.dumps(m) + " -->\n" + body)
        self.assertNotIn("normals", self.cli("recall", "normals"))
        result = self.cli("find", "normals", "--tag", "3d-modeling")
        uid = json.loads(result.splitlines()[1])["id"]
        self.cli("show", uid, fail=True)
        self.assertIn("Check normals", self.cli("show", uid, "--tag", "3d-modeling"))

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

    def test_scope_guards_and_summary(self):
        self.cli("--scope", "session", "propose", *self.args, fail=True)
        self.cli(
            "--universal", "propose", *self.args, "--facet", "subject=test", fail=True
        )
        self.cli("--personal", "propose", "projects", *self.args[1:], fail=True)
        self.cli("propose", *self.args, "--summary", "password=example", fail=True)
        self.cli("--personal", "ruminate", "word", fail=True)
        self.cli("--session", "feedback", "anything", "useful", fail=True)

    def test_dedupe_and_rebuild(self):
        self.save(*self.args)
        self.store(["--personal"], "format", "Use short summaries")
        self.assertEqual(len(self.cli("find", "summaries").splitlines()), 2)
        (self.root / ".search-v4.sqlite").write_bytes(b"broken cache")
        self.assertIn("Use short summaries", self.cli("recall", "summaries"))
        self.assertNotIn("summaries", self.cli("--session", "recall", "summaries"))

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
