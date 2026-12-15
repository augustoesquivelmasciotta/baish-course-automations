---
name: triage-governance-applicants
description: Score BAISH Frontier AI Governance applicants in ASTN against the selection criteria and rank the best candidates. Use when the user wants to triage, review, shortlist, or rank applications for the Gobernanza de IA de Frontera course, or asks who the strongest applicants are.
---

# Triage governance applicants

Pulls applications from ASTN, scores each against
`gobernanza_avanzada_de_ia/governance-selection-criteria.md`, runs the availability pass against the poll
CSV per `docs/cohort-scheduling-criteria.md`, and reports a ranked shortlist with
evidence. Read-only by default: it recommends, it does not decide.

**Argument (optional):** an opportunity title or id. With no argument, use the active
governance opportunity.

## Step 1 — Load the criteria

Read, in this order:

1. `gobernanza_avanzada_de_ia/governance-selection-criteria.md` — the source of truth for what is valued.
2. `references/scoring-rubric.md` (in this skill) — the 0-3 anchors, hard filters, tiering,
   and anti-drift rules.
3. `docs/cohort-scheduling-criteria.md` — how availability enters (and does not enter)
   the triage. Governs step 5.

If the criteria doc has changed in a way the rubric does not reflect, say so and follow the
criteria doc. It outranks the rubric.

## Step 2 — Find the opportunity

```
mcp__astn__list_my_orgs                     # confirm the org slug (expected: baish)
mcp__astn__astn_list(org, resource="opportunities")
```

The opportunities list is large. Pick the governance course, and prefer `status: active`.
As of 2026-08 that is **"Curso de Gobernanza de IA de Frontera"**,
id `ps7bmg8gw36x1nfjm747g71w818b5kq7`. Verify rather than assume — ids change per cohort.

Report the title, deadline, and status before going further. If more than one governance
opportunity is active, ask which cohort.

## Step 3 — Fetch and normalize the applications

```
mcp__astn__astn_list(org="baish", resource="applications",
                     opportunityId="<id>", limit=500)
```

A live cohort overflows the tool result budget and gets persisted to a file — that is
expected, not an error. Take the path from the result and normalize it:

```bash
python3 .claude/skills/triage-governance-applicants/scripts/prepare_applications.py \
  <persisted-path> -o <scratchpad>/gov-prepared.json
```

The helper flattens `responses`, buckets the free-text location, preserves
`alternativePlacement` as a three-way value, drops non-merit fields (consents, phone,
dietary needs), and prints volume plus flags. Read its stdout: it reports thin
applications, location spread, and any unmapped response field.

Then read `gov-prepared.json`. Score in batches of ~25 applicants if it warns about volume.

**Do not skip the helper and read the raw dump.** That is what overflows, and the raw
records carry consent and dietary fields that have no place in a merit judgment.

## Step 4 — Score

For each applicant, score the five dimensions 0-3 per the rubric, apply the hard filters,
and record a one-line justification per dimension citing the applicant's own words.

Hold to the anti-drift rules. The two that break most often:

- **No outside enrichment.** Score only what is in the application. No web search, no
  inference from a name or employer. This is the standing rule against fabricating
  external data, and it matters more here because the subjects are real people.
- **Quote for every 3 and every 0.** A score you cannot quote for is a score you invented.

Essays are in Spanish. Score the substance; keep quoted evidence in the original Spanish.

## Step 5 — Availability pass (required)

Scores are frozen before this step: grade first, only then open the calendar. The rules
live in `docs/cohort-scheduling-criteria.md`. The short version: availability annotates
the ranking; it never moves a score, never breaks a tie by itself, and nobody is dropped
over a checkbox without a direct question first.

Two inputs, both required:

1. **The poll CSV** — the per-person export of the opportunity's availability poll (wide
   format, one row per respondent, one column per 30-min slot). The MCP exposes only the
   anonymous aggregate, so if the user has not provided the export, stop and ask for it.
   Do not improvise the pass from the aggregate alone.
