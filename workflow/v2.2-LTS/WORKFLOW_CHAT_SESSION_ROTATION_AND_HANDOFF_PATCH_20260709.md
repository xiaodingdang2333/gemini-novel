# CHAT_SESSION_ROTATION_AND_HANDOFF_PATCH

patch_id: V2_2_CHAT_SESSION_ROTATION_AND_HANDOFF_20260709
status: ACTIVE
scope: LONG_FORM_NOVEL_PRODUCTION / STRONG_QA_WINDOW / SESSION_RESUME

## Purpose

Prevent a single ChatGPT conversation from becoming the authoritative long-term project container for a million-character novel. Project continuity MUST live in repository state and explicit handoff snapshots, while browser conversations rotate by production window.

## Hard rule — CHAT_SESSION_ROTATION

A long-form novel conversation SHOULD rotate to a fresh chat when any of the following occurs:

1. a 10-chapter production window completes Strong QA;
2. a major old-draft remediation window completes;
3. a full-book or large-range audit completes;
4. the conversation has accumulated many tool-response blocks or visibly degraded browser responsiveness;
5. the user explicitly asks to continue in a new chat.

Default production cadence:

- one novel == one persistent repository project;
- one Strong QA chapter window, normally about 8-10 chapters == one preferred chat production window;
- new chat does NOT mean new project or lost continuity.

The workflow MUST NOT require the user to restate plot, characters, contracts, latest chapter, or QA history when an authoritative handoff snapshot exists.

## Hard rule — SESSION_HANDOFF_SNAPSHOT

Before recommending chat rotation after a completed production window, create or update an authoritative snapshot in the novel project.

Recommended path:

`novels/<BOOK>/handoff/SESSION_HANDOFF_<FROM>_<TO>.json`

Required fields:

- snapshot_id
- book_title
- author
- workflow_version
- repository_authority
- authoritative_branch
- latest_verified_commit_or_minimum_ref
- completed_chapter_window
- completed_window_status
- current_latest_chapter
- current_story_position
- protagonist_state
- key_supporting_character_states
- relationship_state
- professional_ability_state
- current_arc
- open_conflicts
- unresolved_foreshadowing
- hard_continuity_facts
- chapter_length_contract_ref
- prose_and_paragraph_constraints
- title_style_constraints
- next_window
- next_chapter_entry
- next_window_must_do
- next_window_must_not_do
- resume_command

## Resume protocol

When the user starts a fresh chat and says, for example:

`继续《书名》，从最新工程快照恢复。`

The workflow MUST:

1. locate the novel project;
2. read the newest authoritative SESSION_HANDOFF snapshot;
3. read the project file, active chapter-length contract, latest Strong QA result, and the latest 1-3 formal chapters needed for immediate prose continuity;
4. ignore stale conversational memory when it conflicts with repository state;
5. resume from `next_chapter_entry` and `next_window`;
6. do not restart NEW_BOOK_BOOTSTRAP for an existing book;
7. do not ask the user to repeat information already present in the snapshot unless repository state is contradictory or incomplete.

## Authority order

For resumed existing novels:

1. newest authoritative repository project state;
2. newest SESSION_HANDOFF snapshot;
3. active chapter-length contract and QA artifacts;
4. latest formal chapters;
5. current-chat instructions;
6. old conversational memory.

Current-chat user instructions override old project preferences when explicitly stated, but the workflow must record durable production-rule changes back into repository state when appropriate.

## Rotation behavior

After a window reaches READY_AFTER_STRONG_QA and a handoff snapshot is persisted, the assistant should tell the user the window is sealed and that the next production window can be started in a fresh chat with the provided resume command.

The assistant MUST NOT claim that browser performance will certainly improve or that a new chat is technically required. Rotation is a production and UI-load mitigation practice.

## QA assertions

- single_chat_is_project_authority == false
- repository_state_is_project_authority == true
- handoff_snapshot_exists_before_rotation_recommendation == true
- resume_requires_user_restate_project == false
- completed_window_strong_qa_status_preserved == true
- stale_chat_memory_can_override_repo == false
- existing_book_resume_restarts_new_book_bootstrap == false
