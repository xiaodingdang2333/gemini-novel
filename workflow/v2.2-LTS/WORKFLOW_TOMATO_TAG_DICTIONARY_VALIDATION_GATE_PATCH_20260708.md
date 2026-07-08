# TOMATO_TAG_DICTIONARY_VALIDATION_GATE_PATCH

patch_id: V2_2_TOMATO_TAG_DICTIONARY_VALIDATION_GATE_20260708
status: ACTIVE
scope: TOMATO_PUBLICATION_SETUP / NEW_BOOK_BOOTSTRAP

## Hard rule — TAG_DICTIONARY_VALIDATION_GATE

Before presenting Tomato Novel creation metadata to the user, every proposed platform tag MUST be validated against `23_番茄标签词典.md`, currently bundled in `workflow/v2.2-LTS/WORKFLOW_BUNDLE_03.md`.

The workflow MUST NOT invent, paraphrase, semantically approximate, or modernize platform tags.

Examples of invalid behavior:

- suggesting `市井生活` when it is absent from the confirmed female-channel tag pool;
- suggesting `业界精英` when it is absent from the confirmed female-channel role pool;
- suggesting `成长升级` when it is absent from the confirmed female-channel plot pool;
- suggesting `群像` when it is absent from the confirmed female-channel plot pool.

## Required validation

For female-channel books:

- main_category MUST exist in 女频已知标签池/主分类;
- every theme tag MUST exist in 女频已知标签池/主题;
- every role tag MUST exist in 女频已知标签池/角色;
- every plot tag MUST exist in 女频已知标签池/情节;
- main_category_count == 1;
- theme_count <= 2;
- role_count <= 2;
- plot_count <= 2.

If a semantically ideal tag does not exist in the confirmed dictionary, choose the closest valid platform tag and explicitly optimize for the actual book engine rather than inventing a label.

Platform tags may change. The user's newest Tomato backend screenshot overrides this dictionary and the dictionary MUST then be updated.

## QA assertions

- all_proposed_tags_in_confirmed_dictionary == true
- invented_platform_tag_count == 0
- paraphrased_platform_tag_count == 0
- female_tag_pool_used_for_female_book == true
- main_category_count == 1
- theme_count <= 2
- role_count <= 2
- plot_count <= 2
