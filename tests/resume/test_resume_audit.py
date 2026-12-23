"""Resume audits distinguish missing, withdrawn and stale citations."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from career_resume.workbench.store import replace_block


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

    def test_report_source_status_and_unknown_ids_require_review(self):
        self.report([('缺少来源', 'E01-A', ''),
                     ('混合来源', 'E01-A', 'S1 / S999 / confirmed'),
                     ('旧状态', 'E01-D', 'S2 / resume-supported')])
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        for expected in ('缺少可识别', '未登记：S999', '报告状态与当前记录不同', '需人工核对 3 条'):
            self.assertIn(expected, result.stdout)

    def test_three_column_source_is_not_a_boundary_or_an_abbreviated_id(self):
        self.write('local/references/facts.md', '# 虚构记录\n| E01 | 示例甲 | confirmed | S1 |\n'
                   '| E02 | 示例乙 | confirmed | S1 |\n')
        for column, source, code, message in (
                ('来源 / 状态', 'S1 / confirmed', 0, '已核对 1 条'),
                ('来源', 'S2', 1, '来源变化 1 条'),
                ('采用边界', 'S1', 1, '缺少可识别')):
            self.write('local/output/resumes/example/match-report.md',
                       f'# 虚构\n\n## 正文依据\n| 正文位置 | 事实 ID | {column} |\n'
                       f'|---|---|---|\n| 任职 | E01 / E02 | {source} |\n')
            result = self.run_audit()
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
            self.assertIn(message, result.stdout)
            self.assertNotIn('映射缺失', result.stdout)

    def test_summary_counts_abbreviated_and_unreadable_rows_once(self):
        self.write('local/output/resumes/example/match-report.md',
                   '# 虚构\n\n## 正文依据\n| 主张 | ID | 来源 |\n|---|---|---|\n'
                   '| 正文位置一 | E01-A | S1 |\n| 职责 | E01-A / B | S1 |\n| 遗失 | — | S1 |\n')
        result = self.run_audit()
        self.assertEqual(result.returncode, 1)
        self.assertIn('依据表共 3 条，已核对 1 条，来源变化 0 条，需人工核对 2 条', result.stdout)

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
