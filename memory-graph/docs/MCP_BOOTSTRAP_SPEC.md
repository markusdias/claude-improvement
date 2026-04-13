# MCP Tool Specification: bootstrap_project()

**Version:** 1.0  
**Status:** Ready for Implementation (Sprint 1 Week 5)  
**Owner:** memory-orchestrator (via MCP delegation)  
**Created:** 2026-04-13

---

## Overview

**Purpose:** Transform project sources (git history, docs, code, config) into structured memories + Obsidian-ready wiki.

**Invocation:** Called by `memory-orchestrator` → delegates to MemoryGraph MCP server → returns memories + wiki metadata

**Scope:**
- Ingest: Everything (git, docs, comments, signals)
- Output: 50-200 memories (sqlite) + markdown files (wiki/)
- Duration: <30 seconds per project
- No project mutation (read-only analysis)

---

## Tool Definition

### Input Schema

```json
{
  "tool_name": "bootstrap_project",
  "parameters": {
    "type": "object",
    "properties": {
      "project_path": {
        "type": "string",
        "description": "Absolute path to project root (must contain .git)"
      },
      "project_id": {
        "type": "string",
        "description": "Namespace identifier (e.g., 'faqzap', 'orchai'). Extracted from dirname if not provided."
      },
      "mode": {
        "type": "string",
        "enum": ["new", "retroactive"],
        "description": "Mode: 'new' = last 100 commits OR 3 months (whichever smaller), 'retroactive' = entire git history (12 months minimum)"
      },
      "depth_months": {
        "type": "integer",
        "description": "Override: ingest last N months (optional, default: mode-dependent)"
      },
      "source_filters": {
        "type": "array",
        "items": {"type": "string"},
        "description": "Which sources to include. Default: ['git', 'readme', 'docs', 'claude.md', 'architecture.md', 'changelog.md', 'code_comments', 'config_signals']. User can exclude: exclude_sources: ['code_comments']"
      },
      "confidence_threshold": {
        "type": "number",
        "description": "Only store memories with confidence >= threshold. Default: 0.3 (store all, let audit-validator filter)"
      },
      "max_memories": {
        "type": "integer",
        "description": "Cap output memories. Default: 500 (avoid bloat). If ingest would exceed, filter by confidence + domain priority."
      },
      "save_wiki": {
        "type": "boolean",
        "description": "Generate wiki/ markdown files. Default: true"
      },
      "wiki_output_path": {
        "type": "string",
        "description": "Where to save wiki/. Default: {project_path}/wiki/"
      }
    },
    "required": ["project_path"],
    "additionalProperties": false
  }
}
```

### Example Invocation (CLI)

```bash
# New project, last 3 months
memory-graph bootstrap /path/to/project --mode=new

# Retroactive, full history
memory-graph bootstrap /path/to/faqzap --mode=retroactive

# Custom: last 6 months, exclude comments
memory-graph bootstrap /path/to/project --depth_months=6 --exclude_sources=code_comments

# Dry-run (return plan, don't save)
memory-graph bootstrap /path/to/project --dry-run
```

---

## Output Schema

### Success Response

