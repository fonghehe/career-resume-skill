#!/usr/bin/env python3
"""Build the standalone project and career timeline webpage."""

from career_resume import ROOT
import base64
import copy

from career_resume.bundle import page_asset
from career_resume.web.share_review import PATTERNS, SHARE_FIELDS, SHARE_SUBTITLE, UPDATE_DATE
from career_resume.workspace.data import checked_local, parse_iso_datetime, project_ids
from career_resume.file_io import atomic_write
from career_resume.web.presentation import THEMES, profession_modules, theme_colors, validate_presentation, technical_view
from html import escape
import json
from urllib.parse import urlsplit
from pathlib import Path
import re


def timeline_template():
    """Inline both resources so the finished page still works as a single file."""
    def read(name):
        return page_asset(ROOT, 'assets/timeline/' + name).read_text(encoding='utf-8')

    return (read('index.html')
            .replace('__TIMELINE_CSS__', read('timeline.css').removesuffix('\n'))
            .replace('__TIMELINE_JS__', read('timeline.js').removesuffix('\n')))


def validate_data(data):
    """Validate data consumed by the HTML, allowing an empty starter."""
    if not isinstance(data, dict):
        raise ValueError('Timeline must be an object')
    validate_presentation(data)
    for key in ('meta', 'profile', 'leadership'):
        if not isinstance(data.get(key), dict):
            raise ValueError(f'{key} must be an object')
    for key in ('title', 'subtitle', 'updatedAt'):
        if not isinstance(data['meta'].get(key), str):
            raise ValueError(f'meta.{key} must be a string')
    if 'synthetic' in data['meta'] and type(data['meta']['synthetic']) is not bool:
        raise ValueError('meta.synthetic must be a boolean')
    for key in ('careerStart', 'careerEnd', 'headline'):
        if not isinstance(data['profile'].get(key), str):
            raise ValueError(f'profile.{key} must be a string')
    for key in ('phases', 'metrics', 'responsibilities', 'copilot'):
        if not isinstance(data['leadership'].get(key), list):
            raise ValueError(f'leadership.{key} must be an array')
    for key in ('responsibilities', 'copilot'):
        if any(not isinstance(value, str) for value in data['leadership'][key]):
            raise ValueError(f'leadership.{key} entries must be strings')
    if not isinstance(data['leadership'].get('boundary'), str):
        raise ValueError('leadership.boundary must be a string')
    for collection, fields in (('phases', ('period', 'value', 'label')),
                               ('metrics', ('value', 'label'))):
        for record in data['leadership'][collection]:
            if not isinstance(record, dict) or any(not isinstance(record.get(k), str) for k in fields):
                raise ValueError(f'Invalid leadership.{collection} entry')

    def check_dates(record, label):
        dates = []
        for key in ('start', 'end'):
            value = record.get(key)
            if value in (None, ''):
                dates.append(None)
            else:
                if not isinstance(value, str):
                    raise ValueError(f'{label}.{key} must be an ISO date')
                try:
                    dates.append(parse_iso_datetime(value))
                except ValueError:
                    raise ValueError(f'{label}.{key} must be an ISO date') from None
        if bool(dates[0]) != bool(dates[1]):
            raise ValueError(f'{label} needs both dates or neither')
        if dates[0]:
            try:
                if dates[0] > dates[1]:
                    raise ValueError(f'{label} start is after end')
            except TypeError:
                raise ValueError(f'{label} dates must use consistent timezones') from None

    check_dates({'start': data['profile']['careerStart'], 'end': data['profile']['careerEnd']}, 'profile')
    required = {
        'career': ('id', 'organization', 'role', 'summary'),
        'projects': ('id', 'name', 'organization', 'category', 'status'),
        'repositories': ('name', 'group'),
    }
    allowed = {'confirmed', 'resume-supported'}
    for collection, fields in required.items():
        records = data.get(collection)
        if not isinstance(records, list):
            raise ValueError(f'{collection} must be an array')
        values = []
        for record in records:
            if not isinstance(record, dict) or any(not isinstance(record.get(k), str) for k in fields):
                raise ValueError(f'Invalid {collection} entry')
            identity = record[fields[0]]
            if not identity:
                raise ValueError(f'{collection} identity must be nonempty')
            values.append(identity)
            check_dates(record, f'{collection}/{identity}')
            if collection == 'career' and 'level' in record and not isinstance(record['level'], str):
                raise ValueError(f'{identity}.level must be a string')
            if collection == 'career' and 'groupOrganization' in record:
                group = record['groupOrganization']
                if not isinstance(group, str) or not group.strip():
                    raise ValueError(f'{identity}.groupOrganization must be a nonempty string')
            if collection == 'projects':
                milestones = record.get('milestones', [])
                if not isinstance(milestones, list):
                    raise ValueError(f'{identity}.milestones must be an array')
                for milestone in milestones:
                    if not isinstance(milestone, dict) or not isinstance(milestone.get('title'), str):
                        raise ValueError(f'{identity} milestone needs a title')
                    for key in ('date', 'summary', 'status'):
                        if key in milestone and not isinstance(milestone[key], str):
                            raise ValueError(f'{identity} milestone {key} must be a string')
                for key in ('nature', 'summary'):
                    if key in record and not isinstance(record[key], str):
                        raise ValueError(f'{identity}.{key} must be a string')
                if not re.fullmatch(r'[PO]\d{2,}', identity):
                    raise ValueError(f'Invalid project ID: {identity}')
                if record['status'] not in allowed:
                    raise ValueError(f'Non-factual project must not be in the active timeline: {identity}')
                for key in ('tech', 'highlights', 'projectBackend', 'collaboration'):
                    items = record.get(key, [])
                    if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
                        raise ValueError(f'{identity}.{key} must be an array of strings')
                if 'tech' not in record or 'highlights' not in record:
                    raise ValueError(f'{identity} needs tech and highlights arrays (may be empty)')
                if 'svnWorkingCopy' in record:
                    evidence = record['svnWorkingCopy']
                    svn_fields = {'name', 'revision', 'author', 'fileCount', 'directoryCount',
                              'visibleRevisionCount', 'start', 'end', 'historyComplete'}
                    if not isinstance(evidence, dict) or set(evidence) != svn_fields:
                        raise ValueError('SVN working copy requires bounded metadata, not commit counts.')
                    if any(not isinstance(evidence[k], str) or not evidence[k].strip() for k in ('name', 'author')):
                        raise ValueError('SVN repository name and author are required.')
                    for key in ('revision', 'fileCount', 'directoryCount', 'visibleRevisionCount'):
                        if type(evidence[key]) is not int or evidence[key] < 0:
                            raise ValueError('SVN revision and node counts must be nonnegative integers.')
                    if evidence['historyComplete'] is not False:
                        raise ValueError('Working-copy metadata does not represent full SVN history.')
                    try:
                        start = parse_iso_datetime(evidence['start'])
                        end = parse_iso_datetime(evidence['end'])
                        if start.tzinfo is None or end.tzinfo is None or start > end:
                            raise ValueError('Invalid SVN last-change range.')
                    except (ValueError, TypeError, AttributeError):
                        raise ValueError('SVN last-change dates need a valid ordered range with timezones.') from None
                if record.get('url'):
                    if not isinstance(record['url'], str):
                        raise ValueError(f'{identity}.url must be a string')
                    url = urlsplit(record['url'])
                    if url.scheme not in {'http', 'https'} or not url.netloc:
                        raise ValueError(f'{identity}.url must be an HTTP(S) URL')
            if collection == 'repositories':
                if not record.get('start') or not record.get('end'):
                    raise ValueError(f'Repository dates are required: {identity}')
                if type(record.get('count')) is not int or record['count'] < 1:
                    raise ValueError(f'Repository count must be positive: {identity}')
        if len(values) != len(set(values)):
            raise ValueError(f'{collection} identities must be unique')

    for collection in ('career', 'projects'):
        for record in data[collection]:
            confirmed = record.get('confirmedFields', [])
            if not isinstance(confirmed, list) or any(not isinstance(v, str) for v in confirmed):
                raise ValueError('confirmedFields must contain field names.')
            sources = record.get('sources', [])
            if not isinstance(sources, list):
                raise ValueError('Sources must be an array.')
            for source in sources:
                if not isinstance(source, dict) or any(not isinstance(source.get(k), str) for k in ('field', 'label', 'status')):
                    raise ValueError('Source requires field, label and status strings.')
                if source['status'] not in {'confirmed', 'resume-supported', 'git', 'pending'}:
                    raise ValueError('Invalid source status.')
                for key in ('path', 'excerpt'):
                    if key in source and not isinstance(source[key], str):
                        raise ValueError('Source path/excerpt must be a string.')
            if collection == 'projects':
                attachments = record.get('attachments', [])
                if not isinstance(attachments, list):
                    raise ValueError('Attachments must be an array.')
                for item in attachments:
                    if not isinstance(item, dict) or any(not isinstance(item.get(k), str) or not item[k] for k in ('path', 'label')):
                        raise ValueError('Attachment requires a local path and label.')
    projects = {p['id'] for p in data['projects']}
    if not isinstance(data.get('gitEvents', []), list):
        raise ValueError('gitEvents must be an array')
    for collection in ('repositories', 'gitEvents'):
        for record in data.get(collection, []):
            if not isinstance(record.get('projectIds', []), list) or any(not isinstance(p, str) or p not in projects for p in record.get('projectIds', [])):
                raise ValueError('projectIds must reference existing projects.')
            if record.get('projectId') and record['projectId'] not in projects:
                raise ValueError('Repository/event projectId must reference an existing project.')
            if collection == 'repositories':
                counts = record.get('projectCounts', {})
                if not isinstance(counts, dict) or any(p not in projects or type(c) is not int or not 0 <= c <= record['count'] for p, c in counts.items()):
                    raise ValueError('Project counts must be bounded by repository count.')
                stats = record.get('activity', {})
                if not isinstance(stats, dict):
                    raise ValueError('Activity must be an object.')
                for field in ('monthly', 'modules', 'types'):
                    values = stats.get(field, {})
                    if not isinstance(values, dict) or any(not isinstance(k, str) or type(v) is not int or v < 0 for k, v in values.items()):
                        raise ValueError('Activity histogram must contain nonnegative integer counts.')
                    if field == 'monthly' and any(not re.fullmatch(r'\d{4}-(?:0[1-9]|1[0-2])', k) for k in values):
                        raise ValueError('Activity months must use YYYY-MM.')
                    if field == 'monthly' and values and sum(values.values()) != record['count']:
                        raise ValueError('Monthly count must match repository count.')
    career_ids = {c['id'] for c in data['career']}
    for record in data['projects']:
        if not isinstance(record.get('careerIds', []), list) or any(not isinstance(c, str) or c not in career_ids for c in record.get('careerIds', [])):
            raise ValueError('careerIds must reference career stages.')
    repositories = {r['name']: r for r in data['repositories']}
    records = data.get('gitEvents', [])
    if not isinstance(records, list):
        raise ValueError('gitEvents must be an array')
    ids, seen_commits = set(), set()
    for record in records:
        fields = ('id', 'repository', 'sha', 'subject', 'authorDate', 'committerDate')
        if not isinstance(record, dict) or any(not isinstance(record.get(k), str) for k in fields):
            raise ValueError('Invalid gitEvents entry')
        if not record['id'] or record['id'] in ids:
            raise ValueError('Git event IDs must be nonempty and unique')
        ids.add(record['id'])
        pid = record.get('projectId', '')
        if not isinstance(pid, str) or pid and pid not in projects:
            raise ValueError('Git event projectId must reference an existing project')
        if record['repository'] not in repositories:
            raise ValueError('Git event must reference an existing repository')
        if not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', record['sha']):
            raise ValueError('Git event needs a full commit SHA')
        key = (record['repository'], record['sha'])
        if key in seen_commits:
            raise ValueError('Duplicate Git commit in the same repository')
        seen_commits.add(key)
        for field in ('authorDate', 'committerDate'):
            try:
                parsed = parse_iso_datetime(record[field])
                if parsed.tzinfo is None:
                    raise ValueError()
            except ValueError:
                raise ValueError('Git event dates must include a timezone') from None
        if not isinstance(record.get('files', []), list) or any(not isinstance(p, str) for p in record.get('files', [])):
            raise ValueError('Git event files must be strings.')
        repo = repositories[record['repository']]
        try:
            authored = parse_iso_datetime(record['authorDate'])
            if not parse_iso_datetime(repo['start']) <= authored <= parse_iso_datetime(repo['end']):
                raise ValueError('Git event author date is outside repository activity')
        except TypeError:
            raise ValueError('Git events and repository activity must use consistent timezones') from None


