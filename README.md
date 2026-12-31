# Sunao Brain v4

**One fact, one scope. Many ways to find it.** A consent-first Markdown memory for Codex with local SQLite retrieval. No API keys, network calls, background processes or Python packages required by the CLI.

[日本語ガイド](GUIDE.ja.md) · [Model upgrade checks](EVALS.md) · [Retrieval examples](cases.json)

## Install or update

macOS / Linux with Python 3.9+ including sqlite3, default Codex home. From a reviewed source checkout:

```sh
python3 test.py -v
python3 install.py
~/.codex/sunao-brain/brain index
```

Start a new chat. Try “For this project, always include rollback steps because we deploy at night.” Expect one proposal, not an automatic save. The installer backs up changed files under ~/.codex/sunao-brain/backup and updates the marked block in ~/.codex/AGENTS.md. Run `python3 install.py --disable` to remove the block without erasing notes.

## Decide scope before subject

Split mixed statements into individual claims. Apply the first matching rule; flags are mutually exclusive and precede the command.

| Condition | Scope | Storage |
|---|---|---|
| Temporary working detail | Session | Current conversation. --session find/recall reads no notes. Persistent operations refused. |
| Specific to a project, or uncertain | Project | Default Git root or folder; --scope SLUG for a named project across folders |
| Durable personal preference or principle across projects | Personal | --personal, visible to the same user's projects |
| Otherwise reusable, project-independent knowledge | Universal | --universal, searchable across projects; needs at least one facet |

For example, “I favor Blender, but this game uses Godot” contains two claims: a personal preference and a project decision. A technique for mesh export is a separate universal note only if approved. None of these flags publish data to GitHub.

## A staged search

```sh
B=~/.codex/sunao-brain/brain
"$B" --universal propose knowledge mesh-check VERIFIED 'tested workflow' 'Inspect normals before export.' --signal explicit --summary 'Mesh export check' --facet subject=mesh --facet action=export --facet tool=Blender
# After consent only: repeat exactly, replacing propose with reflect
# and appending --approved PREVIEW_ID from the proposal.
"$B" --scope demo find normals --facet tool=Blender
# Substitute an ID returned by find:
"$B" --scope demo show ID
"$B" --scope demo show ID --evidence
```

**Codex interprets intent.** It selects task terms, optional --expand synonyms, and relevant facets. For “make this character run smoothly on mobile”, try `find mobile --expand 'rendering cost' --expand 'mesh simplification'`. The CLI does normalized substring search, not automatic translation or embeddings. --strict ignores expansions. --focus adds an ephemeral query term. Facets use free values on subject, action, tool, purpose, constraint and type. Values on one axis are alternatives; different axes are all required. Missing values fail an explicit filter. Drop a filter if it is too narrow.

**The CLI filters and ranks.** Current project, personal and universal notes are eligible for targeted project searches. Personal or universal search alone stays in its own pool. Explicit facets and legacy tags filter before results are emitted. A broad tag cannot substitute for a requested keyword. Rank by direct hits, key/summary/facet hits, expansion matches, local scope, verification, explicit usefulness vote, then date. Duplicate bodies collapse. Zero results is valid. Default limit: 5 rows and 3,000 JSON characters. Use --limit and --budget to adjust.

**Read only what helps.** find returns IDs, summaries and attributes, not body or sources. show checks the scope, version and active status again. --evidence adds provenance. The older recall command returns bodies directly. Bare project recall excludes universal notes. meditate includes guesses and expired items for review. For a specific note, `feedback ID useful`, `feedback ID irrelevant` or `feedback ID neutral` sets a reversible tie-breaker for that revision only. No automatic usage logging or deletion.

## Data and upgrades

- Markdown with a JSON header is authoritative. New notes use schema 4. v1–3 remain readable without rewriting: global is the personal pool, @domain is the universal pool with legacy tag restrictions, other scopes stay local. --scope global remains an alias for --personal. Legacy --shared needs explicit --tag; use matching tags on find and show for old shared notes. The old domains.json dictionary is no longer consulted. Existing files are not automatically promoted or relabeled. Re-propose pending v3 changes.
- SQLite (.search-v4.sqlite) is a **plaintext derived copy** including normalized bodies. The CLI checks file metadata on each search and rebuilds after changes; index explicitly rebuilds it and INDEX.md. Rebuilds read all notes locally. Active search inspects indexed text in eligible scopes. The model gets only the selected output. .feedback-v4.json stores revision IDs and explicit ratings separately.
- VERIFIED lasts 90 days by default, LIKELY 30, GUESS 7; guesses, archived and expired notes are excluded from ordinary retrieval. Use --days 1..365. history KIND KEY lists revisions; archive KIND KEY hides a note; restore KIND KEY VERSION recovers it. These are not erasure. ruminate TERM explicitly searches short user messages in recent local Codex session files across projects. Avoid sensitive queries.
- Scopes are retrieval filters, not permissions. Model behavior and consent interpretation depend on instructions. A preview binds text, scope, facets, summary, lifetime and prior state; it cannot prove human approval. Files, backups, commands and model context can contain private information. Never publish the installed data directory or pass secrets.

The adapter ([instructions.md](instructions.md)), scoring ([router.py](router.py)), index ([retrieval.py](retrieval.py)) and notes can evolve separately. Inspired by [Brainmaxxing](https://github.com/poteto/brainmaxxing). MIT.
