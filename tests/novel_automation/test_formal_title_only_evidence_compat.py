from __future__ import annotations
import hashlib, json, tempfile, unittest
from pathlib import Path
from scripts.novel_automation.status import title_only_formal_sha_compatible, validate_formal_state_consistency
from scripts.novel_quality_runtime.validate_chapter_pipeline import quality_candidate_paths

class FormalTitleOnlyEvidenceCompatTests(unittest.TestCase):
    def fixture(self, root: Path):
        project=root/'novels/Book'; (project/'正文').mkdir(parents=True); (project/'evidence/CH001').mkdir(parents=True); (project/'audits').mkdir(parents=True)
        old=project/'正文/CH001_旧标题.md'; old.write_text('# 第1章 旧标题\n\n正文主体不变。\n',encoding='utf-8')
        raw=old.read_bytes(); nl=raw.find(b'\n'); body=raw[nl+1:]; old_sha=hashlib.sha256(raw).hexdigest(); body_sha=hashlib.sha256(body).hexdigest()
        evidence={'chapter':'CH001','formal_ref':'正文/CH001_旧标题.md','formal_utf8_sha256':old_sha,'final_decision':{'result':'PASS'}}
        (project/'evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json').write_text(json.dumps(evidence,ensure_ascii=False),encoding='utf-8')
        new=project/'正文/CH001_新标题.md'; new_raw=b'# \xe7\xac\xac1\xe7\xab\xa0 \xe6\x96\xb0\xe6\xa0\x87\xe9\xa2\x98\n'+body; new.write_bytes(new_raw); old.unlink()
        audit={'chapters':[{'chapter':'CH001','scope':'FORMAL_AND_DRAFT_TITLE_ONLY','old_title':'旧标题','new_title':'新标题','old_full_sha256':old_sha,'new_full_sha256':hashlib.sha256(new_raw).hexdigest(),'body_sha256_before':body_sha,'body_sha256_after':hashlib.sha256(body).hexdigest(),'body_unchanged':True}]}
        (project/'audits/CHAPTER_TITLE_ONLY_REVISION_TEST.json').write_text(json.dumps(audit,ensure_ascii=False),encoding='utf-8')
        return project,new

    def test_title_only_revision_preserves_formal_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            project,_=self.fixture(Path(td)); self.assertEqual(validate_formal_state_consistency(project_root=project,manifest={'formal_directory':'正文'},project_state={'formal_until':1}),())

    def test_body_change_still_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            project,new=self.fixture(Path(td)); new.write_text(new.read_text(encoding='utf-8')+'正文变化。\n',encoding='utf-8'); reasons=validate_formal_state_consistency(project_root=project,manifest={'formal_directory':'正文'},project_state={'formal_until':1}); self.assertIn('FORMAL_EVIDENCE_SHA_MISMATCH:CH001',reasons)

    def test_quality_receipt_sha_survives_proven_title_only_revision(self):
        with tempfile.TemporaryDirectory() as td:
            project,new=self.fixture(Path(td))
            audit=json.loads((project/'audits/CHAPTER_TITLE_ONLY_REVISION_TEST.json').read_text(encoding='utf-8'))
            old_sha=audit['chapters'][0]['old_full_sha256']
            self.assertEqual(
                quality_candidate_paths(project, {'chapter_sha256': {'CH001': old_sha}}),
                [new],
            )

    def test_quality_receipt_sha_does_not_survive_body_change(self):
        with tempfile.TemporaryDirectory() as td:
            project,new=self.fixture(Path(td))
            audit=json.loads((project/'audits/CHAPTER_TITLE_ONLY_REVISION_TEST.json').read_text(encoding='utf-8'))
            old_sha=audit['chapters'][0]['old_full_sha256']
            new.write_text(new.read_text(encoding='utf-8')+'正文变化。\n',encoding='utf-8')
            with self.assertRaises(SystemExit):
                quality_candidate_paths(project, {'chapter_sha256': {'CH001': old_sha}})

    def test_old_formal_ref_must_match_title_only_audit(self):
        with tempfile.TemporaryDirectory() as td:
            project,new=self.fixture(Path(td))
            audit=json.loads((project/'audits/CHAPTER_TITLE_ONLY_REVISION_TEST.json').read_text(encoding='utf-8'))
            old_sha=audit['chapters'][0]['old_full_sha256']
            self.assertTrue(title_only_formal_sha_compatible(
                project_root=project, chapter='CH001', prose=new,
                prior_full_sha256=old_sha, prior_formal_ref='正文/CH001_旧标题.md',
            ))
            self.assertFalse(title_only_formal_sha_compatible(
                project_root=project, chapter='CH001', prose=new,
                prior_full_sha256=old_sha, prior_formal_ref='正文/CH001_伪造旧标题.md',
            ))

    def test_wrong_scope_does_not_bypass(self):
        with tempfile.TemporaryDirectory() as td:
            project,_=self.fixture(Path(td)); p=project/'audits/CHAPTER_TITLE_ONLY_REVISION_TEST.json'; d=json.loads(p.read_text()); d['chapters'][0]['scope']='DRAFT_TITLE_ONLY'; p.write_text(json.dumps(d,ensure_ascii=False)); reasons=validate_formal_state_consistency(project_root=project,manifest={'formal_directory':'正文'},project_state={'formal_until':1}); self.assertIn('FORMAL_EVIDENCE_REF_MISMATCH:CH001',reasons)

if __name__=='__main__': unittest.main()
