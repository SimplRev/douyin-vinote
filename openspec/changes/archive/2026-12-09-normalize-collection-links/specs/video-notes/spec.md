## ADDED Requirements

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
