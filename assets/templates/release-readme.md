# career-resume-skill · 记录经历，整理履历与简历

把日常工作、学习或实践告诉 Agent，积累成完整履历，再按需准备简历、面试、述职和个人网页。适用于不同工作背景，从一件记得清楚的事就能开始。

这是包含指南与工具的完整运行包，入口为 `SKILL.md`。公共包不包含任何使用者的真实履历。

## 第一次怎么用

用能读写文件的 Agent 打开解压后的完整文件夹，发送：

```text
请读取这里的 SKILL.md，使用 career-resume-skill。
把这里作为我长期保存履历的目录，先检查已有资料，已有的继续使用。
需要准备文件或运行工具时请帮我完成，告诉我实际使用的文件夹。
我想记录的真实经历是：【你的经历或材料路径】。
先生成完整文字履历，不知道的先留空，完成后帮我打开文件。
```

“履历”是自己的完整档案，“简历”是从中选择内容形成的求职版本。暂时不求职，也可以先记录工作或准备月度回顾。

日常不必自己填数据文件或操作命令。工具需要 Python 3.9+；附件能否读取取决于所用 Agent。只有聊天能力时，可以整理文字，由你自行保存。

## 文件在哪里

个人资料集中在首次使用时创建的 `local/` 中，已有文件保留：

| 想找什么 | 位置 |
|---|---|
| 整理好的完整履历 | `local/output/career/career.md` |
| 简历版本、依据报告及导出文件 | `local/output/resumes/` |
| 原始简历和附件 | `local/private/`，按需创建 |
| 详细记录及来源入口 | `local/references/career/README.md` |
| 离线履历网页 | `local/showcase/project-timeline.html` |

`.md` 是文本文件，可以请 Agent 打开或在对话里展示。核对单位、日期和本人职责后继续补充。升级或换电脑前，完整备份 `local/`；安装新 Skill 不会自动迁移另一目录的履历。

## 在网页里查看和编辑

对 Agent 说：“请启动这个文件夹的履历工作台，使用我的已有资料，不用虚构演示；打开后核对页面顶部的资料路径。”

需要手动启动时：

```sh
python3 scripts/career.py workbench
```

终端保持运行，按 `Ctrl+C` 停止。再次查看时重新启动，使用本次输出的完整地址。加 `--demo` 会使用临时虚构资料，不是你的履历；停止服务后清理。

教程站用于阅读说明和虚构示例；离线 HTML 用于浏览生成好的个人概览。三者用途不同，详情见包内 `docs/guide/workbench.md`。

## 日常可以怎样说

- “把这周处理的工作记下来，我负责的部分是……”
- “上次写成独立负责不准确，应改为协助，只改这一项。”
- “按这个季度的记录准备述职初稿，分清个人工作与团队成果。”
- “根据最新履历生成【目标岗位】的中英文简历，保留旧版，各附内容依据。”
- “用已有记录模拟面试，一次问我一题，结束后复盘。”
- “把这份简历导出 Word 和 PDF，检查字体和分页，给我路径。”

依据报告解释简历内容的来源与选材原因，供自己核对。Word 导出只需 Python；自动生成 PDF 另需本机 LibreOffice，也可在 Word 里另存 PDF。未知日期、数字和结果不补造，团队成果与本人贡献分开。

## 教程与可选命令

包内保留快速开始、网页、工作台、导出、职业发展、排错及数据格式指南。详细教程和不同背景的虚构示例见[文档站](https://fonghehe.github.io/career-resume-skill/)；下载源码、测试或维护工具见[源码仓库](https://github.com/fonghehe/career-resume-skill)。日常不用 Node.js、pnpm 或启动教程站。

以下可交给 Agent 执行：

```sh
python3 scripts/career.py init
python3 scripts/career.py build
python3 scripts/career.py web
python3 scripts/career.py workbench
python3 scripts/career.py export "local/output/resumes/实际版本/resume.en.md" --format all
python3 scripts/career.py validate
```

`init` 只补缺项并生成忽略规则；`build` 汇总已维护的记录，不自动理解新材料。`resume.en.md` 自动使用黑白国际版式，已有导出文件保留。只切换终端所在位置不会切换资料库；选择另一完整目录用命令前的 `--workspace /实际完整路径`。共享或只读安装可用 `init --new /新的私人目录` 创建空白完整副本，不自动搬运个人材料。

排错可让 Agent 执行 `python3 scripts/career.py doctor --smoke`；它在临时空白副本自检，不读取当前私人正文。要验证 PDF 转换时运行 `python3 scripts/career.py doctor --pdf` 试转临时虚构样本。检查自己的资料用 `validate`，只能检查结构和引用，不能证明经历真实或排版正确。

安装到其他客户端可用 `career.py install --skills-dir /客户端技能父目录`，或用 `--output /新的导入包.zip` 导出。版本 ZIP 导出会询问完整版本号，自动化需明确传入 `--version X.Y.Z`。已有目标拒绝覆盖。

许可见包内 `LICENSE.md`。个人文件保存在本机，但模型和附件处理是否使用外部服务取决于 Agent 设置。分享前另做范围选择与检查；本包不会自动上传、发布或投递私人材料。