def classify_capabilities(tech):
    """Group existing timeline tags for review; never invent missing capabilities."""
    frontend_markers = (
        "vue", "react", "angular", "next", "nuxt", "javascript", "typescript",
        "ant design", "element", "umi", "vux", "electron", "flutter", "webgl",
        "canvas", "fabric", "tradingview", "bizcharts", "echarts", "微信小程序",
        "uniapp", "uni-app",
    )
    backend_markers = (
        "node", "fastify", "fastapi", "python", "go /", "gin", "java", "spring",
        "postgresql", "mysql", "redis", "oauth", "jwt", "rbac", "swagger", "crud",
    )
    integration_markers = (
        "websocket", "sse", "mqtt", "hls", "rtmp", "rtsp", "docker", "helm",
        "js bridge", "walletconnect", "evm", "web3", "传感器", "机器人", "设备",
        "支付", "sdk", "后台 mqtt", "物联网",
    )
    groups = {"frontend": [], "backend": [], "integration": []}
    for value in tech:
        lowered = value.lower()
        if lowered == "web" or any(marker in lowered for marker in frontend_markers):
            groups["frontend"].append(value)
        elif any(marker in lowered for marker in backend_markers):
            groups["backend"].append(value)
        elif any(marker in lowered for marker in integration_markers):
            groups["integration"].append(value)
        else:
            groups["integration"].append(value)
    return groups


