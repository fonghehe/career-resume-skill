#!/usr/bin/env python3
"""Export selected factual summaries as a standalone sharing copy; never publish."""
from career_resume import ROOT
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

from career_resume.web.timeline import build_project_details, render_html, validate_data
from career_resume.workspace.data import checked_local, project_ids, activity
from career_resume.cli_support import fail
from career_resume.file_io import write_new
from career_resume.web.share_review import SHARE_SUBTITLE, UPDATE_DATE, organization_names, review, select_fields


def share_data(data, selected=(), *, careers=(), sections=(), name='', keep_companies=False):
    validate_data(data)
    selected, careers, sections = map(set, (selected, careers, sections))
    view = data.get('presentation', {})
    modules = [s for s in view.get('sections', []) if s['items']]
    if not (selected or careers or sections):
        raise ValueError('请至少选择一个项目、任职或职业模块。')
    for ids, rows in ((selected, data['projects']), (careers, data['career']), (sections, modules)):
        if not ids <= {row['id'] for row in rows}:
            raise ValueError('分享范围包含不存在或空白的记录，请重新选择。')
    presentation = {'theme': view.get('theme', 'sky'), 'sections': [
        {'id': s['id'], 'title': s['title'], 'items': [select_fields(item, 'items') for item in s['items']]}
        for s in modules if s['id'] in sections]}
    company_names = sorted({p.get('groupOrganization', p['organization'])
                            for ids, rows in ((selected, data['projects']), (careers, data['career']))
                            for p in rows if p['id'] in ids})
    aliases = {c: c if keep_companies else f'公司 {i+1}' for i, c in enumerate(company_names)}
    career = []
    for item in data['career']:
        if item['id'] not in careers:
            continue
        company = item.get('groupOrganization', item['organization'])
        row = select_fields(item, 'career')
        row['organization'] = aliases[company]
        if item.get('groupOrganization'):
            row['groupOrganization'] = aliases[company]
        career.append(row)
    projects = []
    for item in data['projects']:
        if item['id'] not in selected:
            continue
        row = select_fields(item, 'projects')
        row['organization'] = aliases[item.get('groupOrganization', item['organization'])]
        row['milestones'] = [select_fields(m, 'milestones') for m in item.get('milestones', [])]
        projects.append(row)
    repos = []
    for repo in data['repositories']:
        linked = set(project_ids(repo)) | set(repo.get('projectCounts', {}))
        ids = linked & selected
        if not ids:
            continue
        events = [e for e in data.get('gitEvents', []) if e['repository'] == repo['name']]
        included = [e for e in events if set(project_ids(e)) & selected]
        complete = len(events) == repo['count']
        # Overlapping project counts cannot be summed without the full commit set.
        if complete:
            count = len(included)
            monthly = activity(included)['monthly']
        elif linked <= selected:
            count = repo['count']
            monthly = repo.get('activity', {}).get('monthly', {})
        elif len(ids) == 1 and next(iter(ids)) in repo.get('projectCounts', {}):
            count = repo['projectCounts'][next(iter(ids))]
            monthly = {}
        else:
            raise ValueError('Import complete records before sharing a subset of a shared repository.')
        if not count:
            continue
        counts = {pid: sum(pid in project_ids(e) for e in included) if complete else repo.get('projectCounts', {}).get(pid, count)
                  for pid in ids}
        repos.append({'name': f'仓库 {len(repos)+1}', 'group': '所选项目代码活动', 'start': repo['start'], 'end': repo['end'],
                      'count': count, 'projectIds': sorted(ids), 'projectCounts': counts,
                      'activity': {'monthly': monthly}, 'firstMessage': '', 'lastMessage': ''})
    starts = sorted(c['start'] for c in career if c.get('start'))
    ends = sorted(c['end'] for c in career if c.get('end'))
    updated = data['meta']['updatedAt']
    result = {'presentation': presentation,
              'meta': {'title': (name + ' · ' if name else '') + '职业履历 · 分享版',
                       'subtitle': SHARE_SUBTITLE,
                       'updatedAt': updated if re.fullmatch(UPDATE_DATE, updated) else '未标注',
                       'synthetic': data['meta'].get('synthetic', False)},
              'profile': {'headline': '所选经历概览', 'careerStart': starts[0] if starts else '', 'careerEnd': ends[-1] if ends else ''},
              'leadership': {'phases': [], 'metrics': [], 'responsibilities': [], 'copilot': [], 'boundary': ''},
              'career': career, 'projects': projects, 'repositories': repos, 'gitEvents': []}
    validate_data(result)
    return result


