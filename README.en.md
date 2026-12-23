# career-resume-skill · Keep a Record of Your Work

[中文](README.md) · English · [User guides](https://fonghehe.github.io/career-resume-skill/) · [Fictional examples](docs/examples.md) · [MIT](LICENSE)

**Tell your agent what you have done. Build a lasting career record, then use it for resumes, interviews, work reviews and personal webpages when you need them.**

A Skill is a set of instructions for an AI agent. This one includes tools for saving, checking and exporting files. You provide your experience; the agent helps organize it, asks questions and writes from the recorded facts.

Teaching, sales, finance, operations, design, maintenance, freelance work, study and other backgrounds can all use the same workflow. Start with one task you remember. You do not need programming knowledge, a code repository or a complete set of documents.

## Career record or resume?

Your **career record** is your full personal archive: what happened, what you did and which materials support it. Keep adding to it over time.

A **resume** selects from that archive for a particular application. You can save different versions without removing anything from the full record. You can also keep records without looking for a job.

## Start with a conversation

### 1. Choose a folder you will keep using

Download and extract the complete project, then open that folder in an agent that can read and write files. It should contain `SKILL.md`, `scripts/` and the other supplied resources. The guides also call this folder a “workspace.”

If you installed through a skill marketplace, see [setup and usage](docs/guide/using-skill.md) (Chinese). Installing a Skill supplies instructions and tools; it does not copy your career records from another location.

Send:

```text
Read this folder's SKILL.md and use career-resume-skill.
Use this folder to keep my records. Check for existing records and reuse them.
Please handle any required initialization and tools, and tell me which folder you use.
Write my records in English.
```

### 2. Describe one real experience

You can paste an old resume, give a file path or describe a task in your own words. This is a fictional example to replace with your experience:

```text
I helped organize a community event last week.
I handled registration, reminders and check-in. A colleague planned the event.
I have not checked the attendance total yet.
Add this to my career record, without making a resume yet.
Keep unknowns open and ask only a few important questions at a time.
Give me the saved file path and help me open it.
```

Read the result at **`local/output/career/career.md`**. A `.md` file is a text document; ask the agent to open it or show its contents in chat. Check dates, organizations and what you personally did. The agent maintains the detailed records and sources.

### 3. Ask for what you need next

| Need | What to tell the agent |
|---|---|
| Record recent work | “Add this week's customer follow-up work. My part was…” |
| Correct something | “I assisted with this activity; I did not lead it. Correct only that responsibility.” |
| Review a period | “Review last month's recorded work. Save a draft and list missing evidence.” |
| Prepare a work review | “Draft my quarterly review, separating team results from my contribution.” |
| Write a resume | “Create an English resume for [target role], keep older versions and explain the sources.” |
| Practice interviews | “Use my record for a [role] interview. Ask one question at a time and review my answers at the end.” |
| Export files | “Export this resume to Word and PDF. Check fonts and page breaks and give me the paths.” |

A **JD** means a job description. Paste one for a targeted resume, or ask for a general version without it. Each resume includes a separate `match-report.md` explaining its sources, choices and gaps, for your own review.

## Open your own records in a browser

Tell the agent:

```text
Start this folder's career workbench with my existing records, without demo mode.
Open the page, check the data folder shown at the top and tell me how to reopen it.
```

The workbench can edit employment, cases and source notes, review saved changes, save resume versions and download Word/PDF files. Ask the agent to handle new materials, writing and translation.

| Page | Purpose |
|---|---|
| Local workbench | View and edit records from the selected folder |
| Offline personal page | Browse a generated overview at `local/showcase/project-timeline.html` |
| Documentation site | Read guides and fictional teaching examples |

`workbench --demo` uses temporary fictional data, not your records. Stopping the demo service clears its temporary folder. A normal workbench reads the selected workspace; it does not search other folders for your history. Check the path at the top if the content looks wrong.

For manual startup, run `python3 scripts/career.py workbench` in your complete workspace. Keep the terminal running; press `Ctrl+C` to stop. See the [workbench guide](docs/guide/workbench.md) (Chinese).

## Find your files

| Content | Location |
|---|---|
| Original resume and attachments | `local/private/`, created as needed |
| Complete written career record | `local/output/career/career.md` |
| Resume versions, reports and exports | `local/output/resumes/` |
| Reviews and interview materials | `local/output/reviews/`, `local/output/interviews/` |
| Entry to detailed records and sources | `local/references/career/README.md` |

Back up the **entire `local/` folder** before moving computers or upgrading. The tool's structured private ZIP omits original attachments and generated resume files, so it does not replace a full folder backup.

Personal pages may embed detailed notes beyond the visible summary. Select a sharing scope, generate a separate copy and inspect it before sharing. Creating a file does not publish or submit it.

## Requirements and limits

Let your agent help prepare the environment. File tools need Python 3.9+; attachment reading depends on your chosen agent. A chat-only assistant can help write text, but you must save it yourself. It cannot claim to have read local files or started a workbench.

Word export needs only Python. Automatic PDF export also needs local LibreOffice; otherwise open the Word file and save as PDF there. Check actual dates, contact details, fonts and pagination before use.

Unknown dates or numbers stay unknown. Team results remain distinct from personal contributions. Existing resumes and your statements retain their sources; neither is described as independent verification. Your agent's settings determine whether materials are sent to a model service; local file storage does not mean all processing is offline.

Daily use does not require Node.js, pnpm or running the documentation site. Optional code activity collection needs Git.

## More guides

The detailed guides are in Chinese: [quick start](docs/guide/quick-start.md), [first career record](docs/guide/first-library.md), [updates](docs/guide/update-career.md), [work reviews](docs/guide/review-career.md), [resumes](docs/guide/generate-resume.md), [English resumes](docs/guide/english-resume.md), [Word/PDF exports](docs/guide/export-resume.md), [interviews](docs/guide/prepare-interview.md), [career development](docs/guide/career-development.md), [privacy and backups](docs/guide/privacy.md), [troubleshooting](docs/guide/troubleshooting.md).

The [eight-background showcase](docs/examples.md) contains fictional teacher, designer, sales, finance, software engineer, community operations, maintenance and translator records. These illustrate the workflow; they do not define a supported-profession list.

## For project maintainers

Start at [scripts/career.py](scripts/career.py) for commands. Under `scripts/career_resume/`, `workspace/` manages records, `resume/` handles review and export, `web/` builds offline pages and shares, `workbench/` runs the editor, and `runtime/` handles setup and packaging.

The offline page and editor have separate resources in `assets/timeline/` and `assets/workbench/`. Public instructions live in `references/`, fictional examples in `examples/`, and user guides in `docs/`. Tests are grouped by feature in `tests/`. Repository checks and release tools live in `tools/`. Personal records stay under Git-ignored `local/`. See [directory details](docs/reference/directories.md) and [commands](docs/reference/commands.md).

```sh
python3 -B tools/check.py
pnpm install --frozen-lockfile
pnpm docs:build
```

The documentation site needs Node.js 24.x and pinned pnpm. Tests cover tool behavior, not model understanding, factual accuracy or document layout. Public packages use an explicit file list and blank personal records; do not archive a private workspace for publication. Use `pnpm package` and enter your chosen full version when prompted. See [releasing](docs/maintainers/releasing.md), [contributing](.github/CONTRIBUTING.md) and [security](.github/SECURITY.md).

MIT covers generic code and templates, not personal or third-party materials.
