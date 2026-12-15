# Scoring rubric — Frontier AI Governance applicants

> Scoring detail for `/triage-governance-applicants`. Operationalizes the table in
> `gobernanza_avanzada_de_ia/governance-selection-criteria.md`; that file stays the source of truth for
> *what* is valued, this one for *how* to turn it into a comparable score.
> Does not belong here: the criteria themselves (→ the criteria doc), ASTN field mappings
> (→ SKILL.md), venue logistics (→ `docs/cohort-venue-criteria.md`), availability and
> scheduling rules (→ `docs/cohort-scheduling-criteria.md`).

## Scale

Score every dimension **0-3** against the applicant's own words:

| Score | Meaning |
|---|---|
| 3 | Strong. Specific, verifiable-in-text evidence. |
| 2 | Solid. Real evidence, thinner or less specific. |
| 1 | Weak. Gestures at it without substance. |
| 0 | Absent. Nothing in the application speaks to this. |

Total = sum of five dimensions, **0-15**.

## Dimensions

Each dimension names the ASTN response fields that feed it. Read all of them before
scoring; applicants often answer a dimension under a different question.

### 1. Prior engagement — `aiSafetyEngagement`

- **3** — Completed AGI Strategy, TAIS, or an equivalent structured course; sustained
  reading they can name; active in a group, reading circle, or research community.
- **2** — Real self-directed reading with named sources, or one-off event/workshop
  attendance, but no sustained track.
- **1** — Follows the topic through general media, podcasts, or conversation only.
- **0** — "Just getting started", no engagement described.

Named specifics (a paper, an author, a course, an organization) are the signal. Generic
enthusiasm for "el futuro de la IA" is not engagement.

### 2. Profile fit — `fieldsOfStudy`, `careerStage`, `relevantSkills`, `linkedinUrl`

Does the applicant map onto one of the three target profiles, **with leverage** — a
plausible route from where they sit to influencing governance outcomes?

- **3** — Clearly one profile, with a concrete position or trajectory that gives reach
  (regulator, policy shop, technical lead, journalist with a beat, founder).
- **2** — Fits a profile, leverage less obvious or still forming (strong student, early
  career in a relevant field).
- **1** — Adjacent interest, no clear angle on governance.
- **0** — No discernible fit.

Do not treat "technical" as automatically stronger than "policy" or vice versa: the
criteria value all three profiles. A mixed cohort is the goal.

### 3. Bias to action — `proudestAchievement`

The criteria call this a **required** prerequisite ("people who do, not just think").

- **3** — Shipped, built, founded, led, or published something concrete and named, with
  their own role clear.
- **2** — Real delivered work, smaller in scope or with a fuzzier personal role.
- **1** — Responsibilities described without an outcome; plans not yet acted on.
- **0** — Ideas and intentions only.

Judge delivery, not prestige. A student who ran a reading group scores above a senior hire
who lists a job title and no output.

### 4. Plan / theory of change — `howCourseHelps`

- **3** — Specific next steps the course plugs into: a role they are moving toward, a
  decision they need to make, work already underway that this unblocks.
- **2** — A direction with some specificity, not yet a plan.
- **1** — Generic "quiero aprender más sobre el tema".
- **0** — No stated purpose, or purely credential-seeking (see below).

### 5. Analytical seriousness — all essay fields

- **3** — Engages with the technology as it actually is; weighs trade-offs; distinguishes
  claims by strength; framing lands on real governance problems.
- **2** — Sound and on-target, less depth.
- **1** — Vague, sloganeering, or off-target framing.
- **0** — Misunderstands the field, or off-topic.

## Hard filters (applied before ranking)

These are not scores. They change what happens to the applicant.

| Filter | Source | Effect |
|---|---|---|
| Not reachable in person | `locationBucket` = `other` | Flag `LOGISTICS`. In-person Buenos Aires cohort. `ar_unspecified` or `amba` → note the commute, do not filter. |
| Credential-collector | Essays | Flag `CREDENTIAL`. Explicitly out of scope per the criteria. Requires text evidence: the course framed only as a line on a CV, certificate asked about, no substantive interest. |
| Empty application | `<200` essay chars | Flag `THIN`. Cannot be scored fairly; list separately rather than rejecting on volume alone. |

`alternativePlacement` is **not** a filter. It is the redirect path: a strong applicant who
misfits governance and answered `yes` goes to the redirect list (e.g. Technical AI Safety)
instead of the reject list. `unanswered` is not `no` — it means they were never asked
effectively, so a redirect is still worth proposing, just flagged as unconfirmed.

## Tiering

**The cohort is 12.** Rank by total, then take the top 12. Acceptance rate is an output: do
not report it as if it were a constraint, and do not cut a qualified applicant to protect a
percentage.

Two things override seat-filling:

- **Never promote past a hard filter or a required-prerequisite 0.** If fewer than 12
  applicants clear that floor, report the seats short with the reason. An unfilled seat is a
  real finding; a seat filled by someone who fails a prerequisite is a silent one.
- **Surface ties at the cut line.** If the 12th seat is contested by applicants on equal
  totals, do not break the tie on score alone — it has none left to give. Name every tied
  applicant, recommend one with a reason drawn from cohort composition or from a resolvable
  unknown (a question a short call would answer), and leave the choice with the user.

Tier definitions:

- **Accept** — inside the top 12, no unresolved hard filter, no 0 on a required
  prerequisite (bias to action, analytical seriousness).
- **Borderline** — just outside the 12, or inside it with an open question. Say what would
  decide it, and rank the borderline list so the first name is the obvious promotion if a
  seat frees up.
- **Redirect** — strong person, wrong course. Name the course you would send them to.
- **Reject** — below the bar on the dimensions that matter.
- **Thin / Logistics** — held out with the reason, not silently dropped.

## Anti-drift rules

The failure modes are predictable. Guard against each:

- **Length is not quality.** Essays run 200-2300 characters. A tight 400-character answer
  with three specifics beats 2000 characters of throat-clearing.
- **Do not penalize the language.** Every essay is in Spanish and the rubric is in English.
  Score the substance. Register, polish, and grammar are not dimensions.
- **Score the text, not the résumé.** A recognizable employer, university, or job title is
  not evidence of engagement, action, or seriousness. If the applicant did not describe it,
  it does not count.
- **Never enrich from outside the application.** No web lookups, no inference from a
  LinkedIn URL's existence, no filling gaps from prior knowledge of a person. Absent
  evidence scores 0, it does not get a charitable guess.
- **Quote before you judge.** Every score of 3 or 0 must cite a short verbatim fragment
  from the application. A score you cannot quote for is a score you invented.
- **Blank ≠ negative.** An unanswered optional field is missing data. Say "no evidence",
  not "lacks X".
- **Availability is not a score input.** The poll never feeds these dimensions, a tie is
  never resolved by calendar alone, and grades are frozen before the availability pass
  runs (see `docs/cohort-scheduling-criteria.md`).
