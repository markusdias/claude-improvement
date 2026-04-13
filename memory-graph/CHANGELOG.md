# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Changed — Monorepo Reorganization
- **Project moved to subfolder:** `claude-improvement/` → `claude-improvement/memory-graph/`
- **Reason:** claude-improvement is now a monorepo hosting multiple Claude Code packages
- **Impact:** Scripts use relative `PROJECT_DIR=$(dirname $SCRIPT_DIR)` so no code changes needed
- **Migration:** Reinstall with `cd memory-graph && ./scripts/install-to-claude.sh` (symlinks updated)
- **Tests:** 160/160 passing (2 new tests for monorepo structure)
- **Paths updated:** absolute references in docs/seeds point to new location
- **Git:** `.git` and `.gitignore` remain at monorepo root (shared by all packages)

### Added
- Global installer: `scripts/install-to-claude.sh` (symlinks or copy)
- Global uninstaller: `scripts/uninstall-from-claude.sh`
- Status dashboard: `scripts/status.sh` (human, JSON, short formats)
- Backup system: `scripts/backup-memory.sh` + `scripts/restore-memory.sh`
- Migration tool: `scripts/migrate-flat-memory.sh` (imports `~/.claude/projects/*/memory/*.md`)
- Seed system: `scripts/seed-memories.sh` + `examples/seed-memories.json`
- Auto-seed projects: `scripts/seed-from-projects.sh` (scans `/Volumes/HDextMacMini/projetos-DEV/`)
- Real MCP tests: `tests/test-mcp-operations.py` (store/recall/search via stdio)
- Performance benchmark: `scripts/benchmark.sh`
- Examples directory with seed templates
- Comprehensive documentation:
  - `docs/ARCHITECTURE.md`
  - `docs/INTEGRATION_GUIDE.md`
  - `docs/PERFORMANCE.md`

### Changed
- `tests/run-all.sh` now invokes `test-mcp-operations.py` for real MCP tests
- `README.md` updated with one-liner install and status badge

---

## [0.1.0-week2-3] — 2026-04-13

### Added
- **Skill:** `semantic-search-agent` — 3 search strategies (recall/search/find_related),
  relevance scoring, temporal filtering, fallback to flat memory
- **Skill:** `memory-audit-validator` — weekly audit, decay detection, duplicate detection,
  no auto-delete policy (user approval required)
- **Agent:** `memory-orchestrator` — session start/task/end flows, token budget (<250/session),
  framework-agnostic integration hooks
- **Tests:** `tests/run-all.sh` — 84 test suite (Structural, MCP, Semantic, Agent Flow)
  - Suite 1: Structural (48 tests)
  - Suite 2: MCP Integration (10 tests)
  - Suite 3: Semantic Memory (2 tests + 8 requiring live session)
  - Suite 4: Agent Flow (22 tests)
  - **Result: 82/84 passing**

### Fixed
- Removed all GSD framework dependencies — project is now 100% framework-agnostic
- Health check script now accepts Python 3.10+ via brew or uv runtime
- Test assertions updated to match real memorygraph CLI output (stderr, capitalization)

---

## [0.1.0-week1] — 2026-04-13

### Added
- **Installation:** Python 3.11 + memorygraphMCP v0.12.4 via `uv tool install`
- **MCP Registration:** `claude mcp add --scope user memorygraph -- memorygraph --profile extended`
- **Skill:** `memory-graph-suggester` — detects MCP status, suggests installation, provides troubleshooting
- **Scripts:**
  - `mcp-configs/install.sh` — automated MemoryGraph setup
  - `mcp-configs/health-check.sh` — validates environment (7 checks)
  - `scripts/weekly-report.sh` — Friday sprint review automation
- **Docs:** `docs/INSTALLATION.md` — complete installation guide for macOS
- **Architecture decision:** stdio MCP (not HTTP) — Claude Code manages process automatically

### Health Status
- 7/7 health checks pass
- MCP status: Connected
- Backend: SQLite (default)

---

## [0.1.0-init] — 2026-04-13

### Added
- **Project initialization** with consensus approval (PM + Kanban Coach + SAFe Agilist + PO + Architect)
- **Core documentation:**
  - `README.md` — project overview
  - `STRATEGY.md` — 4-week roadmap with success metrics
  - `GOVERNANCE.md` — 5-role decision framework
  - `QUICKSTART.md` — how to start Week 1
  - `docs/DECISIONS.md` — 8 Architecture Decision Records (ADRs 001-008)
  - `RECAP.md` — project creation summary
- **Folder structure:**
  - `skills/` — 3 skill placeholders
  - `agents/` — agent definitions
  - `mcp-configs/` — MCP server setup
  - `docs/` — deep documentation
  - `scripts/` — automation
  - `tests/` — test suites
- **Git repository** initialized with `.gitignore`

### Approved Architecture
- **Protocol:** MCP (Model Context Protocol) — Anthropic standard
- **Database:** SQLite (Phase 1) → Neo4j (Phase 2, if metrics trigger)
- **Pattern:** Delegation, not embedding — skills suggest external tool installation
- **Scope:** 4 weeks Phase 1, targeting 80% token reduction vs flat memory

---

## Version Numbering

- **Major (x.0.0):** Breaking changes to skill/agent API or MCP protocol
- **Minor (0.x.0):** New features (skills, agents, scripts) — backwards compatible
- **Patch (0.0.x):** Bug fixes, documentation improvements, test additions

Pre-release tags (`v0.1.0-week1`, etc.) mark sprint milestones within Phase 1.
The first stable release will be **v0.1.0** (end of Phase 1, target 2026-05-12).

---

## Links

- **Repository:** https://github.com/markusdias/claude-improvement
- **Issues:** https://github.com/markusdias/claude-improvement/issues
- **MemoryGraph upstream:** https://github.com/memory-graph/memory-graph
