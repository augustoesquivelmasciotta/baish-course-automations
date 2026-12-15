# BAISH course automations

[BAISH](https://baish.com.ar) is an AI safety hub in Buenos Aires. This repository holds the [Claude Code](https://claude.com/claude-code) skills and scripts the BAISH courses team uses to run its courses: preparing and processing recurring meetings, setting up new course editions, onboarding people, triaging applicants, drafting grant requests and reporting.

The skills are written in Spanish, as they are used internally. Identifiers and personal data were removed for publication: names are replaced by roles (for example "the course owner"), and Slack, Notion, Google and Airtable IDs, emails, absolute paths and amounts appear as placeholders such as `<NOTION_ID>`, `<SLACK_USER_ID>` or `<REPO_ROOT>`. The skills reference internal documents and workspaces that are not included, so they are a reference for how the workflows are built, not a drop-in install.

## Skills (`skills/`)

| Skill | What it does |
|---|---|
| `pre-weekly` | Prepares the next recurring meeting (course weekly, leadership weekly, governance squad weekly, 1:1) from Notion, Slack, Granola and calendar sources, with a review gate before anything is written. |
| `post-weekly` | Processes the last recurring meeting: writes the minutes, proposes tasks with owners, and notifies people on Slack after approval. |
| `nueva-edicion-curso` | Creates a new course edition in the Notion projects and tasks system from the course template, with dates derived from the first session. |
| `sincronizar-template-curso` | Compares the course template against live editions and syncs changes in both directions, with a reviewable view and copy rules. |
| `ddi-curso` | Checks or builds a course's declaration of interest in the application platform against the team's protocol. |
| `onboarding` | Onboards a new team member: accounts and access, a shared Notion onboarding page and the messages to send. |
| `triage-governance-applicants` | Scores and ranks course applicants with a rubric and an availability poll, with scripts that prepare the data. |
| `asesoria-carrera` | Gives career advice in AI safety and governance for course participants, based on a framework of paths and next steps. |
| `armar-pedido-grant` | Drafts a grant request end to end from per-edition metrics and a unit-cost catalog, deriving the amount from the itemized breakdown. |
| `informe-mensual` | Builds the monthly activity report from time tracking, repos and meetings, and carries it through review to the invoice. |

## Scripts (`scripts/`)

- `recordatorios-tareas.py`: Slack bot that reads the course tasks tracked in Notion and sends each person reminders about due dates and blocked or overdue tasks, with escalation and a Monday summary. No AI involved, plain Notion and Slack calls.
- `retros-faltantes.py`: checks which course owners have not sent the weekly retro in Notion and pings them on Slack.
- `recordatorio-weekly.py`: DM reminder before each weekly meeting, driven by `weeklies.example.json`.

Secrets are read from the macOS Keychain, never from files. The Notion database IDs and Slack user IDs in the scripts are placeholders to fill in.

## Certificates (`docs/certificados/`)

Course completion certificates are issued from Certifier with a single shared design. This folder keeps the design spec (`diseno.json`) and the notes to rebuild it.

## License

MIT, see `LICENSE`.
