# Sunao Brain

**Memory that asks first.** Local Markdown notes for Codex, with a reviewable proposal before a new memory is written. No model SDK, daemon, database or network calls in the CLI.

> 「設計を選ぶときは、初期費用よりも運用の手間を優先する」を長期記憶に保存する？（この案件／90日）

Codex が好みや判断基準を見つけて提案し、ユーザーが決める。提案は最大1件。返事がなければ新しいメモは作らない。保存先はローカルの Markdown。詳しくは [日本語ガイド](GUIDE.ja.md)。

## Install or update

macOS / Linux, Python 3.9+ on PATH, default Codex home (~/.codex). Review the files, then run from a source checkout:

```sh
python3 test.py -v
python3 install.py
~/.codex/sunao-brain/brain recall
```

Start a new Codex conversation. Try “For this project, I always choose simple rollbacks over faster deployments.” Expect a short question after the answer. Say yes to save or decline to skip. An explicit “remember this” already counts as consent. A one-off choice like “use blue today” should not trigger a question.

The installer backs up changed files under ~/.codex/sunao-brain/backup and replaces just its marked instructions in ~/.codex/AGENTS.md. Run `python3 install.py --disable` to remove the block without erasing notes. Check for conflicting instructions if your setup overrides that file.

## How it works

1. **Model adapter** ([instructions.md](instructions.md)): classify a user statement and choose a minimal paraphrase. Only consider a durable preference, decision with reason, stated principle, reusable correction, or pattern seen at least twice. Never infer personality. One question at most, after doing the job.
2. **Local policy** ([brain](brain)): check the provided signal, scope, exact normalized duplicates, basic sensitive-string patterns and existing versions. Return SKIP or a JSON preview. No pending database. Only issue a write after the user agrees to the proposed text, scope and duration.
3. **Portable notes**: Markdown with one JSON header in an HTML comment. Missing schema means v1. New notes use schema 2. Unknown versions fail closed on read. The preview ID binds the text, scope, source, duration and prior state, not the model name. A changed proposal requires a new preview.

### CLI walkthrough

```sh
B=~/.codex/sunao-brain/brain
"$B" --scope demo propose preferences review VERIFIED 'user preference' 'Show failure cases first.' --signal preference
# Only after approval, substitute the preview value printed above:
"$B" --scope demo reflect preferences review VERIFIED 'user preference' 'Show failure cases first.' --signal preference --approved PREVIEW_ID
"$B" --scope demo recall failure
"$B" --scope demo meditate
"$B" --scope demo history preferences review
```

Scope defaults to a hash of the Git root or current directory. Named scopes span folders; global notes appear everywhere. Use --replace to propose an update, archive KIND KEY to hide a note, restore KIND KEY VERSION to recover a revision. Neither archive nor expiry erases data. INDEX.md is a snapshot; run index to rebuild. Default lifetimes: VERIFIED 90 days, LIKELY 30, GUESS 7. Ordinary recall excludes guesses and expired notes. On explicit request only, ruminate TERM searches short user messages in recent local Codex JSONL files across projects (30 files by default). It can display private text.

### Trust boundary and upgrades

The assistant interprets consent. A preview ID detects accidental changes; it is **not proof of human approval**. An agent with filesystem access can write files. Suggestions are best-effort instructions, not an enforced callback. Do not supply sensitive material: plaintext files, command arguments, transcripts, backups and model context may retain it. Scopes are filters, not access controls.

When changing models, run the offline tests and [behavior checks](EVALS.md) in a disposable profile. Replace the conversation adapter if needed, not the notes. No future model compatibility is assumed.

Inspired by [Brainmaxxing](https://github.com/poteto/brainmaxxing). Independent implementation. MIT license.