def embedded_attachment(root, item):
    path = checked_local(root, item['path'])
    raw = path.read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError('Attachment exceeds 2 MiB; resize it first.')
    suffix = path.suffix.lower()
    types = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
             '.webp': 'image/webp', '.pdf': 'application/pdf', '.txt': 'text/plain', '.md': 'text/plain'}
    if suffix not in types:
        raise ValueError('Use PNG/JPEG/WebP/PDF/text attachments; active SVG/HTML is not embedded.')
    valid = (suffix == '.png' and raw.startswith(b'\x89PNG\r\n\x1a\n') or
             suffix in {'.jpg', '.jpeg'} and raw.startswith(b'\xff\xd8\xff') or
             suffix == '.webp' and raw.startswith(b'RIFF') and raw[8:12] == b'WEBP' or
             suffix == '.pdf' and raw.startswith(b'%PDF-') or suffix in {'.txt', '.md'})
    if not valid:
        raise ValueError('Attachment bytes do not match the declared file type.')
    if suffix in {'.txt', '.md'}:
        raw.decode('utf-8')
    return {'label': item['label'], 'filename': path.name, 'image': types[suffix].startswith('image/'),
            'url': 'data:' + types[suffix] + ';base64,' + base64.b64encode(raw).decode('ascii')}


