## MODIFIED Requirements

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

#### Scenario: One note follows the teaching
- **WHEN** a source develops an idea through examples, intermediate reasoning and qualifications
- **THEN** the writer follows that progression in one manuscript, explaining how each pivotal example supports the conclusion and choosing the amount of detail by its role in the source. For a visual demonstration the observed progression of states supplies that order.

### Requirement: Visual evidence across the source
The skill SHALL surface all current overview sheets with its writing materials, allow selecting additional moments from the original stream, and choose readable screenshots for distinct visual explanations, comparisons and state changes. Image count SHALL follow the source and editorial purpose.

#### Scenario: A demonstration visits several informative screens
- **WHEN** the work shows different settings, choices or outcomes in separate passages
- **THEN** the writer inspects the overview across the video, checks the relevant states against the original frames, illustrates materially different visual evidence near its explanation, and can omit repeated imagery with no added information

#### Scenario: A passage benefits from a particular view
- **WHEN** an action changes a visible state, alternatives differ on a meaningful feature, or a reader could confuse two similar settings
- **THEN** the writer chooses a legible screen or detail near the passage and explains what to notice. A single screen may support several related points. A passage fully explained by its words can stand without an image.

### Requirement: End-to-end comparative trials
An independent retest SHALL start one fresh writer per supplied work and deliver one note per work by default. Each run SHALL start with its original input in an empty output location, acquire and verify its own media, prepare evidence, choose images and publish its own manuscript. Shared installed software and model weights are permitted.

#### Scenario: Two different videos
- **WHEN** the reader requests one independent result per video for two works
- **THEN** two fresh writers each produce a single complete note with the adaptive default and the coordinator verifies both against their own source material

#### Scenario: The reader explicitly requests alternative versions
- **WHEN** the reader requests several editorial variants of the same work
- **THEN** each requested variant starts independently from the original input, publishes one note, and the reader receives the requested comparison

#### Scenario: Online acquisition cannot finish
- **WHEN** a trial cannot obtain or decode its own media after the supported recovery paths
- **THEN** that trial is reported incomplete and a transcript, cached media or image set from another run cannot qualify it as end-to-end
