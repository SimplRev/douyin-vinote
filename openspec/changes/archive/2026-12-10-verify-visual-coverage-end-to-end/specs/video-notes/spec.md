## ADDED Requirements

### Requirement: Visual evidence across the source
The skill SHALL surface all current overview sheets with its writing materials, allow selecting additional moments from the original stream, and choose readable screenshots for distinct visual explanations, comparisons and state changes. Image count SHALL follow the source and editorial purpose.

#### Scenario: A demonstration visits several informative screens
- **WHEN** the work shows different settings, choices or outcomes in separate passages
- **THEN** the writer inspects the overview across the video, checks the relevant states against the original frames, illustrates materially different visual evidence near its explanation, and can omit repeated imagery with no added information

### Requirement: End-to-end comparative trials
For an independent trial the skill SHALL run four distinct editorial approaches from the same original input in fresh contexts and empty, separate output locations. Each run SHALL acquire and verify its own media, prepare speech and visual evidence, select its own images, and publish a complete note. Shared installed software and model weights are permitted.

#### Scenario: The reader asks to choose an approach
- **WHEN** four independent trials are run for the same online work
- **THEN** each starts with the supplied link, keeps its own acquisition and publication evidence, and returns its own portable note with independently chosen images and a comparable excerpt; the coordinator verifies the deliverables before asking the reader to select

#### Scenario: Online acquisition cannot finish
- **WHEN** a trial cannot obtain or decode its own media after the supported recovery paths
- **THEN** that trial is reported incomplete and a transcript, cached media or image set from another run cannot qualify it as end-to-end
