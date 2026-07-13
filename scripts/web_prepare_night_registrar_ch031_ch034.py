#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
BLOBS = {
    31: "a1526de5e8b1565d85c85918f7156f4283ffb9c2",
    32: "13a98fbd153ad123e5cb7142d316699cf2e98eaa",
    33: "243ad6860df7ba50c07ef37bd71d46ecb7eb4232",
    34: "ed4e29f50c326e2f2e9f209b8070f3158bd33634",
}
FILES = {
    31: "正文/第031章_限制停下来的时候.md",
    32: "正文/第032章_谁都别替整家医院签字.md",
    33: "正文/第033章_先把失败写在成功前面.md",
    34: "正文/第034章_医院终于记住了三个人.md",
}
SEMANTICS = {
31: {
"continuity_from_ch030":"PASS","restriction_components_reviewed_separately":"PASS","shared_metal_limit_narrowed_by_current_evidence":"PASS","event_continuity_not_confused_with_action_restriction":"PASS","patient_appeal_changes_process":"PASS","actor001_manual_identity_verification_uses_independent_records":"PASS","actor002_not_allowed_as_medical_identity_witness":"PASS","actor002_advisory_role_not_restored":"PASS","new_information_index_protocol_preserves_professional_fracture":"PASS","hospital_prototype_hook_causal":"PASS","no_romance_shortcut":"PASS"},
32: {
"continuity_from_ch031":"PASS","prototype_fields_emerge_from_role_refusals_not_abstract_meeting":"PASS","bedside_clinical_sample_restriction_and_scope_signatures_separated":"PASS","patient_self_report_refusal_appeal_withdrawal_slots_preserved":"PASS","actor001_guarantee_limited_to_event_scope_and_expiry":"PASS","shift_handoff_inherits_facts_not_conclusions":"PASS","witness_withdrawal_does_not_silently_transfer_to_actor001":"PASS","actor002_not_used_as_prototype_designer":"PASS","not_full_identity_or_cross_hospital_permission":"PASS","four_failure_modes_locked":"PASS"},
33: {
"continuity_from_ch032":"PASS","no_patient_exposed_to_new_induced_risk":"PASS","failure_tests_use_isolated_copies":"PASS","bedside_anchor_drift_stops_future_append_only":"PASS","sample_conflict_goes_to_unattributed_zone":"PASS","information_withdrawal_blocks_only_dependent_component":"PASS","witness_withdrawal_does_not_transfer_to_actor001":"PASS","staffing_cost_visible":"PASS","actor002_source_index_used_without_advisory_restoration":"PASS","live_handoff_hook_causal":"PASS"},
34: {
"continuity_from_ch033":"PASS","real_shift_handoff_uses_signed_facts_not_oral_memory":"PASS","three_patients_receive_distinct_executable_results":"PASS","no_full_medical_identity_or_cross_hospital_permission":"PASS","prototype_limited_to_third_hospital_current_event":"PASS","actor001_mirror_limit_not_auto_restored":"PASS","actor002_professional_trust_fracture_preserved":"PASS","arc003_payoff_complete":"PASS","47_is_record_count_not_person_count":"PASS","no_batch_queue_or_batch_restore_freeze":"PASS","arc004_hook_causal":"PASS"}
}


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    candidate = PROJECT / "草稿"
    candidate.mkdir(parents=True, exist_ok=True)
    for n in range(31, 35):
        source = PROJECT / FILES[n]
        if not source.exists():
            raise SystemExit(f"missing {source}")
        shutil.copyfile(source, candidate / f"CH{n:03d}-R1.md")
        provisional = {
            "schema_version":"1.1",
            "qa_id":f"YB-HJ-CH{n:03d}-PROVISIONAL-STRONG-QA-20260713",
            "chapter":f"CH{n:03d}",
            "formal_path":FILES[n],
            "formal_git_blob_sha":BLOBS[n],
            "contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md",
            "candidate_ref":f"草稿/CH{n:03d}-R1.md",
            "qa_result":"PENDING_MACHINE_P0_AND_READY",
            "critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE",
            "semantic_checks":SEMANTICS[n],
            "blocking_codes":["CURRENT_BLOB_MACHINE_P0_NOT_YET_COMMITTED","CURRENT_BLOB_READY_PROMOTION_NOT_YET_COMMITTED"]
        }
        write_json(PROJECT / f"audits/CHAPTER_STRONG_QA_CH{n:03d}_PROVISIONAL_20260713.json", provisional)
        tx = {
            "schema_version":"1.2",
            "transaction_id":f"COMMIT_CH{n:03d}_R1",
            "chapter":f"CH{n:03d}",
            "formal_path":FILES[n],
            "formal_git_blob_sha":BLOBS[n],
            "candidate_ref":f"草稿/CH{n:03d}-R1.md",
            "contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md",
            "provisional_qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_PROVISIONAL_20260713.json",
            "execution_origin":"web_chatgpt","execution_owner":"web_chatgpt",
            "transaction_state":"PENDING_MACHINE_QUALITY","qa_result":"PENDING",
            "state_applied":False,"route_updated":False,"result":"PENDING",
            "required_machine_outputs":{
                "p0_manifest_ref":"audits/P0_NUMERIC_MANIFEST_CH031_CH034_R1_WEB_CI_20260713.json",
                "ready_manifest_ref":"检查点/HOLISTIC_READY_PROMOTION_CH031_CH034_R1_WEB_CI_20260713.json"
            },
            "next_action":"RUN_CH031_CH034_EXACT_BLOB_MACHINE_QUALITY"
        }
        write_json(PROJECT / f"提交事务/COMMIT_CH{n:03d}_R1.json", tx)

if __name__ == "__main__":
    main()
