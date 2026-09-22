import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / 'scripts' / 'novel_quality_runtime'
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

from first_100k_story_engine import gate_required, load_and_validate, validate_payload


def valid_payload(project_id='TEST'):
    bands=[]
    for band in ['0-20000','20000-40000','40000-60000','60000-80000','80000-100000']:
        bands.append({
            'band':band,
            'dominant_event_chain':['外部事件主动打破现状并迫使主角行动','主角选择造成新的现实后果与关系变化'],
            'story_state_change':'本阶段结束时人物目标、风险或资源状态发生不可逆变化',
            'new_pressure':'外部人物或世界继续主动施压，不能只靠主角自设实验推进',
            'payoff_or_reversal':'至少兑现一个此前承诺并产生新的因果方向，而非只增加设定知识',
            'reader_pull':'结尾留下来自事件后果的新问题，让读者关心下一步会发生什么',
        })
    return {
        'schema_version':'1.0','project_id':project_id,'workflow_version':'4.1.0','status':'PASS',
        'planning_horizon_words':100000,'scope_rule':'FIRST_100K_ONLY_NOT_TOTAL_BOOK_TARGET',
        'story_engine':{
            'core_loop':'人物目标与外部压力不断碰撞，每次选择都会制造下一轮更具体的冲突',
            'external_pressure_source':'外部人物、组织、环境与关系都能主动发动事件，而非等待主角做试验',
            'escalation_rule':'每次阶段推进必须改变风险、资源、关系或目标，不能只把同一问题测得更精确',
            'character_cost_rule':'关键选择必须让人物付出关系、机会、资源或安全上的真实代价',
            'event_over_explanation_rule':'设定规则优先在真实事件中被看见，禁止为了证明规则单独拆成解释章',
        },
        'story_bands':bands,
        'event_density':{
            'every_chapter_must_change_story_state':True,
            'max_consecutive_analysis_or_experiment_dominant_chapters':1,
            'pure_rule_proof_chapter_forbidden':True,
            'setting_or_rule_proof_must_ride_on_story_event':True,
            'five_chapter_window_min_irreversible_or_external_event':1,
            'ten_chapter_window_requires_multiple_payoffs_not_setup_only':True,
        },
        'engine_sufficiency_test':{
            'result':'PASS',
            'can_generate_conflict_without_exposition_only_chapters':True,
            'external_actor_can_initiate_events':True,
            'protagonist_choices_create_costs':True,
            'relationship_or_goal_changes_recur':True,
            'first_100k_has_multiple_payoffs_not_only_setup':True,
        },
    }


class First100kStoryEngineTests(unittest.TestCase):
    def test_new_project_requires_gate_without_total_size_requirement(self):
        brief={'confirmed_at':'2026-09-21T08:00:00+08:00'}
        self.assertTrue(gate_required(brief=brief, master_lock={}, static={}))
        self.assertFalse(gate_required(brief={'confirmed_at':'2026-09-20T23:59:59+08:00'}, master_lock={}, static={}))

    def test_valid_payload_passes(self):
        self.assertEqual(validate_payload(valid_payload(), project_id='TEST', project_workflow_version='4.1.0'), [])

    def test_total_size_fields_are_rejected_from_first_100k_gate(self):
        payload=valid_payload()
        payload['planned_total_chapters']=480
        self.assertIn('TOTAL_SIZE_GATE_FIELDS_FORBIDDEN', validate_payload(payload, project_id='TEST', project_workflow_version='4.1.0'))

    def test_missing_artifact_blocks_new_project(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)
            ref, errors=load_and_validate(
                root=ROOT, project=project, project_id='TEST', project_workflow_version='4.1.0',
                brief={'confirmed_at':'2026-09-21T08:00:00+08:00'}, master_lock={}, static={},
            )
            self.assertEqual(ref, '工程元数据/FIRST_100K_STORY_ENGINE.json')
            self.assertEqual(errors, ['FIRST_100K_STORY_ENGINE_MISSING'])

    def test_project_brief_and_master_plan_schemas_have_no_total_size_required_fields(self):
        brief=json.loads((ROOT/'workflow/current/PROJECT_BRIEF.schema.json').read_text(encoding='utf-8'))
        self.assertNotIn('minimum_word_count', brief['required'])
        lock=json.loads((ROOT/'workflow/current/MASTER_PLAN_LOCK.schema.json').read_text(encoding='utf-8'))
        for field in ['planned_total_volumes','planned_total_chapters','planned_total_word_count_range']:
            self.assertNotIn(field, lock['required'])

    def test_rolling_plan_does_not_require_total_volume_count(self):
        policy=json.loads((ROOT/'workflow/current/ROLLING_PLAN_POLICY.json').read_text(encoding='utf-8'))
        self.assertNotIn('volume_count_range', policy['whole_book']['required'])
        self.assertEqual(set(policy['whole_book']['forbidden_hard_gates']), {'total_word_count','total_volume_count','total_chapter_count'})
        self.assertEqual(policy['current_volume']['chapter_range_semantics'], 'ROLLING_DETAIL_HORIZON_NOT_VOLUME_LENGTH_QUOTA')
        self.assertTrue(policy['current_volume']['no_padding_to_reach_planned_chapter_to'])
        self.assertTrue(policy['current_volume']['unused_planned_chapters_may_be_discarded_when_story_goal_completes'])


if __name__ == '__main__':
    unittest.main()
