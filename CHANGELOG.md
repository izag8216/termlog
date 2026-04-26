# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-04-26

### Added
- Initial release
- `record` command to record terminal sessions
- `search` command with full-text search across commands and outputs
- `replay` command to replay recorded sessions
- `bookmark` command to bookmark important commands
- `list` command to view recorded sessions
- `delete` command to remove sessions
- `init` command to initialize database
- SQLite with FTS5 for full-text search
- Session metadata (timestamps, command count)
