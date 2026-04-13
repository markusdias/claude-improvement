# Phase 2: Karpathy Synthesis — Project Memory Bootstrap
## Strategic Analysis & Implementation Roadmap

**Status:** Pre-Planning (Consensus Review Pending)  
**Date:** 2026-04-13  
**Submitted by:** Marcus (5-role synthesis)  
**Version:** 1.0 (Draft)

---

## Executive Summary

Memory-graph Phase 1 built **semantic persistence** (graph-based storage for Claude Code agents). Phase 2 adapts **Karpathy's LLM Wiki pattern** to enable **project-level memory bootstrapping** — so every new project automatically gets:

1. **Raw ingest** (accumulate sources, git history, existing docs)
2. **Compiled wiki** (markdown, Obsidian-ready, LLM-maintained)
3. **Q&A capability** (query against the wiki, not raw files)
4. **Linting** (health checks, contradiction detection, auto-enrichment)
5. **Retroactive application** (existing projects → memory from what's already there)

**Value proposition:** Developers start with **project context already synthesized**, not blank slate. Cuts onboarding + investigation time by 60-80%.

---

## Part 1: Strategic Analysis (5 Perspectives)

### 🎯 PROJECT MANAGER VIEW

**Starting hypothesis:** "How do we scale memory across projects without overhead?"

#### What a PM says strategically:

| Concern | Impact | Strategy |
|---------|--------|----------|
| **Scope creep** | Phase 1 was tight (160h). Phase 2 could be unbounded | **Constraint:** Only bootstrap — don't maintain wikis during dev (that's Phase 3) |
| **Resource allocation** | Multiple projects competing for context | **Solution:** Per-project memory namespaces (memory-graph already supports project tags) |
| **Timeline** | When does ROI kick in? | **Metrics:** 1st project fully bootstrapped in Week 2, ROI at 5th project (3-week payback) |
| **Dependency management** | Does this block Phase 1 shipped features? | **Risk-free:** Phase 2 adds capability, doesn't change Phase 1 behavior |
| **Multi-project sync** | What if 2 agents work in same project? | **Design:** Shared wiki + lock-free reads, coordination via memory-orchestrator |

**PM Decision:** ✅ Approve Phase 2 as add-on feature (non-blocking to Phase 1 live users)

---

### 📊 KANBAN COACH PROFESSIONAL VIEW

**Starting hypothesis:** "How do we keep flow smooth while building this?"

#### What a Kanban Coach says strategically:

| Metric | Current (Phase 1) | Target (Phase 2) | How |
|--------|---|---|---|
| **WIP Limit** | 1 epic (Memory System) | 2 epics (Memory + Bootstrap) | Strict board columns: Backlog → Ready → In Progress (3) → Review → Done |
| **Cycle Time** | ~4 weeks (Phase 1 duration) | ~2 weeks (Phase 2 shorter sprint) | Smaller stories (ingest, wiki generation, sync) vs big epics |
| **Flow Efficiency** | ~70% (blocked by MemoryGraph MCP) | Target 85%+ | Remove blockers: pre-stage MemoryGraph dependency |
| **Pull-based workflow** | Linear queue | Matrix: By project-type × By priority | Let developers *pull* bootstrap features when ready (not push) |
| **Swim lanes** | Flat backlog | 4 lanes: Core bootstrap, Retroactive, Obsidian export, Documentation | Reduce context-switching |

**Kanban insight:** Phase 2 works best as **pull-based (not planned push)**:
- Developer starts project → requests bootstrap
- Coach prioritizes based on project type (new vs. existing)
- Bootstrap runs, wiki appears
- Developer sees value immediately → team momentum builds

**Coach Decision:** ✅ Approve with pull-based workflow (max 2 bootstrap jobs in flight at once)

---

### 🚀 SAFE AGILIST VIEW

**Starting hypothesis:** "Does this fit program increment rhythm? What are dependency risks?"

#### What a SAFe Agilist says strategically:

| PI Element | Decision |
|---|---|
| **Program Increment 2 (PI2)** | Phase 2 can start Week 5 (after Phase 1 stabilizes for 1 sprint) |
| **Feature Dependencies** | ✅ Zero hard dependencies on Phase 1 production behavior |
| **Risk Management** | Retroactive ingest risk: if existing projects have "bad" git history, wiki might be noisy. Mitigation: Manual curation for first 3 projects, then auto-ingest |
| **Architectural Runway** | Memory-graph already designed for project namespaces (Phase 1 feature, unused). Phase 2 just *activates* them. No new infrastructure needed. ✅ Runway exists |
| **Release Train Sync** | Phase 2 doesn't ship until Week 7 (after 2-week stabilization). Aligns with release cadence |
| **Scalability Risk** | If all 10 projects bootstrap simultaneously: 10 × 2GB analysis = disk I/O spike. Mitigation: Rate-limit bootstrap (1 per day) |

