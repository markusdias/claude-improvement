# Phase 2: Visual Architecture & Flows

## 1. Karpathy's Original Pattern vs. Our Adaptation

### Karpathy's "LLM Wiki" (Research Context)
```
┌─────────────────────────────────────────────────────────┐
│ RESEARCH KNOWLEDGE BASE                                 │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Raw/  ──[LLM Compiler]──> wiki/  ──[Q&A Agent]──> Insights
│  sources (articles,        (markdown,               (answers,
│   papers,                   concepts,               connections)
│   images)                   entities)               
│                                                         │
│  Plus: Linting (contradiction detection)               │
│        Auto-enrichment (suggest new questions)         │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### Our Adaptation for Projects (Phase 2)
```
┌────────────────────────────────────────────────────────────┐
│ PROJECT KNOWLEDGE BASE (memory-graph Phase 2)               │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  Git history + ──[memory-orchestrator]──> memory.db + ──[semantic-search]──> Dev context
│  docs + code     (via MCP bootstrap_project)  wiki.md     (Q&A)
│  (project sources)  (LLM-driven compilation)  (Obsidian)  (Answers + links)
│                                                            │
│  Plus: Audit validation (health checks)                   │
│        Auto-discovery (suggest learnings)                 │
│        Obsidian integration (visual graph)                │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

---

## 2. Data Flow: Bootstrap to Q&A

### A. Ingest Phase
```
Developer runs:
  memory-graph bootstrap /path/to/project

                    ↓

Scanner analyzes:
  ├── git log (last 100 commits)
  ├── README.md + docs/
  ├── CLAUDE.md (project rules)
  ├── ARCHITECTURE.md (existing design docs)
  ├── CHANGELOG.md (version history)
  └── code comments (patterns, warnings)

                    ↓

Structured output: ingest_payload
  {
    "project": "faqzap",
    "sources": [
      {"type": "commit", "text": "feat: add WhatsApp queue", "date": "2024-06-15"},
      {"type": "docs", "text": "Architecture overview...", "source": "ARCHITECTURE.md"},
      {"type": "decision", "text": "Use Baileys for session mgmt", "from": "git_msg"},
      ...
    ]
  }

                    ↓

Memory-graph MCP Tool: bootstrap_project(ingest_payload)
  Delegates to: memory-orchestrator (processes via MCP)
  
  Outputs:
    ├── 50-200 memories in memory.db (type: decision, pattern, warning, tech, etc)
    ├── Relationships created (causal, context, learning)
    └── Ready for compilation
```

### B. Compilation Phase
```
memory-orchestrator.compile_wiki(memory_ids=[...])

         ↓

For each memory group (by concept):
  1. Synthesize concept page
     "Authentication" concept:
       - Gather all auth-related memories
       - Synthesize into narrative
       - Extract key decisions
       - Note trade-offs
  
  2. Create markdown file
     wiki/concepts/authentication.md
     - Front matter: tags, links, confidence
     - Body: synthesized content + citations
     - Back links: "references from X, Y, Z"
  
  3. Cross-link
     Link auth → API design → testing strategy
     (relationships follow graph edges)

         ↓

Output structure:
  wiki/
    ├── README.md           (entry point)
    ├── index.md            (catalog with metadata)
    ├── log.md              (ingest events: 2026-04-13 bootstrap faqzap)
    ├── concepts/
    │   ├── architecture.md
    │   ├── authentication.md
    │   ├── testing.md
    │   ├── deployment.md
    │   └── tech-stack.md
    ├── entities/
    │   ├── team.md
    │   ├── dependencies.md
    │   └── external-services.md
    ├── decisions/
    │   ├── 2024-03-01_database-choice.md
    │   └── 2024-06-15_queue-system.md
    └── warnings/
        └── known-issues.md
```

