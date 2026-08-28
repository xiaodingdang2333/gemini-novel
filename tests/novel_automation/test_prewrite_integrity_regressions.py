from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.prewrite_integrity import (
    bind_authorization_to_contract,
    canonical_contract_sha256,
    stamp_contract_hash,
    validate_prewrite_integrity,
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


if __name__ == "__main__":
    unittest.main()
