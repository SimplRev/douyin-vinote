# video-notes Specification

## Purpose

Produce portable, source-grounded Chinese notes from identifiable Douyin video works or user-supplied recordings. Verify media and protect existing user work across macOS and Windows agent hosts.
## Requirements
### Requirement: Verified media handoff
The skill SHALL bind online inputs to the requested Douyin work ID and accept downloaded files, split tracks, or authorized public ViNote acquisition. It SHALL validate video decoding before analysis and honor human login or verification.

#### Scenario: Agent browser can only read a page
- **WHEN** a Windows host opens a public work but cannot deliver its media
- **THEN** the agent may use the public ViNote route and reports success only after a video is decoded

#### Scenario: Mismatched work
- **WHEN** browser evidence names a different work ID
- **THEN** acquisition fails for that work and its siblings can continue

### Requirement: Grounded reader-oriented notes
The skill SHALL retain the source sequence, separate speaker opinions and explanatory additions, and publish a title, linked source, one-sentence introduction, content headings, relative screenshots and a final recap. Reader-visible timecodes SHALL be omitted.

#### Scenario: Missing captions
- **WHEN** a work has an audio track and lacks usable captions
- **THEN** local ViNote ASR can transcribe the complete audio while OCR and images verify uncertain terms

#### Scenario: Silent, fast, or opinion-led work
- **WHEN** evidence consists primarily of visual changes or personal opinions
- **THEN** the agent uses meaningful screen changes or attributed claims and adds diagrams only where they help a beginner

### Requirement: Independent resumable jobs
The skill SHALL deduplicate work IDs, preserve user edits and input files and clean only owned intermediate materials after validated publication.

#### Scenario: Failure, retry, and explicit revision
- **WHEN** an item fails or an existing note has been edited
- **THEN** a retry can reuse surviving work, a completed note is preserved and an explicit revision receives a separate destination

### Requirement: Reproducible installation
The package SHALL provide a cross-platform installer, matching installed directory, name and display name, configurable output and diagnostics for browser, transcription and OCR.

#### Scenario: Locally modified installation
- **WHEN** an update finds an independent local edit
- **THEN** installation stops with the existing copy intact

#### Scenario: Clean Windows host
- **WHEN** the user follows the PowerShell instructions
- **THEN** the offline test and a separate browser handoff check can be run independently

### Requirement: Canonical navigation from collection links
The skill SHALL emit a direct work URL for every resolved online work in batch planning and browser handoff. Agents SHALL open this URL before judging whether a work requires login, and SHALL use it as the source link for notes originating in a personal profile. The input URL SHALL remain available for provenance. Local files retain their existing behavior.

#### Scenario: A personal likes URL points to one video
- **WHEN** a supported personal list URL includes one valid `modal_id`
- **THEN** the direct URL is `https://www.douyin.com/video/<id>`, and submitting it alongside the personal URL is treated as one work

#### Scenario: No single intended work can be identified
- **WHEN** a personal list has no work ID or contains conflicting IDs
- **THEN** the item reports that a single work link is needed and the other items continue

#### Scenario: Source is accessible independently of the profile
- **WHEN** the direct work page plays the matching video without a verification step
- **THEN** the agent continues with that work even when the personal list would require login

#### Scenario: Direct page restricts access
- **WHEN** the work itself requires login or verification, or is private or unavailable
- **THEN** the agent honors the actual restriction and reports the affected work

### Requirement: Publication-date note library
The skill SHALL place Markdown notes in the output root, and SHALL place local screenshots under `assets/<same stem>/`. Filenames SHALL use the source video's Douyin publication date and original title; where the date is unavailable it SHALL be marked unknown. Long titles SHALL be visibly abbreviated without invalid Windows filenames. The author's date SHALL be obtained from the matching work, independently of the time the note is generated.

#### Scenario: Completed note and reader links
- **WHEN** a dated work is published with screenshots
- **THEN** its root note has an eight-digit publication-date prefix and each screenshot resolves after the root note and corresponding assets are moved together

#### Scenario: Legacy, collision, or interrupted write
- **WHEN** a legacy note is explicitly migrated, a name is already occupied, or publication is interrupted
- **THEN** an existing note remains discoverable, unrelated files and hand edits are protected, and retry leads to one complete indexed destination

#### Scenario: Local input with no known release date
- **WHEN** no work publication date can be confirmed
- **THEN** the fallback is visibly marked and does not substitute the processing or filesystem date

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

### Requirement: Source context for editorial emphasis
The writing brief SHALL keep the available source title and pair the ordered primary transcript with frame clues in short local intervals. When the writer requests a time range with text, the review SHALL return the available overlapping speech or caption evidence and identify separately any supplemental captions and frame OCR.

#### Scenario: A screen answers a question raised in speech
- **WHEN** a speaker raises a question and the screen shows the consequential condition
- **THEN** the writer can locate both in context even if a spoken segment starts before the requested interval. The original visual remains available to resolve a mistranscribed term or an unclear relationship.

#### Scenario: The source switches to a visual demonstration
- **WHEN** a spoken passage is followed by an interval with little or no speech
- **THEN** the neighboring speech does not suppress the detailed visual clues in the quiet interval.

#### Scenario: The useful screen falls between indexed candidates
- **WHEN** the writer asks for the screen text of an interval with gaps in the candidate index
- **THEN** the review can read a bounded number of original frames in those gaps, return timestamped additional lines and reuse the result for the same media. A missing recognition engine leaves the other available evidence usable.

#### Scenario: An interval falls between sampled frames
- **WHEN** a text-assisted review finds overlapping spoken or caption evidence but no sampled image in the interval
- **THEN** the text stays available with a clear indication of the missing preview.

#### Scenario: Copying media tracks into a different container
- **WHEN** the source exposes a video track duration that the prepared container omits
- **THEN** the evidence retains the measured video track duration independently of the total playback duration. An unknown track duration remains unknown.

### Requirement: Reader can recover the central idea
A note SHALL reflect the relative importance of ideas in its source. In a technical explanation the reader SHALL be able to identify the central distinction, operation or mechanism and use the associated example to understand its consequence. Names that make a concept identifiable SHALL remain recognizable when supported by the source. In a personal or nontechnical piece, the relevant experience or change of view can carry that role.

#### Scenario: A source contrasts two choices
- **WHEN** one changed condition leads to a different decision
- **THEN** the reader can find the distinction, understand a representative case and see what changes in practice.

#### Scenario: A visual sequence demonstrates an underlying mechanism
- **WHEN** several pictures show the same object under different parameters
- **THEN** the text connects the changed parameter to the observed result, and the pictures preserve enough context to check the explanation.

#### Scenario: The material is personal or inconclusive
- **WHEN** a speaker shares an experience, a doubt or a correction
- **THEN** the note retains its ownership and turning point without imposing an unsupported technical lesson.

#### Scenario: Checking the reader's route through the draft
- **WHEN** the writer reviews an existing draft, alone or together with its pictures
- **THEN** the writer can inspect its headings and short opening excerpts in written order. This read-only view carries no style score, word quota or demand to create a new manuscript.

#### Scenario: A source example already explains the decision
- **WHEN** the nearby speech and screen establish a representative example and its consequence
- **THEN** the default writer develops that example in a single note. Additional evidence views serve a concrete uncertainty. A clear draft can proceed directly to publication after verifying any selected pictures.
