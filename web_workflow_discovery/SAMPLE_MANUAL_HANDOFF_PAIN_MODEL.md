# Sample Manual Handoff Pain Model

## CURRENT_SAMPLE_GAP_TRIGGER

`SAMPLE_COVERAGE_CHECK` or `MARKET_OPPORTUNITY_SCAN` determines that current KB coverage is not enough for a target genre, niche, trend refresh, QA failure, different causal structure, or special topic.

## CURRENT_USER_MANUAL_STEPS

Observed/manual chain has about 6 mechanical user steps:

1. search target novels;
2. determine correct title and author;
3. legally obtain/download text;
4. normalize or rename file;
5. place/upload file into repository or inbox;
6. git add/commit/push or otherwise hand it back to the web workflow.

## CURRENT_SAMPLE_IDENTITY_MODEL

Latest patch requires title plus author for every formal sample item. Registry also tracks fingerprints, chapter indexes, source quality, and teardown status.

## CURRENT_SOURCE_QUALITY_GATE

Valid samples must pass source quality audit. Downloaded or uploaded text is not automatically usable.

## CURRENT_GIT_HANDOFF

Large files enter `source-samples/inbox-large/`; formal knowledge enters market KB after dedup, teardown, staging and batch merge.

## AUTOMATABLE_STEPS

For legally accessible sources, the server can automate discovery, access classification, batch acquisition, normalization, fingerprinting, source quality audit, dedup, registration, Git staging, commit and push.

## NON_AUTOMATABLE_STEPS

The server cannot bypass paywalls, subscriptions, login controls, DRM, captchas, anti-scraping rules, or pirate-source restrictions. Those samples remain `MANUAL_MATERIAL_REQUIRED`.

## LEGAL_ACCESS_BOUNDARY

Automatic acquisition is only acceptable for public domain, open license, official downloads, user-authorized material, user-provided files, or sites that clearly allow automated access.

## PROPOSED_SERVER_SAMPLE_PIPELINE

`REQUIRED_SAMPLE_QUEUE -> SOURCE_DISCOVERY -> LEGAL_ACCESS_CHECK -> IDENTITY_RESOLUTION -> BATCH_ACQUISITION -> TEXT_NORMALIZATION -> SOURCE_QUALITY_AUDIT -> DEDUP -> REGISTRATION -> GIT_COMMIT_PUSH -> WEB_DISCOVERY`

## WEB_HANDOFF_REQUIREMENTS

The web workflow needs machine-readable batch manifests, sample registry updates, quality status, teardown status, source refs, fingerprints, duplicates, rejected files, manual-required items, commit hash and push status.

