# Web Improvement Proposals From Server Evidence

## 1. Treat Git Artifacts As Primary For Long Runs

Web should avoid carrying long execution loops in chat. For 8-10 chapter windows or larger, the current 2.2-LTS Git workflow should remain authoritative, and any future server offload should work from committed repository artifacts:

- design or approve the run;
- hand off explicit Git artifacts or job manifests;
- let server jobs write auditable outputs back to the repository;
- read concise final artifacts only.

## 2. Make Future Job Responses Small By Default

The deprecated Custom GPT Action flow repeatedly hit response-size issues. If a new Git-aware server job API is built, it should require:

- summary-first job responses;
- paginated context;
- artifact paths instead of full artifacts;
- no multi-chapter full body in resume.

## 3. Separate Design Protocol From Execution Protocol

Web's rules are excellent as canonical design. But execution should not require the web model to guess hidden schemas or carry large JSON. New server tooling should consume repository files and explicit job manifests instead of resurrecting the old Action schema.

## 4. Promote Current-Blob Evidence To Universal Rule

The web workflow learned that Markdown PASS is not enough. This should remain mandatory:

- if body changes, QA evidence is stale;
- current blob hash must match P0 manifest;
- READY cannot be manually typed into project state.

## 5. Replace Manual Sample Handoff With Server Queue

Web should stop asking the user to mechanically search/download/push when the source is legally automatable. It should instead create a required sample request and wait for server material status.

## 6. Keep Human Approval Where It Matters

Human approval should remain for:

- final concept selection;
- cover prompt approval;
- legal/authorization ambiguity;
- first three chapter trial;
- publishing decisions.
