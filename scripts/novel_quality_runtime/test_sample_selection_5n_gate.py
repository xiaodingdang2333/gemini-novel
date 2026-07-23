#!/usr/bin/env python3
from __future__ import annotations
import copy, unittest
from validate_sample_selection_5n_gate import validate


def candidate(i):
    return {"title":f"书{i}","author":f"作者{i}","selection_reason":"覆盖目标方向","dedup_status":"CHECKED"}


def base_payload():
    return {
        "workflow_version":"2.2-LTS",
        "protocol_id":"SAMPLE_SELECTION_5N_MACHINE_GATE",
        "candidate_multiplier":5,
        "ruleset_load_receipt":{
            "status":"PASS",
            "loaded_rules":["SAMPLE_SELECTION_5N_MACHINE_GATE","SAMPLE_SELECTION_REQUEST","PROTOCOL_INDEX","EFFECTIVE_RULESET"],
            "ruleset_files":[{"path":"workflow/v2.2-LTS/PROTOCOL_INDEX.json","sha256":"a"*64}],
            "task_scope":"sample selection",
            "generated_at":"2026-07-23T00:00:00Z"
        },
        "directions":[
            {"direction_id":"D01","direction_name":"方向一","required_samples":3,"required_candidate_count":15,"candidates":[candidate(i) for i in range(1,16)]},
            {"direction_id":"D02","direction_name":"方向二","required_samples":2,"required_candidate_count":10,"candidates":[candidate(i) for i in range(16,26)]},
            {"direction_id":"D03","direction_name":"方向三","required_samples":1,"required_candidate_count":5,"candidates":[candidate(i) for i in range(26,31)]}
        ],
        "declared_total_required_samples":6,
        "declared_total_required_candidates":30
    }


class GateTests(unittest.TestCase):
    def run_gate(self,payload): return validate(payload,"input.json","0"*64)
    def test_valid_15_10_5_passes(self): self.assertEqual(self.run_gate(base_payload())["status"],"PASS")
    def test_n3_with_five_candidates_fails(self):
        p=base_payload(); p["directions"][0]["candidates"]=p["directions"][0]["candidates"][:5]
        self.assertEqual(self.run_gate(p)["status"],"FAIL")
    def test_total_ok_but_direction_short_fails(self):
        p=base_payload(); moved=p["directions"][0]["candidates"].pop(); p["directions"][1]["candidates"].append(moved)
        self.assertIn("SAMPLE_SELECTION_CANDIDATE_POOL_INSUFFICIENT",{x["code"] for x in self.run_gate(p)["errors"]})
    def test_duplicate_reduces_unique_count(self):
        p=base_payload(); p["directions"][2]["candidates"][-1]=copy.deepcopy(p["directions"][2]["candidates"][0])
        codes={x["code"] for x in self.run_gate(p)["errors"]}
        self.assertIn("DIRECTION_CANDIDATE_DUPLICATE",codes); self.assertIn("SAMPLE_SELECTION_CANDIDATE_POOL_INSUFFICIENT",codes)
    def test_cross_direction_duplicate_fails(self):
        p=base_payload(); p["directions"][1]["candidates"][0]=copy.deepcopy(p["directions"][0]["candidates"][0])
        codes={x["code"] for x in self.run_gate(p)["errors"]}
        self.assertIn("CROSS_DIRECTION_CANDIDATE_DUPLICATE",codes); self.assertIn("GLOBAL_UNIQUE_CANDIDATE_POOL_INSUFFICIENT",codes)
    def test_missing_author_fails(self):
        p=base_payload(); p["directions"][0]["candidates"][0]["author"]=""
        self.assertEqual(self.run_gate(p)["status"],"FAIL")
    def test_missing_ruleset_receipt_fails(self):
        p=base_payload(); p.pop("ruleset_load_receipt")
        self.assertEqual(self.run_gate(p)["status"],"FAIL")

if __name__=="__main__": unittest.main()
