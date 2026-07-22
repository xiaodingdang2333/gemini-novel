import importlib.util
import unittest
from pathlib import Path


MODULE = Path(__file__).resolve().parents[1] / "scripts" / "novel_git_directional_sample_orchestrator.py"
SPEC = importlib.util.spec_from_file_location("directional", MODULE)
directional = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(directional)


def task(count: int, candidates: int = 1):
    directions = []
    for index in range(1, count + 1):
        directions.append({
            "direction_id": f"D{index}", "name": f"direction {index}", "functional_duty": "test duty",
            "material_scope": "full_authorized_text" if index % 2 else "key_chapter_packet",
            "full_text_required": index % 2 == 1, "material_scope_reason": "test",
            "candidates": [{"title": f"book {number}", "author": "author", "channel": "test", "identity_confidence": "exact"} for number in range(candidates)],
        })
    return {"task_id": "TEST-DIRECTIONAL-001", "requested_by": "user", "target_platform": "test", "directions": directions,
            "success_policy": {"required_direction_count": count}}


class DirectionalTaskTests(unittest.TestCase):
    def test_direction_count_is_dynamic(self):
        for count in (1, 3, 6):
            with self.subTest(count=count):
                value = task(count)
                directional.validate_task(value)
                self.assertEqual(len(directional.default_parent_status(value)["directions"]), count)

    def test_required_direction_count_mismatch_fails_closed(self):
        value = task(3); value["success_policy"]["required_direction_count"] = 2
        with self.assertRaises(ValueError):
            directional.validate_task(value)

    def test_candidate_count_is_dynamic_and_preserved(self):
        value = task(1, candidates=3)
        child = directional.build_child_request(value, value["directions"][0])
        self.assertEqual(child["max_attempts"], 3)
        self.assertEqual(len(child["books"]), 3)

    def test_unvalidated_book_cannot_complete_direction(self):
        child = {"books": [{"quality_status": "effective", "material_scope": "key_chapter_packet", "acquisition_status": "packet_ready", "packet_path": "x", "packet_git_push_status": "pushed", "teardown_status": "blocked", "teardown_validation_status": "failed", "kb_merge_eligible": False}]}
        self.assertIsNone(directional.effective_book_for_direction(child, "key_chapter_packet"))

    def test_validated_book_can_complete_direction(self):
        book = {"quality_status": "effective", "material_scope": "key_chapter_packet", "acquisition_status": "teardown_ready", "packet_path": "x", "packet_git_push_status": "pushed", "teardown_status": "completed", "teardown_validation_status": "passed", "kb_merge_eligible": True}
        self.assertIs(directional.effective_book_for_direction({"books": [book]}, "key_chapter_packet"), book)


if __name__ == "__main__":
    unittest.main()
