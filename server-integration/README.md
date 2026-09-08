# Server Integration Contract

This directory defines the Git-based handoff between Web ChatGPT and the server production node.

The old custom GPT Action workflow is not part of this contract. Both execution surfaces exchange authoritative state through committed repository files.

## Execution ownership

The user chooses the complete workflow owner by where the new-book or continuation command is issued.

### Web-origin session

When the user starts or resumes a book in Web ChatGPT:

- Web ChatGPT owns story planning, prose generation/revision and semantic editorial decisions.
- The project's `工程元数据/PROJECT_STATE.json` is the single dynamic project-state authority.
- The server has no story-decision authority and must not generate or revise prose unless the user explicitly hands over that scope.

A registered production branch may use the repository-managed **quality autowatch**. A non-automation business commit on that branch may automatically trigger only this quality path:

1. bind the exact committed candidate bytes and emit the candidate fact packet;
2. run deterministic quality/structure/numeric checks;
3. run calibrated context-isolated Codex review when the current boundary requires it;
4. validate exact hash-bound evidence;
5. atomically promote the candidate after every applicable gate passes, including rollback/post-validation safety.

Quality autowatch may write machine receipts, derived ledgers/state artifacts and the derived human status card needed by promotion. It may not create story content, choose story direction, rewrite prose, broaden the candidate range or infer user publication authorization.

Automation-authored receipt commits must not retrigger the quality autowatch.

Separate listener workers may also perform:

- eligible sample-book acquisition and Packet upload;
- exact READY-authorized Fanqie draft-box upload.

Any other Web-to-server write task requires an explicit named handoff with current-conversation authorization.

### Server-origin session

When the user starts or resumes a book directly in the server Codex session:

- Server Codex owns the complete end-to-end novel-production workflow.
- The server may perform market research, sample orchestration, bootstrap, drafting, revision, P0, QA, READY, ledger/state writes, recovery, continuation and draft-upload preparation.
- The user's server-side command is the session authorization; a separate web-created server-write request is not required for every chapter.

Every active handoff must persist `execution_origin`, `execution_owner`, `ownership_started_at` and the entry command/event.

Ownership may change only at a safe checkpoint through an explicit user command or an accepted handoff. Neither side may silently take over an unfinished transaction.

## Candidate fact packet and Web semantic review

For Web-origin chapter production, the server derives exact candidate bindings from committed draft bytes. The current machine surface is:

`audits/WEB_REVIEW_QUEUE.json` → `evidence_binding`

It records the exact candidate SHA256, byte count, line count and batch binding. Web semantic review must bind to this packet. Any later body edit invalidates downstream body-bound evidence and returns the batch to candidate validation.

This internal two-pass machine exchange is automatic. The user should experience it simply as **正在检查** unless an actual blocker requires attention.

## Sample requests and Packet handoff

Web-origin and server-origin sessions may place eligible sample requests under:

`sample-requests/pending/<request_id>.json`

Every requested book must include title and author. Acquisition automation must declare an allowed legal/access basis and `automation_allowed: true`. Materials that cannot be legally acquired automatically must be marked `manual_material_required`.

Server workers write progress and results under:

`sample-results/<request_id>/status.json`

Allowed committed artifacts include acquisition manifests, normalized Packets, basic statistics and explicitly authorized teardown outputs. Raw copyrighted full text must not be committed unless storage is legally allowed.

## Draft-box upload

The server continuously listens for upload-ready repository state. It may upload only when all workflow gates are present, including:

- exact approved chapter range;
- exact current Git blob set;
- READY evidence for that range;
- a passing project `CREATIVE_CRAFT_PROFILE` and exact-blob sequential Creative Craft review receipt for every chapter to which that profile applies;
- correct Fanqie account, author identity and book ID;
- required upload authorization/approval receipt.

Draft upload is transport only. The server must never publish, release, schedule publication, alter prose during upload or expand the approved range.

## Server write requests

`server-write-requests/pending/` is used only when a Web-origin session explicitly hands a named non-quality task to the server.

Such a request must satisfy schema version 1.3 and include current-conversation explicit authorization fields.

Normal quality autowatch is not a server-write-request queue task; its authority is limited by the registered production branch, committed candidate/evidence state and the canonical quality policy above.

A server-origin session does not require this queue for its normal end-to-end work. When a server-origin request record is used, it must identify `execution_origin: server_codex`, `session_owner: server_codex` and the recorded server-side user entry command.

## Quality evidence

A prose-only or model-written PASS is not machine evidence. The quality executor must actually run the canonical scripts and bind machine evidence to the exact current Git bytes. Semantic PASS remains a reviewer judgment and deterministic code must never synthesize it.

## User-visible status

Machine receipts keep detailed internal codes. The human status card is derived display only and must not become another state authority.

Normal user-facing states are:

- 正在写
- 正在检查
- 已正式入库

Exception state:

- 已阻塞

When blocked, user-facing reporting states what happened, the affected chapter/range, who handles the next step and whether user action is required. Raw machine codes remain available for technical diagnosis but are hidden by default.

## Safety

Server tools must not:

- bypass paywalls, login controls, CAPTCHA, DRM or anti-crawl controls;
- force-push the repository;
- overwrite the other executor's active transaction;
- upload without account, identity, range and READY verification;
- publish or schedule publication;
- infer story/prose ownership from convenience or from a Git change;
- treat status cards, receipts or the project registry as a parallel dynamic project-state authority.