```json
{
  "status": "success",
  "project_id": "faqzap",
  "project_path": "/path/to/faqzap",
  "duration_seconds": 18.5,
  "timestamp": "2026-04-13T14:30:00Z",
  
  "memories_summary": {
    "total": 157,
    "by_type": {
      "decision": 42,
      "pattern": 38,
      "technology": 31,
      "warning": 22,
      "context": 24
    },
    "by_confidence": {
      "high": 98,
      "medium": 47,
      "low": 12
    },
    "by_domain": {
      "authentication": 34,
      "api_design": 28,
      "deployment": 21,
      "testing": 18,
      "infrastructure": 14,
      "performance": 12,
      "other": 30
    }
  },
  
  "relationships_summary": {
    "total": 143,
    "by_type": {
      "causal": 45,
      "context": 38,
      "learning": 32,
      "similarity": 28
    }
  },
  
  "sources_analyzed": {
    "git": {
      "commits_analyzed": 87,
      "date_range": "2026-01-13 to 2026-04-13",
      "decisions_extracted": 42
    },
    "readme": {
      "sections_found": 8,
      "entities_extracted": 12
    },
    "docs": {
      "files_found": 5,
      "concepts_extracted": 23
    },
    "claude.md": {
      "rules_extracted": 7,
      "preferences_noted": 3
    },
    "architecture.md": {
      "diagrams_analyzed": 2,
      "concepts_extracted": 18
    },
    "changelog.md": {
      "entries_parsed": 24,
      "version_history": "v1.0 to v2.1"
    },
    "code_comments": {
      "todos_found": 4,
      "fixmes_found": 3,
      "patterns_noted": 8
    },
    "config_signals": {
      "dependencies": 45,
      "tech_stack": "Node.js + Express + PostgreSQL + Redis",
      "patterns_inferred": 11
    }
  },
  
  "wiki_output": {
    "path": "/path/to/faqzap/wiki",
    "files_generated": {
      "index.md": "Master catalog (1.2 KB)",
      "log.md": "Ingest log (0.8 KB)",
      "concepts": {
        "authentication.md": "34 memories, confidence 0.92",
        "api_design.md": "28 memories, confidence 0.87",
        "deployment.md": "21 memories, confidence 0.85",
        "testing_strategy.md": "18 memories, confidence 0.82"
      },
      "entities": {
        "dependencies.md": "Tech stack summary",
        "team.md": "Contributors + roles"
      },
      "decisions": {
        "2026-03-01_database_choice.md": "PostgreSQL chosen for ACID guarantees",
        "2026-02-15_use_express.md": "Express chosen for routing + middleware"
      },
      "warnings": {
        "known_issues.md": "Session timeout edge case (4 FIXMEs)"
      }
    },
    "obsidian_ready": true,
    "estimated_context_size": "~12KB markdown, ~3000 tokens if fully loaded"
  },
  
  "quality_metrics": {
    "ingest_coverage": {
      "git_history": "100% (87 commits)",
      "documentation": "80% (5 of 6 docs found)",
      "code_signals": "45% (selective: auth, errors, patterns)"
    },
    "synthesis_quality": {
      "decision_extraction_confidence": 0.89,
      "pattern_detection_confidence": 0.82,
      "entity_linking_confidence": 0.76
    },
    "conflicts_detected": {
      "count": 2,
      "examples": [
        "Docs mention JWT auth, but code uses sessions (confidence: 0.75)",
        "CHANGELOG says PostgreSQL, but package.json has MongoDB (stale doc)"
      ]
    }
  },
  
  "recommendations": {
    "next_steps": [
      "Review 12 low-confidence memories (confidence < 0.5) in wiki/warnings/review-needed.md",
      "Verify 2 contradictions flagged (auth method mismatch, DB choice)",
      "Run memory-audit-validator to auto-detect staleness"
    ],
    "follow_up": "Retroactive bootstrap of 6-month history recommended (currently 3-month new project mode)"
  },
  
  "memory_db_stats": {
    "inserted": 157,
    "skipped": 8,
    "skip_reason": "Low confidence (<0.3) or duplicate",
    "relationships_created": 143,
    "project_namespace": "faqzap",
    "storage_size_delta": "+2.3 KB (memory.db)"
  }
}
```

### Error Response

```json
{
  "status": "error",
  "error_code": "BOOTSTRAP_FAILED",
  "message": "Project path does not contain .git directory",
  "details": {
    "project_path": "/path/to/invalid",
    "reason": "NOT_A_GIT_REPO"
  },
  "recovery": "Ensure project_path is a valid git repository (contains .git/)"
}
```

---

## Implementation Details

### Phase 1: Ingest (Parallel analysis)

#### Git Analysis (Thread 1)
```
1. Run: git log --format="%H|%ae|%ad|%s|%b" --date=iso
2. For each commit (last 50/100 based on mode):
   a. Parse commit message + body
   b. Extract intent: "fix:" = bug, "feat:" = feature, "refactor:" = pattern
   c. Extract domain signal (keywords: auth, api, deploy, test, etc)
   d. Extract decision (commit that changed architecture)
   e. Store: { type, text, date, confidence, domain }
3. Output: 30-50 git-sourced memories
```

