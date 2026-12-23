"""Review a saved Markdown resume and its evidence mappings without changing files."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from career_resume import ROOT
from career_resume.workspace.data import checked_local, profile_root
from career_resume.cli_support import fail
from career_resume.resume.versions import FACT_ID, MappingIssues, evidence, markdown_cells
from career_resume.workbench.store import current_block

USABLE = {'confirmed', 'resume-supported'}
STATES = USABLE | {'pending', 'proposed-to-verify', 'legacy-only', 'superseded',
                   'synthetic-draft', 'fabricated-excluded'}
STATE = re.compile(r'^(' + '|'.join(sorted(STATES)) + r')`?(?=$|[\s（(，,；;。])')


# Source IDs belong to the manifest, independently of the fact ID grammar.
# Also retain unknown conventional IDs so a typo is reported, even next to a valid ID.
SOURCE_TOKEN = re.compile(r'(?<![A-Za-z0-9_-])(?:WB[A-F0-9]{32}|[A-Z]+[0-9][A-Za-z0-9_-]*)(?![A-Za-z0-9_-])')
REPORT_STATE = re.compile(r'(?<![A-Za-z0-9_-])(' + '|'.join(sorted(STATES)) + r')(?![A-Za-z0-9_-])')


def source_ids(cell, manifest):
    tokens = set(SOURCE_TOKEN.findall(cell))
    # A manifest can also contain locally chosen names such as interview-may.
    for token in re.split(r'[\s,，。；;、/()\[\]（）:：`]+', cell):
        if token in manifest:
            tokens.add(token)
    return tokens


def facts_and_sources(profile):
    records = defaultdict(set)
    managed = defaultdict(set)
    refs = profile / 'references'
    manifest = refs / 'sources/manifest.json'
    sources = {}
    if manifest.exists() or manifest.is_symlink():
        data = json.loads(checked_local(profile, 'references/sources/manifest.json').read_text(encoding='utf-8'))
        for entry in data['sources']:
            if entry['id'] in sources:
                raise ValueError(f"Duplicate source ID: {entry['id']}")
            sources[entry['id']] = entry['extracted_text']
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
                cited = tuple(sorted(source_ids(cells[3], sources))) if len(cells) >= 4 else ()
                records[fact_id].add((status[1], cited))
    # Current workbench values replace the same ID's older prose. Conflicting
    # current blocks still require review.
    records.update(managed)

    return records, sources


def audit(profile, path, *, counts=None):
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
    issues = MappingIssues()
    rows, incomplete = evidence(report.read_text(encoding='utf-8'), include_source=True, issues=issues)
    if counts is not None:
        counts['需人工核对'] += issues.skipped
    if incomplete:
        findings.append('依据映射缺失或格式不完整，请逐条核对正文与报告。')
    facts, sources = facts_and_sources(profile)
    checked_sources = {}
    for index, (claim, ids, source_cell) in enumerate(rows):
        before = len(findings)
        expected_sources = source_ids(source_cell, sources)
        reported_states = set(REPORT_STATE.findall(source_cell))
        if not expected_sources:
            findings.append(f'{claim}：报告缺少可识别的来源编号，无法核对。')
        unknown = expected_sources - sources.keys()
        if unknown:
            findings.append(f'{claim}：报告来源未登记：{", ".join(sorted(unknown))}。')
        known = expected_sources - unknown
        current_sources = set()
        current_states = set()
        stale = False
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
            current_sources.update(cited)
            current_states.add(status)
            if known and cited and set(cited).isdisjoint(known):
                stale = True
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
        if stale or (current_sources and known - current_sources):
            findings.append(f'{claim}（{", ".join(sorted(ids))}）：报告所列来源与当前记录不同，检查是否引用了旧值。')
            stale = True
        if reported_states and current_states and reported_states != current_states:
            findings.append(f'{claim}：报告状态与当前记录不同，当前为 {", ".join(sorted(current_states))}。')
        if counts is not None:
            unresolved = len(findings) > before or index in issues.partial
            category = '来源变化' if stale else '需人工核对' if unresolved else '已核对'
            counts[category] += 1
    return findings


def audit_summary(profile, path):
    counts = defaultdict(int)
    findings = audit(profile, path, counts=counts)
    total = sum(counts.values())
    summary = (f'依据表共 {total} 条，已核对 {counts["已核对"]} 条，'
               f'来源变化 {counts["来源变化"]} 条，需人工核对 {counts["需人工核对"]} 条。'
               if total else '未找到可逐条核对的依据表，需人工核对正文。')
    return findings, summary


def main(argv=None, *, root=ROOT):
    cli = argparse.ArgumentParser(prog='career.py audit', description=__doc__)
    cli.add_argument('--resume', type=Path, required=True, help='Resume Markdown path relative to workspace')
    args = cli.parse_args(argv)
    try:
        profile = profile_root(root)
        path = (Path(root).resolve() / args.resume)
        if path.suffix.lower() != '.md':
            raise ValueError('请指定 Markdown 简历正文。')
        findings, summary = audit_summary(profile, path)
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        return fail(exc)
    for finding in findings:
        print(f'需复核 · {finding}')
    print(summary)
    print(f'发现 {len(findings)} 项需复核。正文覆盖、语义、日期和双语一致性仍需逐项核对。')
    return 1 if findings else 0
