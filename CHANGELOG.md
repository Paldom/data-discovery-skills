# Changelog

All notable changes to this repository's skills are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [SemVer](https://semver.org) on the plugin manifest
(breaking skill-interface change → major, new skill → minor, fix → patch).

## [Unreleased]

### Added
- `assets/social-preview.png`, the repository's link preview, compiled from a spec in the
  same theme as the README's demo. Uploading it is a manual step in the repository settings.

### Changed
- README: opens with a one-line flow, draws "How it works" as a Mermaid diagram and shows
  the measurements as tables.

## [0.1.0] - 2026-12-07

### Added
- `discovery` skill (`/discovery`, also loaded from a plain request): runs a data
  discovery for an app or dashboard and writes it as a pack of files under
  `discovery/` - a UI data spec (or a domain model when there is only a brief), an
  evidence file from profiling the source tables, a readiness report with a scored
  ledger, and on request the serving tables. Bundles `profile_sql.py` (prints proof
  queries, runs nothing), `readiness_score.py` (scores the ledger) and `ddl_tool.py`
  (static lint of the serving DDL).
- Repository scaffolded from the skills template.
