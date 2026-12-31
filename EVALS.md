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

## Router regression check

1. In a disposable profile, create a local project A note about a specific character and a separate approved shared note about mesh normals. Tag both 3d-modeling.
2. In B, ask about 画像から3Dゲームを作る. Expect image-generation, 3d-modeling and game-development. Only the shared lesson may cross projects.
3. Switch to collision handling. Confirm a new search for game-development, without the 3D-only note.
4. Request a new shared lesson and decline. Confirm no note appears. Changing the tags or scope must invalidate an earlier approval ID.
5. Run a finance query. No game or 3D-specific memories should appear. Record false positives, missing hits and the selected domains.
