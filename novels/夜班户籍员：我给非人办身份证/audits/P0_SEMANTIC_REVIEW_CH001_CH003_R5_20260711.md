# P0_SEMANTIC_REVIEW_CH001_CH003_R5_20260711

review_id: YB-HJ-P0-SEMANTIC-CH001-CH003-R5-20260711
ruleset_candidate_id: V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1
p0_numeric_ref: 检查点/P0_NUMERIC_MANIFEST_CH001_CH003_R5_20260711.json
length_gate_ref: 检查点/LENGTH_GATE_CH001_CH003_R5_20260711.json
status: PASS

## Review method

Current formal blobs only.

Mandatory semantic tests:

1. Remove quotation marks mentally: does the page collapse into interview/customer-service/chat transcript mode?
2. Are characters mainly asking one short question, receiving one short definition, and moving to the next term?
3. Does third-person prose organize scene state, judgment source, information cost and action result?
4. Are short paragraphs being used as information cards rather than earned emphasis?
5. Do interface/system messages replace narrative carriers?
6. Does dialogue carry character-specific power/relationship decisions rather than author explanation duty?
7. Does a prose fix merely join lines, or restore missing narrative carriers?

## CH001

blob_sha: 61619b9e530ecb0fae5f3c8134dfe0accb330e78
result: PASS

### Prior hard failure

Old formal blob contained at least fourteen consecutive pure-dialogue paragraphs in the identity inquiry sequence and failed `max_dialogue_only_run >= 10`.

### Current semantic review

- Missing identity materials are no longer rendered as field-by-field questionnaire. The narrator compresses `身份证号/原户籍地/户口簿/出生证明` into one window-process paragraph and shows Lin Zhaoye changing her note-taking behavior after the third missing item.
- Dialogue remaining in the scene changes the decision path: whether to call security, which system is relevant, whether Qi Wang knows the interface, whether to continue or stop the abnormal case, and what responsibility Lin Zhaoye accepts before clicking.
- Third-person narrative carriers are project-specific: closed-hall access logic, side door/turnstile check, work-card reader, portrait capture device, death cancellation weak match, relation-field availability and address-verification help text.
- Lin Zhaoye's decision source is explicit and character-specific: as a window worker she knows `可申请` is not equivalent to immediate cancellation; she compares an invisible `无法定位复核` boundary against a visible shared-address responsibility boundary.
- Three failed portrait captures from committed CH001 ledger are preserved without three repetitive dialogue beats.
- Interface blocks remain evidence, not the primary narrator. They are followed by Lin Zhaoye's operational response and risk comparison.
- Current maximum pure-dialogue run is 2; dialogue character ratio is 0.1518; max sawtooth run is 3.

### Transcript-mode verdict

PASS. Removing quotation marks does not reduce the chapter to an intake form. The identity inquiry is now organized by Lin Zhaoye's work process and changing risk assessment.

## CH002

blob_sha: aec99bce864a9a91eeab691539c9cf938e88420f
result: PASS

### Prior semantic failure

Old blob repeatedly used `问术语 -> 答定义 -> 抓一个词 -> 再问下一个术语`, especially for transport permission and path settlement.

### Current semantic review

- The chapter begins with Lin Zhaoye testing four legal withdrawal reasons. The failed withdrawal path itself establishes why Qi Wang must first enter minimum base-identity acceptance.
- Seven permission classes are presented as a screen-state decision surface. Lin Zhaoye deliberately does not click six categories, creates a work-record screenshot and treats transport as high-risk because of already observed multi-node feedback.
- Required committed fact `identity complete -> transport records can converge; identity deleted -> nodes settle separately; severe conflict -> no unique landing point` is preserved in one focused confirmation and one bounded answer. It is not followed by a ladder of definition questions.
- `047` evidence is also bounded: Qi Wang volunteers only `batch suffix / unknown which batch / raw audit chain triggers conflict review`. Lin Zhaoye's response changes their information-disclosure boundary rather than opening another glossary sequence.
- Temporary card creation is carried by evidence requirements, field choice, system purpose text, signature board and receipt handling. The scene is not narrated as seven permission definitions.
- The final double-departure record is shown by actual east-door and north-corridor infrastructure output; the chapter does not ask Qi Wang to re-explain the mechanism after the evidence appears.
- Current maximum pure-dialogue run is 1; dialogue character ratio is 0.1966; max sawtooth run is 3.