### C. Query Phase
```
Developer in Claude Code:
  "How should we handle WhatsApp session timeouts?"

                    ↓

semantic-search-agent.recall_memories("session timeout")

  Search strategy:
    1. Semantic: find "session", "timeout", "WhatsApp" in memory.db
    2. Relationship: follow context edges (session ← authentication ← design)
    3. Rank: by confidence + recency
    4. Load: wiki/concepts/authentication.md + related pages

                    ↓

Answer synthesis:
  "According to our architecture (wiki/concepts/authentication.md),
   we use Baileys session management (decision 2024-06-15) with
   30-minute timeout (pattern from testing notes).
   
   Trade-offs:
   - Pro: Matches WhatsApp best practices
   - Con: Requires periodic refresh
   
   Related: deployment strategy in wiki/concepts/deployment.md"

                    ↓

Output format: Markdown with citations
  ✅ Readable in terminal
  ✅ Stored in memory (Q&A becomes future context)
  ✅ Indexed for next bootstrap iteration
```

### D. Linting Phase
```
memory-audit-validator runs weekly:

  Checks:
    ✅ Contradictions:
       "Docs say auth is JWT, but code uses sessions"
       → Flag: High priority

    ✅ Staleness:
       "Testing strategy created 2024-03, no update since"
       → Suggest: Verify against current code

    ✅ Orphans:
       "API design page has no backlinks"
       → Suggest: Link from architecture or tech-stack

    ✅ Quality:
       "Authentication page is 5 words long"
       → Suggest: Expand from docs + comments

  Output: Weekly audit report (markdown)
    - Issues found: 3 contradictions, 2 staleness, 1 orphan
    - Suggestions: Auto-generated content gaps
    - Next steps: Manual review + wiki updates
```

---

## 3. Bootstrap Workflow (Swimlane Diagram)

```
Developer         │  memory-graph CLI    │  memory-orchestrator  │  wiki/ export
                  │                      │  (MCP delegation)     │
                  │                      │                       │
bootstrap cmd     │                      │                       │
────────────────────────────────────────────────────────────────
       │          │                      │                       │
       ├─ scan ─────────────────────────>│                       │
       │ sources   │                     │                       │
       │          │                     ├─ ingest ────────────> │ (raw analysis)
       │          │                     │                       │
       │          │                     ├─ analyze ────────────> │ (tagged)
       │          │                     │                       │
       │          │                     ├─ compile ────────────> │ concepts/
       │          │                     │ store to memory.db    │ entities/
       │          │                     │                       │ decisions/
       │          │                     │                       │
       <─ result ───────────────────────┤                       │
       │ (50-200   │                     │                       │
       │ memories) │                     │                       │
       │          │                     │                       │
   Display        │                     │                       │
   wiki to        │                     │                       │
   Obsidian       │                     │                       │
       │          │                     │                       │
```

---

## 4. Multi-Project Architecture

### Single Project (Isolated)
```
Project A: faqzap
  memory.db (namespaced to "faqzap")
    ├── memory_1001: Decision: use Baileys
    ├── memory_1002: Pattern: session management
    ├── memory_1003: Warning: session timeout risk
    └── 47 more...

  wiki/ (Obsidian vault for faqzap)
    ├── concepts/authentication.md
    ├── concepts/api-design.md
    └── ...
```

### Multiple Projects (Shared memory-graph)
```
memory-graph (Phase 2 benefit: one system, N projects)
  
  memory.db (SQLite, all projects)
    ├── [project: faqzap]
    │   ├── memory_1001-1050 (faqzap-specific)
    │   └── relationships (internal to faqzap)
    │
    ├── [project: orchai]
    │   ├── memory_2001-2150 (orchai-specific)
    │   └── relationships (internal to orchai)
    │
    ├── [project: internal-tools]
    │   ├── memory_3001-3100 (tools-specific)
    │   └── relationships
    │
    └── [cross-project]
        ├── memory_9001: Pattern: "state machine testing"
        │   (used by faqzap AND orchai)
        ├── memory_9002: Decision: "use PostgreSQL"
        │   (shared learning across projects)
        └── relationships (causal, similarity)

  wiki exports (independent per project)
    ├── faqzap/wiki/ (Obsidian)
    ├── orchai/wiki/ (Obsidian)
    └── internal-tools/wiki/ (Obsidian)

  Benefits:
    ✅ Shared learnings (one pattern, N projects reference it)
    ✅ Cross-project analysis (find patterns across codebases)
    ✅ Central store (1 memory.db vs. scattered .md files)
    ✅ Upgrade path: when memory.db → Neo4j, all projects benefit
```