2. **The heatmap JSON** — persist the `mcp__astn__availability_heatmap` result for the
   opportunity's poll (pollId from `astn_list resource=polls, opportunityId=<id>`) to a
   file. It is the validation baseline, not the data source.

```bash
python3 .claude/skills/triage-governance-applicants/scripts/prepare_availability.py \
  <poll.csv> <scratchpad>/gov-prepared.json --heatmap <scratchpad>/heatmap.json \
  --top <accept refs in rank order, from THIS run's prepared payload> \
  -o <scratchpad>/gov-availability.json
```

Run it without `--top` if scoring is not done yet; run it again with the accept list's
refs once it is. The helper joins poll rows to applicants by normalized name, validates
every slot count against the heatmap and aborts on mismatch (usually a stale export
while the poll is live — re-export and retry), then reports viable blocks by top-N
coverage and the partition: core / partial / individual cases / no data. Poll
respondents who match no applicant are listed and ignored (the poll link is public).
Read the stdout before writing the report; resolve any unexpected join drop before
trusting the partition.

## Step 6 — Report

Write the report to `gobernanza_avanzada_de_ia/triage-<cohort-slug>-<YYYY-MM-DD>.md` and summarize inline.

1. **Header** — cohort, deadline, applications scored, date, and the seat target (12).
2. **Ranked table** — rank, ref, name, five dimension scores, total, tier, availability
   (`fits` / `conflict` / `no data`), flags.
3. **Accept** — the top 12. One paragraph each: why, and the single strongest piece of
   evidence. If a tie contests the last seat, say so here and carry it to §9.
4. **Availability partition** — full names, never refs: core (fit every viable window),
   partial (fit some), individual cases (fit none; each with their availability profile
   and the suggested direct question), no data (plus the reminder to send). Straight
   from the helper's output; scores never move because of this section.
5. **Borderline** — ranked, first name first. What would decide it, phrased as a question a
   human can answer.
6. **Redirect** — who, which course, and their `alternativePlacement` state.
7. **Held out** — thin and logistics cases with the reason.
8. **Cohort composition** — profile mix across the accept list, against the criteria's
   three profiles. Flag a monoculture (e.g. all technical, no policy or legal).
9. **Judgment calls** — every place the rubric was ambiguous and what was decided.

Rank by total score, but do not present the ranking as the answer. The deliverable is a
recommendation with its reasoning exposed so a human can overturn any line of it. Scores
place the cut; they do not resolve what happens at it.

## Step 7 — Write back (opt-in, never automatic)

Default is read-only. Only if the user explicitly asks to record decisions in ASTN:

```
mcp__astn__astn_update(org="baish", resource="applications", id=<_id>,
                       status=<...>, reviewNotes=<...>)
```

- Writable fields are **only** `status` and `reviewNotes`.
- `status` ∈ `submitted|under_review|accepted|rejected|redirected|waitlisted|participated`.
  Redirect cases take `redirected`, not `rejected`.
- Updating stamps `reviewedAt`/`reviewedBy` and **does not email the applicant**.
  Decision emails are a separate, unexposed step — say this explicitly so nobody assumes
  applicants have been notified.

Before the first write: show the exact list of id → status → note and get confirmation.
Use the `_id` from the prepared payload, never a truncated id from a rendered table.

Safer intermediate step worth offering: write `reviewNotes` only, leaving `status` at
`submitted`, so the reasoning lands in ASTN while the decision stays with a human.

## Notes

- Scores are advisory. The essays are judged by a model that cannot interview anyone, so a
  score is a reading of the application, not of the applicant.
- Applicants already decided are skipped by default. Pass `--include-reviewed` to the
  helper to re-score a finished cohort, for calibration.
- If a future cohort's form renames fields, the helper prints unmapped response keys.
  Check that list before trusting the scores.
- If the poll CSV is missing, the run stops after scoring and asks for the export rather
  than shipping a report without the availability sections.
