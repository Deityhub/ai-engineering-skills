# Changelog

All notable changes to this project will be documented here. The project has no prior version tags or release history yet.

## [Unreleased]

### Fixed

- Fixed crash paths in existing skill scripts and made their error handling consistent.

### Added

- Added deterministic helper scripts and an evaluation harness for checking skill behavior.
- Added the `review-validation`, `ai-engineering`, and `security-engineering` skills.
- Added `skill-author` guidance, templates, and a standard-library package validator.
- Added a `skills/` discovery index so GitHub CLI can discover root-level skills as a unit.

### Changed

- Aligned script documentation and command-line flags with the actual implementations.
- Standardized evaluation cases around shared metadata, input, expected outcomes, and success criteria.
- Documented GitHub CLI, local, and manual symlink installation, plus semantic versioning and pinned installs.
