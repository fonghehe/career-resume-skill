    const PAGE_THEMES = __PAGE_THEMES__;
    const DATA = JSON.parse(document.getElementById('timeline-data').textContent);
    const SOURCE_DETAILS = JSON.parse(document.getElementById('fact-source-details').textContent);
    const PROJECT_DETAILS = JSON.parse(document.getElementById('project-details').textContent);
    const DAY = 86400000;
    const statusText = {confirmed: '我已确认', 'resume-supported': '来自简历', 'synthetic-draft': '演示草稿'};
    const palette = ['#2563eb','#0f766e','#7c3aed','#c15b20','#0369a1','#15803d','#be185d','#4f46e5'];
    const $ = (id) => document.getElementById(id);
    const date = (s) => s ? new Date(s.includes('T') ? s : s + 'T00:00:00Z') : null;
    const fmt = (s, withDay = true) => {
      if (!s) return '时间待定';
      const original = typeof s === 'string' && s.match(/^(\d{4})-(\d{2})-(\d{2})/);
      if (original) return withDay ? `${original[1]}.${original[2]}.${original[3]}` : `${original[1]}.${original[2]}`;
      const d = date(s);
      return withDay
        ? `${d.getUTCFullYear()}.${String(d.getUTCMonth()+1).padStart(2,'0')}.${String(d.getUTCDate()).padStart(2,'0')}`
        : `${d.getUTCFullYear()}.${String(d.getUTCMonth()+1).padStart(2,'0')}`;
    };
    const rangeEnd = (item) => item.ongoing ? '至今' : fmt(item.end);
    const days = (a, b) => Math.max(1, Math.round((date(b) - date(a)) / DAY) + 1);
    const duration = (a, b) => {
      const value = days(a, b);
      if (value < 60) return `${value} 天`;
      const months = Math.round(value / 30.44);
      if (months < 24) return `${months} 个月`;
      const years = value / 365.25;
      return `${years.toFixed(1)} 年`;
    };
    const escapeHtml = (value) => String(value ?? '').replace(/[&<>'"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));
    const hashColor = (value) => palette[[...value].reduce((n,c) => n + c.charCodeAt(0), 0) % palette.length];

    const projectIds = item => [...new Set([...(item.projectIds || []), ...(item.projectId ? [item.projectId] : [])])];
    const companyOf = item => item.groupOrganization || item.organization;
    const inYear = item => !$('yearFilter').value || !item.start || !item.end ||
      (item.start.slice(0,4) <= $('yearFilter').value && item.end.slice(0,4) >= $('yearFilter').value);
    const eventInYear = item => !$('yearFilter').value || item.authorDate.slice(0,4) === $('yearFilter').value;
    function viewProjects() {
      const company = $('companyFilter').value;
      return DATA.projects.filter(p => inYear(p) && (!company || companyOf(p) === company ||
        (p.careerIds || []).some(id => DATA.career.some(c => c.id === id && companyOf(c) === company))));
    }
    function viewEvents() {
      const ids = new Set(viewProjects().map(p => p.id));
      return (DATA.gitEvents || []).filter(e => eventInYear(e) &&
        (!$('companyFilter').value || projectIds(e).some(id => ids.has(id))));
    }
    function viewRepositories() {
      const ids = new Set(viewProjects().map(p => p.id));
      const year = $('yearFilter').value;
      return DATA.repositories.filter(r => inYear(r) && (!$('companyFilter').value ||
        [...projectIds(r), ...Object.keys(r.projectCounts || {})].some(id => ids.has(id)))).map(r => {
        const loaded = (DATA.gitEvents || []).filter(e => e.repository === r.name);
        const matched = viewEvents().filter(e => e.repository === r.name);
        let count = r.count, countLabel = '';
        if (year || $('companyFilter').value) {
          if (loaded.length === r.count) count = matched.length;
          else if (year && !$('companyFilter').value && r.activity?.monthly) {
            count = Object.entries(r.activity.monthly).filter(([month]) => month.startsWith(year + '-')).reduce((n,[,v]) => n+v,0);
          } else if (!year && $('companyFilter').value && projectIds(r).length === 1) {
            count = r.projectCounts?.[projectIds(r)[0]] ?? r.count;
          } else { count = matched.length; countLabel = '已载入'; }
        }
        const scoped = year || $('companyFilter').value;
        const ordered = [...matched].sort((a,b)=>date(a.authorDate)-date(b.authorDate));
        const range = scoped && loaded.length === r.count && ordered.length ? {
          start:ordered[0].authorDate,end:ordered.at(-1).authorDate,
          firstMessage:ordered[0].subject,lastMessage:ordered.at(-1).subject
        } : {};
        return {...r, ...range, count, countLabel};
      });
    }
    function sourcesMarkup(sources = []) {
      if (!sources.length) return '';
      const labels = {confirmed:'本人确认', 'resume-supported':'简历记载', git:'Git 证据', pending:'待确认'};
      const fields = {start:'开始时间', end:'结束时间', role:'职位', level:'职级', summary:'职责 / 概述', milestones:'项目阶段'};
      return `<details class="source-details"><summary>查看事实来源（${sources.length}）</summary>${sources.map(source =>
        `<article><strong>${escapeHtml(fields[source.field] || source.field)} · ${escapeHtml(labels[source.status])}</strong>
        <p>${escapeHtml(source.label)}</p>${source.excerpt ? `<p>${escapeHtml(source.excerpt)}</p>` : ''}
        ${SOURCE_DETAILS[source.path] ? `<details><summary>查看来源文字</summary><pre>${escapeHtml(SOURCE_DETAILS[source.path])}</pre></details>` : ''}</article>`).join('')}</details>`;
    }
    function renderActivity() {
      const monthly = Object.create(null), modules = Object.create(null), types = Object.create(null);
      const events = viewEvents();
      const year = $('yearFilter').value, company = $('companyFilter').value;
      let covered = 0, total = 0;
      for (const repo of viewRepositories()) {
        const records = events.filter(e => e.repository === repo.name);
        const complete = (DATA.gitEvents || []).filter(e => e.repository === repo.name).length === DATA.repositories.find(r => r.name === repo.name).count;
        const stats = complete || company ? activityFromEvents(records) : repo.activity || activityFromEvents(records);
        for (const [month, count] of Object.entries(stats.monthly || {})) if (!year || month.startsWith(year + '-')) monthly[month] = (monthly[month] || 0) + count;
        // Aggregate module/type histograms have no date/project partition; filter from records instead.
        const scoped = year || company ? activityFromEvents(records) : stats;
        for (const [name,count] of Object.entries(scoped.modules || {})) modules[name] = (modules[name] || 0) + count;
        for (const [name,count] of Object.entries(scoped.types || {})) types[name] = (types[name] || 0) + count;
        covered += records.filter(e => Array.isArray(e.files)).length;
        total += repo.count;
      }
      const chart = (title, histogram) => {
        const entries = Object.entries(histogram);
        const max = Math.max(1,...entries.map(([,n])=>n));
        return `<article><h3>${escapeHtml(title)}</h3>${entries.length ? entries.map(([label,n])=>
          `<div class="activity-row"><span>${escapeHtml(label)}</span><meter min="0" max="${max}" value="${n}" aria-label="${escapeHtml(label)}：${n} 次"></meter><span>${n}</span></div>`).join('') : '<p class="filter-note">暂无采集数据</p>'}</article>`;
      };
      $('activityCharts').innerHTML = chart('每月本人 Commit', Object.fromEntries(Object.entries(monthly).sort())) + chart('主要修改模块 · 涉及提交数', Object.fromEntries(Object.entries(modules).sort((a,b)=>b[1]-a[1]).slice(0,8))) + chart('提交类型 · 按原始主题分类',types);
      $('activityNote').textContent = `活跃月份 ${Object.keys(monthly).length} · 文件证据覆盖已载入 ${covered} 条 / 当前统计 ${total} 条。模块统计可重叠；类型不明保留 other，不用于评价能力。`;
    }
    function activityFromEvents(events) {
      const monthly = Object.create(null), modules = Object.create(null), types = Object.create(null);
      for (const e of events) {
        const month = e.authorDate.slice(0,7); monthly[month] = (monthly[month] || 0) + 1;
        const kind = e.subject.match(/^(feat|fix|docs|test|refactor|chore|perf|build|ci)(?:\([^)]*\))?[!:]/)?.[1] || 'other';
        types[kind] = (types[kind] || 0) + 1;
        for (const m of new Set((e.files || []).map(p => p.includes('/') ? p.split('/')[0] : '(root)'))) modules[m] = (modules[m] || 0) + 1;
      }
      return {monthly,modules,types};
    }
    function reviewShare(data, names, hasAttachments) {
      const patterns = Object.entries(__SHARE_PATTERNS__).map(([label, pattern]) => [label, new RegExp(pattern, 'i')]);
      const findings = [];
      const scan = (value, path) => {
        if (Array.isArray(value)) value.forEach((item, i) => scan(item, `${path}[${i+1}]`));
        else if (value && typeof value === 'object') {
          Object.entries(value).forEach(([key, item]) => scan(item, `${path}.${key}`));
        } else if (typeof value === 'string') {
          const labels = patterns.filter(([,pattern]) => pattern.test(value)).map(([label]) => label);
          if (names.some(name => value.toLowerCase().includes(name))) labels.push('原组织名');
          if (labels.length) findings.push(`${path} · ${labels.join('、')}`);
        }
      };
      scan(data.meta.title, 'meta.title');
      for (const group of ['career', 'projects']) {
        for (const row of data[group]) scan(row, `${group}.${row.id}`);
      }
      for (const section of data.presentation.sections) scan(section, 'sections.' + section.id);
      if (hasAttachments) findings.push('已包含附件，请逐个检查内容及文件名。');
      const items = findings.map(text => {
        const item = document.createElement('li');
        item.textContent = text;
        return item;
      });
      $('shareReviewFindings').replaceChildren(...items);
      $('shareReviewNote').textContent = `发现 ${findings.length} 项需复核。请在下载前查看预览，并检查客户名等未识别的敏感文字。`;
    }
    // The renderer and styles are public. Never copy the populated page into a share.
    const shareMarkup = __SHARE_MARKUP__;
    const shareFields = __SHARE_FIELDS__;
    const renderer = document.currentScript.textContent;

    function sharePage(data, details) {
      const page = document.implementation.createHTMLDocument(data.meta.title);
      page.documentElement.lang = 'zh-CN';
      page.head.prepend(...Array.from(document.querySelectorAll('head > meta, head > style'), el => el.cloneNode(true)));
      page.body.innerHTML = shareMarkup;
      for (const [id, rows] of [['career', data.career], ['projects', data.projects], ['repositories', data.repositories]]) {
        page.getElementById(id).hidden = !rows.length;
        page.querySelector('a[href="#' + id + '"]').hidden = !rows.length;
      }
      for (const module of data.presentation.sections) {
        const id = 'professional-' + module.id;
        const link = page.createElement('a');
        link.href = '#' + id;
        link.textContent = module.title;
        page.getElementById('toggleModules').before(link);
        const panel = page.createElement('details');
        panel.className = 'panel module';
        panel.id = id;
        panel.open = true;
        panel.innerHTML = '<summary class="module-summary"><h2>' + escapeHtml(module.title) +
          '</h2></summary><div class="module-content"><div class="professional-grid"></div></div>';
        for (const item of module.items) {
          const card = page.createElement('article');
          card.className = 'professional-item';
          for (const key of ['title', 'subtitle', 'period', 'summary']) {
            if (!item[key]) continue;
            const field = page.createElement(key === 'title' ? 'h3' : 'p');
            field.className = 'professional-' + key;
            field.textContent = item[key];
            card.append(field);
          }
          if (item.bullets?.length) {
            const list = page.createElement('ul');
            for (const point of item.bullets) {
              const li = page.createElement('li');
              li.textContent = point;
              list.append(li);
            }
            card.append(list);
          }
          panel.querySelector('.professional-grid').append(card);
        }
        page.getElementById('projects').before(panel);
      }
      for (const [id, value] of [['timeline-data',data], ['project-details',details], ['fact-source-details',{}]]) {
        const script = page.createElement('script');
        script.type = 'application/json';
        script.id = id;
        script.textContent = JSON.stringify(value).replace(/</g,'\\u003c');
        page.body.append(script);
      }
      const app = page.createElement('script');
      app.textContent = renderer;
      page.body.append(app);
      return '<!doctype html>\n' + page.documentElement.outerHTML;
    }

    function clearShare() {
      $('shareResult').hidden = true;
      const url = $('shareDownload').getAttribute('href');
      if (url) URL.revokeObjectURL(url);
      $('shareDownload').removeAttribute('href');
      $('sharePreview').removeAttribute('srcdoc');
    }

    function shareChoices() {
      const choices = $('shareChoices');
      choices.replaceChildren();
      const add = (group, id, label) => {
        const row = document.createElement('label'), input = document.createElement('input');
        row.className = 'filter-note';
        input.type = 'checkbox';
        input.name = group;
        input.value = id;
        row.append(input, document.createTextNode(label));
        choices.append(row);
      };
      for (const row of DATA.career) {
        if (inYear(row) && (!$('companyFilter').value || companyOf(row) === $('companyFilter').value)) {
          add('career', row.id, [row.organization, row.role, row.start, row.id].filter(Boolean).join(' · '));
        }
      }
      for (const section of DATA.presentation?.sections || []) {
        if (section.items.length) add('section', section.id, section.title + '（整个栏目）');
      }
      $('shareProjects').parentElement.hidden = !DATA.projects.length;
      $('shareAttachments').parentElement.hidden = !DATA.projects.length;
    }

    function downloadShare() {
      clearShare();
      const selected = name => new Set([...$('shareChoices').querySelectorAll('input:checked')]
        .filter(el => el.name === name).map(el => el.value));
      const projects = $('shareProjects').checked ? filteredProjects() : [];
      const careerIds = selected('career'), sectionIds = selected('section');
      const careers = DATA.career.filter(row => careerIds.has(row.id));
      const pick = (row, group) => Object.fromEntries(shareFields[group].filter(k => k in row).map(k => [k,row[k]]));
      const sections = (DATA.presentation?.sections || []).filter(s => sectionIds.has(s.id))
        .map(s => ({id:s.id, title:s.title, items:s.items.map(item => pick(item, 'items'))}));
      if (!projects.length && !careers.length && !sections.length) {
        $('scopeNote').textContent = '请至少选择一个项目、任职或职业模块。';
        return;
      }
      const keepCompanies = $('shareCompanies').checked;
      const companies = [...new Set([...projects, ...careers].map(companyOf))].sort();
      const alias = Object.fromEntries(companies.map((c,i) => [c, keepCompanies ? c : '公司 ' + (i+1)]));
      const ids = new Set(projects.map(p => p.id));
      const career = careers.map(c => ({
        ...pick(c,'career'), organization:alias[companyOf(c)],
        ...(c.groupOrganization ? {groupOrganization:alias[companyOf(c)]} : {})
      }));
      const safeProjects = projects.map(p => ({...pick(p,'projects'),
        organization:alias[companyOf(p)], milestones:(p.milestones || []).map(m => pick(m,'milestones'))}));

      const repos = [];
      for (const repo of viewRepositories()) {
        const original = DATA.repositories.find(r => r.name === repo.name);
        const linked = new Set([...projectIds(original),...Object.keys(original.projectCounts || {})]);
        const mapped = [...linked].filter(p => ids.has(p));
        if (!mapped.length) continue;
        const all = (DATA.gitEvents || []).filter(e => e.repository === repo.name);
        const events = viewEvents().filter(e => e.repository === repo.name && projectIds(e).some(p => ids.has(p)));
        const complete = all.length === original.count;
        let count, monthly = {}, counts = {};
        if (complete) {
          count = events.length; monthly = activityFromEvents(events).monthly;
          counts = Object.fromEntries(mapped.map(p => [p,events.filter(e => projectIds(e).includes(p)).length]));
        } else if (!$('yearFilter').value && [...linked].every(p => ids.has(p))) {
          count=original.count; monthly=original.activity?.monthly || {};
          counts=Object.fromEntries(mapped.map(p => [p,original.projectCounts?.[p] ?? count]));
        } else if (!$('yearFilter').value && mapped.length === 1 && mapped[0] in (original.projectCounts || {})) {
          count=original.projectCounts[mapped[0]]; counts={[mapped[0]]:count};
        } else { $('scopeNote').textContent='当前范围缺少完整提交记录，请先让智能体补采，再生成分享页。'; return; }
        if (count) repos.push({name:`仓库 ${repos.length+1}`,group:'所选项目代码活动',start:repo.start,end:repo.end,count,
          projectIds:mapped,projectCounts:counts,activity:{monthly},firstMessage:'',lastMessage:''});
      }
      const starts=career.map(c=>c.start).filter(Boolean).sort(), ends=career.map(c=>c.end).filter(Boolean).sort();
      const updatedAt = new RegExp(__UPDATE_DATE__).test(DATA.meta.updatedAt) ? DATA.meta.updatedAt : '未标注';
      const safe = {meta:{title:'职业履历 · 分享版',subtitle:__SHARE_SUBTITLE__,updatedAt,synthetic:!!DATA.meta.synthetic},
        profile:{headline:'所选经历概览',careerStart:starts[0] || '',careerEnd:ends.at(-1) || ''},
        presentation:{sections,theme:$('pageTheme')?.value || DATA.presentation?.theme || 'sky'},
        leadership:{phases:[],metrics:[],responsibilities:[],copilot:[],boundary:''},career,projects:safeProjects,repositories:repos,gitEvents:[]};
      const details = Object.fromEntries(safeProjects.map(p => [p.id,{path:'',
        markdown:`# ${p.id}｜${p.name}\n\n## 项目概述\n${p.summary || ''}\n\n## 关键工作\n${p.highlights.map(h=>'- '+h).join('\n')}`,
        capabilities:{frontend:[],backend:[],integration:[],collaboration:[],business:[]},
        attachments:$('shareAttachments').checked ? (PROJECT_DETAILS[p.id]?.attachments || []) : []}]));
      const html = sharePage(safe, details);
      const url=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'}));
      $('shareDownload').href=url;
      $('sharePreview').srcdoc=html;
      const names = keepCompanies ? [] : [...new Set([...DATA.career, ...DATA.projects]
        .flatMap(row => [row.organization, row.groupOrganization])
        .filter(name => name?.trim()).map(name => name.toLowerCase()))];
      reviewShare(safe, names, Object.values(details).some(item => item.attachments.length));
      $('shareResult').hidden=false;
    }
    function renderAll() {
      clearShare();
      shareChoices();
      renderHeader(); renderCareer(); renderProjects(); renderRepositories(); renderGitEvents(); renderActivity(); updateModuleSummaries();
      $('scopeNote').textContent = $('yearFilter').value ? '日期未知的经历 / 案例仍保留。' : '组织、职业经历和项目同步筛选。';
      if ((DATA.presentation?.sections || []).some(s => s.items.length)) $('scopeNote').textContent += '其他职业模块展示完整资料。';
    }

    function bounds(items) {
      const starts = items.map(x => date(x.start)).filter(Boolean);
      const ends = items.map(x => date(x.end)).filter(Boolean);
      return {start: new Date(Math.min(...starts)), end: new Date(Math.max(...ends))};
    }
    function percent(value, span) {
      return ((date(value) - span.start) / (span.end - span.start || 1)) * 100;
    }
    function buildAxis(span, mode = 'year') {
      const axis = document.createElement('div');
      axis.className = 'axis';
      axis.innerHTML = '<div></div><div class="axis-track"></div>';
      const track = axis.lastElementChild;
      if (mode === 'year') {
        for (let y = span.start.getUTCFullYear(); y <= span.end.getUTCFullYear(); y++) {
          const when = new Date(Date.UTC(y, 0, 1));
          const p = Math.max(0, Math.min(100, ((when - span.start) / (span.end - span.start || 1)) * 100));
          track.insertAdjacentHTML('beforeend', `<i class="tick" style="left:${p}%"><span>${y}</span></i>`);
        }
      } else {
        const startYear = span.start.getUTCFullYear();
        for (let cursor = new Date(Date.UTC(startYear, 0, 1)); cursor <= span.end; cursor.setUTCMonth(cursor.getUTCMonth()+3)) {
          if (cursor >= span.start) {
            const p = ((cursor - span.start) / (span.end - span.start || 1)) * 100;
            const label = cursor.getUTCMonth() === 0 ? String(cursor.getUTCFullYear()) : `${cursor.getUTCMonth()+1}月`;
            track.insertAdjacentHTML('beforeend', `<i class="tick" style="left:${p}%"><span>${label}</span></i>`);
          }
        }
      }
      return axis;
    }
    function timelineRow(item, span, color, label, sublabel, projectId = '') {
      const start = percent(item.start, span);
      const width = Math.max(.55, percent(item.end, span) - start);
      const row = document.createElement('div');
      row.className = 'timeline-row';
      const short = width < 10;
      const projectAttrs = projectId ? `data-project-id="${escapeHtml(projectId)}" role="button" tabindex="0" aria-label="查看${escapeHtml(label)}项目详情"` : '';
      row.innerHTML = `
        <div class="row-label"><strong>${escapeHtml(label)}</strong><span>${escapeHtml(sublabel)}</span></div>
        <div class="track"><div class="bar ${short ? 'short' : ''}" ${projectAttrs} data-label="${escapeHtml(item.name)}" style="left:${start}%;width:${width}%;background:${color}" title="${escapeHtml(item.name)}｜${fmt(item.start)}–${rangeEnd(item)}"></div></div>`;
      return row;
    }

    function capabilityBox(title, items) {
      if (!items.length) return '';
      return `<article class="capability-box"><h3>${escapeHtml(title)}</h3>${items.length
        ? `<div class="chips">${items.map(item => `<span class="chip">${escapeHtml(item)}</span>`).join('')}</div>`
        : '<span class="empty-capability">当前项目卡尚未补充</span>'}</article>`;
    }

    // Render a small, escaped Markdown subset. Raw HTML and remote resources stay text.
    function renderProjectRecord(markdown) {
      const output = [];
      let paragraph = [], listOpen = false, code = null;
      const inline = value => escapeHtml(value).replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/`([^`]+)`/g, '<code>$1</code>');
      const flush = () => { if (paragraph.length) { output.push(`<p>${inline(paragraph.join('\n'))}</p>`); paragraph = []; } };
      const closeList = () => { if (listOpen) { output.push('</ul>'); listOpen = false; } };
      for (const line of markdown.split(/\r?\n/)) {
        if (line.startsWith('```')) {
          flush(); closeList();
          if (code === null) code = [];
          else { output.push(`<pre><code>${escapeHtml(code.join('\n'))}</code></pre>`); code = null; }
          continue;
        }
        if (code !== null) { code.push(line); continue; }
        if (/^# /.test(line)) { flush(); closeList(); continue; }
        const heading = line.match(/^(#{2,6})\s+(.+)$/);
        const bullet = line.match(/^\s*[-*]\s+(.+)$/);
        if (heading) { flush(); closeList(); const level = heading[1].length === 2 ? 3 : 4; output.push(`<h${level}>${inline(heading[2])}</h${level}>`); }
        else if (bullet) { flush(); if (!listOpen) { output.push('<ul>'); listOpen = true; } output.push(`<li>${inline(bullet[1])}</li>`); }
        else if (!line.trim()) { flush(); closeList(); }
        else { closeList(); paragraph.push(line); }
      }
      flush(); closeList();
      if (code !== null) output.push(`<pre><code>${escapeHtml(code.join('\n'))}</code></pre>`);
      return output.join('');
    }

    let detailReturnFocus = null;
    function openProjectDetail(projectId) {
      const project = DATA.projects.find(item => item.id === projectId);
      const detail = PROJECT_DETAILS[projectId];
      if (!project || !detail) return;
      $('detailId').textContent = `${project.id} · ${project.category} · ${project.nature === 'personal' ? '独立项目' : statusText[project.status] || project.status}`;
      $('detailTitle').textContent = project.name;
      $('detailMeta').textContent = `${project.organization} · ${fmt(project.start)}–${rangeEnd(project)}`;
      $('detailOverview').innerHTML = projectMetrics(project.id) + projectMilestones(project);
      $('detailSources').innerHTML = sourcesMarkup(project.sources);
      $('detailAttachments').innerHTML = (detail.attachments || []).map(a => a.image ? `<figure><img src="${a.url}" alt="${escapeHtml(a.label)}" loading="lazy"><figcaption>${escapeHtml(a.label)}</figcaption></figure>` : `<a href="${a.url}" download="${escapeHtml(a.filename)}">下载 ${escapeHtml(a.label)}</a>`).join('');
      $('detailCapabilities').innerHTML = __TECHNICAL_VIEW__ ? [
        capabilityBox('前端 / 客户端', detail.capabilities.frontend),
        capabilityBox('项目后端 / 本人参与', detail.capabilities.backend),
        capabilityBox('实时通信 / 设备 / 基础设施', detail.capabilities.integration),
        capabilityBox('研发协作 / 项目工具', detail.capabilities.collaboration),
        capabilityBox('业务能力', detail.capabilities.business),
      ].join('') : [capabilityBox('方法与工具', project.tech || []), capabilityBox('协作方式', detail.capabilities.collaboration), capabilityBox('业务与实践', detail.capabilities.business)].join('');
      $('detailPath').textContent = detail.path;
      $('detailMarkdown').textContent = detail.markdown;
      $('detailRecord').innerHTML = renderProjectRecord(detail.markdown);
      document.querySelectorAll('.project-extra').forEach(element => element.open = false);
      const projectEvents = viewEvents().filter(e => projectIds(e).includes(projectId)).sort((a,b) => date(b.authorDate) - date(a.authorDate));
      $('detailGit').hidden = !projectEvents.length;
      $('detailGitEvents').innerHTML = projectEvents.slice(0,5).map(event => eventMarkup(event, false)).join('');
      $('detailGitMore').onclick = () => {
        $('gitProject').value = projectId;
        $('gitRepository').value = '';
        $('gitSearch').value = '';
        gitLimit = 30;
        renderGitEvents();
        closeProjectDetail();
        $('repositories').open = true;
        $('gitRecords').open = true;
        $('gitHistory').scrollIntoView({behavior: 'smooth'});
      };
      const modal = $('projectDetail');
      detailReturnFocus = document.activeElement;
      modal.hidden = false;
      modal.setAttribute('aria-hidden', 'false');
      document.body.classList.add('modal-open');
      $('detailClose').focus();
    }

    function closeProjectDetail() {
      const modal = $('projectDetail');
      modal.hidden = true;
      modal.setAttribute('aria-hidden', 'true');
      document.body.classList.remove('modal-open');
      if (detailReturnFocus?.isConnected) detailReturnFocus.focus({preventScroll: true});
    }

    function updateModuleSummaries() {
      const career = DATA.career.filter(c => inYear(c) && (!$('companyFilter').value || companyOf(c) === $('companyFilter').value));
      const repos = viewRepositories();
      $('careerModuleCount').textContent = `${new Set(career.map(companyOf)).size} 家公司 · ${career.length} 个任职阶段`;
      $('projectsModuleCount').textContent = `${filteredProjects().length} 个项目`;
      const svnCount = new Set(viewSvnWorkingCopies().map(e => e.name)).size;
      $('repositoriesModuleCount').textContent = `${repos.length} 个 Git 仓库${svnCount ? ` · ${svnCount} 个 SVN 工作副本` : ''} · ${repos.reduce((n,r) => n+r.count,0).toLocaleString('zh-CN')} ${repos.some(r=>r.countLabel) ? '已载入本人 Commit' : '本人 Commit'}`;
    }
    function renderHeader() {
      $('title').textContent = DATA.meta.title;
      $('subtitle').textContent = DATA.meta.subtitle;
      $('headline').textContent = DATA.profile.headline;
      $('updatedAt').textContent = DATA.meta.updatedAt;
      const confirmed = viewProjects().filter(p => p.status !== 'synthetic-draft');
      const repos = viewRepositories();
      const commitCount = repos.reduce((sum, r) => sum + r.count, 0);
      const cards = [
        [new Set(DATA.career.filter(c => inYear(c) && (!$('companyFilter').value || companyOf(c) === $('companyFilter').value)).map(companyOf)).size, '任职组织'],
        [DATA.career.filter(c => inYear(c) && (!$('companyFilter').value || companyOf(c) === $('companyFilter').value)).length, '任职 / 职级阶段'],
        [confirmed.length, '项目数量'],
        [repos.length + new Set(viewSvnWorkingCopies().map(e => e.name)).size, '代码仓库'],
        [commitCount.toLocaleString('zh-CN'), repos.some(r=>r.countLabel) ? '已载入本人 Commit' : DATA.meta.synthetic ? '演示本人 Commit' : '本人 Commit']
      ];
      const hasCode = DATA.repositories.length || DATA.projects.some(p => p.svnWorkingCopy);
      const shown = cards.filter((_, i) => i < 2 ? DATA.career.length : i === 2 ? DATA.projects.length : hasCode);
      $('stats').innerHTML = shown.map(([v,k]) => `<article class="stat"><strong>${escapeHtml(v)}</strong><span>${escapeHtml(k)}</span></article>`).join('');
      $('stats').hidden = !shown.length;
      $('professionHeading').textContent = DATA.presentation?.profession ? '职业履历 · ' + DATA.presentation.profession : '职业履历与实践记录';
      $('demoNotice').hidden = !DATA.meta.synthetic;
    }

    function careerSummary(text) {
      const content = escapeHtml(text);
      if (String(text || '').length <= 100) return `<p class="career-summary">${content}</p>`;
      return `<details class="career-summary-details"><summary><span class="summary-preview">${content}</span><span class="summary-action expand-label">展开完整职责</span><span class="summary-action collapse-label">收起职责说明</span></summary><p class="career-summary" tabindex="0">${content}</p></details>`;
    }
    function renderCareer() {
      const entries = [];
      const groups = new Map();
      DATA.career.filter(c => inYear(c) && (!$('companyFilter').value || companyOf(c) === $('companyFilter').value)).forEach(item => {
        if (!item.groupOrganization) {
          entries.push({items: [item]});
          return;
        }
        if (!groups.has(item.groupOrganization)) {
          const group = {organization: item.groupOrganization, items: []};
          groups.set(item.groupOrganization, group);
          entries.push(group);
        }
        groups.get(item.groupOrganization).items.push(item);
      });
      $('careerList').innerHTML = entries.map(entry => {
        if (entry.organization) {
          const phases = [...entry.items].sort((a, b) => (a.start || '9999').localeCompare(b.start || '9999'));
          const roles = [...new Set(phases.map(item => item.role + (item.level ? ' · ' + item.level : '')))];
          const starts = phases.map(item => item.start).filter(Boolean).sort();
          const ends = phases.map(item => item.end).filter(Boolean).sort();
          return `<article class="career-item career-company">
            <header class="career-company-head">
              <div><h3>${escapeHtml(entry.organization)}</h3><p><strong>${escapeHtml(roles.join(' → '))}</strong></p></div>
              <div class="career-date">${fmt(starts[0])} — ${fmt(ends[ends.length - 1])}</div>
            </header>
            <details class="career-stage-details"><summary>查看 ${phases.length} 个任职阶段</summary><div class="career-stage-scroll" tabindex="0" role="region" aria-label="任职阶段，可滚动查看"><ol class="career-phases" aria-label="公司内部阶段">${phases.map(item => `
              <li class="career-phase">
                <time>${fmt(item.start)} — ${fmt(item.end)}</time>
                <div><h4>${escapeHtml(item.role)}${item.level ? ' · ' + escapeHtml(item.level) : ''}</h4><p>${escapeHtml(item.organization)} · ${escapeHtml(item.summary)}</p>${sourcesMarkup(item.sources)}</div>
              </li>`).join('')}</ol></div></details>
          </article>`;
        }
        const item = entry.items[0];
        return `
        <article class="career-item">
          <div class="career-date">${fmt(item.start)} — ${fmt(item.end)}</div>
          <div><h3>${escapeHtml(item.organization)}</h3><p class="career-role">${escapeHtml(item.role)}${item.level ? ' · ' + escapeHtml(item.level) : ''}</p>${careerSummary(item.summary)}${sourcesMarkup(item.sources)}</div>
        </article>`;
      }).join('');
    }

    function viewSvnWorkingCopies() {
      return viewProjects().filter(p => p.svnWorkingCopy).map(p => ({project: p, ...p.svnWorkingCopy}));
    }
    function svnMetrics(evidence) {
      return `<div class="project-metrics svn-metrics"><span><strong>SVN r${evidence.revision}</strong> 工作副本</span><span><strong>${evidence.fileCount}</strong> 个文件最后修改署名</span><span>完整 SVN 提交次数未知</span></div>`;
    }
    function renderSvnWorkingCopies() {
      const items = viewSvnWorkingCopies();
      $('svnRepositories').hidden = !items.length;
      $('svnRepositoryCards').innerHTML = items.map(e => `<article class="svn-card">
        <h4>${escapeHtml(e.name)} <span class="tag">SVN</span></h4>
        <p>${escapeHtml(e.project.name)} · ${escapeHtml(e.project.organization)}</p>
        ${svnMetrics(e)}
        <p>作者 ${escapeHtml(e.author)} · ${e.directoryCount} 个目录 · ${e.visibleRevisionCount} 个可见节点最后修改修订号</p>
        <p class="meta">节点最后修改日期：${fmt(e.start)}–${fmt(e.end)}。当前快照不按年份拆分，不能作为完整活动范围或提交总数。</p>
        <button class="detail-link" type="button" data-project-id="${escapeHtml(e.project.id)}">查看项目与 SVN 证据</button>
      </article>`).join('');
    }
    function projectMetrics(projectId) {
      const repos = viewRepositories().filter(r => projectIds(r).includes(projectId) || projectId in (r.projectCounts || {}));
      const commits = repos.reduce((total,r) => {
        if ($('yearFilter').value) return total + viewEvents().filter(e => e.repository === r.name && projectIds(e).includes(projectId)).length;
        return total + (r.projectCounts?.[projectId] ?? (r.projectId === projectId ? r.count : viewEvents().filter(e => e.repository === r.name && projectIds(e).includes(projectId)).length));
      },0);
      const svn = DATA.projects.find(p => p.id === projectId)?.svnWorkingCopy;
      const git = repos.length ? `<div class="project-metrics"><span><strong>${repos.length}</strong> 关联仓库</span><span><strong>${commits.toLocaleString('zh-CN')}</strong> ${$('yearFilter').value ? '已载入本人 Git Commit' : '本人 Git Commit'}</span></div>` : '';
      return git + (svn ? svnMetrics(svn) : '');
    }
    function projectMilestones(project) {
      return (project.milestones || []).length ? `<ol class="project-milestones">${project.milestones.map(m => `<li><time>${escapeHtml(m.date || '时间待确认')}</time><div><strong>${escapeHtml(m.title)}</strong>${m.summary ? `<p>${escapeHtml(m.summary)}</p>` : ''}${m.status === 'pending' ? '<span class="tag">待确认</span>' : ''}</div></li>`).join('')}</ol>` : '';
    }
    function filteredProjects() {
      const q = $('search').value.trim().toLowerCase();
      const category = $('category').value;
      return viewProjects().filter(p => {
        if (category && p.category !== category) return false;
        const haystack = [p.name,p.organization,p.category,p.summary,...p.tech,...p.highlights].join(' ').toLowerCase();
        return !q || haystack.includes(q);
      });
    }
    function renderProjects() {
      const items = filteredProjects();
      $('projectsModuleCount').textContent = `${items.length} 个项目`;
      const dated = items.filter(p => p.start && p.end);
      const timeline = $('projectTimeline');
      timeline.innerHTML = '';
      if (dated.length) {
        const span = bounds(dated);
        timeline.appendChild(buildAxis(span, 'year'));
        dated.sort((a,b) => a.start.localeCompare(b.start)).forEach(p => {
          const row = timelineRow(p, span, hashColor(p.category), p.name, `${p.organization} · ${fmt(p.start)}–${rangeEnd(p)}`, p.id);
          timeline.appendChild(row);
        });
      } else {
        timeline.innerHTML = '<div class="empty">没有符合当前筛选条件且带时间的项目。</div>';
      }
      const grid = $('projectGrid');
      if (!items.length) {
        grid.innerHTML = '<div class="empty">没有符合当前筛选条件的项目。</div>';
        return;
      }
      grid.innerHTML = items.map(p => `
        <article class="project-card" data-project-id="${escapeHtml(p.id)}">
          <div class="card-top"><span>${escapeHtml(p.category)}</span><span class="tag ${escapeHtml(p.status)}">${p.nature === 'personal' ? '独立项目' : (statusText[p.status] || escapeHtml(p.status))}</span></div>
          <h3>${escapeHtml(p.name)}</h3>
          <p>${escapeHtml(p.summary)}</p>
          ${projectMetrics(p.id)}
          ${projectMilestones(p)}
          <p class="meta">${escapeHtml(p.organization)}<br>${fmt(p.start)} – ${rangeEnd(p)}</p>
          ${p.url ? `<a class="project-link" href="${escapeHtml(p.url)}" target="_blank" rel="noreferrer">访问线上项目 ↗</a>` : ''}
          <div class="chips">${p.tech.map(t => `<span class="chip">${escapeHtml(t)}</span>`).join('')}</div>
          <button class="detail-link" type="button" data-project-id="${escapeHtml(p.id)}">查看项目详情 →</button>
        </article>`).join('');
    }

    function renderRepositories() {
      renderSvnWorkingCopies();
      const items = [...viewRepositories()].sort((a,b) => date(a.start)-date(b.start));
      const span = bounds(items);
      const groups = [...new Set(items.map(r => r.group))];
      $('repositoryNote').textContent = DATA.meta.repositoryNote || '按本人署名统计本地仓库活动，提交日期只表示代码活动。';
      $('repoLegend').innerHTML = groups.map(g => `<span class="pill" style="color:${hashColor(g)}"><i class="dot"></i>${escapeHtml(g)}</span>`).join('');
      const timeline = $('repoTimeline');
      timeline.innerHTML = '';
      if (items.length) timeline.appendChild(buildAxis(span, 'quarter'));
      else timeline.innerHTML = '<div class="empty">尚未录入仓库活动。</div>';
      let current = '';
      items.forEach(repo => {
        if (repo.group !== current) {
          current = repo.group;
          const heading = document.createElement('div');
          heading.className = 'repo-group';
          heading.textContent = current;
          timeline.appendChild(heading);
        }
        timeline.appendChild(timelineRow(repo, span, hashColor(repo.group), repo.name, `${repo.countLabel || ''}${repo.count} 次 · ${fmt(repo.start)}–${fmt(repo.end)}`));
      });
      $('repoTable').innerHTML = items.map(r => `
        <tr>
          <td><strong>${escapeHtml(r.name)}</strong></td>
          <td class="count">${r.countLabel || ''}${r.count.toLocaleString('zh-CN')}</td>
          <td>${fmt(r.start)}<small>${escapeHtml(r.firstMessage)}</small></td>
          <td>${fmt(r.end)}<small>${escapeHtml(r.lastMessage)}</small></td>
          <td>${duration(r.start, r.end)}</td>
        </tr>`).join('');
    }

    let gitLimit = 30;
    function eventMarkup(event, showProject = true) {
      const projects = DATA.projects.filter(p => projectIds(event).includes(p.id));
      return `<li class="git-event">
        <time>${fmt(event.authorDate)} · ${escapeHtml(event.repository)}${DATA.meta.synthetic ? ' · 演示提交' : ''}</time>
        <h3>${escapeHtml(event.subject)}</h3>
        ${showProject ? projects.map(project => `<button class="event-project" type="button" data-project-id="${escapeHtml(project.id)}">${escapeHtml(project.name)}</button>`).join(' · ') : ''}
        <details><summary>原始提交信息</summary><p>${escapeHtml(event.subject)}</p><code>${escapeHtml(event.sha)}</code><p>作者记录时间：${escapeHtml(event.authorDate)}<br>提交写入时间：${escapeHtml(event.committerDate)}</p>${event.files?.length ? `<p>修改文件：${event.files.map(escapeHtml).join('、')}</p>` : ''}</details>
      </li>`;
    }
    function renderGitEvents() {
      const query = $('gitSearch').value.trim().toLowerCase();
      const project = $('gitProject').value;
      const repository = $('gitRepository').value;
      const events = viewEvents().filter(e => (!project || projectIds(e).includes(project))
        && (!repository || e.repository === repository)
        && (!query || [e.subject,e.title,e.repository].join(' ').toLowerCase().includes(query)))
        .sort((a,b) => date(b.authorDate) - date(a.authorDate) || a.id.localeCompare(b.id));
      $('gitEventCount').textContent = `匹配 ${events.length} 条本人提交 · 按作者记录时间倒序`;
      $('gitEvents').innerHTML = events.length ? events.slice(0,gitLimit).map(event => eventMarkup(event)).join('') : '<li class="empty">没有匹配的本人提交。</li>';
      $('gitMore').hidden = events.length <= gitLimit;
    }

    function applyPageTheme(theme) {
      const palette = PAGE_THEMES[theme];
      if (!palette) return;
      document.documentElement.style.setProperty('--blue', '#' + palette.accent);
      document.documentElement.style.setProperty('--theme-soft', '#' + palette.background);
      $('pageTheme').value = theme;
    }

    function init() {
      const themePicker = $('pageTheme');
      if (themePicker) {
        Object.entries(PAGE_THEMES).forEach(([key, palette]) => themePicker.appendChild(new Option(palette.name, key)));
        applyPageTheme(DATA.presentation?.theme || 'sky');
        themePicker.addEventListener('change', event => {clearShare(); applyPageTheme(event.target.value);});
      }
      const companies = new Set([...DATA.career.map(companyOf), ...DATA.projects.map(companyOf)]);
      [...companies].sort().forEach(c => $('companyFilter').appendChild(new Option(c,c)));
      const years = new Set();
      for (const item of [...DATA.career,...DATA.projects,...DATA.repositories]) {
        if (item.start && item.end) for (let y=Number(item.start.slice(0,4)); y<=Number(item.end.slice(0,4)) && years.size < 500; y++) years.add(String(y));
      }
      [...years].sort().reverse().forEach(y => $('yearFilter').appendChild(new Option(y,y)));
      for (const id of ['companyFilter','yearFilter']) $(id).addEventListener('change', () => {gitLimit=30; renderAll();});
      $('downloadShare').addEventListener('click',downloadShare);
      document.querySelector('.share-options').addEventListener('change', clearShare);
      $('resetFilters').addEventListener('click', () => {
        for (const id of ['companyFilter','yearFilter','search','category','gitProject','gitRepository','gitSearch']) $(id).value='';
        gitLimit=30; renderAll();
      });
      $('gitHistory').hidden = !(DATA.gitEvents || []).length;
      $('gitRecordsSummary').textContent = `查看本人提交记录（${(DATA.gitEvents || []).length} 条已载入）`;
      for (const project of DATA.projects) {
        const option = new Option(project.name, project.id);
        $('gitProject').appendChild(option);
      }
      for (const repository of DATA.repositories) $('gitRepository').appendChild(new Option(repository.name,repository.name));
      for (const id of ['gitProject','gitRepository','gitSearch']) $(id).addEventListener(id === 'gitSearch' ? 'input' : 'change', () => {gitLimit = 30; renderGitEvents();});
      $('gitMore').addEventListener('click', () => {gitLimit += 30; renderGitEvents();});
      [...new Set(DATA.projects.map(p => p.category))].sort().forEach(value => {
        const option = document.createElement('option'); option.value = value; option.textContent = value; $('category').appendChild(option);
      });
      ['search','category'].forEach(id => $(id).addEventListener(id === 'search' ? 'input' : 'change', () => {clearShare(); renderProjects();}));
      document.querySelector('main').addEventListener('click', event => {
        if (event.target.closest('a')) return;
        const trigger = event.target.closest('[data-project-id]');
        if (trigger) openProjectDetail(trigger.dataset.projectId);
      });
      $('projects').addEventListener('keydown', event => {
        if (!['Enter',' '].includes(event.key)) return;
        const trigger = event.target.closest('[data-project-id]');
        if (!trigger) return;
        event.preventDefault();
        openProjectDetail(trigger.dataset.projectId);
      });
      document.querySelectorAll('[data-close-detail]').forEach(button => button.addEventListener('click', closeProjectDetail));
      document.addEventListener('keydown', event => {
        if ($('projectDetail').hidden) return;
        if (event.key === 'Escape') closeProjectDetail();
        if (event.key !== 'Tab') return;
        const controls = [...document.querySelectorAll('.detail-drawer button, .detail-drawer a[href], .detail-drawer summary, .detail-drawer [tabindex="0"]')]
          .filter(element => !element.disabled && element.getClientRects().length);
        const first = controls[0], last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      });
      const view = DATA.presentation || {};
      const order = [...new Set([...(view.order || []), 'career', ...(view.sections || []).map(s => s.id), 'projects', 'repositories'])];
      const anchor = document.querySelector('.scope-details');
      for (const id of order) {
        const key = ['career','projects','repositories'].includes(id) ? id : 'professional-' + id;
        const module = $(key), link = document.querySelector(`.section-nav a[href="#${key}"]`);
        if (module) document.querySelector('main').insertBefore(module, anchor);
        if (link) document.querySelector('.section-nav').insertBefore(link, $('toggleModules'));
      }
      document.querySelector('.global-filters').hidden = !DATA.career.length && !DATA.projects.length &&
        !(view.sections || []).some(section => section.items.length);
      const modules = [...document.querySelectorAll('.module')].filter(el => !el.hidden);
      $('toggleModules').hidden = !modules.length;
      const syncModuleToggle = () => { $('toggleModules').textContent = modules.every(el => el.open) ? '收起全部模块' : '展开全部模块'; };
      $('toggleModules').addEventListener('click', () => {
        const open = !modules.every(el => el.open);
        modules.forEach(el => el.open = open);
        syncModuleToggle();
      });
      modules.forEach(el => el.addEventListener('toggle', syncModuleToggle));
      const revealModule = () => {
        const target = document.getElementById(location.hash.slice(1));
        if (target?.classList.contains('module')) target.open = true;
      };
      document.querySelectorAll('.section-nav a').forEach(link => link.addEventListener('click', () => {
        const target = document.querySelector(link.getAttribute('href'));
        if (target) target.open = true;
      }));
      window.addEventListener('hashchange', revealModule);
      revealModule();
      renderAll();
    }
    init();
