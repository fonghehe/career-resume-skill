"""Flag recognizable sensitive text in the selected share data."""

import re

# Patterns are also passed to the offline browser share preview.
PATTERNS = {
    '邮箱': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',
    '可能的电话号码': r'(?<![0-9])(?:\+86[ -]?)?1[3-9][0-9](?:[ -]?[0-9]){8}(?![0-9])|\+[1-9][0-9]{0,2}[ -](?:\(?[0-9]{2,4}\)?[ -])?[0-9]{3,4}[ -][0-9]{4}(?![0-9])',
    '本地路径': r'file://|/(?:Users|home|private|tmp|var|mnt)/|(?<![A-Za-z0-9])[A-Za-z]:[\\/]|\\\\[A-Za-z0-9._-]+[\\/]',
    '链接': r'https?://|(?:https?://)?[A-Za-z0-9.-]+\.(?:local|internal|intranet)\b',
}

# Only share a date here. Some older profiles use free text for the update note.
UPDATE_DATE = r'^[0-9]{4}(?:-[0-9]{2}){0,2}$'

# Both the offline page and the CLI project only these public fields.
SHARE_FIELDS = {
    'career': ('id', 'role', 'level', 'start', 'end', 'summary'),
    'projects': ('id', 'name', 'category', 'status', 'start', 'end', 'tech', 'highlights', 'summary', 'nature'),
    'milestones': ('date', 'title', 'summary', 'status'),
    'items': ('title', 'subtitle', 'period', 'summary', 'bullets'),
}


def select_fields(row, group):
    return {key: row[key] for key in SHARE_FIELDS[group] if key in row}


SHARE_SUBTITLE = '已移除独立来源和提交明细，分享前请检查摘要、名称和所选附件。'


def organization_names(data):
    return {row[key] for group in ('career', 'projects') for row in data[group]
            for key in ('organization', 'groupOrganization') if row.get(key)}


def review(data, originals=(), sensitive=()):
    findings = []
    patterns = {label: re.compile(pattern, re.I) for label, pattern in PATTERNS.items()}
    names = tuple(name.casefold() for name in originals if name.strip())
    terms = tuple(term.casefold() for term in sensitive if term.strip())

    def scan(value, path):
        if isinstance(value, list):
            for index, item in enumerate(value, 1):
                scan(item, f'{path}[{index}]')
        elif isinstance(value, dict):
            for key, item in value.items():
                scan(item, f'{path}.{key}')
        elif isinstance(value, str):
            labels = [label for label, regex in patterns.items() if regex.search(value)]
            text = value.casefold()
            if any(name in text for name in names):
                labels.append('原组织名')
            if any(term in text for term in terms):
                labels.append('指定敏感词')
            if labels:
                findings.append(f'{path} · {"、".join(labels)}')

    scan(data['meta']['title'], 'meta.title')
    for group in ('career', 'projects'):
        for row in data[group]:
            scan(row, f'{group}.{row["id"]}')
    for section in data.get('presentation', {}).get('sections', []):
        scan(section, f'sections.{section["id"]}')
    return findings
