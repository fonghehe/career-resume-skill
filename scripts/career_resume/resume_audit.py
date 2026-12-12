"""Review a saved Markdown resume and its evidence mappings without changing files."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from career_resume import ROOT
from career_resume.career_data import checked_local, profile_root
from career_resume.cli_support import fail
from career_resume.resume_versions import FACT_ID, ID_IN_CELL, evidence, markdown_cells
from career_resume.workbench_store import current_block

USABLE = {'confirmed', 'resume-supported'}
STATES = USABLE | {'pending', 'proposed-to-verify', 'legacy-only', 'superseded',
                   'synthetic-draft', 'fabricated-excluded'}
STATE = re.compile(r'^(' + '|'.join(sorted(STATES)) + r')`?(?=$|[\s（(，,；;。])')


def facts_and_sources(profile):
    records = defaultdict(set)
    managed = defaultdict(set)
    refs = profile / 'references'
    fact_file = refs / 'facts.md'
    paths = [fact_file, refs / 'profile.md']
    cards = refs / 'projects'
    if cards.is_symlink():
        raise ValueError('Refusing a symlink project directory.')
    paths.extend(sorted(cards.glob('*.md')))
    for path in paths:
        if not path.exists() and not path.is_symlink():
            continue
        relative = path.relative_to(profile).as_posix()
        raw = checked_local(profile, relative).read_text(encoding='utf-8')
        for fields in current_block(raw).values():
            for field in fields.values():
                if field['status'] != 'display-only':
                    managed[field['id']].add((field['status'], (field['source'],)))
        if path != fact_file:
            continue
        fenced = False
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith('```'):
                fenced = not fenced
            if fenced:
                continue
            if line.startswith('|'):
                cells = markdown_cells(line)
            else:
                cells = re.split(r'\s*｜\s*', line.removeprefix('- ').removeprefix('* '))
            if len(cells) < 3 or not FACT_ID.fullmatch(cells[0].strip('` ')):
                continue
            fact_id = cells[0].strip('` ')
            status = STATE.match(cells[2].strip('` '))
            if status:
                sources = tuple(sorted(set(ID_IN_CELL.findall(cells[3])))) if len(cells) >= 4 else ()
                records[fact_id].add((status[1], sources))
    # Current workbench values replace the same ID's older prose. Conflicting
    # current blocks still require review.
    records.update(managed)

    manifest = refs / 'sources/manifest.json'
    sources = {}
    if manifest.exists() or manifest.is_symlink():
        data = json.loads(checked_local(profile, 'references/sources/manifest.json').read_text(encoding='utf-8'))
        for entry in data['sources']:
            if entry['id'] in sources:
                raise ValueError(f"Duplicate source ID: {entry['id']}")
            sources[entry['id']] = entry['extracted_text']
    return records, sources


def audit(profile, path):
    resume = checked_local(profile, path.relative_to(profile).as_posix())
    body = resume.read_text(encoding='utf-8')
    findings = []
    for number, line in enumerate(body.splitlines(), 1):
        if re.search(r'\{\{.+?\}\}|【(?:待补充|待确认|暂无外部证据)】', line):
            findings.append(f'第 {number} 行：有模板占位或内部待确认标记。')

    report_path = resume.with_name('match-report.md')
    if not report_path.exists() and not report_path.is_symlink():
        return findings + ['未找到同目录依据报告，正文主张需逐项人工核对。']
    report = checked_local(profile, report_path.relative_to(profile).as_posix())
    rows, incomplete = evidence(report.read_text(encoding='utf-8'), include_source=True)
    if incomplete:
        findings.append('依据映射缺失或格式不完整，请逐条核对正文与报告。')
    facts, sources = facts_and_sources(profile)
    checked_sources = {}
    for claim, ids, source_cell in rows:
        expected_sources = set(ID_IN_CELL.findall(source_cell)) & sources.keys()
        for fact_id in sorted(ids):
            candidates = facts.get(fact_id, set())
            active = {record for record in candidates if record[0] != 'superseded'} or candidates
            label = f'{fact_id}（{claim}）'
            if not active:
                findings.append(f'{label}：当前可解析事实中没有此编号，检查遗留格式或编号错误。')
                continue
            if len(active) > 1:
                findings.append(f'{label}：有多条当前记录，请确认适用状态与来源。')
                continue
            status, cited = next(iter(active))
            if status not in USABLE:
                findings.append(f'{label}：当前状态为 {status}，需按事实约定检查正文。')
                continue
            if expected_sources and set(cited).isdisjoint(expected_sources):
                findings.append(f'{label}：报告所列来源与当前记录不同，检查是否引用了旧值。')
            if not cited:
                findings.append(f'{label}：未识别到来源编号。')
            for source_id in cited:
                if source_id not in checked_sources:
                    try:
                        source_path = sources.get(source_id, '')
                        checked_local(profile, source_path)
                    except (ValueError, OSError):
                        checked_sources[source_id] = False
                    else:
                        checked_sources[source_id] = True
                if not checked_sources[source_id]:
                    findings.append(f'{label}：找不到来源 {source_id} 的库内快照。')
    return findings


def main(argv=None, *, root=ROOT):
    cli = argparse.ArgumentParser(prog='career.py audit', description=__doc__)
    cli.add_argument('--resume', type=Path, required=True, help='Resume Markdown path relative to workspace')
    args = cli.parse_args(argv)
    try:
        profile = profile_root(root)
        path = (Path(root).resolve() / args.resume)
        if path.suffix.lower() != '.md':
            raise ValueError('请指定 Markdown 简历正文。')
        findings = audit(profile, path)
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        return fail(exc)
    for finding in findings:
        print(f'需复核 · {finding}')
    print(f'发现 {len(findings)} 项需复核。正文覆盖、语义、日期和双语一致性仍需逐项核对。')
    return 1 if findings else 0
