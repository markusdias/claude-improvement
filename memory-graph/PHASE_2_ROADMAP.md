# Phase 2 Roadmap: From Karpathy's Pattern to Memory-Graph Implementation

**Status:** Phase 1 ✅ Complete | Phase 2 🚀 Ready to Start  
**Created:** 2026-04-13  
**Duration:** 2 weeks (Week 5-6)  
**Goal:** Project memory bootstrap system live

---

## What This Roadmap Contains

This document connects **Karpathy's LLM Wiki pattern** → **5-role strategic analysis** → **Technical specification** → **Week 5 sprint plan**.

### Reading Order

1. **This file** (you are here) — Overview + connections
2. **PHASE_2_KARPATHY_SYNTHESIS.md** — Strategic decisions (5 roles)
3. **PHASE_2_ARCHITECTURE_DIAGRAM.md** — Visual flows + examples
4. **MCP_BOOTSTRAP_SPEC.md** — Technical API specification
5. **SPRINT_1_IMPLEMENTATION_PLAN.md** — What to code Week 5

---

## The Pattern: Karpathy → Memory-Graph

### Karpathy's Research Knowledge Base
```
Raw data ingest → Wiki compilation → Q&A + Linting
(articles, papers, images) → (markdown, concepts, entities) → (answers, health checks)
```

### Our Project Knowledge Base (Phase 2)
```
Project ingest → Memory compilation → Q&A + Validation
(git, docs, code) → (memory.db + markdown wiki) → (developer context, audit checks)
```

### Key Insight
**Karpathy's idea works because:**
1. Raw data is messy and scattered
2. Compiler (LLM) synthesizes into organized structures
3. Organized structures are queryable + discoverable
4. Queries themselves add learnings (fedback to wiki)

**Our implementation:**
- Step 1: `bootstrap_project()` = compiler
- Step 2: `memory-orchestrator` = synthesis engine (delegates to MCP)
- Step 3: `semantic-search-agent` = Q&A engine (existing, reused)
- Step 4: `audit-validator` = health checks (existing, extended)

---

## Strategic Decisions (5-Role Consensus)

