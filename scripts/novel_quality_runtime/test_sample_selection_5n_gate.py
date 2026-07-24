#!/usr/bin/env python3
from __future__ import annotations

import copy
import unittest

from validate_sample_selection_5n_gate import validate

CONTEXT = ("3.0.1", "RULESET_TEST", "b" * 64, "workflow/current/EFFECTIVE_RULESET.json")


def candidate(index):
    return {
        "title": f"书{index}",
        "author": f"作者{index}",
        "selection_reason": "覆盖目标方向",
        "dedup_status": "CHECKED",
        "legal_access_basis": "官方公开页面或用户自有合法文本",
    }


def base_payload():
    return {
        "workflow_version": "3.0.1",
        "protocol_id": "SAMPLE_SELECTION_5N_MACHINE_GATE",
        "candidate_multiplier": 5,
        "ruleset_load_receipt": {
            "status": "PASS",
            "ruleset_id": "RULESET_TEST",
            "ruleset_manifest_sha256": "b" * 64,
            "loaded_rules": ["SAMPLE_SELECTION_5N_MACHINE_GATE", "RESEARCH_RISK_POLICY", "EFFECTIVE_RULESET"],
            "ruleset_files": [{"path": "workflow/current/EFFECTIVE_RULESET.json", "sha256": "b" * 64}],
            "task_scope": "enhanced sample selection",
            "generated_at": "2026-07-24T00:00:00Z",
        },
        "directions": [
            {"direction_id":"D01","direction_name":"方向一","required_samples":3,"required_candidate_count":15,"candidates":[candidate(i) for i in range(1,16)]},
            {"direction_id":"D02","direction_name":"方向二","required_samples":2,"required_candidate_count":10,"candidates":[candidate(i) for i in range(16,26)]},
            {"direction_id":"D03","direction_name":"方向三","required_samples":1,"required_candidate_count":5,"candidates":[candidate(i) for i in range(26,31)]},
        ],
        "declared_total_required_samples": 6,
        "declared_total_required_candidates": 30,
    }


class GateTests(unittest.TestCase):
    def run_gate(self, payload):
        return validate(payload, "input.json", "0" * 64, CONTEXT)

    def test_valid_15_10_5_passes(self):
        self.assertEqual(self.run_gate(base_payload())["status"], "PASS")

    def test_wrong_workflow_version_fails(self):
        payload = base_payload()
        payload["workflow_version"] = "3.0.0"
        self.assertIn("WORKFLOW_VERSION_MISMATCH", {item["code"] for item in self.run_gate(payload)["errors"]})

    def test_direction_shortfall_fails(self):
        payload = base_payload()
        payload["directions"][0]["candidates"] = payload["directions"][0]["candidates"][:5]
        self.assertIn("SAMPLE_SELECTION_CANDIDATE_POOL_INSUFFICIENT", {item["code"] for item in self.run_gate(payload)["errors"]})

    def test_duplicate_reduces_unique_count(self):
        payload = base_payload()
        payload["directions"][2]["candidates"][-1] = copy.deepcopy(payload["directions"][2]["candidates"][0])
        codes = {item["code"] for item in self.run_gate(payload)["errors"]}
        self.assertIn("DIRECTION_CANDIDATE_DUPLICATE", codes)
        self.assertIn("SAMPLE_SELECTION_CANDIDATE_POOL_INSUFFICIENT", codes)

    def test_cross_direction_duplicate_fails(self):
        payload = base_payload()
        payload["directions"][1]["candidates"][0] = copy.deepcopy(payload["directions"][0]["candidates"][0])
        codes = {item["code"] for item in self.run_gate(payload)["errors"]}
        self.assertIn("CROSS_DIRECTION_CANDIDATE_DUPLICATE", codes)

    def test_missing_legal_access_basis_fails(self):
        payload = base_payload()
        payload["directions"][0]["candidates"][0]["legal_access_basis"] = ""
        self.assertIn("LEGAL_ACCESS_BASIS_MISSING", {item["code"] for item in self.run_gate(payload)["errors"]})

    def test_stale_ruleset_receipt_fails(self):
        payload = base_payload()
        payload["ruleset_load_receipt"]["ruleset_manifest_sha256"] = "a" * 64
        self.assertIn("RULESET_MANIFEST_SHA_MISMATCH", {item["code"] for item in self.run_gate(payload)["errors"]})


if __name__ == "__main__":
    unittest.main()
