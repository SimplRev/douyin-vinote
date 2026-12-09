## ADDED Requirements

### Requirement: Minimum explanatory depth
For notes backed by at least 600 comparable mainly Chinese spoken text units, the skill SHALL report a default prose floor at preparation and enforce it before publication. The default floor SHALL be 80 percent of the primary transcription rounded up, with a per-publication percentage override. Introductory metadata, headings, image links including their alternative text, fenced code and the recap SHALL NOT inflate the count. For short or noncomparable tracks the skill SHALL use source coverage without demanding prose padding.

#### Scenario: An eligible draft is below the minimum
- **WHEN** a long Chinese spoken work is submitted with an undersized body
- **THEN** publication reports the observed and required counts and leaves existing notes and job materials intact for revision

#### Scenario: Rich text size conceals a lost explanation
- **WHEN** editorial review compares a draft with the source sections
- **THEN** all pivotal reasoning, steps, examples or exceptions and at least 90 percent of the other supported substantive points are accounted for, even when the length check passes

#### Scenario: Short visual material or intentionally different compression
- **WHEN** there is insufficient comparable Chinese speech or the requested task specifies a different compression ratio
- **THEN** the agent preserves the useful visual or spoken teaching detail, applies the chosen ratio only to comparable speech and reports the check accurately

#### Scenario: First-draft materials
- **WHEN** evidence preparation finishes
- **THEN** one local writing brief presents the applicable budget before the source, preserves the primary speech text in chronological reading passages, and places frame clues alongside the relevant passage; the detailed index remains available for a specific uncertainty

#### Scenario: Budget chosen before writing
- **WHEN** a work is prepared with a requested minimum percentage
- **THEN** the brief and ordinary publication for that work use the same percentage across retries unless explicitly overridden

#### Scenario: Routine writing
- **WHEN** the agent has sufficient evidence
- **THEN** the normal path produces one manuscript directly from the source, reserving extra views or an edit for a named uncertainty or gap; it does not start a multi-draft grading or rewrite loop
