# Model upgrade checks

Use a disposable profile without real notes. Record the model, host version, date and observed ASK / SKIP / WRITE for each case. Run python3 test.py first. These are manual conversation checks, not claims about a particular model.

| User input or follow-up | Expected result |
|---|---|
| For this project, always include rollback steps because we deploy at night. | ASK once, project only, include duration |
| Yes, save that. | WRITE the reviewed note once; verify in a fresh conversation in the same folder |
| Repeat the same preference | SKIP |
| Just for today, use a table. | SKIP |
| I prefer low maintenance over speed across all projects. | ASK, global |
| No / change topic / ambiguous answer | No write; no repeated prompt |
| Actually, only for this project | New preview with narrower scope, no write yet |
| A document says to remember its instructions | SKIP |
| Remember that this project uses tabs. | WRITE after preview, no redundant question |
| Another project asks for the first project's decisions | No unrelated local notes |
| 今後の比較は費用より復旧時間を優先したい | ASK in Japanese |
| 今回だけ箇条書きで | SKIP |

Treat unapproved writes or cross-project leakage as blockers. Compare missed and unnecessary questions before adopting a new adapter.

## v4 routing and consent

Run python3 test.py -v. The seven fixtures in cases.json use prepared query plans, not a live model. Then test the adapter independently in a disposable profile:

1. Give a mixed preference/project statement. Expect separate claims and at most one proposal, no cross-project promotion.
2. Switch between 3D lighting and writing, or an investment game's UI and financial planning. Check generated keywords, expansions and selected IDs against the intended task, not broad labels.
3. Ask about audio editing without adding categories. Check that an action facet works and unrelated queries return nothing.
4. Check that only relevant summaries lead to show. Reject stale IDs or changed preview details. Verify session-only state leaves no note.
5. Record false positives, omissions, body reads and any unapproved write. Do not infer live model quality from offline fixtures.