def share_details(data, root=None, *, original=None, include_attachments=False):
    details = {}
    for p in data['projects']:
        markdown = f"# {p['id']}｜{p['name']}\n\n## 项目概述\n{p.get('summary', '')}\n\n## 关键工作\n"
        markdown += '\n'.join('- ' + value for value in p['highlights'])
        details[p['id']] = {'path': '', 'markdown': markdown,
                           'capabilities': {key: [] for key in ('frontend', 'backend', 'integration', 'collaboration', 'business')},
                           'attachments': original[p['id']].get('attachments', []) if include_attachments else []}
    return details


def export(root, selected=(), output=None, *, careers=(), sections=(), name='', keep_companies=False, include_attachments=False,
           check_only=False, sensitive=(), report=None):
    from career_resume.workspace.data import profile_root
    root = profile_root(root)
    source = json.loads(checked_local(root, 'data/timeline.json').read_text())
    data = share_data(source, selected, careers=careers, sections=sections, name=name, keep_companies=keep_companies)
    if include_attachments and not data['projects']:
        raise ValueError('包含附件需要先选择项目。')
    if report is not None:
        findings = review(data, () if keep_companies else organization_names(source), sensitive)
        if include_attachments:
            findings.append('已选择包含附件，请逐个检查内容及文件名。')
        for finding in findings:
            report('需复核 · ' + finding)
        report(f'发现 {len(findings)} 项需复核。请同时检查未识别的敏感文字。')
    if check_only:
        return None
    original = build_project_details(source, root) if include_attachments else None
    details = share_details(data, original=original, include_attachments=include_attachments)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    target = Path(output) if output else root / 'output/shares' / f'career-{stamp}.html'
    if not target.is_absolute():
        target = root / target
    if not target.resolve().is_relative_to(root / 'output') or any(p.is_symlink() for p in (target, *target.parents)):
        raise ValueError('Sharing copy must be a new file under workspace/output/.')
    target.parent.mkdir(parents=True, exist_ok=True)
    write_new(target, render_html(data, details).encode('utf-8'))
    return target


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(prog='career.py share', description=__doc__)
    parser.add_argument('--workspace', type=Path, default=root)
    for kind in ('project', 'career', 'section'):
        parser.add_argument('--' + kind, action='append', default=[], help=f'Select a {kind} ID (repeatable)')
    parser.add_argument('--name', default='', help='Optional display name for this copy')
    parser.add_argument('--keep-company-names', action='store_true')
    parser.add_argument('--include-attachments', action='store_true', help='Only after reviewing images/documents for sharing')
    parser.add_argument('--check', action='store_true', help='Inspect the selected share without creating a file')
    parser.add_argument('--sensitive', action='append', default=[], metavar='TEXT',
                        help='Also flag this text in the selected content; may be repeated')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    try:
        target = export(args.workspace, args.project, args.output, careers=args.career,
                        sections=args.section, name=args.name,
                        keep_companies=args.keep_company_names, include_attachments=args.include_attachments,
                        check_only=args.check, sensitive=args.sensitive,
                        report=print if args.check else lambda line: print(line, file=sys.stderr))
        if target is not None:
            print(target)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        return fail(exc)
