# Web Workflow Real Model

The web workflow is a repository-authoritative long novel production system. A ChatGPT conversation is treated as an execution window, not as the long-term project container.

Authority order for resumed books:

1. repository project state;
2. newest `SESSION_HANDOFF` snapshot;
3. chapter length contract and QA artifacts;
4. latest formal chapters needed for prose continuity;
5. current chat instruction;
6. old chat memory.

The system is designed for 200k to 2m words, with state layers:

- L0 locked canon;
- L1 global state;
- L2 volume state;
- L3 arc state;
- L4 hot runtime state.

Chapter production route:

`MILLION_WORD_RESUME -> CHAPTER_FUNCTION_AND_CONTRACT -> draft_candidate -> CRITIC_ROUTE -> conditional revision -> checkpoint_commit -> CHAPTER_STRONG_QA -> CHAPTER_LEDGER -> CHAPTER_COMMIT_TRANSACTION -> TRIGGER_DISPATCH`

Market and originality route:

`SAMPLE_COVERAGE_CHECK / MARKET_OPPORTUNITY_SCAN -> SAMPLE_SELECTION_REQUEST if needed -> SAMPLE_DEDUP_CHECK -> MARKET_SAMPLE_TEARDOWN -> STAGING -> KB_BATCH_MERGE -> PROJECT_MARKET_SLICE -> PLOT_NOVELTY_REVIEW`

Major quality gates:

- PLOT_NOVELTY_REVIEW before core arcs;
- CRITIC_LITE / CRITIC_DEEP;
- CHAPTER_STRONG_QA;
- P0 prose authenticity;
- current-blob dialogue visual hard gate;
- LOCAL_10_CHAPTER_AUDIT;
- title pattern review;
- explicit surface consistency;
- chapter length contract;
- hook type and causal source check.

The current web workflow is not a simple prompt. It is a Git-backed protocol set plus project files, sample registry, audit artifacts, scripts, GitHub Actions, and handoff snapshots.

