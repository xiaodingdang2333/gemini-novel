# QA Gate Model

Base QA:

- `CRITIC_ROUTE` catches prose, pacing, character, information structure, hook and AI-like expression issues.
- `CHAPTER_STRONG_QA` catches hard continuity, physical/social constraints, knowledge leaks, causal gaps, locked canon breaks, title mismatch, and upload-level prose failures.
- `LOCAL_10_CHAPTER_AUDIT` catches repeated chapter-window patterns: conflict repetition, hook repetition, title pattern, language/action repetition, emotion flatness, foreshadow debt, genre payoff miss, and AI production pattern.

Active overlays:

- Chapter length contract: project-specific hard minimum and distribution checks.
- Paragraph fragmentation: single-sentence paragraph trend, short paragraph chains, semantic grouping quality.
- P0 prose authenticity: dialogue fragmentation, transcript mode, short-QA chain, visual fragmentation, narrative carrier deficit.
- Dialogue visual absolute gate: current-blob metrics, no stale evidence, hard limits on dialogue/short paragraph runs.
- Explicit surface consistency: character counts, enumerations, comparison bases, arithmetic, evidence order, visible low-level syntax.
- Hook type and causal source: prevents repeated same hook type and missing causal source.
- Base sync and registry: centralizes contract/error/responsibility fields.
- Title style: avoid mechanical repeated title length and syntax.

Important property:

Machine metrics are necessary but not sufficient. The latest rules explicitly say a numeric PASS cannot override manual semantic failure where the page still reads like chat log, meeting minutes, questionnaire, or customer-service dialogue.

READY promotion requires current Git blob evidence. If formal chapter text changes, prior QA/P0 evidence becomes stale.