#### Documentation Analysis (Thread 2)
```
Files: README.md, ARCHITECTURE.md, docs/*.md, CHANGELOG.md, CLAUDE.md

1. README.md
   → Extract: purpose, tech stack, setup steps
   → Store as: context + technology memories

2. ARCHITECTURE.md
   → Parse: diagrams (via image descriptions), concepts, layers
   → Store as: decision + pattern memories

3. CHANGELOG.md
   → Parse: version history, breaking changes, major features
   → Store as: decision + learning memories (timeline)

4. CLAUDE.md
   → Parse: rules, preferences, constraints
   → Store as: context + pattern memories

5. docs/*.md
   → Extract: specific domains (testing, deployment, etc)
   → Store as: decision + context memories

Output: 30-50 doc-sourced memories
```

#### Code Signal Analysis (Thread 3)
```
Shallow scan (don't parse every line):

1. package.json / requirements.txt
   → Extract: dependencies + versions
   → Store as: technology memories

2. Dockerfile / docker-compose.yml
   → Extract: deployment strategy, services
   → Store as: context + technology memories

3. Source code (selective)
   → Find TODOs, FIXMEs (via grep)
   → Find patterns (e.g., repeated auth checks)
   → Store as: warning + pattern memories

4. Config files (.env.example, config/*.json)
   → Extract: what needs configuration
   → Store as: context memories

Output: 20-30 code-signal memories
```

### Phase 2: Compilation (Serial, after ingest complete)

```
For each domain (auth, api, deployment, etc):
  1. Gather all memories tagged with domain
  2. Deduplicate (similar memories merged with confidence boost)
  3. Create concept page (markdown)
  4. Extract relationships (memory_1 influences memory_2)
  5. Generate backlinks

Output: concept/*.md files
```

### Phase 3: Wiki Generation (Markdown output)

```
Files generated:

1. index.md
   Master catalog, organized by:
   - Domain (30 lines max, links to concept/*.md)
   - Recency (timeline)
   - Confidence (high/medium/low)
   - Entity types (tech, team, external)

2. log.md
   Append-only record:
   [2026-04-13] bootstrap | faqzap | 157 memories | 18.5s
   [2026-04-13] ingest | git | 87 commits analyzed
   [2026-04-13] ingest | docs | 5 files analyzed

3. concepts/*.md
   One file per domain concept:
   - Front matter: tags, confidence, date, source_count
   - Body: synthesized narrative + citations
   - Backlinks: "referenced by" section

4. entities/*.md
   Team, dependencies, external services

5. decisions/*.md
   ADR-style format (decision, rationale, alternatives)

6. warnings/*.md
   Known issues, TODOs, contradictions
```

---

## Context Window Management

### Challenge
Memory.db grows to 1000+ memories → queries load many pages → context explosion

### Solution: Multi-Layer Index Strategy

```
Layer 1: index.md (master catalog)
  └─ By domain: 30 lines max
     ├─ "authentication: 12 memories [links]"
     └─ Each link is hash(concept_id) for quick lookup

Layer 2: concept/*.md files (domain-specific)
  └─ Single domain, 50-100 lines each
     ├─ Summarized memories (1 line per memory)
     └─ Backlinks (which other concepts reference this)

Layer 3: memory.db relationships
  └─ No need to load full memories if searching by concept
     └─ Query: "find memories for authentication" → return concept_id + summary

Best practice (Dev workflow):
  1. Query: "how does auth work?"
  2. semantic-search finds: authentication concept
  3. Load: wiki/concepts/authentication.md (~2KB, ~500 tokens)
  4. If needs detail: Load specific memory from memory.db
```

### Config to Prevent Bloat

```yaml
bootstrap:
  max_memories_per_project: 200  # Cap per project
  max_concept_lines: 100         # Keep concept files small
  index_max_lines: 50            # Keep index.md small
  auto_archive_after_days: 180   # Move old memories to .archive/
  token_budget_per_session: 250  # Don't load more than 250 tokens context
```