---

## 5. Obsidian Integration

### Graph View (What Developer Sees)
```
In Obsidian, open wiki/ for project:

Graph showing:
  
         ┌─────────────┐
         │ Architecture│
         └──────┬──────┘
                │
        ┌───────┼───────┐
        ▼       ▼       ▼
   ┌─────┐ ┌─────┐ ┌──────┐
   │Auth │ │ API │ │Errors│
   └─────┘ └─────┘ └──────┘
        ▲       ▲       │
        └───────┼───────┘
                │
       ┌─────────────────┐
       │ Session Mgmt    │
       └─────────────────┘
       
Links (bidirectional):
  - Auth ↔ API (session tokens passed in headers)
  - API ↔ Errors (error handling)
  - Session Mgmt ← Auth (authentication source)
```

### Backlinks (Navigation)
```
When viewing wiki/concepts/authentication.md:

Backlinks to this page:
  • Architecture page mentions auth
  • API design page links to auth
  • Testing strategy page covers auth tests

Forward links from this page:
  → Session management (related)
  → Database (stores sessions)
  → External services (IdP integration)
```

### Search + Dataview
```
Obsidian search (full-text):
  "timeout" → finds all pages mentioning timeout
  → Shows: concepts/authentication.md, warnings/known-issues.md

Dataview query (structured metadata):
  ```dataview
  WHERE type = "decision" AND date > 2024-06-01
  SORT date DESC
  ```
  Results:
    • 2024-06-15: Use Baileys for sessions
    • 2024-06-01: PostgreSQL for auth tokens
```

---

## 6. Retroactive Bootstrap (Existing Projects)

### Problem
```
FaqZap started 6 months ago without memory-graph.
Lots of learnings scattered in:
  - git commits (50+ commits about auth)
  - ARCHITECTURE.md (outdated but informative)
  - Issues + PRs (decisions, bug patterns)
  - Code comments (warnings, patterns)
  - Team discussions (Slack? → not accessible, skip)

Goal: Create comprehensive wiki retroactively
```

### Solution
```
memory-graph bootstrap --retroactive /path/to/faqzap \
  --depth 6-months \
  --include "ARCHITECTURE.md,CHANGELOG.md,git" \
  --exclude "node_modules,build/"

                    ↓

Scanner does:
  1. Git analysis (6-month history)
     - Extract decisions from commit messages
     - Timeline: when was auth added? when did we fix bugs?
     - Patterns: "fix: " commits reveal bugs, "refactor: " reveal improvements

  2. Document analysis
     - Parse ARCHITECTURE.md → extract existing synthesis
     - Parse CHANGELOG.md → what changed and why
     - Extract README → current state

  3. Code signal
     - Scan for TODOs/FIXMEs (technical debt)
     - Analyze dependencies (what we use and why)
     - Look for patterns (repeated code = potential abstraction)

                    ↓

Result: Comprehensive wiki summarizing 6 months of learnings
  
  wiki/concepts/authentication.md
    (synthesized from 50 commits + ARCHITECTURE.md)
    - Original design decision (date: 2024-01-15, commit: abc123)
    - Evolutions (added session caching on 2024-04-20)
    - Known issues (timeout problem discovered 2024-06-10, PR: #42)
    - Current state (as of 2024-07-13)

Benefits:
  ✅ Onboard new devs without reading 6 months of history
  ✅ Identify patterns and technical debt
  ✅ Timeline view (when did things happen)
  ✅ Creates starting point for Phase 3 (live sync)
```

---

## 7. Query Flow (Dev Perspective)

### Scenario: New developer starting FaqZap

