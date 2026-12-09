## ADDED Requirements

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
