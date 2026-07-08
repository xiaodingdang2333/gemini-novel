# SAMPLE_IDENTITY_AND_FALLBACK_POOL_PATCH

patch_id: V2_2_SAMPLE_IDENTITY_FALLBACK_POOL_20260708
status: ACTIVE
scope: NEW_BOOK_BOOTSTRAP / MARKET_SAMPLE_SELECTION / MARKET_SAMPLE_TEARDOWN

## Hard rule 1 — SAMPLE_IDENTITY_VERIFY

Whenever the workflow presents any sample-book download, teardown, or supplementation list to the user, every item MUST include both verified title and author.

Required display format:

`《书名》—作者：XXX`

A title without an author is not a valid user-facing sample item. If title/author identity cannot be reliably matched, the sample MUST remain outside the formal download list until verified.

## Hard rule 2 — SAMPLE_FALLBACK_POOL

When the workflow determines that N additional samples are required, the user-facing candidate pool MUST contain at least 2N title+author verified candidates whenever enough matching sources exist.

The pool MUST:

1. mark priority tiers or ranking;
2. state the functional coverage duty of each candidate;
3. allow the user to satisfy the gate with any N functionally matching available samples;
4. never deadlock NEW_BOOK_BOOTSTRAP on one exact unavailable title;
5. re-evaluate coverage after the user supplies fewer than N samples and release the gate when the received samples plus existing KB already cover the target gap.

## Hard rule 3 — NO_MECHANICAL_SAMPLE_QUOTA

Sample quantity is a coverage heuristic, not a mechanical quota. If fewer samples than initially requested pass SOURCE_QUALITY_AUDIT and jointly close the target knowledge gap, the workflow MUST proceed to MARKET_SAMPLE_TEARDOWN, STAGING and KB coverage recheck instead of repeatedly demanding another sample solely to reach a number.

## QA assertions

- user_sample_list_has_author == true
- unverified_identity_in_formal_download_list == false
- fallback_pool_size >= 2 * required_sample_count, when sufficient verified candidates exist
- sample_gate_reason == FUNCTIONAL_COVERAGE, not FIXED_COUNT
- unavailable_exact_title_can_deadlock_bootstrap == false
