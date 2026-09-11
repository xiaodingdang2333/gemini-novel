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

    def test_four_zero_next_chapter_binds_latest_working_memory_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            contract_path = project / "章节合同/CH047_CONTRACT.json"
            auth_path = project / "章节授权/CH047_PREWRITE_AUTHORIZATION.json"
            state_path = project / "状态快照/CH047_BEFORE.json"
            long_path = project / LONG_TERM_MEMORY_REF
            working_path = project / BATCH_WORKING_MEMORY_REF
            for path in (contract_path, auth_path, state_path, long_path, working_path):
                path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps({"formal_until": 45}), encoding="utf-8")
            long_path.write_text(json.dumps({
                "schema_version": "1.0", "project_id": "fixture", "formal_until": 45,
                "facts": [], "character_states": [], "relationships": [], "knowledge_boundaries": [],
                "open_tasks": [], "open_debts": [], "foreshadowing": [], "promises": [], "causal_chains": [],
            }, ensure_ascii=False), encoding="utf-8")
            working = {
                "schema_version": "1.0", "project_id": "fixture", "base_formal_until": 45,
                "chapters": [
                    {"chapter": "CH046", "web_self_review_result": "PASS", "fact_delta": {"facts_added": ["第一章变化"]}},
                    {"chapter": "CH047", "web_self_review_result": "PASS", "fact_delta": {"facts_added": ["第二章变化"]}},
                ],
            }
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")
            contract = stamp_contract_hash({
                "schema_version": "2.1", "project_id": "fixture", "chapter_id": "CH047",
                "contract_state": "IMMUTABLE", "planned_target_length": {"min": 2200, "max": 2600},
            })
            contract_path.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            authorization = bind_authorization_to_contract({
                "chapter": "CH047",
                "immutable_contract_ref": "章节合同/CH047_CONTRACT.json",
                "authorized_state_ref": "状态快照/CH047_BEFORE.json",
                "authorized_state_fingerprint": hashlib.sha256(state_path.read_bytes()).hexdigest(),
                "long_term_memory_ref": LONG_TERM_MEMORY_REF,
                "long_term_memory_sha256": hashlib.sha256(long_path.read_bytes()).hexdigest(),
                "batch_working_memory_ref": BATCH_WORKING_MEMORY_REF,
                "batch_working_memory_prefix_sha256": batch_working_memory_prefix_sha256(working, prior_count=1),
                "batch_working_memory_read_through": "CH046",
                "memory_inputs_read_before_write": True,
                "write_authorized": True,
                "result": "AUTHORIZED",
            }, contract)
            auth_path.write_text(json.dumps(authorization, ensure_ascii=False), encoding="utf-8")

            self.assertEqual(validate_prewrite_integrity(
                project_root=project, chapter="CH047", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 45},
                four_zero_project=True,
            ), [])

            working["chapters"][0]["fact_delta"]["facts_added"] = ["第一章变化已经被改写"]
            working_path.write_text(json.dumps(working, ensure_ascii=False), encoding="utf-8")
            reasons = validate_prewrite_integrity(
                project_root=project, chapter="CH047", contract_path=contract_path,
                authorization_path=auth_path, project_state={"formal_until": 45},
                four_zero_project=True,
            )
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
