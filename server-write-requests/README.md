# Server Write Requests

This queue is for explicit server-side Codex writing requests.

Default production still prefers web ChatGPT writing. The server only writes when
a request JSON under `pending/` declares:

- `status: "pending"`
- `allow_server_codex: true`
- `target_mode: "continue_formal"`
- `chapter_count` from 1 to 4

Server writing consumes server Codex quota. It must follow the active 2.2-LTS
workflow files, write into the target novel project, and let the upload worker
perform the final independent upload quality gate before Fanqie draft upload.

The deprecated custom GPT Action workflow is not used.
