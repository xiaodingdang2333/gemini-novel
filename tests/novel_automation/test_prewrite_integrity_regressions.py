from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
import subprocess
from pathlib import Path

from scripts.novel_automation.prewrite_integrity import (
    bind_authorization_to_contract,
    canonical_contract_sha256,
    prewrite_prose_input_hashes,
    stamp_contract_hash,
    validate_prewrite_integrity,
)
from scripts.novel_automation.workflow_400_cycle import (
    BATCH_WORKING_MEMORY_REF,
    LONG_TERM_MEMORY_REF,
    batch_working_memory_prefix_sha256,
)


class PrewriteIntegrityRegressionTests(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, Path, Path, Path]:
        project = root / "novels" / "Book"
        contract_path = project / "章节合同/CH046_CONTRACT.json"
        auth_path = project / "章节授权/CH046_PREWRITE_AUTHORIZATION.json"
        state_path = project / "状态快照/CH046_BEFORE.json"
        for path in (contract_path, auth_path, state_path):
            path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"formal_until": 45}), encoding="utf-8")
        contract = stamp_contract_hash({
            "schema_version": "2.1",
            "project_id": "fixture",
            "chapter_id": "CH046",
            "contract_state": "IMMUTABLE",
            "planned_target_length": {"min": 2200, "max": 2600},
        })
        contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
        authorization = bind_authorization_to_contract({
            "chapter": "CH046",
            "immutable_contract_ref": "章节合同/CH046_CONTRACT.json",
            "authorized_state_ref": "状态快照/CH046_BEFORE.json",
            "authorized_state_fingerprint": hashlib.sha256(state_path.read_bytes()).hexdigest(),
            "write_authorized": True,
            "result": "AUTHORIZED",
        }, contract)
        auth_path.write_text(json.dumps(authorization, ensure_ascii=False), encoding="utf-8")
        return project, contract_path, auth_path, state_path

    def test_shared_canonical_hash_and_authorization_binding_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, contract_path, auth_path, _ = self._fixture(Path(td))
            contract = json.loads(contract_path.read_text(encoding="utf-8"))
            self.assertEqual(contract["contract_content_sha256"], canonical_contract_sha256(contract))
            self.assertEqual(validate_prewrite_integrity(
                project_root=project,
                chapter="CH046",
                contract_path=contract_path,
                authorization_path=auth_path,
            ), [])

    def test_ch046_wrong_claimed_hash_is_caught_before_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, contract_path, auth_path, _ = self._fixture(Path(td))
            contract = json.loads(contract_path.read_text(encoding="utf-8"))
            contract["contract_content_sha256"] = "83be9593" + "0" * 56
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project,
                chapter="CH046",
                contract_path=contract_path,
                authorization_path=auth_path,
            )
            self.assertIn("IMMUTABLE_CONTRACT_HASH_MISMATCH", reasons)

    def test_wrong_authorization_binding_is_caught_before_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, contract_path, auth_path, _ = self._fixture(Path(td))
            authorization = json.loads(auth_path.read_text(encoding="utf-8"))
            authorization["authorized_contract_sha256"] = "0" * 64
            auth_path.write_text(json.dumps(authorization, ensure_ascii=False), encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project,
                chapter="CH046",
                contract_path=contract_path,
                authorization_path=auth_path,
            )
            self.assertIn("AUTHORIZATION_CONTRACT_MISMATCH", reasons)

    def test_state_snapshot_fingerprint_drift_is_caught(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, contract_path, auth_path, state_path = self._fixture(Path(td))
            state_path.write_text(json.dumps({"formal_until": 44}), encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project,
                chapter="CH046",
                contract_path=contract_path,
                authorization_path=auth_path,
            )
            self.assertIn("AUTHORIZATION_STATE_SNAPSHOT_MISMATCH", reasons)

    def test_four_zero_next_chapter_binds_latest_working_memory_and_prose_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            contract_path = project / "章节合同/CH042_CONTRACT.json"
            auth_path = project / "章节授权/CH042_PREWRITE_AUTHORIZATION.json"
            state_path = project / "状态快照/CH042_BEFORE.json"
            long_path = project / LONG_TERM_MEMORY_REF
            working_path = project / BATCH_WORKING_MEMORY_REF
            for path in (contract_path, auth_path, state_path, long_path, working_path):
                path.parent.mkdir(parents=True, exist_ok=True)
            (project / "正文").mkdir(parents=True, exist_ok=True)
            (project / "草稿").mkdir(parents=True, exist_ok=True)
            for number in range(31, 41):
                (project / "正文" / f"CH{number:03d}_正式.md").write_text(
                    f"# 第{number}章\n\n正式正文{number}\n", encoding="utf-8"
                )
            prior_draft = project / "草稿/CH041_候选.md"
            prior_draft.write_text("# 第41章\n\n第四十一章候选正文。\n", encoding="utf-8")

            state_path.write_text(json.dumps({"formal_until": 40}), encoding="utf-8")
            long_path.write_text(json.dumps({
                "schema_version": "1.0", "project_id": "fixture", "formal_until": 40,
                "facts": [], "character_states": [], "relationships": [], "knowledge_boundaries": [],
                "open_tasks": [], "open_debts": [], "foreshadowing": [], "promises": [], "causal_chains": [],
                "history_index": [],
            }, ensure_ascii=False), encoding="utf-8")
            full_delta = {
                key: [] for key in (
                    "facts_added","debts_opened","debts_resolved","character_state_changes",
                    "relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved",
                    "foreshadowing_opened","foreshadowing_resolved","promises_opened",
                    "promises_resolved","causal_links_added"
                )
            }
            full_delta["facts_added"] = ["第四十一章变化"]
            working = {
                "schema_version": "1.0", "project_id": "fixture", "base_formal_until": 40,
                "chapters": [
                    {"chapter": "CH041", "fact_delta": full_delta},
                    {"chapter": "CH042", "fact_delta": {
                        key: [] for key in full_delta
                    }},
                ],
            }
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")
            contract = stamp_contract_hash({
                "schema_version": "2.1", "project_id": "fixture", "chapter_id": "CH042",
                "contract_state": "IMMUTABLE", "planned_target_length": {"min": 2200, "max": 2600},
            })
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            formal_sha, prior_candidate_sha = prewrite_prose_input_hashes(
                project_root=project,
                formal_directory="正文",
                draft_directory="草稿",
                formal_until=40,
                chapter_number=42,
            )
            authorization = bind_authorization_to_contract({
                "chapter": "CH042",
                "immutable_contract_ref": "章节合同/CH042_CONTRACT.json",
                "authorized_state_ref": "状态快照/CH042_BEFORE.json",
                "authorized_state_fingerprint": hashlib.sha256(state_path.read_bytes()).hexdigest(),
                "long_term_memory_ref": LONG_TERM_MEMORY_REF,
                "long_term_memory_sha256": hashlib.sha256(long_path.read_bytes()).hexdigest(),
                "batch_working_memory_ref": BATCH_WORKING_MEMORY_REF,
                "batch_working_memory_prefix_sha256": batch_working_memory_prefix_sha256(working, prior_count=1),
                "batch_working_memory_read_through": "CH041",
                "memory_inputs_read_before_write": True,
                "recent_formal_prose_sha256": formal_sha,
                "prior_candidate_prose_sha256": prior_candidate_sha,
                "write_authorized": True,
                "result": "AUTHORIZED",
            }, contract)
            auth_path.write_text(json.dumps(authorization, ensure_ascii=False), encoding="utf-8")

            self.assertEqual(validate_prewrite_integrity(
                project_root=project, chapter="CH042", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 40},
                four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            ), [])

            original_prior = prior_draft.read_bytes()
            prior_draft.write_text("# 第41章\n\n第四十一章候选正文已经修改。\n", encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project, chapter="CH042", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 40},
                four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            )
            self.assertIn("AUTHORIZATION_PRIOR_CANDIDATE_PROSE_SHA_MISMATCH", reasons)

            prior_draft.write_bytes(original_prior)
            working["chapters"][0]["fact_delta"]["facts_added"] = ["第四十一章事实变化已经改变"]
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project, chapter="CH042", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 40},
                four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            )
            self.assertIn("AUTHORIZATION_BATCH_WORKING_MEMORY_PREFIX_MISMATCH", reasons)

    def test_title_only_formal_refresh_preserves_recent_formal_authorization_binding(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            for rel in ("章节合同", "章节授权", "状态快照", "工程元数据", "正文", "草稿", "audits"):
                (project / rel).mkdir(parents=True, exist_ok=True)

            old_files = {}
            for number in (1, 2):
                path = project / "正文" / f"CH{number:03d}_旧标题.md"
                path.write_text(f"# 第{number:03d}章 旧标题\n\n正文主体{number}。\n", encoding="utf-8")
                raw = path.read_bytes()
                newline = raw.find(b"\n")
                old_files[number] = {
                    "path": path,
                    "full": hashlib.sha256(raw).hexdigest(),
                    "body": hashlib.sha256(raw[newline + 1:]).hexdigest(),
                }

            state_path = project / "状态快照/CH003_BEFORE.json"
            state_path.write_text(json.dumps({"formal_until": 2}), encoding="utf-8")
            long_path = project / LONG_TERM_MEMORY_REF
            long_path.write_text(json.dumps({"schema_version": "1.0", "project_id": "fixture"}), encoding="utf-8")
            working = {"schema_version": "1.0", "project_id": "fixture", "base_formal_until": 2, "chapters": []}
            working_path = project / BATCH_WORKING_MEMORY_REF
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")

            contract = stamp_contract_hash({
                "schema_version": "2.1", "project_id": "fixture", "chapter_id": "CH003",
                "contract_state": "IMMUTABLE", "planned_target_length": {"min": 1, "max": 100},
            })
            contract_path = project / "章节合同/CH003_CONTRACT.json"
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            formal_sha, candidate_sha = prewrite_prose_input_hashes(
                project_root=project, formal_directory="正文", draft_directory="草稿",
                formal_until=2, chapter_number=3,
            )
            auth = bind_authorization_to_contract({
                "chapter": "CH003",
                "immutable_contract_ref": "章节合同/CH003_CONTRACT.json",
                "authorized_state_ref": "状态快照/CH003_BEFORE.json",
                "authorized_state_fingerprint": hashlib.sha256(state_path.read_bytes()).hexdigest(),
                "long_term_memory_ref": LONG_TERM_MEMORY_REF,
                "long_term_memory_sha256": hashlib.sha256(long_path.read_bytes()).hexdigest(),
                "batch_working_memory_ref": BATCH_WORKING_MEMORY_REF,
                "batch_working_memory_prefix_sha256": batch_working_memory_prefix_sha256(working, prior_count=0),
                "batch_working_memory_read_through": "CH002",
                "memory_inputs_read_before_write": True,
                "recent_formal_prose_sha256": formal_sha,
                "prior_candidate_prose_sha256": candidate_sha,
                "write_authorized": True,
                "result": "AUTHORIZED",
            }, contract)
            auth_path = project / "章节授权/CH003_PREWRITE_AUTHORIZATION.json"
            auth_path.write_text(json.dumps(auth, ensure_ascii=False), encoding="utf-8")

            audit_rows = []
            for number in (1, 2):
                old = old_files[number]
                new_path = project / "正文" / f"CH{number:03d}_新标题.md"
                old["path"].rename(new_path)
                raw = new_path.read_bytes()
                newline = raw.find(b"\n")
                body = raw[newline + 1:]
                new_raw = f"# 第{number:03d}章 新标题\n".encode("utf-8") + body
                new_path.write_bytes(new_raw)
                audit_rows.append({
                    "chapter": f"CH{number:03d}",
                    "scope": "FORMAL_AND_DRAFT_TITLE_ONLY",
                    "old_full_sha256": old["full"],
                    "new_full_sha256": hashlib.sha256(new_raw).hexdigest(),
                    "body_sha256_before": old["body"],
                    "body_sha256_after": hashlib.sha256(body).hexdigest(),
                    "body_unchanged": True,
                })
            (project / "audits/CHAPTER_TITLE_ONLY_REVISION_20260913.json").write_text(
                json.dumps({"chapters": audit_rows}, ensure_ascii=False), encoding="utf-8"
            )

            self.assertEqual(validate_prewrite_integrity(
                project_root=project, chapter="CH003", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 2},
                four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            ), [])

            changed = project / "正文/CH002_新标题.md"
            changed.write_text(changed.read_text(encoding="utf-8") + "正文真的变化。\n", encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project, chapter="CH003", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 2},
                four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            )
            self.assertIn("AUTHORIZATION_RECENT_FORMAL_PROSE_SHA_MISMATCH", reasons)

    def test_title_only_candidate_refresh_preserves_prior_candidate_authorization_binding(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            for rel in ("章节合同", "章节授权", "状态快照", "工程元数据", "正文", "草稿", "audits"):
                (project / rel).mkdir(parents=True, exist_ok=True)

            for number in (1, 2):
                (project / "正文" / f"CH{number:03d}_正式.md").write_text(
                    f"# 第{number:03d}章 正式\n\n正式正文{number}。\n", encoding="utf-8"
                )
            prior = project / "草稿/CH003_旧标题.md"
            prior.write_text("# 第003章 旧标题\n\n第三章候选正文主体。\n", encoding="utf-8")
            old_raw = prior.read_bytes()
            newline = old_raw.find(b"\n")
            old_full = hashlib.sha256(old_raw).hexdigest()
            body_sha = hashlib.sha256(old_raw[newline + 1:]).hexdigest()

            state_path = project / "状态快照/CH004_BEFORE.json"
            state_path.write_text(json.dumps({"formal_until": 2}), encoding="utf-8")
            long_path = project / LONG_TERM_MEMORY_REF
            long_path.write_text(json.dumps({"schema_version": "1.0", "project_id": "fixture"}), encoding="utf-8")
            delta = {key: [] for key in (
                "facts_added","debts_opened","debts_resolved","character_state_changes",
                "relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved",
                "foreshadowing_opened","foreshadowing_resolved","promises_opened",
                "promises_resolved","causal_links_added"
            )}
            working = {
                "schema_version": "1.0", "project_id": "fixture", "base_formal_until": 2,
                "chapters": [
                    {"chapter": "CH003", "fact_delta": delta},
                    {"chapter": "CH004", "fact_delta": {key: [] for key in delta}},
                ],
            }
            working_path = project / BATCH_WORKING_MEMORY_REF
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")

            contract = stamp_contract_hash({
                "schema_version": "2.1", "project_id": "fixture", "chapter_id": "CH004",
                "contract_state": "IMMUTABLE", "planned_target_length": {"min": 1, "max": 100},
            })
            contract_path = project / "章节合同/CH004_CONTRACT.json"
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            formal_sha, candidate_sha = prewrite_prose_input_hashes(
                project_root=project, formal_directory="正文", draft_directory="草稿",
                formal_until=2, chapter_number=4,
            )
            auth = bind_authorization_to_contract({
                "chapter": "CH004",
                "immutable_contract_ref": "章节合同/CH004_CONTRACT.json",
                "authorized_state_ref": "状态快照/CH004_BEFORE.json",
                "authorized_state_fingerprint": hashlib.sha256(state_path.read_bytes()).hexdigest(),
                "long_term_memory_ref": LONG_TERM_MEMORY_REF,
                "long_term_memory_sha256": hashlib.sha256(long_path.read_bytes()).hexdigest(),
                "batch_working_memory_ref": BATCH_WORKING_MEMORY_REF,
                "batch_working_memory_prefix_sha256": batch_working_memory_prefix_sha256(working, prior_count=1),
                "batch_working_memory_read_through": "CH003",
                "memory_inputs_read_before_write": True,
                "recent_formal_prose_sha256": formal_sha,
                "prior_candidate_prose_sha256": candidate_sha,
                "write_authorized": True,
                "result": "AUTHORIZED",
            }, contract)
            auth_path = project / "章节授权/CH004_PREWRITE_AUTHORIZATION.json"
            auth_path.write_text(json.dumps(auth, ensure_ascii=False), encoding="utf-8")

            new_path = project / "草稿/CH003_新标题.md"
            prior.rename(new_path)
            body = old_raw[newline + 1:]
            new_raw = b"# \xe7\xac\xac003\xe7\xab\xa0 \xe6\x96\xb0\xe6\xa0\x87\xe9\xa2\x98\n" + body
            new_path.write_bytes(new_raw)
            audit = {
                "chapters": [{
                    "chapter": "CH003", "scope": "DRAFT_TITLE_ONLY",
                    "old_full_sha256": old_full,
                    "new_full_sha256": hashlib.sha256(new_raw).hexdigest(),
                    "body_sha256_before": body_sha,
                    "body_sha256_after": hashlib.sha256(body).hexdigest(),
                    "body_unchanged": True,
                }]
            }
            (project / "audits/CHAPTER_TITLE_ONLY_REVISION_20260913.json").write_text(
                json.dumps(audit, ensure_ascii=False), encoding="utf-8"
            )

            self.assertEqual(validate_prewrite_integrity(
                project_root=project, chapter="CH004", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 2},
                four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            ), [])

            new_path.write_text(new_path.read_text(encoding="utf-8") + "候选正文真的变化。\n", encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project, chapter="CH004", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 2},
                four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            )
            self.assertIn("AUTHORIZATION_PRIOR_CANDIDATE_PROSE_SHA_MISMATCH", reasons)

    def test_server_targeted_revision_preserves_original_prewrite_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            for rel in ("章节合同", "章节授权", "状态快照", "工程元数据", "草稿", "正文", "audits"):
                (project / rel).mkdir(parents=True, exist_ok=True)
            ch1 = project / "草稿/CH001_候选.md"
            ch2 = project / "草稿/CH002_候选.md"
            ch1.write_text("# 第1章\n\n第一章原始候选。\n", encoding="utf-8")
            ch2.write_text("# 第2章\n\n第二章候选。\n", encoding="utf-8")
            state_path = project / "状态快照/CH002_BEFORE.json"
            state_path.write_text(json.dumps({"formal_until": 0}), encoding="utf-8")
            long_path = project / LONG_TERM_MEMORY_REF
            long_path.write_text(json.dumps({"schema_version":"1.0","project_id":"fixture"}), encoding="utf-8")
            delta = {key: [] for key in (
                "facts_added","debts_opened","debts_resolved","character_state_changes",
                "relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved",
                "foreshadowing_opened","foreshadowing_resolved","promises_opened",
                "promises_resolved","causal_links_added"
            )}
            delta["facts_added"] = ["第一章原始事实"]
            working = {"schema_version":"1.0","project_id":"fixture","base_formal_until":0,"chapters":[
                {"chapter":"CH001","fact_delta":delta}, {"chapter":"CH002","fact_delta":{k:[] for k in delta}}
            ]}
            working_path = project / BATCH_WORKING_MEMORY_REF
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")
            contract = stamp_contract_hash({
                "schema_version":"2.1","project_id":"fixture","chapter_id":"CH002",
                "contract_state":"IMMUTABLE","planned_target_length":{"min":1,"max":100}
            })
            contract_path = project / "章节合同/CH002_CONTRACT.json"
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            formal_sha, candidate_sha = prewrite_prose_input_hashes(
                project_root=project, formal_directory="正文", draft_directory="草稿",
                formal_until=0, chapter_number=2,
            )
            auth = bind_authorization_to_contract({
                "chapter":"CH002","immutable_contract_ref":"章节合同/CH002_CONTRACT.json",
                "authorized_state_ref":"状态快照/CH002_BEFORE.json",
                "authorized_state_fingerprint":hashlib.sha256(state_path.read_bytes()).hexdigest(),
                "long_term_memory_ref":LONG_TERM_MEMORY_REF,
                "long_term_memory_sha256":hashlib.sha256(long_path.read_bytes()).hexdigest(),
                "batch_working_memory_ref":BATCH_WORKING_MEMORY_REF,
                "batch_working_memory_prefix_sha256":batch_working_memory_prefix_sha256(working, prior_count=1),
                "batch_working_memory_read_through":"CH001","memory_inputs_read_before_write":True,
                "recent_formal_prose_sha256":formal_sha,"prior_candidate_prose_sha256":candidate_sha,
                "write_authorized":True,"result":"AUTHORIZED",
            }, contract)
            auth_path = project / "章节授权/CH002_PREWRITE_AUTHORIZATION.json"
            auth_path.write_text(json.dumps(auth, ensure_ascii=False), encoding="utf-8")
            original_sha = hashlib.sha256(ch1.read_bytes()).hexdigest()
            review = {
                "schema_version":"1.0","reviewer_type":"SERVER_CODEX_CONTEXT_ISOLATED",
                "context_isolation":True,"result":"TARGETED_REVISION_REQUIRED",
                "chapter_sha256":{"CH001":original_sha,"CH002":hashlib.sha256(ch2.read_bytes()).hexdigest()},
                "findings":[{"chapter":"CH001","location":"CH001结尾","evidence":"旧证据",
                    "reason":"需要修订","minimal_revision":"仅修改CH001相关段落",
                    "preserve":"保留其余正文"}],
            }
            review_path = project / "audits/ISOLATED_CODEX_REVIEW_CH001_CH002.json"
            review_path.write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
            ch1.write_text("# 第1章\n\n第一章按服务器意见定点修订。\n", encoding="utf-8")
            working["chapters"][0]["fact_delta"]["facts_added"] = ["第一章修订后事实"]
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(validate_prewrite_integrity(
                project_root=project, chapter="CH002", contract_path=contract_path, authorization_path=auth_path,
                project_state={"formal_until":0}, four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            ), [])

            review["result"] = "BLOCKED"
            review_path.write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(validate_prewrite_integrity(
                project_root=project, chapter="CH002", contract_path=contract_path, authorization_path=auth_path,
                project_state={"formal_until":0}, four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            ), [])

            review["findings"][0]["chapter"] = "CH002"
            review["findings"][0]["location"] = "CH002结尾"
            review["findings"][0]["minimal_revision"] = "仅修改CH002"
            review_path.write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project, chapter="CH002", contract_path=contract_path, authorization_path=auth_path,
                project_state={"formal_until":0}, four_zero_project=True, formal_directory="正文", draft_directory="草稿",
            )
            self.assertIn("AUTHORIZATION_PRIOR_CANDIDATE_PROSE_SHA_MISMATCH", reasons)
            self.assertIn("AUTHORIZATION_BATCH_WORKING_MEMORY_PREFIX_MISMATCH", reasons)

    def test_creation_time_314_stamp_requires_exact_git_backed_repair_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, contract_path, auth_path, _ = self._fixture(root)
            contract = json.loads(contract_path.read_text(encoding="utf-8"))
            contract["workflow_version"] = "3.1.4"
            contract["contract_content_sha256"] = "a" * 64
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            authorization = json.loads(auth_path.read_text(encoding="utf-8"))
            authorization["authorized_contract_sha256"] = "a" * 64
            auth_path.write_text(json.dumps(authorization, ensure_ascii=False), encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "historical creation"], cwd=root, check=True)
            source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            authorization["historical_note"] = "state binding reviewed"
            auth_path.write_text(json.dumps(authorization, ensure_ascii=False), encoding="utf-8")
            subprocess.run(["git", "add", str(auth_path)], cwd=root, check=True)
            subprocess.run(["git", "commit", "-qm", "later state binding correction"], cwd=root, check=True)
            receipt = {
                "schema_version": "1.0",
                "transaction_type": "HISTORICAL_CONTRACT_STAMP_REPAIR",
                "project_id": "fixture",
                "chapter": "CH046",
                "source_git_commit": source,
                "contract_ref": "章节合同/CH046_CONTRACT.json",
                "authorization_ref": "章节授权/CH046_PREWRITE_AUTHORIZATION.json",
                "before_contract_content_sha256": "a" * 64,
                "after_canonical_contract_sha256": canonical_contract_sha256(contract),
                "repair_method": "PRESERVE_AUTHORIZED_BYTES_AND_ACCEPT_CREATION_TIME_STAMP",
                "reason": "CREATION_TIME_DERIVED_STAMP_ERROR",
            }
            receipt_path = project / "提交事务/HISTORICAL_CONTRACT_STAMP_REPAIR_CH046.json"
            receipt_path.parent.mkdir(parents=True)
            receipt_path.write_text(json.dumps(receipt, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(validate_prewrite_integrity(
                project_root=project, chapter="CH046", contract_path=contract_path,
                authorization_path=auth_path,
            ), [])
            relative_project = Path(os.path.relpath(project, Path.cwd()))
            self.assertEqual(validate_prewrite_integrity(
                project_root=relative_project, chapter="CH046",
                contract_path=relative_project / "章节合同/CH046_CONTRACT.json",
                authorization_path=relative_project / "章节授权/CH046_PREWRITE_AUTHORIZATION.json",
            ), [])
            receipt["source_git_commit"] = "0" * 40
            receipt_path.write_text(json.dumps(receipt, ensure_ascii=False), encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project, chapter="CH046", contract_path=contract_path,
                authorization_path=auth_path,
            )
            self.assertIn("IMMUTABLE_CONTRACT_HASH_MISMATCH", reasons)


if __name__ == "__main__":
    unittest.main()
