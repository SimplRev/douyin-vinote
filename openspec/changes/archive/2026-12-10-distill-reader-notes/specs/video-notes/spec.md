## MODIFIED Requirements

### Requirement: Minimum explanatory depth
For notes backed by at least 600 comparable mainly Chinese spoken text units, the skill SHALL report a default prose floor at preparation and enforce it before publication. The default floor SHALL be 55 percent for newly started work of the primary transcription rounded up, with a per-publication percentage override. Introductory metadata, headings, image links including their alternative text, fenced code and the recap SHALL NOT inflate the count. For short or noncomparable tracks the skill SHALL use source coverage without demanding prose padding.

#### Scenario: An eligible draft is below the minimum
- **WHEN** a long Chinese spoken work is submitted with an undersized body
- **THEN** publication reports the observed and required counts and leaves existing notes and job materials intact for revision

#### Scenario: Rich text size conceals a lost explanation
- **WHEN** editorial review compares a draft with the source sections
- **THEN** each conclusion-changing reason, step, example or exception remains understandable. Repeated examples, definitions and figures already conveyed by a visual can be shortened. Passing the length check alone does not establish comprehension

#### Scenario: Short visual material or intentionally different compression
- **WHEN** there is insufficient comparable Chinese speech or the requested task specifies a different compression ratio
- **THEN** the agent preserves the useful visual or spoken teaching detail, applies the chosen ratio only to comparable speech and reports the check accurately

#### Scenario: First-draft materials
- **WHEN** evidence preparation finishes
- **THEN** one local writing brief presents the applicable budget before the source, preserves the primary speech text in chronological reading passages, and places frame clues alongside the relevant passage; the detailed index remains available for a specific uncertainty

#### Scenario: Budget chosen before writing
- **WHEN** a work is prepared with a specified or previously recorded minimum percentage
- **THEN** the brief and ordinary publication for that work use the same percentage across retries unless explicitly overridden

#### Scenario: Routine writing
- **WHEN** the agent has sufficient evidence
- **THEN** the normal path produces one manuscript directly from the source, reserving extra views or an edit for a named uncertainty or gap; it does not start a multi-draft grading or rewrite loop

#### Scenario: One note follows the teaching
- **WHEN** a source develops an idea through examples, intermediate reasoning and qualifications
- **THEN** the writer follows that progression in one manuscript, explaining how each pivotal example supports the conclusion and choosing the amount of detail by its role in the source. For a visual demonstration the observed progression of states supplies that order.

#### Scenario: A picture or table already carries the detail
- **WHEN** a figure, sequence or table shows the evidence and the source explains its meaning
- **THEN** the prose highlights the relevant change and why it matters. The reader can follow the main argument without repeated inventories across prose, captions and recap.

### Requirement: Economical and traceable authoring
The default authoring materials SHALL preserve the complete primary speech in source order, all candidate overviews, and access to original-resolution evidence. In speech-rich passages, a short OCR clue MAY point to the full frame text. Visual-led passages SHALL retain detailed clues. The normal writer SHALL deliver one source-grounded note with content-driven screenshots.

#### Scenario: A demonstration changes between automatic candidates
- **WHEN** a writer inspects a specific interval in a prepared job
- **THEN** local sampled frames are shown with their actual times, with relevant candidate OCR available and exact original frames still individually accessible

#### Scenario: Inspecting and publishing selected images
- **WHEN** the writer reviews a screenshot manifest before publication
- **THEN** the writer can see the requested full-resolution crops together and inspect individual images. Publication may reuse verified bytes for each matching original time and crop on the same media, including after a reorder, rename, addition or removal. Missing, changed or corrupt images use original extraction. Publication without a review continues to work.

#### Scenario: Assessing an optimization
- **WHEN** a cost or speed improvement is reported
- **THEN** the measurement identifies its scope and baseline and a fresh end-to-end retest verifies note depth, evidence coverage and readability for both spoken and visual-led works

#### Scenario: Reading labels on reviewed original crops
- **WHEN** a writer requests text for a screenshot manifest
- **THEN** the review can return local OCR grouped by the corresponding crop together with the visual overview. An unavailable recognizer leaves the images usable, and spatial relationships, math and disputed text can be checked in the originals.