```
Day 1: Onboarding
─────────────────

Dev: "I'm new to FaqZap. Where do I start?"

Claude Code (with memory-graph):
  1. Detects: ~/projetos/faqzap (memory-graph project detected)
  2. Loads: Recent project context from memory.db
  3. Suggests:
     "I found context for FaqZap. Would you like a project overview?"

Dev: "Yes, tell me about authentication"

Claude Code (via semantic-search-agent):
  → Recalls "authentication" concept pages
  → Returns markdown:

     "FaqZap uses Baileys library for WhatsApp session management
      (Decision: 2024-06-15).
      
      Key points:
      - Sessions stored in Redis (for clustering)
      - Timeout: 30 minutes (trade-off: security vs. UX)
      - Refresh: Automatic on activity
      
      See also:
      - API authentication (token in headers)
      - Database schema (session table structure)
      - Known issues (timeout edge cases)"

  → Dev clicks link to wiki/concepts/authentication.md
  → Reads in Obsidian (with graph view showing related topics)
  → Understands context without reading 6 months of git history

Day 5: Debugging Session Issue
──────────────────────────────

Dev: "Sessions are timing out after 15 minutes, expected 30"

Claude Code (with memory-graph):
  → Recalls "session timeout" memories
  → Finds warning: "timeout edge case identified 2024-06-10"
  → Returns PR link + explanation
  → Dev fixes in 10 minutes instead of 2 hours

Benefit:
  ✅ Institutional memory = faster decisions
  ✅ No reading git history from scratch
  ✅ Patterns visible (timeout edge case not just 1 bug, recurs)
  ✅ Confidence (decisions are documented, not guessed)
```

---

## 8. Implementation Phases (Timeline)

```
Week 4 (Phase 1 Stabilization)
  Review Phase 2 design
  Get 5-role consensus
  Spec MCP bootstrap_project() tool

Week 5 (Phase 2 Sprint 1)
  Implement ingest scanner
  Build MCP bootstrap_project()
  Test on real project (faqzap retroactive)

Week 6 (Phase 2 Sprint 2)
  Implement wiki compilation
  Generate markdown files
  Obsidian export + integration test
  Release v0.2.0

Week 7+ (Phase 2 Stabilization)
  Real-world usage on 3-5 projects
  Gather feedback
  Plan Phase 3 (live sync)
```

---

## 9. Risk Mitigation Architecture

### Problem: Noisy Ingest
```
Git history is messy:
  "WIP", "test", "fix fix fix" commits don't help

Solution:
  1. Semantic filtering
     Extract meaning from noisy commits
     "fix: attempt 1" + "fix: attempt 2" → "Pattern: iterated debugging"

  2. Confidence scoring
     Store { text, confidence: 0.3-0.9 }
     Query filtering: show >0.7 by default, show <0.7 with caveat

  3. Manual review for first project
     Dev reviews wiki output, tweaks, signals "good"
     Subsequent projects auto-apply learned thresholds
```

### Problem: Wiki Staleness
```
Code changes, but wiki doesn't update

Phase 2 solution: Audit-validator detects gaps
  "Code now uses JWT, but wiki says sessions"

Phase 3 solution: Auto-sync (future)
  When git commits, auto-update wiki
  Track: when was this page last verified?
```

### Problem: Memory.db Grows Too Large
```
After 10 projects:
  memory.db = 2000 memories
  Search latency may increase

Solution:
  Monitoring detects: >1000 memories or >100MB
  Trigger: Recommend upgrade to Neo4j
  Process: 1-line config change (MCP handles migration)
  Zero skill/code changes
```

---

## 10. Success Indicators (Phase 2)

### Technical Metrics
| Metric | Target | Current |
|---|---|---|
| Ingest speed | <30s per project | TBD (Sprint 1) |
| Memory growth | 50-200 per bootstrap | TBD (Sprint 1) |
| Wiki pages generated | 5-10 per project | TBD (Sprint 2) |
| Query latency | <50ms | TBD (Sprint 2) |
| Obsidian compatibility | 100% | TBD (Sprint 2) |

### User Experience Metrics
| Metric | Target | How to Measure |
|---|---|---|
| Onboarding time (new dev) | 50% faster | Time to answer "what's the auth architecture?" |
| Memory trust | ≥85% queries useful | Dev feedback: "answer was helpful" |
| Discovery rate | ≥3 new patterns found | Audit: cross-project pattern detection |
| Adoption | ≥5 projects bootstrapped | Count unique project_ids in memory.db |

---

**Diagram Version:** 1.0  
**Last Updated:** 2026-04-13  
**Author:** Marcus (5-role synthesis)
