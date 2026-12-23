"""Offline assets, share preflight and export scopes."""
import copy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from career_resume.web.timeline import build, validate_data, embedded_attachment
from career_resume.runtime.demo import create
from career_resume.web.share import export, share_data


class ShareTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve() / 'demo'
        create(ROOT, self.root)
        self.data = json.loads((self.root / 'data/timeline.json').read_text())

    def tearDown(self):
        self.temp.cleanup()

    def test_sources_and_attachments_are_offline_and_safe(self):
        html=build(self.root).read_text()
        details=json.loads(re.search(r'<script id="project-details" type="application/json">(.*?)</script>',html,re.S).group(1))
        self.assertTrue(details['P03']['attachments'][0]['url'].startswith('data:image/png;base64,'))
        self.assertIn('虚构演示来源', html)
        for path in ('../outside.png','/tmp/outside.png'):
            with self.assertRaises(ValueError): embedded_attachment(self.root,{'path':path,'label':'invalid'})
        asset=self.root/'references/attachments/fake.png';asset.write_text('<script>bad</script>')
        with self.assertRaises(ValueError): embedded_attachment(self.root,{'path':asset.relative_to(self.root).as_posix(),'label':'fake'})
        target=self.root/'references/attachments/link.png';target.symlink_to(self.root/'references/attachments/demo-phases.png')
        with self.assertRaises(ValueError): embedded_attachment(self.root,{'path':target.relative_to(self.root).as_posix(),'label':'link'})

    def test_extension_schema_rejects_unbounded_counts_and_unknown_ids(self):
        for change in (lambda d:d['repositories'][0].update(projectCounts={'P01':999}),
                       lambda d:d['gitEvents'][0].update(projectIds=['P99']),
                       lambda d:d['projects'][0].update(careerIds=['E99']),
                       lambda d:d['repositories'][0].update(activity={'monthly':{'2024-13':5}})):
            data=copy.deepcopy(self.data);change(data)
            with self.assertRaises(ValueError): validate_data(data)

    def test_share_allowlist_removes_private_data_and_preserves_original(self):
        self.data['privateToken']='PRIVATE_TOKEN_SENTINEL'
        self.data['projects'][0]['sources'][0]['excerpt']='PRIVATE_SOURCE_SENTINEL'
        self.data['repositories'][0]['path']='/Users/PRIVATE_PATH_SENTINEL'
        self.data['gitEvents'][0]['authorEmail']='PRIVATE_EMAIL_SENTINEL@example.test'
        path=self.root/'data/timeline.json';path.write_text(json.dumps(self.data))
        before=path.read_bytes()
        target=export(self.root,['P01'])
        html=target.read_text()
        for text in ('PRIVATE_', 'knowledge-portal', self.data['gitEvents'][0]['sha'], 'sample-portal.md','示例甲公司（虚构）'):
            self.assertNotIn(text,html)
        self.assertNotIn('data:image/png',html)
        self.assertEqual(path.read_bytes(),before)
        with self.assertRaises(FileExistsError): export(self.root,['P01'],target)
        with self.assertRaises(ValueError): export(self.root,['P01'],self.root/'data/timeline.json')

    def test_share_preflight_reports_sensitive_free_text_before_export(self):
        project = self.data['projects'][0]
        project['summary'] = (f"{project['organization']}联系 demo@example.com，"
                              "示例客户可查看 https://example.com/status 或 /Users/demo/report。")
        project['highlights'] = ['虚构联系方式 138 0000 0000']
        path = self.root / 'data/timeline.json'
        path.write_text(json.dumps(self.data), encoding='utf-8')
        before = path.read_bytes()
        target = self.root / 'output' / 'checked.html'
        messages = []
        self.assertIsNone(export(self.root, [project['id']], target, check_only=True,
                                 sensitive=['示例客户'], report=messages.append))
        self.assertFalse(target.exists())
        text = '\n'.join(messages)
        for value in ('projects.P01.summary', '邮箱', '链接', '本地路径', '原组织名',
                      '指定敏感词', 'projects.P01.highlights[1]', '电话号码'):
            self.assertIn(value, text)
        self.assertNotIn('demo@example.com', text)
        self.assertEqual(path.read_bytes(), before)

    def test_share_explicit_scope_and_neutral_offline_template(self):
        data = self.data
        data['meta']['updatedAt'] = 'PRIVATE_UPDATE'
        data['presentation'] = {'theme': 'sage', 'projectsIntro':'private-intro@example.com',
                                'projectsTitle':'PRIVATE_HEADING', 'careerTitle':'PRIVATE_CAREER',
                                'profession':'PRIVATE_PROFESSION', 'sections':[
                                    {'id':'service','title':'虚构服务','items':[
                                        {'title':'虚构课程','summary':'review@example.com',
                                         'factIds':['PRIVATE_ID'],'notes':'PRIVATE_NOTE'}]}]}
        (self.root / 'data/timeline.json').write_text(json.dumps(data))
        page = build(self.root).read_text()
        shell = json.loads(re.search(r'const shareMarkup = (.*);', page)[1])
        self.assertNotIn('PRIVATE_', shell)
        self.assertNotIn('private-intro@', shell)
        self.assertNotIn('document.documentElement.cloneNode', page)
        self.assertIn('page.body.innerHTML = shareMarkup', page)
        project = share_data(data, ['P01'])
        self.assertEqual(project['meta']['updatedAt'], '未标注')
        data['meta']['updatedAt'] = '2026-12'
        self.assertEqual(share_data(data, ['P01'])['meta']['updatedAt'], '2026-12')
        self.assertEqual(project['career'], [])
        self.assertEqual(project['presentation'], {'theme':'sage', 'sections':[]})
        career = share_data(data, careers=[data['career'][0]['id']])
        self.assertEqual(len(career['career']), 1)
        self.assertFalse(career['projects'] or career['repositories'])
        data.update(career=[], projects=[], repositories=[], gitEvents=[])
        (self.root / 'data/timeline.json').write_text(json.dumps(data))
        messages = []
        html = export(self.root, sections=['service'], report=messages.append).read_text()
        self.assertIn('sections.service.items[1].summary · 邮箱', '\n'.join(messages))
        self.assertIn('review@example.com', html)
        self.assertNotIn('PRIVATE_', html)
        self.assertNotIn('private-intro@', html)
        self.assertIn('"theme":"sage"', html)
        with self.assertRaises(ValueError):
            share_data(data, sections=['missing'])
        with self.assertRaises(ValueError):
            share_data(data)

    def test_share_selected_counts_and_optional_attachments(self):
        safe=share_data(self.data,['P03'])
        self.assertEqual(sum(r['count'] for r in safe['repositories']),5)
        self.assertEqual(len(safe['projects']),1)
        with_media=export(self.root,['P03'],include_attachments=True)
        self.assertIn('data:image/png;base64,',with_media.read_text())
        self.assertNotIn('sample-notebook.md',with_media.read_text())

    def test_partial_shared_repository_subset_is_not_guessed(self):
        data=copy.deepcopy(self.data);data['gitEvents']=[]
        data['repositories'][0]['projectIds']=['P01','P02','P03']
        data['repositories'][0]['projectCounts']={'P01':5,'P02':2,'P03':1}
        with self.assertRaises(ValueError): share_data(data,['P02','P03'])


if __name__ == '__main__':
    unittest.main()
