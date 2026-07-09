# Web Improvement Proposals From Server Evidence

## 1. Treat Server Jobs As Primary For Long Runs

Web should avoid carrying long execution loops in chat. For 8-10 chapter windows or larger, the web node should:

- design or approve the run;
- call server job start;
- poll concise job status;
- read final artifacts only.

## 2. Make Action Responses Small By Default

The server has repeatedly hit response-size issues. Web workflow should require:

- summary-first job responses;
- paginated context;
- artifact paths instead of full artifacts;
- no multi-chapter full body in resume.

## 3. Separate Design Protocol From Execution Protocol

Web's rules are excellent as canonical design. But execution should not require the web model to guess hidden schemas or carry large JSON. Every server action must return a directly executable payload template.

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

