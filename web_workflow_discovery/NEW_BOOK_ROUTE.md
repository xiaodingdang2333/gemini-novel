# New Book Route

Scenario: user says, "我要新开一本番茄女频小说，暂时不指定具体方向。"

True route from latest rules:

1. Read `CURRENT.json`.
2. Load `workflow/v2.2-LTS/workflow.json` and `PROTOCOL_INDEX.json`.
3. Load only required bundles, primarily bundle 02, 03, 04, 05 plus active patches.
4. Confirm platform, channel, target length if missing.
5. Run `MARKET_OPPORTUNITY_SCAN` because direction is unspecified.
6. For each candidate lane, run `SAMPLE_COVERAGE_CHECK`.
7. Reuse saturated KB when enough. Do not demand samples mechanically.
8. If a real coverage gap exists, run `SAMPLE_SELECTION_REQUEST`.
9. User-facing sample list must use `《书名》—作者：XXX`.
10. Candidate pool should include fallback options and functional coverage duties.
11. Uploaded samples pass `SAMPLE_DEDUP_CHECK` and `SOURCE_QUALITY_AUDIT`.
12. New valid samples go through `MARKET_SAMPLE_TEARDOWN`, `STAGING`, `DEDUP_ALL` equivalent checks, and `KB_BATCH_MERGE`.
13. Generate `PROJECT_MARKET_SLICE`.
14. Produce candidate book concepts, normally 12 candidates then top 3.
15. User chooses final direction.
16. Enter `TOMATO_PUBLICATION_SETUP` before worldbuilding.
17. Confirm author/account.
18. Validate all Tomato tags against bundle 03 dictionary.
19. Produce book title, tags, protagonist 1, protagonist 2, synopsis, and cover prompt.
20. Cover prompt must explicitly request 600x800, 3:4, exact title and author.
21. Stop for cover prompt approval before image generation.
22. After setup is ready, build L0-L4 state, outline, first arc, and chapter contracts.
23. Run `PLOT_NOVELTY_REVIEW` before core arc writing.
24. Write first three chapters and QA them.
25. Stop for human trial review before ongoing production.

Hard locks:

- No direct worldbuilding before Tomato publication setup after final concept selection.
- No invented Tomato tags.
- No title-only sample requests.
- No mechanical sample quota.
- No cover generation before prompt approval.
- No core arc without novelty review.

