# career-resume-skill · 记录经历，整理履历与简历

中文 · [English](README.en.md) · [使用教程](https://fonghehe.github.io/career-resume-skill/) · [虚构示例](docs/examples.md) · [MIT](LICENSE)

**把工作、学习和实践中做过的事告诉 Agent，积累成自己的完整履历。需要时，再用这些记录准备简历、面试或述职材料。**

这是一份供 Agent 使用的工作指南（Skill）。你提供经历和材料，Agent 按指南整理、追问和写作，并用随附工具保存、检查和导出文件。教师、销售、财务、运营、设计、设备维护、自由职业或其他工作背景，都可以从自己的日常经历开始。

会使用能读写文件的 Agent，就可以按下面的提示开始。日常操作可以交给 Agent 执行；不需要先学编程、填数据表，或把所有经历准备齐全。

## 先分清：履历和简历

- **履历**是自己的完整经历档案：做过什么、什么时候做、自己负责哪部分、有哪些材料能说明。平时持续补充。
- **简历**是准备给招聘方看的版本：从履历里选择与岗位有关的内容。不同岗位可以另存不同版本。

暂时不求职也能用。比如记录一次客户沟通、一次教学活动、一项设备排查，到了季度回顾或述职时再整理。

## 第一次使用，照着这三步

### 1. 准备一个长期保存资料的文件夹

下载完整项目并解压到你打算长期使用的位置，用 Agent 打开这个文件夹。这里把它叫作“个人资料文件夹”；它应包含 `SKILL.md`、`scripts/` 等文件。以后继续用同一个文件夹，Agent 才能找到原来的记录。

如果你已经从技能市场安装，或不知道怎样让 Agent 打开文件夹，先看[安装与开始使用](docs/guide/using-skill.md)。安装 Skill 只带来指南和工具，不会自动带来你在其他目录保存的履历。

把下面这段话发给 Agent：

```text
请读取这个文件夹里的 SKILL.md，用 career-resume-skill 帮我整理经历。
把这里作为我长期保存履历的目录，先检查是否已有我的资料，已有的继续使用。
需要准备空档案或运行工具时请帮我完成，告诉我实际使用的文件夹。
```

### 2. 讲一段经历，先得到完整履历

不必一次说完。可以粘贴旧简历，也可以先讲一件记得清楚的事：

```text
我做社区运营，最近协助组织了一次居民活动。
我负责报名登记、活动提醒和现场签到，活动策划由同事负责。
参加人数还没核对。请把这段经历记进履历，暂时不要写成简历。
不清楚的内容先留空，每次只问我一到三个关键问题。
完成后给我可打开的文件路径。
```

这是虚构的表达示例，请换成自己的真实经历。你也可以直接说：“请整理这份旧简历，文件在【实际路径】。”

完成后，让 Agent 帮你打开 **`local/output/career/career.md`**，核对日期、单位和本人职责。`.md` 是可以用文本编辑器阅读的文件，也可以让 Agent 在对话里展示内容。详细记录由 Agent 维护，你不用手动改文件格式。

### 3. 以后有需要，再说本次要做什么

| 你的需求 | 可以直接发给 Agent |
|---|---|
| 补记工作 | “把这周处理的客户投诉记下来，我负责的部分是……” |
| 更正记录 | “上次写成独立负责不准确，应改为协助，只改这一项。” |
| 月度回顾 | “根据已有记录回顾上个月，列出做过的事和还缺的材料，先给我草稿。” |
| 准备述职 | “按这个季度的记录写述职初稿，分清本人工作和团队成果。” |
| 生成简历 | “用已有履历生成【目标岗位】的中文简历，保留旧版，附上内容依据。” |
| 准备面试 | “用已有履历准备【岗位】的面试，一次问我一题，结束后帮我复盘。” |
| 导出文件 | “把刚才的简历导出为 Word 和 PDF，检查字体和分页，给我文件路径。” |
| 生成个人网页 | “把已有履历做成离线网页，先和我核对展示范围。” |

需要按招聘要求写简历时，粘贴岗位说明即可。教程中的 **JD** 就是岗位说明。没有岗位说明也可以生成通用简历。

[第一次整理履历](docs/guide/first-library.md) · [补充与更正](docs/guide/update-career.md) · [回顾工作经历](docs/guide/review-career.md) · [简历与求职](docs/guide/generate-resume.md) · [述职和面试练习](docs/guide/career-development.md)

## 想在网页里查看和编辑

直接对 Agent 说：

```text
请启动这个资料文件夹的履历工作台，用我的已有资料，不要使用虚构演示。
打开页面，核对页面顶部的资料路径，再告诉我怎样重新打开。
```

工作台可以编辑任职、项目与案例、原文记录，查看修改历史，以及另存简历版本、下载 Word / PDF。理解新材料、组织文字和翻译仍交给 Agent。

**三种页面用途不同：**

| 页面 | 用来做什么 | 怎么打开 |
|---|---|---|
| 履历工作台 | 查看和编辑当前文件夹里的个人资料 | 请 Agent 启动；命令是 `python3 scripts/career.py workbench` |
| 离线履历网页 | 浏览生成好的经历概览 | 生成后打开 `local/showcase/project-timeline.html` |
| 使用教程站 | 阅读说明和虚构示例 | [在线阅读](https://fonghehe.github.io/career-resume-skill/)，日常无需自己启动 |

带 `--demo` 的工作台使用临时虚构资料，**不会显示你的履历**；关闭服务后清理。普通工作台只读取所选目录，不会自动搜索其他地方的履历。发现内容不对时，先核对页面顶部的路径，再请 Agent 查找或复制你指定的资料，并保留备份。

[工作台详细步骤](docs/guide/workbench.md) · [生成个人网页](docs/guide/generate-webpage.md) · [常见问题](docs/guide/troubleshooting.md)

## 文件保存在哪里

个人材料集中在这个文件夹的 `local/` 里。日常记住下面几个位置即可，也可以直接让 Agent 帮你查找并打开。

| 想找什么 | 文件位置 |
|---|---|
| 原来的简历、证明或附件 | `local/private/`，提供材料时按需创建 |
| 整理好的完整履历 | `local/output/career/career.md` |
| 不同版本的简历和依据报告 | `local/output/resumes/` |
| 回顾、述职、面试等材料 | `local/output/reviews/`、`local/output/interviews/` 等对应目录 |
| 详细记录及来源入口 | `local/references/career/README.md` |

“依据报告”说明简历内容从哪段经历而来、为什么选用、还缺哪些信息，便于你核对；通常留作自己查看。生成 Word 后可用 Word 或兼容编辑器打开；自动导出 PDF 需要本机 LibreOffice，没有时可以在 Word 里另存为 PDF。

换电脑、更新工具或迁移资料前，**完整备份 `local/`**。工具生成的结构化私人 ZIP 不包含全部原始附件和简历产物，不能代替整份文件夹备份。[隐私、分享与备份](docs/guide/privacy.md)说明具体范围。

## 使用时留意这几件事

- 未知的日期、人数和结果可以留空；“参与”不能写成“主导”，团队成果要与本人工作分开。
- 旧简历和口述会保留来源；材料中写过不等于已经独立核实。Agent 不会仅凭工作年限推断职称或能力。
- 生成的文件先由你核对，尤其是日期、职责、联系方式和分页。已有简历按你的要求另存新版。
- 个人文件默认放在 `local/`，公共包使用空模板。材料是否发送给模型取决于你所用 Agent 的设置；保存在本机不代表模型处理全程离线。
- 个人网页可能内嵌未在摘要中显示的原文。分享前另选范围、生成分享副本并检查；生成文件不等于上传或投递。

## 安装、环境与进阶操作

第一次可以把环境准备也交给 Agent。随附工具需要 **Python 3.9+**；附件能否读取取决于你所用的 Agent。只有聊天能力时，可以在对话里整理文字，再由你保存；不能直接读写本地资料或启动工作台。

[安装与调用](docs/guide/using-skill.md) · [Word / PDF 导出](docs/guide/export-resume.md) · [英文简历](docs/guide/english-resume.md) · [命令参考](docs/reference/commands.md) · [目录说明](docs/reference/directories.md) · [代码活动统计（可选）](docs/guide/git-timeline.md)

安装到客户端与迁移个人资料是两件事。支持文件读取的 Agent 可以直接读取完整目录中的 `SKILL.md`；其他安装方式见安装教程。日常使用无需 Node.js、pnpm 或启动教程站；代码统计另需 Git。

## 维护这个项目

按要修改的内容找文件。完整路径见[目录与运行流程](docs/reference/directories.md)。

| 要修改的内容 | 从这里开始 |
|---|---|
| Agent 如何处理经历与简历 | [SKILL.md](SKILL.md) 和 `references/` |
| 空档案、内容模板、配色 | `assets/starter/`、`assets/templates/`、`assets/themes/` |
| 离线网页或本地工作台 | `assets/timeline/`、`assets/workbench/` |
| 命令和处理逻辑 | [scripts/career.py](scripts/career.py) 分发命令，`scripts/career_resume/` 按功能分组 |
| 使用教程和虚构案例 | `docs/`、`examples/` |
| 测试、构建和发布 | `tests/`、`tools/` |

```sh
python3 -B tools/check.py
pnpm install --frozen-lockfile
pnpm docs:build
```

文档站需要 Node.js 24.x 和项目锁定的 pnpm。测试只检查相应工具行为，不能证明模型理解正确、事实已核实或 Word / PDF 排版完成。

准备上传公开包时使用 `pnpm package`，按提示输入本次由你选定的完整版本号；不要直接压缩包含个人资料的目录。打包规则见[公开导出与发布](docs/maintainers/releasing.md)。

[贡献指南](.github/CONTRIBUTING.md) · [安全报告](.github/SECURITY.md) · [文档站维护](docs/maintainers/documentation.md)

通用代码与模板采用 MIT，个人资料和第三方材料不因此获得公开授权。
