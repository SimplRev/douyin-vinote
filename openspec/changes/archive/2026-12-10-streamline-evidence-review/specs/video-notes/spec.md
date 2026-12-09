## ADDED Requirements

### Requirement: Economical and traceable authoring
The default authoring materials SHALL preserve the complete primary speech in source order, all candidate overviews, and access to original-resolution evidence. In speech-rich passages, a short OCR clue MAY point to the full frame text. Visual-led passages SHALL retain detailed clues. The normal writer SHALL deliver one source-grounded note with content-driven screenshots.

#### Scenario: A demonstration changes between automatic candidates
- **WHEN** a writer inspects a specific interval in a prepared job
- **THEN** local sampled frames are shown with their actual times, with relevant candidate OCR available and exact original frames still individually accessible

#### Scenario: Inspecting and publishing selected images
- **WHEN** the writer reviews a screenshot manifest before publication
- **THEN** the writer can see the requested full-resolution crops together and inspect individual images. Publication may reuse verified bytes for the same media and selection, falling back to original extraction on a missing, mismatched or corrupt review. Publication without a review continues to work.

#### Scenario: Assessing an optimization
- **WHEN** a cost or speed improvement is reported
- **THEN** the measurement identifies its scope and baseline and a fresh end-to-end retest verifies note depth, evidence coverage and readability for both spoken and visual-led works
