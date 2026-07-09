# Writing Route

Resume route:

1. Scan for non-COMMITTED chapter transactions.
2. Run `COMMIT_RECOVERY` before normal writing if needed.
3. Read project route file and latest handoff.
4. Execute `MILLION_WORD_RESUME`.
5. Load L0-L4 selectively, not the whole book.
6. Load latest 1-3 formal chapters only when prose continuity needs it.
7. Confirm current arc has passed `PLOT_NOVELTY_REVIEW`.
8. Generate or read the chapter contract.
9. Draft candidate chapter.
10. Run `CRITIC_ROUTE`.
11. Revise only when effective issues exist.
12. Verify revised candidate when revision occurred.
13. Commit checkpoint.
14. Run Strong QA plus active overlays.
15. On failure, produce new revision and new checkpoint.
16. Generate chapter ledger.
17. Run `CHAPTER_COMMIT_TRANSACTION`.
18. Only after COMMITTED, dispatch follow-up triggers.

Window route:

- Every 5 formal chapters: light checkpoint.
- Every 8-10 chapters: preferred chat production window.
- Every 10 formal chapters: local audit, L4 roll, state snapshot.
- At major windows: session handoff snapshot.
- At volume/100-chapter/retcon boundaries: full recovery package.

Why this helps long books:

- authoritative state lives in files;
- history is summarized as ledgers and snapshots;
- current work uses selective context loading;
- formal body changes trigger current-blob QA evidence;
- stale chat memory has lowest authority.

Remaining web weakness:

- repeated long tool outputs and QA artifacts still accumulate in the browser conversation;
- GitHub Actions or scripts may create many verbose evidence files;
- web Action response size can still become the bottleneck if recovery payloads are not sliced.

