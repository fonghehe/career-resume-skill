"""Resume audits distinguish missing, withdrawn and stale citations."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from career_resume.workbench_store import replace_block


class ResumeAuditTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.resume = 'local/output/resumes/example/resume.zh-CN.md'
        self.write(self.resume, '# 虚构简历\n\n- 协助核对交接记录。\n')
        self.write('local/references/facts.md',
                   '# 虚构事实\n\n| E01-A | 协助核对交接记录 | confirmed | S1 |\n'
                   '- E01-B｜指标提升 50%｜pending｜。\n'
                   '- E01-C｜已撤回值｜superseded｜S1。\n'
                   '| E01-D | 已修订工作 | confirmed | S2 |\n'
                   '- E01-E｜仅有旧版｜resume-supported｜S3。\n')
        for source in ('S1', 'S2'):
            self.write(f'local/references/sources/{source}.md', '# 虚构来源\n')
        manifest = {'sources': [{'id': source, 'extracted_text': f'references/sources/{source}.md'}
                                for source in ('S1', 'S2', 'S3')]}
        self.write('local/references/sources/manifest.json', json.dumps(manifest))

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def report(self, rows):
        path = Path(self.resume).with_name('match-report.md').as_posix()
        self.write(path, '# 虚构报告\n\n## 正文依据\n\n'
                   '| 正文位置 / 主张 | 履历条目 ID | 来源 / 状态 | 边界 |\n|---|---|---|---|\n'
                   + '\n'.join(f'| {claim} | {ids} | {source} | 示例 |'
                               for claim, ids, source in rows))

    def run_audit(self):
        return subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/career.py'),
                               '--workspace', str(self.root), 'audit', '--resume', self.resume],
                              capture_output=True, text=True)

    def test_audit_checks_current_facts_and_report_without_writing(self):
        self.report([('原主张', 'E01-A', 'S1 / confirmed')])
        result = self.run_audit()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.write(self.resume, '# 虚构简历\n\n{{待填}}')
        self.report([('有效条目', 'E01-A', 'S1'), ('无证据指标', 'E01-B', 'S1'),
                     ('撤回', 'E01-C', 'S1'), ('旧主张', 'E01-D', 'S1'), ('遗留条目', 'E01-E', 'S3'),
                     ('新条目', 'P99-Z', ''), ('旧格式', 'E01-A / B', 'S1')])
        before = {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()}
        result = self.run_audit()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for snippet in ('占位', 'pending', 'superseded', '报告所列来源与当前记录不同',
                        '找不到来源 S3', 'P99-Z', '映射缺失或格式不完整'):
            self.assertIn(snippet, result.stdout)
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob('*') if path.is_file()})

    def test_current_workbench_clear_replaces_old_confirmation(self):
        block = {'career/E01': {'summary': {'id': 'E01-A', 'value': '', 'status': 'pending', 'source': 'S2'}}}
        self.write('local/references/profile.md', replace_block('# 虚构档案', block))
        self.report([('旧措辞', 'E01-A', 'S1')])
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        self.assertIn('pending', result.stdout)

    def test_legacy_resume_without_report_has_a_manual_review_finding(self):
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        self.assertIn('未找到同目录依据报告', result.stdout)