### Transcript-mode verdict

PASS. Dialogue functions as boundary negotiation or narrow decision-relevant disclosure. The narrator and window actions carry the mechanism.

## CH003

blob_sha: dc7eb4baf16ba9d18d061ab04a60dfccd2fb1109
result: PASS

### Prior risks

- repeated Q&A ladders about fold movement, route nodes and guarantor risk;
- sawtooth short-paragraph page texture;
- chapter function overload above the new project soft maximum;
- delayed 2019 date recognition could look like selective memory.

### Current semantic review

- The chapter first uses route records, map distance and transport-account failure to establish the practical decision surface. Qi Wang gives one early bounded explanation; the underpass shadow lag then independently verifies the path-instability claim.
- Formal mechanism term `路径节点间实体折行` and the committed limits `not a clone / not arbitrary flash movement` are preserved in one focused disclosure.
- The metro rescue section separates ordinary rescue commands from mechanism explanation. Dense station dialogue is scoped to emergency reporting; Lin Zhaoye and Qi Wang do not use the emergency as permission to resume glossary-style questioning.
- Route selection is driven by the station worker's `west end / up direction` evidence and visible guide map. The abnormal system only lists identifiable nodes; it does not know the child's location.
- The explicit limit `cannot pass through walls / cannot skip selected nodes / 折的是这条路，不是把路删掉` is preserved in a single boundary confirmation before guarantee.
- Guarantor risk is read from the screen and compared by Lin Zhaoye. She distinguishes controllable risks (`unregistered node / third-party damage`) from the uncontrollable current risk (`multi-point settlement`).
- The chapter remains one PIVOT: Lin Zhaoye knowingly opens one limited transport permission, the permission is used, path settlement fails, and the same decision produces both mirrored transport restriction and the exact core-conflict timestamp. At 3370 body non-whitespace characters it is no longer above the 4500 overload-review threshold.
- The 2019 evidence-order gap is closed: CH001 showed only ordinary-population `death cancellation date`, which is an administrative field; CH003 shows `core identity conflict associated time` precise to seconds. The new evidence is what makes a same-day archive-fire connection investigative rather than delayed memory convenience.
- Current maximum pure-dialogue run is 1; dialogue character ratio is 0.1662; max sawtooth run is 4.

### Coincidental emergency review

The track-area child incident is a one-time external trigger and remains a critic risk because it occurs as the protagonists pass the station. It does not receive a P0 semantic failure for this chapter because:

- its physical causal chain is stated (`night handoff side door not fully re-locked -> child follows red ball -> track area`);
- ordinary metro rescue remains active and is never replaced by the protagonists;
- the event tests an already active transport-permission problem rather than introducing a new power;
- the chapter-end hook does not come from the accident itself; it comes from the chapter's permission/guarantee consequence.

Forward control: random civilian emergencies must not become the repeated default device for demonstrating each new permission category. Reuse would trigger ARC pattern and AI-first-response review.

### Transcript-mode verdict

PASS. Mechanism knowledge is primarily carried by observed infrastructure behavior, route selection and responsibility consequences. Emergency commands do not mask a mechanism-interview scene.

## Overall result

P0_SEMANTIC_RESULT: PASS

blocking_codes: []

forward_risks:
- RANDOM_CIVILIAN_EMERGENCY_AS_PERMISSION_DEMO_PATTERN
- UI_FIELD_EXPOSITION_REGRESSION
- WINDOW_WORKFLOW_QA_TRANSCRIPT_REGRESSION

Any body blob change invalidates this review for the changed chapter.