### Sources to Ingest
| Source | Scope | Reason |
|---|---|---|
| **Git history** | 12 months (retroactive) or last 3 months (new) | Decisions, patterns, evolution |
| **README.md** | Full file | Purpose, setup, tech stack |
| **ARCHITECTURE.md** | Full file | System design, concepts |
| **docs/** | All files | Domain-specific knowledge |
| **CLAUDE.md** | Full file | Project rules, preferences |
| **CHANGELOG.md** | Full file | Version history, breaking changes |
| **Code comments** | TODOs, FIXMEs only | Warnings, known issues |
| **Config files** | package.json, Dockerfile, etc | Tech signals, deployment |

**Ingest strategy:** Read everything, organize while reading, deduplicate + score confidence

### Multi-Dimensional Index (Context Efficiency)
```
Master catalog (index.md) organized by:
├─ Domain (authentication, api, deployment, etc) — 30 lines max
├─ Recency (timeline: new-to-old) — 10 lines
├─ Confidence (high/medium/low) — 10 lines
└─ Type (decision, pattern, warning, context, tech) — 10 lines

Concept pages (wiki/concepts/*.md) — 100 lines max per page
├─ Front matter: tags, confidence, memory count
├─ Summary: 1-2 sentences
└─ Key memories: bulleted list + citations

Query strategy:
  Dev: "How is auth handled?" 
    → Search index.md for "authentication"
    → Load wiki/concepts/authentication.md (~2KB)
    → If needs detail: Load specific memories from memory.db
  
Result: Never load full memory.db (thousands of memories), load concepts (10-20 pages)
```

### Bootstrap Timing (Hybrid)
```
Trigger 1: Auto-offer
  IF new project (first session)
  THEN: "Bootstrap context for project_x?" prompt

Trigger 2: On-demand
  $ memory-graph bootstrap /path/to/project
  (developer wants immediate context)

Trigger 3: Auto-detect (Phase 3)
  IF >5 new commits since last bootstrap
  THEN: Next session suggests "New context available"
```

### Obsidian Integration
```
Phase 2: View-only
  └─ wiki/ is generated, read-only
  └─ Dev browses in Obsidian (graph view, backlinks, search)
  └─ No manual edits (overwritten on re-bootstrap)

Phase 3: IDE mode (future)
  └─ Dev edits wiki in Obsidian
  └─ Changes auto-sync to memory.db
  └─ Conflict resolution: last-write-wins OR manual merge
```

---

## How Each Professional Views Phase 2

### PM (Project Manager)
> "Phase 2 fits in 2 weeks. 50-200 memories per project. ROI at project #5. Risk: low (doesn't break Phase 1). Blocking issue: **namespace isolation** (must prevent project A memories from leaking to project B). Solution: memory.db namespaced by project_id."

**Key metric:** Time to answer "what's the auth architecture?" drops from 2 hours (reading git history) to 2 minutes (reading wiki).

### Kanban Coach
> "Pull-based workflow is critical. Dev decides when to bootstrap. 2 jobs max in flight at once. Swim lanes: (1) ingest, (2) compile, (3) wiki, (4) docs. Blockers: pre-stage MCP tool before Week 5 starts."

**Key metric:** Flow efficiency stays >80%. No task blocked waiting for memory system.

### Safe Agilist
> "Fits in PI2. Low risk (non-breaking). Runway exists (namespaces already designed in Phase 1). Mitigation: rate-limit bootstrap (1 per day) to avoid I/O spikes. Auto-escalate to Neo4j if memory.db >500MB."

**Key metric:** Velocity stable week-to-week. No regressions from Phase 1.

### PO Harness
> "MVP is tight: bootstrap + retroactive + Obsidian export + Q&A. Everything else (auto-relationships, linting, IDE mode) defers to Phase 3. Acceptance: bootstrap <30s, generates 50-200 memories, index stays <50 lines."

**Key metric:** Developer perceives value immediately (wiki appears, searchable, useful).

### Architect
> "MCP delegation keeps core agnóstic. Ingest → memory.db + wiki/markdown is clean separation. Scalability: 1 project ✅, 5 projects (namespace isolation) ✅, 20+ projects (consider Neo4j) ✅. Zero change to Phase 1 code (pure add-on feature)."

**Key metric:** System stays modular. Can swap ingest logic, wiki format, MCP server without touching Phase 1.

---

## Technical Architecture

### New MCP Tool: `bootstrap_project()`

**Input:**
```json
{
  "project_path": "/path/to/faqzap",
  "mode": "retroactive|new",
  "source_filters": ["git", "readme", "docs", "claude.md", "..."],
  "max_memories": 200
}
```

**Process:**
```
1. GitAnalyzer → parse git log (last 100 commits OR 12 months)
2. DocsAnalyzer → read README, ARCHITECTURE, docs/, CHANGELOG, CLAUDE.md
3. CodeSignalAnalyzer → extract dependencies, deployment signals, TODOs
4. Deduplicate → remove similar memories, boost confidence
5. Extract relationships → link memories by type (causal, context, learning, similarity)
6. Store → save to memory.db (via existing memory-orchestrator)
7. Wiki generate → create markdown files in wiki/
```

**Output:**
```json
{
  "status": "success",
  "memories_created": 157,
  "relationships_created": 143,
  "wiki_path": "/path/to/faqzap/wiki",
  "duration_seconds": 18.5,
  "quality": {
    "high_confidence": 98,
    "medium_confidence": 47,
    "low_confidence": 12
  }
}
```

### Integration Points

```
Phase 1 Components (existing):
├─ memory-orchestrator agent (decision-maker)
├─ memory-graph-suggester skill (health checks)
├─ semantic-search-agent skill (Q&A)
└─ audit-validator skill (weekly health)

Phase 2 Components (new):
├─ bootstrap_project() MCP tool (ingest + compile)
├─ wiki_generator.py (markdown export)
└─ ingest_engine.py (git + docs + code analysis)

How they connect:
bootstrap_project() → creates memories in memory.db
semantic-search-agent → queries those memories (no change needed)
wiki_generator → exports to markdown (Obsidian)
memory-orchestrator → orchestrates when to bootstrap (calls bootstrap_project)
```

---

## Week-by-Week Timeline

### Week 4 (This Week: 2026-04-14 to 2026-04-20)
**Phase 1 Stabilization + Phase 2 Planning**

- ✅ Review PHASE_2_KARPATHY_SYNTHESIS.md (5-role consensus)
- ✅ Finalize MCP_BOOTSTRAP_SPEC.md (technical details)
- ✅ Get agreement: sources, index strategy, Obsidian approach
- ✅ Prepare environment (Python, git, dependencies)
- 📅 Standup: "Phase 2 ready to start Monday"

### Week 5 (2026-04-21 to 2026-04-25)
**Sprint 1: Bootstrap Tool Implementation**

| Day | Task | Deliverable |
|---|---|---|
| Mon-Tue | Ingest engine (git + docs + code analysis) | `ingest_engine.py` working |
| Wed | Compilation (dedup + relationships) | 157 memories extracted from FaqZap |
| Thu | Wiki generation (markdown files) | wiki/ directory created, Obsidian compatible |
| Fri | Integration test + documentation | Bootstrap working end-to-end, tests passing |

**Friday standup:** "Sprint 1 complete. Bootstrap tool live. Ready for Sprint 2."

### Week 6 (2026-04-28 to 2026-05-02)
**Sprint 2: Wiki Optimization + Release**

| Day | Task | Deliverable |
|---|---|---|
| Mon-Tue | Concept page synthesis + optimization | Concept pages <100 lines each, searchable |
| Wed | Obsidian integration test | Graph view works, backlinks verified |
| Thu | Performance optimization | Bootstrap <30s, index.md <50 lines |
| Fri | Release v0.2.0 | Phase 2 complete, shipped, documented |

**Friday standup:** "Phase 2 complete. v0.2.0 live. Projects can bootstrap context immediately."

---

## How to Use Phase 2 (Developer Experience)

### Day 1: New Project
```bash
# Dev starts FaqZap project
cd /path/to/faqzap
git init && git add . && git commit -m "Initial commit"

# Claude Code detects new project
# Suggestion: "Bootstrap context for FaqZap?"
# Dev: "Yes"

# Behind scenes:
memory-graph bootstrap /path/to/faqzap --mode=new

# Result: 
# ✅ 157 memories in memory.db (tagged: project=faqzap)
# ✅ wiki/ directory created (Obsidian-ready)
# Dev can now ask: "What's the auth architecture?" 
#   → Claude finds wiki/concepts/authentication.md
#   → Returns answer with citations
```

### Week 1: Understanding Project
```bash
# Dev is new, reads wiki in Obsidian
open -a Obsidian /path/to/faqzap/wiki

# Sees:
# ├─ index.md (overview, organized by domain)
# ├─ concepts/
# │   ├─ authentication.md (34 memories)
# │   ├─ api_design.md (28 memories)
# │   └─ deployment.md (21 memories)
# └─ decisions/
#    ├─ 2024-03-01_database_choice.md (PostgreSQL)
#    └─ 2024-06-15_queue_system.md (Bull)

# Dev explores graph view:
# Sees authentication → api_design → deployment → testing
# Understands "why we made each decision"
# Can trace consequences (if auth changed, what breaks?)
```

### Month 1: Adding Knowledge
```bash
# Dev discovers new pattern (how sessions are cached)
# Does NOT edit wiki directly (view-only in Phase 2)
# Instead: Documents in commit message
git commit -m "fix: improve session cache hit rate

Discovered: session cache strategy needs
- Key: user_id + timestamp
- TTL: 5 minutes (trade-off: staleness vs memory)
- Invalidation: on logout OR timeout

Alternative considered: LRU cache (rejected: too complex)"

# Next week, dev (or team) runs:
memory-graph bootstrap /path/to/faqzap --mode=retroactive

# Bootstrap detects new commit
# Extracts: new pattern about session caching
# Updates memory.db + wiki
# Dev sees updated wiki automatically
```

### Quarterly: Cross-Project Learning
```bash
# Have bootstrapped 5+ projects
# Dev queries: "Which projects handle caching?"

semantic-search-agent.search("cache strategy")
# Returns: FaqZap uses Redis, OrchaI uses Memcached
# Dev: "Interesting, can we align these?"
# Leads to architecture discussion, code sharing

# Phase 3: Cross-project patterns automatically detected
# System suggests: "Caching pattern appears in 3 projects, could abstract"
```

---

## Success Metrics

### Phase 2 Completion (Week 6)

| Metric | Target | How to Verify |
|---|---|---|
| **Ingest speed** | <30s per project | time bootstrap <project> |
| **Memory creation** | 50-200 per project | memory_analytics() |
| **Wiki generated** | 5+ concept files | ls wiki/concepts/ |
| **Index efficiency** | <50 lines | wc -l wiki/index.md |
| **Obsidian compatibility** | 100% | Open in Obsidian, graph works |
| **Query latency** | <50ms | Time recall_memories() |
| **Relationship density** | >100 per project | memory_analytics() relationships |
| **Developer value** | Perceivable within 1 day | Ask: "Can you find the auth architecture?" |

### Long-term Success (Month 2+)

| Metric | Target | Why |
|---|---|---|
| **Adoption rate** | ≥5 projects bootstrapped | Team sees value, uses feature |
| **Onboarding time** | 50% faster | New devs answer questions in wiki |
| **Decisions discoverable** | ≥90% findable in wiki | Institutional memory works |
| **Knowledge synthesis** | ≥3 cross-project patterns found | System adds value beyond single-project scope |
| **Phase 3 demand** | Team requests live sync | "Can wiki update when code changes?" |

---

## Next Actions (Starting Week 5)

### For Marcus (Developer)
1. **Monday:** Clone Phase 2 plan, start ingest_engine.py
2. **Daily:** Standup: what works, what's blocking
3. **Wednesday:** Bootstrap FaqZap (real test)
4. **Friday:** Deploy, test with team

### For Team (Using Phase 2)
1. **Week 5:** Try `memory-graph bootstrap` on real project
2. **Week 6:** Explore wiki in Obsidian
3. **Feedback:** "What's missing? What's valuable?"
4. **Week 7+:** Request features for Phase 3

---

## What Phase 3 Might Look Like

(Not in this sprint, but planned for after v0.2.0 stabilizes)

```
Phase 3: Live Memory Synthesis
├─ Auto-detect: Nightly monitor for git changes
├─ Auto-update: When code changes, re-bootstrap affected domains
├─ IDE mode: Edit wiki in Obsidian, auto-sync to memory.db
├─ Cross-project: Share patterns across projects
└─ Visualization: Export graph as PNG, HTML slides

Timeline: Week 9-12 (after Phase 2 stabilizes for 2+ weeks)
```

---

## Documentation Index (What to Read When)

| Document | Purpose | Read When |
|---|---|---|
| **This file (PHASE_2_ROADMAP.md)** | Overview + connections | First (you're reading it now) |
| **PHASE_2_KARPATHY_SYNTHESIS.md** | 5-role strategic decisions | Want to understand "why" |
| **PHASE_2_ARCHITECTURE_DIAGRAM.md** | Visual flows + examples | Want to understand "how" |
| **MCP_BOOTSTRAP_SPEC.md** | Technical API spec | Implementing the tool |
| **SPRINT_1_IMPLEMENTATION_PLAN.md** | Week 5 sprint tasks | Ready to code |
| **docs/ARCHITECTURE.md** | Phase 1 context | Understanding existing system |

---

## Communication Plan

### Standup (Daily, ~5 min)
- **Monday:** "Starting Sprint 1. Ingest engine first."
- **Wednesday:** "Ingest working. Bootstrap on real project Friday."
- **Friday:** "Sprint 1 done. Ready for Sprint 2."

### Weekly Review (Friday, 30 min)
- Demo: Show bootstrap output on screen
- Metrics: "Bootstrap took 18.5s, 157 memories created"
- Feedback: "What should Phase 3 focus on?"

### Monthly Sync (End of Phase 2)
- Release announcement: "v0.2.0 shipped"
- ROI summary: "Onboarding time 50% faster, institutional memory now searchable"
- Roadmap: "What's next (Phase 3)?"

---

## Version History

| Version | Date | What Changed |
|---|---|---|
| 1.0 | 2026-04-13 | Initial roadmap, 5-role consensus, Week 5-6 sprint plan |

---

**Last Updated:** 2026-04-13  
**Owner:** Marcus  
**Status:** ✅ Ready to start Week 5  
**Questions?** See PHASE_2_KARPATHY_SYNTHESIS.md (strategy) or MCP_BOOTSTRAP_SPEC.md (technical details)