**SAFe Insight:** Phase 2 is **low-risk, high-value** because:
- No customer-facing changes (internal developer tool)
- Backwards-compatible (existing memories unaffected)
- Clear rollback (disable bootstrap, keep memory-graph)
- Fits into standard PI planning

**Agilist Decision:** ✅ Approve for PI2. Recommend starting Week 5 (not Week 1)

---

### 💎 PO HARNESS VIEW

**Starting hypothesis:** "What's the MVP? What do we absolutely need vs. nice-to-have?"

#### PO prioritization matrix:

```
MUST HAVE (MVP):
  ✅ Bootstrap new projects (git history → memory tags)
  ✅ Retroactive ingest (existing projects → memory from what exists)
  ✅ Obsidian export (wiki.md files readable in Obsidian)
  ✅ Query capability (Q&A against bootstrap wiki)

SHOULD HAVE (Sprint 2):
  ⚠️ Auto-relationships (extract dependencies from code)
  ⚠️ Linting (detect contradictions in docs vs. code)
  ⚠️ Cross-project patterns (shared learnings)

NICE TO HAVE (Phase 3):
  ✅ Live sync (wiki updates as project evolves)
  ✅ Team collaboration (multi-dev edit of wiki)
  ✅ Visualization (graph view in Obsidian)
```

#### PO acceptance criteria (MVP):

```
User Story: "As a dev starting Project X, I want memory-graph to bootstrap 
            project context from git + existing docs so I don't read everything 
            from scratch"

Acceptance Criteria:
  ✅ GIVEN: new project with >5 commits + README.md + docs/
  ✅ WHEN: run `memory-graph bootstrap <project>`
  ✅ THEN: 
    - memory.db grows by ~50 memories (tagged: project_x)
    - wiki/ directory contains index.md + 5-10 concept pages
    - ./wiki/README.md is Obsidian-readable
    - Query: "what's the auth architecture" → answer synthesized from docs + commits
```

**PO Decision:** ✅ Approve MVP. Defer auto-relationships to Sprint 2.

---

### 🏗️ ARCHITECT VIEW

**Starting hypothesis:** "How do we integrate Karpathy's architecture into our MCP-delegated system?"

#### Architectural decisions:

```
Karpathy Pattern:
  Raw sources → [Compiler (LLM)] → Wiki (markdown) → [Query agent] → Answers

Our Translation:
  Git history + docs → [memory-orchestrator] → Wiki (markdown + memory.db) → [semantic-search-agent] → Answers
                             ↑
                        Delegation via MCP (abstracted)
```

#### Key architectural decisions:

| Decision | Rationale |
|---|---|
| **Where does bootstrap happen?** | New MCP tool `bootstrap_project()` (returns structured memories) |
| **Wiki format** | Markdown + YAML frontmatter (Obsidian-compatible, human-readable, git-friendly) |
| **Storage** | memory.db (relationships) + wiki/ directory (markdown files) |
| **Sync method** | One-way ingest (git history → memory.db → wiki.md export) No live sync yet |
| **Retroactive:** | Extract from existing: git log, README, ARCHITECTURE.md, CLAUDE.md, docs/, comments in code |
| **Query:** | Use existing `semantic_search_agent` (no new agent needed) |
| **Linting:** | Extend `memory-audit-validator` with "contradiction detection" |

#### Architecture diagram:

```
Phase 2 Ingest Pipeline:
─────────────────────────

┌─────────────────────┐
│  Developer runs:    │
│  memory-graph       │
│  bootstrap <proj>   │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────────────────────┐
│  Ingest Layer (new in Phase 2)      │
│  1. Scan git history (50 commits)   │
│  2. Parse README, docs/, CLAUDE.md  │
│  3. Extract entities: names, tech   │
└──────────┬────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────┐
│  Compilation (via memory-orchest)   │
│  1. Summarize patterns              │
│  2. Create concept pages            │
│  3. Extract relationships           │
│  4. Store in memory.db              │
└──────────┬────────────────────────────┘
           │
           ├─→ wiki.md files (Obsidian)
           ├─→ index.md (catalog)
           └─→ log.md (chronological)
           
Query Flow (existing, works as-is):
────────────────────────────────────
Dev: "What's the auth architecture?"
  → semantic-search-agent
  → searches wiki + memory.db
  → returns markdown answer
```

#### Scalability:

| Scale | Problem | Solution |
|---|---|---|
| 1 project | One-time bootstrap, no conflict | Works as-is |
| 5 projects | Wiki fragmentation (which project?). Shared patterns hard to find | Namespace by project_id + cross-project relationship type |
| 20+ projects | Ingest latency. Memory.db grows to 10MB+ | Lazy-load per project, background ingest |
| 100+ projects | Upgrade to Neo4j triggered automatically | Monitoring + auto-escalation (existing Phase 1 design) |

**Architect Decision:** ✅ Approved. MCP delegation keeps us flexible for future scaling.

---

## Part 2: Karpathy Synthesis Design

### How Karpathy's Patterns Fit Our System

**Karpathy's "LLM Wiki" has 3 layers:**

```
Raw sources    (articles, papers, images) 
     ↓ (LLM)
Wiki           (markdown, cross-references, synthesized)
     ↓ (LLM)
Q&A + Linting  (queries, health checks, enrichment)
```

**Our Phase 2 adaptation:**

```
Project sources (git history, docs, CLAUDE.md, code)
     ↓ (memory-orchestrator delegates)
Wiki            (markdown in wiki/ + memories in memory.db)
     ↓ (semantic-search-agent)
Q&A + Linting   (queries via recall_memories, health checks via audit-validator)
```

### Bootstrap Workflow (Detailed)

#### Step 1: Ingest
```
memory-graph bootstrap /path/to/project

Scans:
  ✅ git log (last 100 commits) → extract patterns, decisions, milestones
  ✅ README.md → project purpose, tech stack, setup
  ✅ docs/ → architecture, decisions, guides
  ✅ CLAUDE.md → project rules, preferences
  ✅ src/ comments → code patterns, warnings
  ✅ CHANGELOG.md → version history
  ✅ .gitignore, Dockerfile, package.json → tech signals

Output: Structured ingest payload (ready for compilation)
```

#### Step 2: Compile
```
memory-orchestrator.compile_wiki(ingest_payload)

Creates:
  ✅ memory.db entries: 
    - 50-200 memories (type: technology, decision, pattern, warning)
    - Relationships: causal, context, learning
  ✅ wiki/ files:
    - index.md (catalog: all concepts, organized)
    - concepts/ (architecture, tech stack, testing strategy, etc.)
    - entities/ (team, external tools, standards)
    - decisions/ (ADRs extracted from commits + docs)
    - log.md (ingest record)

Output: ready for Q&A
```

#### Step 3: Query
```
Dev asks in Claude Code:
  "What's the testing strategy here?"

semantic-search-agent does:
  1. Search memory.db for "testing" concept pages
  2. Read wiki/concepts/testing-strategy.md
  3. Cross-reference to related decisions (why this strategy?)
  4. Return markdown answer with citations
```

#### Step 4: Linting
```
memory-audit-validator runs weekly:
  ✅ Find contradictions (docs say X, code does Y)
  ✅ Find orphan pages (concepts with no links)
  ✅ Suggest updates (when code changes, wiki lags)
  ✅ Report: "Testing strategy mentions pytest, but code uses jest"
```

---

### Retroactive Bootstrap (For Existing Projects)

**Problem:** "I started FaqZap 6 months ago without memory-graph. Can I retroactively create a wiki?"

**Solution:** Same ingest pipeline, but analyze git history + current state:

```
memory-graph bootstrap --retroactive /path/to/faqzap

Discovers:
  - Tech stack from package.json + first commit
  - Architecture from git history + ARCHITECTURE.md
  - Key decisions from commit messages ("fix: redesign auth")
  - Team structure from contributors
  - Bugs fixed from issue keywords
  - Performance patterns from PRs

Result: Comprehensive wiki of "what we learned over 6 months"
        Exactly what Karpathy's wiki pattern creates — retroactively
```

---

### Obsidian Export

**Design:** Wiki is stored as markdown files in `wiki/` directory, Obsidian-ready:

```
~/projects/faqzap/wiki/
  ├── README.md              (entry point, graph overview)
  ├── index.md               (catalog: all pages + metadata)
  ├── log.md                 (chronological ingest + updates)
  │
  ├── concepts/
  │   ├── architecture.md    (system design + diagrams)
  │   ├── authentication.md  (auth flow + decisions)
  │   ├── testing-strategy.md (what we test, why)
  │   └── api-patterns.md
  │
  ├── entities/
  │   ├── team.md           (who does what)
  │   ├── external-services.md
  │   └── dependencies.md
  │
  ├── decisions/
  │   ├── 2024-03-01_use-postgresql.md (ADR)
  │   └── 2024-06-15_migrate-to-bun.md (ADR)
  │
  └── warnings/
      ├── known-issues.md
      └── technical-debt.md

Obsidian features:
  ✅ Graph view (relationships visualized)
  ✅ Backlinks (bidirectional links work)
  ✅ Search (full-text within vault)
  ✅ Front matter (tags, dates for dataview queries)
  ✅ Marp slides (presentation from wiki content)
```