---

## Error Handling & Fallback

| Scenario | Handling |
|---|---|
| **Git repo not found** | Error: "project_path must contain .git/" |
| **Ingest timeout** (>60s) | Partial success: return what was analyzed, log remainder |
| **Memory.db write fails** | Rollback: return error, don't save wiki |
| **Markdown generation fails** | Error: return memories but no wiki/ |
| **Obsidian format invalid** | Warning: wiki generated but may not render in Obsidian |

---

## Testing Strategy

### Unit Tests (Python, memorygraphMCP)
```
✅ test_ingest_git_history.py
   - Parse commits correctly
   - Extract decisions from messages
   - Handle merge commits gracefully

✅ test_ingest_documentation.py
   - Extract sections from README
   - Parse ARCHITECTURE.md links
   - Handle missing files gracefully

✅ test_compilation.py
   - Deduplicate similar memories
   - Create relationships correctly
   - Handle orphan memories

✅ test_wiki_generation.py
   - Generate markdown files
   - Verify Obsidian compatibility
   - Check backlinks are valid

✅ test_context_efficiency.py
   - index.md < 50 lines
   - concept/*.md < 100 lines each
   - Total markdown <200KB
```

### Integration Tests (End-to-end)
```
✅ test_bootstrap_real_project.py
   - Bootstrap /path/to/faqzap
   - Verify 50-200 memories created
   - Verify wiki/ directory exists
   - Verify Obsidian graph view works
   - Measure duration (<30s)

✅ test_retroactive_vs_new.py
   - New mode: <3 months history
   - Retroactive mode: 12+ months history
   - Verify memory counts differ appropriately

✅ test_multi_project_namespacing.py
   - Bootstrap 2 projects
   - Verify memories namespaced by project_id
   - Verify no cross-project contamination
```

### Performance Tests
```
✅ Ingest speed: <30s for typical project (100 commits, 5 docs)
✅ Memory growth: 50-200 per project
✅ Markdown size: <200KB total
✅ Obsidian loading: <2s to open graph view
✅ Query latency: <50ms to find concept by name
```

---

## Success Criteria (Phase 2, Sprint 1)

| Criterion | Target | How to Verify |
|---|---|---|
| **Ingest complete** | <30s per project | time bootstrap <project_path> |
| **Memories created** | 50-200 per project | memory_analytics() shows count |
| **Wiki generated** | 5+ concept files | ls -la wiki/concepts/ |
| **Obsidian compatible** | 100% | open wiki/ in Obsidian, verify graph view works |
| **Index organization** | <50 lines | wc -l wiki/index.md |
| **Concept files** | <100 lines each | for f in wiki/concepts/*.md; do wc -l $f; done |
| **Relationships created** | >100 per project | memory.db relationship count |
| **Confidence distribution** | ≥70% high confidence | memory_analytics() by confidence |
| **Zero project mutation** | Verify .git unchanged | git status --porcelain (empty) |

---

## Deployment Checklist

- [ ] MCP tool registered in `memorygraphMCP` server
- [ ] CLI integrated: `memory-graph bootstrap <path>`
- [ ] Tests passing: 100% of unit + integration tests
- [ ] Documentation: README updated with examples
- [ ] Backwards compatible: Phase 1 memories unaffected
- [ ] Error messages user-friendly
- [ ] Monitored: logs captured, metrics collected
- [ ] Rollback plan: documented

---

## Future Enhancements (Phase 3+)

- **Auto-detect:** Nightly monitor for new commits → suggest re-bootstrap
- **Live sync:** Wiki updates as code evolves (needs conflict resolution)
- **IDE mode:** Allow manual edits in Obsidian + auto-merge back to memory.db
- **Cross-project:** Shared learnings (same pattern used in 3+ projects)
- **Visualization:** Export graph as PNG for presentations
- **Import:** Bootstrap from other sources (Notion, Confluence, Slack)

---

**Last Updated:** 2026-04-13  
**Author:** Marcus (5-role consensus)  
**Next Step:** Implement Phase 2, Sprint 1, Week 5