def embed_sources(data, root):
    snapshots = {}
    for collection in ('career', 'projects'):
        for record in data[collection]:
            for source in record.get('sources', []):
                if source.get('path'):
                    path = checked_local(root, source['path'])
                    if path.suffix.lower() not in {'.md', '.txt', '.json'} or path.stat().st_size > 1024 * 1024:
                        raise ValueError('Use a bounded extracted text snapshot as a source.')
                    snapshots[source['path']] = path.read_text(encoding='utf-8')[:16000]
    return snapshots


def build_project_details(data, root=ROOT):
    root = Path(root).resolve()
    cards = {}
    total_asset_bytes = 0
    for path in (root / "references/projects").glob("*.md"):
        path = checked_local(root, path.relative_to(root).as_posix())
        markdown = path.read_text(encoding="utf-8")
        match = re.match(r"# ([PO]\d{2,})｜", markdown)
        if match:
            cards[match.group(1)] = {
                "path": str(path.relative_to(root)),
                "markdown": markdown,
            }
    details = {}
    for project in data["projects"]:
        project_id = project["id"]
        if project_id not in cards:
            raise ValueError(f"Missing Markdown project card for timeline detail: {project_id}")
        capabilities = classify_capabilities(project.get("tech", []))
        project_backend = project.get("projectBackend", [])
        participation = project.get("backendParticipation")
        backend_context = []
        if project_backend:
            backend_context.append("项目后端：" + "、".join(project_backend))
        if participation:
            backend_context.append("参与边界：" + participation)
        capabilities["backend"] = backend_context + capabilities["backend"]
        capabilities["collaboration"] = project.get("collaboration", [])
        capabilities["business"] = project.get("highlights", [])
        attachments = [embedded_attachment(root, a) for a in project.get('attachments', [])]
        total_asset_bytes += sum(len(a['url']) for a in attachments)
        if total_asset_bytes > 16 * 1024 * 1024:
            raise ValueError('Embedded attachments exceed the page size budget.')
        details[project_id] = {**cards[project_id], "capabilities": capabilities, 'attachments': attachments}
    return details


