## ADDED Requirements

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
