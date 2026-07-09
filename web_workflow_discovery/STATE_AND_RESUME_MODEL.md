# State And Resume Model

The system uses layered state and snapshots rather than full conversation memory.

Key state files or concepts:

- `CURRENT.json` as global router.
- `00_PROJECT.json` or equivalent project file.
- L0 locked canon.
- L1 global state.
- L2 current volume.
- L3 current arc.
- L4 hot runtime state.
- chapter length contract.
- audits and QA artifacts.
- formal chapter blobs.
- handoff snapshots under `novels/<BOOK>/handoff/`.
- checkpoints and state snapshots.
- chapter commit transactions.

Resume payload fields from `MILLION_WORD_RESUME`:

- global stage;
- current volume and arc;
- hot state;
- chapter contract;
- actor baseline/runtime;
- timeline constraints;
- props;
- knowledge permissions;
- foreshadowing;
- growth and scale constraints;
- locked canon;
- next action.

Current effective handoff behavior:

- a fresh chat should read newest `SESSION_HANDOFF`, project file, chapter contract, latest Strong QA, and latest 1-3 formal chapters;
- it should not restart new-book bootstrap;
- it should ignore stale chat memory when repository state conflicts;
- completed window status is preserved by repository artifact.

Server relevance:

This model is already close to a server long-running engine design. The missing part is not theory; it is robust API slicing and execution tooling so large responses, current-blob QA, and batch windows do not rely on a single browser conversation.