def encode_json_for_html(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def render_html(data, details, sources=None, *, local_demo=False, show_empty=False):
    view = validate_presentation(data)
    modules, links = profession_modules(data)
    palette = theme_colors(view.get('theme', 'sky'))
    has_code = bool(data['repositories'] or data.get('gitEvents') or any(p.get('svnWorkingCopy') for p in data['projects']))
    # Render a neutral body for offline exports before inserting any personal text.
    picker = ('<label class="theme-picker">网页主题<select id="pageTheme" aria-label="网页主题色"></select></label>'
              if data['meta'].get('synthetic') else '')
    neutral = {
        'THEME_PICKER': picker, 'CAREER_TITLE': '职业经历', 'PROJECTS_TITLE': '项目与案例',
        'PROJECTS_INTRO': '查看代表案例、本人职责、业务问题和实践过程。', 'EMPTY_NOTICE': ' hidden',
        'PROFESSION_MODULES': '', 'PROFESSION_NAV': '', 'LOCAL_DEMO_LINK': '',
        'CAREER_VISIBILITY': '', 'PROJECTS_VISIBILITY': '', 'CODE_VISIBILITY': '',
    }
    template = timeline_template()
    body = template.split('<body>', 1)[1].split('<script id="timeline-data"', 1)[0]
    placeholders = re.compile(r'__([A-Z_]+)__')
    share_markup = placeholders.sub(lambda m: neutral[m[1]], body)
    values = {
        **neutral, 'PAGE_TITLE': escape(data['meta']['title']),
        'TECHNICAL_VIEW': 'true' if technical_view(data) else 'false',
        'THEME_ACCENT': palette['accent'], 'THEME_BACKGROUND': palette['background'],
        'PAGE_THEMES': encode_json_for_html(THEMES if data['meta'].get('synthetic') else {}),
        'PROFESSION_MODULES': modules, 'PROFESSION_NAV': links,
        'CAREER_TITLE': escape(view.get('careerTitle', neutral['CAREER_TITLE'])),
        'PROJECTS_TITLE': escape(view.get('projectsTitle', neutral['PROJECTS_TITLE'])),
        'PROJECTS_INTRO': escape(view.get('projectsIntro', neutral['PROJECTS_INTRO'])),
        'CAREER_VISIBILITY': '' if data['career'] else ' hidden',
        'PROJECTS_VISIBILITY': '' if data['projects'] else ' hidden',
        'CODE_VISIBILITY': '' if has_code else ' hidden',
        'EMPTY_NOTICE': '' if show_empty else ' hidden',
        'LOCAL_DEMO_LINK': ('<a id="localDemoLink" href="../output/demo/showcase/project-timeline.html">打开虚构示例</a>'
                            if local_demo and show_empty else ''),
        'SHARE_MARKUP': encode_json_for_html(share_markup), 'SHARE_FIELDS': encode_json_for_html(SHARE_FIELDS),
        'UPDATE_DATE': encode_json_for_html(UPDATE_DATE),
        'SHARE_PATTERNS': encode_json_for_html(PATTERNS), 'SHARE_SUBTITLE': encode_json_for_html(SHARE_SUBTITLE),
        'TIMELINE_DATA': encode_json_for_html(data), 'PROJECT_DETAILS': encode_json_for_html(details),
        'SOURCE_DETAILS': encode_json_for_html(sources or {}),
    }
    return placeholders.sub(lambda m: values[m[1]], template)


def build(root=ROOT, output=None):
    from career_resume.workspace.data import profile_root
    root = profile_root(root)
    target = Path(output).absolute() if output else root / 'showcase/project-timeline.html'
    if any(path.is_symlink() for path in (target, *target.parents)):
        raise ValueError('Refusing a symlink timeline output path.')
    if target.suffix.lower() != '.html':
        raise ValueError('Timeline output must be an HTML file.')
    if target.exists() and (not target.is_file() or '<script id="timeline-data"' not in target.read_text(encoding='utf-8')):
        raise ValueError('Refusing to replace a file that is not a generated timeline artifact.')
    data = json.loads((root / 'data/timeline.json').read_text(encoding='utf-8'))
    validate_data(data)
    details = build_project_details(data, root)
    data = copy.deepcopy(data)
    sources = embed_sources(data, root)
    empty = not data['career'] and not data['projects'] and not any(s['items'] for s in data.get('presentation', {}).get('sections', [])) and not data['meta'].get('synthetic')
    has_demo = (target == root / 'showcase/project-timeline.html'
                and (root / 'output/demo/showcase/project-timeline.html').is_file())
    page = render_html(data, details, sources, local_demo=has_demo, show_empty=empty)
    target.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(target, page.encode('utf-8'))
    return target