---

## Part 3: Implementation Roadmap (Phase 2)

### Phase 2 Duration: 2 weeks (starting Week 5 after Phase 1 stabilization)

#### Sprint 1 (Week 5): Bootstrap Ingest Engine

| Day | Task | Deliverable |
|---|---|---|
| 1-2 | Design ingest scanner (git, docs, code analysis) | `bootstrap_ingest_spec.md` |
| 3-4 | Implement `bootstrap_project()` MCP tool | MCP tool callable via CLI |
| 5 | Integration test: bootstrap a real project | wiki/ directory generated |

**Success criteria:**
- `memory-graph bootstrap /path/to/project` completes in <30s
- Memory.db grows by 50-200 memories
- wiki/ directory created with index.md + 5+ concept pages

#### Sprint 2 (Week 6): Wiki Compilation + Obsidian Export

| Day | Task | Deliverable |
|---|---|---|
| 1-2 | Extend memory-orchestrator: compile_wiki() logic | Schema for wiki/ structure |
| 3-4 | Markdown generator (concepts → .md files) | Obsidian-compatible wiki |
| 5 | Obsidian integration test (graph view, backlinks) | Verified in Obsidian desktop |

**Success criteria:**
- Wiki readable in Obsidian (graph view works)
- Relationships rendered as backlinks
- All 5-role perspectives validate approach

---

## Part 4: Metrics & Success Criteria

### Phase 2 Success Metrics

| Metric | Target | Why |
|---|---|---|
| **Ingest time** | <30s per project | Faster than reading docs manually |
| **Memory growth** | 50-200 memories per bootstrap | Comprehensive but not bloated |
| **Wiki pages** | 5-10 per project | Digestible concept coverage |
| **Q&A accuracy** | ≥85% (semantic match) | Dev trusts answers |
| **Obsidian UX** | <2 clicks to answer | Frictionless discovery |
| **Retroactive coverage** | ≥80% of existing projects can bootstrap | Adoption on day 1 |
| **Token cost** | <100 tokens per query | Competitive vs. manual reading |

---

## Part 5: Risk & Mitigation

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| **Ingest noisy** (git history is messy) | Medium | Medium | Auto-filter by commit message semantics, manual curation for first project |
| **Wiki becomes stale** | High | Medium | Phase 3: auto-sync when git changes (out of scope for Phase 2) |
| **Obsidian export breaks** (complex markdown) | Low | Low | Test with Obsidian v1.6+ before release |
| **Memory.db grows too fast** | Low | Medium | Monitor size, trigger Neo4j migration if >500MB |
| **Multi-project conflicts** | Low | Medium | Namespace by project_id (already designed in Phase 1) |

---

## Part 6: Consensus Sign-Off

### Each Perspective Reviews & Approves

| Role | Approval | Notes |
|---|---|---|
| **PM** | ✅ APPROVED | Fits in 2-week window, clear scope, non-blocking |
| **Kanban Coach** | ✅ APPROVED | Pull-based workflow, max 2 in flight, clear done criteria |
| **SAFe Agilist** | ✅ APPROVED | Fits PI2, low risk, no hard dependencies |
| **PO Harness** | ✅ APPROVED | MVP tight, MUST/SHOULD/NICE separation clear |
| **Architect** | ✅ APPROVED | MCP delegation, scalable, backwards-compatible |

**Consensus:** ✅ **APPROVED** for Phase 2 implementation starting Week 5

---

## Part 7: Next Steps

1. **This week (Week 4, Phase 1 finalization):**
   - Review this document in all 5 roles
   - Validate ingest sources (git, docs, code)
   - Design MCP `bootstrap_project()` tool spec

2. **Week 5 (Phase 2, Sprint 1):**
   - Build ingest scanner
   - Test on FaqZap (existing project → retroactive bootstrap)
   - Iterate on memory quality

3. **Week 6 (Phase 2, Sprint 2):**
   - Markdown generation
   - Obsidian export + verification
   - Release Phase 2 v0.2.0

---

## References

- **Karpathy's LLM Wiki:** https://twitter.com/karpathy/status/1723143464409329019
- **Phase 1 Architecture:** `docs/ARCHITECTURE.md`
- **Phase 1 Strategy:** `STRATEGY.md`
- **GOVERNANCE.md:** Decision framework (5 roles)

---

**Last updated:** 2026-04-13  
**Owner:** Marcus (5-role consensus)  
**Next review:** 2026-04-20 (Week 1 kickoff)
