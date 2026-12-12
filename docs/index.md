---
layout: home
hero:
  name: career-resume-skill
  text: 记下做过的事，需要时用得上
  tagline: 把经历告诉 Agent，积累自己的完整履历，再按需准备简历、面试、述职和个人网页。日常会用 Agent 就能开始。
  actions:
    - theme: brand
      text: 第一次怎么用
      link: /guide/quick-start
    - theme: alt
      text: 看虚构示例
      link: /examples
features:
  - title: 从一件日常工作开始
    details: 客户沟通、教学活动、设备排查、学习和服务经历都能记录，不用一次准备齐全部材料。
  - title: 直接对 Agent 说需求
    details: 用日常语言补记或更正，文件整理和工具操作交给 Agent；记不清的内容先留空。
  - title: 为回顾和述职积累材料
    details: 从已有记录梳理月度进展、职责变化和具体成果，区分个人工作与团队结果。
  - title: 需要求职时再生成简历
    details: 同一份履历可生成不同岗位和语言的版本，并附上内容依据，方便自己核对。
  - title: 在网页里查看和编辑
    details: 工作台读写自己的资料，离线网页用于浏览；教程站展示说明和虚构示例。
  - title: 资料有出处，未知不补造
    details: 保留原始材料与更正记录；分享前核对范围，个人文件与公共模板分开保存。
---

## 这是什么

这是一份供 Agent 使用的指南和配套工具。你讲述经历，Agent 帮你整理成文件，并在以后继续补充。适用于不同工作背景，也可以记录学习、实践和自由职业经历。

**履历**是自己长期积累的完整档案；**简历**是从中选择内容，准备给招聘方看的版本。暂时不求职，也可以先记录工作或准备述职。

## 第一条消息可以这样发

用能读写文件的 Agent 打开已下载并解压的完整目录，发送：

```text
请读取这个文件夹的 SKILL.md，使用 career-resume-skill。
先检查已有资料，继续使用；需要准备文件或运行工具时请帮我完成。
我想记录的一段真实经历是：【你的经历】。
先生成完整履历，不知道的内容留空，完成后帮我打开文件。
```

还没有准备文件夹，或通过技能市场安装？先看[第一次怎么用](guide/quick-start.md)。

## 按你现在的需要继续

| 想做什么 | 去哪里看 |
|---|---|
| 整理口述经历或旧简历 | [建立第一份履历](guide/first-library.md) |
| 补记工作、更正日期或职责 | [补充与更正](guide/update-career.md) |
| 回顾过去工作或本月进展 | [工作与经历回顾](guide/review-career.md) |
| 准备简历和面试 | [生成简历](guide/generate-resume.md)、[面试准备](guide/prepare-interview.md) |
| 准备述职、练习面试或记录投递 | [职业发展与求职](guide/career-development.md) |
| 打开自己的资料页面 | [履历工作台](guide/workbench.md) |
| 搬家、备份或分享资料 | [隐私、分享与备份](guide/privacy.md) |

## 页面里的示例不是你的履历

本教程站展示的经历和人物均为虚构。要看自己的资料，请让 Agent 启动个人资料文件夹的工作台，并核对页面顶部的路径。生成的离线履历网页则保存在 `local/showcase/project-timeline.html`。

日常使用不用自己启动教程站。[文件位置](reference/directories.md)和[工具命令](reference/commands.md)供需要查细节时使用；修改项目的人可查看[文档站维护](maintainers/documentation.md)。
