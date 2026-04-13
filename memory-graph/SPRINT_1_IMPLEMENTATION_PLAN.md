# Sprint 1 Implementation Plan — Phase 2, Week 5

**Status:** Ready to Start  
**Duration:** 5 days (Mon 2026-04-21 to Fri 2026-04-25)  
**Goal:** MemoryGraph MCP `bootstrap_project()` tool working end-to-end  
**Owner:** Marcus (architect + dev)

---

## Overview

### What We're Building This Week
```
Memory-graph Phase 1:  ✅ Semantic storage (memory.db)
Memory-graph Phase 2:  🚀 This week — Bootstrap tool that populates memory.db

New MCP Tool:
  bootstrap_project(project_path, mode="new|retroactive")
    ↓
  Ingests: git + docs + code signals
    ↓
  Outputs: 50-200 memories in memory.db + wiki/ markdown files
    ↓
  Ready for Sprint 2: Wiki compilation + Obsidian export
```

### Success = This Works
```bash
$ memory-graph bootstrap /path/to/faqzap --mode=retroactive

[Ingest] Analyzing git history... (87 commits)
[Ingest] Scanning docs... (5 files)
[Ingest] Extracting code signals...
[Compile] Creating concepts... (6 domains)
[Compile] Generating wiki...

✅ Bootstrap complete: 157 memories created, 143 relationships
✅ Wiki ready: /path/to/faqzap/wiki/index.md
✅ Duration: 18.5 seconds
```

---

## Technical Architecture (Week 5 Focus)

### What Lives Where

```
memory-graph repo (this project):
├── mcp-configs/
│   └── memory-graph-mcp-server.json  (Config for Claude Code MCP registry)
│
├── mcp-server/                        ← NEW (Week 5)
│   ├── bootstrap_project.py           (Main ingest + compile logic)
│   ├── ingest_engine.py               (Git + docs + code analysis)
│   ├── wiki_generator.py              (Markdown file creation)
│   ├── utils.py                       (Helpers: dedup, confidence, etc)
│   └── tests/
│       ├── test_ingest_git.py
│       ├── test_ingest_docs.py
│       ├── test_compilation.py
│       ├── test_wiki_generation.py
│       └── test_bootstrap_integration.py
│
├── docs/
│   └── MCP_BOOTSTRAP_SPEC.md          ✅ (Already written)
│
├── examples/
│   └── bootstrap_example.md           ← NEW (Example output)
│
└── scripts/
    └── test-bootstrap.sh              ← NEW (Run bootstrap on real project)
```

### MCP Server Integration

```
memorygraphMCP (external Python package, v0.12.4+)
  ├── Existing tools: store_memory, recall_memories, search_memories, etc
  └── NEW tool: bootstrap_project()  ← Added this week
      
Claude Code calls:
  claude/tools/call → bootstrap_project(project_path)
    ↓ (stdio MCP protocol)
  memorygraphMCP server process
    ├── Runs ingest_engine.py
    ├── Stores results in memory.db
    └── Generates wiki/ markdown
  ↓
  Returns: bootstrap response JSON (157 memories, etc)
```

---

## Week 5 Breakdown (5 Days)

### Day 1-2 (Mon-Tue): Ingest Engine

#### Goal
Build `ingest_engine.py` that analyzes project sources

#### Tasks

**Task 1.1: Git Analysis**
```python
# mcp-server/ingest_engine.py

class GitAnalyzer:
    def __init__(self, project_path, depth_months=3):
        self.project_path = project_path
        self.depth_months = depth_months
    
    def analyze(self) -> List[Memory]:
        """
        Run: git log --format="..." for last N commits
        Extract:
          - Commit hash, date, message, body
          - Decision intent (feat: = feature, fix: = pattern, refactor: = learning)
          - Domain signal (keywords: auth, api, deploy, test)
          - Confidence score (0.3-1.0)
        Return: List of Memory objects (type=decision, pattern, warning, etc)
        """
        pass

# Pseudocode:
commits = run_git_log(last_months=3)  # Last 100 commits or 3 months
for commit in commits:
    intent = extract_intent(commit.message)  # "fix", "feat", "refactor"
    domains = extract_domains(commit.message + commit.body)  # ["auth", "api"]
    confidence = score_confidence(commit, intent, domains)  # 0.3-0.95
    
    memory = Memory(
        type=intent_to_type(intent),  # fix→pattern, feat→decision, etc
        content=f"Commit {commit.hash}: {commit.message}",
        tags=domains + ["git"],
        confidence=confidence,
        metadata={"date": commit.date, "source": "git"}
    )
    memories.append(memory)
```

**Task 1.2: Documentation Analysis**
```python
# mcp-server/ingest_engine.py

class DocsAnalyzer:
    def analyze_readme(self) -> List[Memory]:
        """Parse README.md → extract purpose, tech stack, setup"""
        pass
    
    def analyze_architecture(self) -> List[Memory]:
        """Parse ARCHITECTURE.md → extract concepts, layers, decisions"""
        pass
    
    def analyze_changelog(self) -> List[Memory]:
        """Parse CHANGELOG.md → extract version history, breaking changes"""
        pass
    
    def analyze_claude_md(self) -> List[Memory]:
        """Parse CLAUDE.md → extract rules, preferences"""
        pass

# Pseudocode:
def analyze_readme():
    content = read_file("README.md")
    sections = split_by_headers(content)
    
    memories = []
    for section in sections:
        if section.title in ["Getting Started", "Installation"]:
            memory = Memory(
                type="context",
                content=section.content,
                confidence=0.8,  # Docs are usually reliable
                tags=["docs", "readme"]
            )
            memories.append(memory)
    
    return memories
```

**Task 1.3: Code Signal Analysis**
```python
# mcp-server/ingest_engine.py

class CodeSignalAnalyzer:
    def extract_dependencies(self) -> List[Memory]:
        """Parse package.json, requirements.txt → tech stack"""
        pass
    
    def extract_deployment_signals(self) -> List[Memory]:
        """Parse Dockerfile, docker-compose.yml → deployment strategy"""
        pass
    
    def extract_code_annotations(self) -> List[Memory]:
        """Grep for TODOs, FIXMEs → warnings"""
        pass

# Pseudocode:
def extract_dependencies():
    pkg_json = parse_json("package.json")
    dependencies = [f"{name}@{version}" for name, version in pkg_json["dependencies"].items()]
    
    memory = Memory(
        type="technology",
        content=f"Tech stack: {', '.join(dependencies[:10])}... ({len(dependencies)} total)",
        confidence=0.95,  # package.json is authoritative
        tags=["tech", "dependencies"],
        metadata={"dependency_count": len(dependencies)}
    )
    return [memory]
```

**Deliverable:** `ingest_engine.py` (200 lines)
**Test:** Unit tests for each analyzer (git, docs, code)

---

### Day 3 (Wed): Compilation Engine

#### Goal
Build `bootstrap_project.py` that combines ingested memories → removes dupes → creates relationships

#### Tasks

**Task 3.1: Deduplication**
```python
# mcp-server/bootstrap_project.py

class BootstrapCompiler:
    def deduplicate_memories(self, memories: List[Memory]) -> List[Memory]:
        """
        Remove duplicates by semantic similarity:
        - If 2 memories have >85% semantic similarity AND same domain
          → Keep higher confidence one, boost its confidence
        - Store: (memory_id, merged_from=[list of deduplicated ids])
        """
        pass

# Pseudocode:
memories_unique = []
seen_ids = set()

for memory in sorted(memories, key=lambda m: m.confidence, reverse=True):
    # Check if similar to already-seen
    is_duplicate = False
    for seen_memory in memories_unique:
        similarity = cosine_similarity(memory.embedding, seen_memory.embedding)
        if similarity > 0.85 and same_domain(memory, seen_memory):
            seen_memory.confidence = min(1.0, seen_memory.confidence + 0.1)
            seen_memory.metadata['merged_from'].append(memory.id)
            is_duplicate = True
            break
    
    if not is_duplicate:
        memories_unique.append(memory)

return memories_unique
```

**Task 3.2: Relationship Extraction**
```python
# mcp-server/bootstrap_project.py

def extract_relationships(memories: List[Memory]) -> List[Relationship]:
    """
    Create relationships between memories:
    - If memory_A mentions memory_B's topic → CONTEXT
    - If memory_A caused memory_B → CAUSAL
    - If memory_A taught memory_B → LEARNING
    - If memory_A similar to memory_B → SIMILARITY
    """
    relationships = []
    
    for i, mem_a in enumerate(memories):
        for mem_b in memories[i+1:]:
            rel_type = infer_relationship(mem_a, mem_b)  # CAUSAL, CONTEXT, etc
            if rel_type:
                relationship = Relationship(
                    source_id=mem_a.id,
                    target_id=mem_b.id,
                    relationship_type=rel_type,
                    confidence=score_relationship(mem_a, mem_b)
                )
                relationships.append(relationship)
    
    return relationships
```

**Task 3.3: Main Bootstrap Logic**
```python
# mcp-server/bootstrap_project.py

def bootstrap_project(project_path: str, mode: str = "new") -> Dict:
    """
    Orchestrate: ingest → deduplicate → relate → store
    """
    
    # 1. Ingest
    git_memories = GitAnalyzer(project_path, depth_months=get_depth(mode)).analyze()
    docs_memories = DocsAnalyzer(project_path).analyze()
    code_memories = CodeSignalAnalyzer(project_path).analyze()
    
    all_memories = git_memories + docs_memories + code_memories
    
    # 2. Deduplicate
    unique_memories = deduplicate_memories(all_memories)
    
    # 3. Create relationships
    relationships = extract_relationships(unique_memories)
    
    # 4. Store in memory.db (delegate to existing memory-orchestrator)
    project_id = extract_project_id(project_path)
    for memory in unique_memories:
        memory.metadata['project'] = project_id
        store_memory(memory)  # Existing MCP tool
    
    for rel in relationships:
        create_relationship(rel)  # Existing MCP tool
    
    # 5. Return summary
    return {
        "status": "success",
        "memories_created": len(unique_memories),
        "relationships_created": len(relationships),
        "duration": elapsed_time()
    }
```

**Deliverable:** `bootstrap_project.py` (150 lines)

---

### Day 4 (Thu): Wiki Generation

#### Goal
Build `wiki_generator.py` that converts memories → Obsidian-ready markdown

#### Tasks

**Task 4.1: Index Generation**
```python
# mcp-server/wiki_generator.py

def generate_index(memories: List[Memory], project_path: str) -> str:
    """
    Create index.md (master catalog)
    
    Format:
    ## By Domain
    - Authentication (12 memories) [[concepts/authentication]]
    - API Design (8 memories) [[concepts/api_design]]
    ...
    
    ## By Recency
    - [2026-04-13] Added: 157 memories
    ...
    
    ## By Confidence
    - High (0.8+): 98 memories
    - Medium: 47 memories
    - Low: 12 memories
    """
    
    domains = group_by_domain(memories)
    
    markdown = "# FaqZap Project Memory\n\n"
    markdown += "## By Domain\n\n"
    
    for domain, domain_memories in domains.items():
        concept_file = f"concepts/{domain}.md"
        markdown += f"- **{domain}** ({len(domain_memories)} memories) [[{concept_file}]]\n"
    
    return markdown
```

**Task 4.2: Concept Pages**
```python
# mcp-server/wiki_generator.py

def generate_concept_pages(memories: List[Memory], project_path: str) -> Dict[str, str]:
    """
    For each domain, create concept/*.md file
    
    Example: concepts/authentication.md
    ---
    tags: [authentication, security]
    memories: 34
    confidence: 0.92
    ---
    
    # Authentication
    
    FaqZap uses [Baileys](link) for WhatsApp session management.
    
    ## Key Memories
    - Baileys chosen for session handling (decision, 2026-06-15)
    - 30-minute timeout for security (pattern, confidence: 0.95)
    - Session stored in Redis for clustering (decision, confidence: 0.85)
    
    ## Related Concepts
    - [[api_design]] (sessions passed in headers)
    - [[deployment]] (session sync across instances)
    """
    
    concept_pages = {}
    
    for domain, domain_memories in group_by_domain(memories).items():
        markdown = f"---\ntags: [{domain}]\nmemories: {len(domain_memories)}\n---\n\n"
        markdown += f"# {domain.title()}\n\n"
        
        # Summarize memories
        for memory in sorted(domain_memories, key=lambda m: m.confidence, reverse=True)[:10]:
            markdown += f"- {memory.content[:100]}... ({memory.type}, confidence: {memory.confidence})\n"
        
        # Backlinks
        markdown += "\n## Related Concepts\n"
        for related in find_related_domains(domain, memories):
            markdown += f"- [[concepts/{related}]]\n"
        
        concept_pages[f"concepts/{domain}.md"] = markdown
    
    return concept_pages
```

**Task 4.3: Write Markdown to Disk**
```python
# mcp-server/wiki_generator.py

def save_wiki(wiki_pages: Dict[str, str], wiki_output_path: str) -> None:
    """
    Write all markdown files to wiki/ directory
    Create subdirectories as needed
    """
    
    os.makedirs(wiki_output_path, exist_ok=True)
    os.makedirs(f"{wiki_output_path}/concepts", exist_ok=True)
    os.makedirs(f"{wiki_output_path}/entities", exist_ok=True)
    os.makedirs(f"{wiki_output_path}/decisions", exist_ok=True)
    os.makedirs(f"{wiki_output_path}/warnings", exist_ok=True)
    
    for file_path, content in wiki_pages.items():
        full_path = f"{wiki_output_path}/{file_path}"
        with open(full_path, 'w') as f:
            f.write(content)
```

**Deliverable:** `wiki_generator.py` (200 lines)

---

### Day 5 (Fri): Testing + Integration

#### Goal
End-to-end test on real project (FaqZap)

#### Tasks

**Task 5.1: Integration Tests**
```python
# mcp-server/tests/test_bootstrap_integration.py

def test_bootstrap_real_project():
    """
    Run bootstrap on /path/to/faqzap
    Verify:
      ✅ 50-200 memories created
      ✅ >100 relationships
      ✅ wiki/ directory exists
      ✅ All concept files have content
      ✅ index.md < 50 lines
      ✅ Obsidian graph view compatible
    """
    pass

def test_bootstrap_duration():
    """Verify bootstrap completes in <30s"""
    pass

def test_wiki_obsidian_compatibility():
    """Verify wiki/ can be opened in Obsidian"""
    pass
```

**Task 5.2: Manual Test Script**
```bash
# scripts/test-bootstrap.sh

#!/bin/bash

PROJECT_PATH=/Volumes/HDextMacMini/projetos-DEV/faqzap

echo "🚀 Testing bootstrap on real project..."
time memory-graph bootstrap $PROJECT_PATH --mode=retroactive

echo "✅ Checking output..."
ls -la $PROJECT_PATH/wiki/
wc -l $PROJECT_PATH/wiki/index.md
wc -l $PROJECT_PATH/wiki/concepts/*.md

echo "✅ Opening in Obsidian..."
open -a Obsidian $PROJECT_PATH/wiki
```

**Task 5.3: Example Output**
```markdown
# examples/bootstrap_example.md

This file shows what bootstrap output looks like for FaqZap:
- Sample index.md
- Sample concepts/authentication.md
- Sample memory counts
- Sample duration
```

**Deliverable:** 
- Integration tests (all passing)
- Bootstrap working on FaqZap
- Example output documented

---

## File Structure (What Gets Created)

```
memory-graph/
├── mcp-server/                        ← NEW DIRECTORY
│   ├── __init__.py
│   ├── bootstrap_project.py           ← Main orchestrator (150 lines)
│   ├── ingest_engine.py               ← Git + docs + code analysis (200 lines)
│   ├── wiki_generator.py              ← Markdown generation (200 lines)
│   ├── utils.py                       ← Helpers: dedup, score, etc (100 lines)
│   ├── requirements.txt               ← Python deps (gitpython, etc)
│   └── tests/
│       ├── __init__.py
│       ├── test_ingest_git.py         ← Unit: git analysis (50 lines)
│       ├── test_ingest_docs.py        ← Unit: docs parsing (50 lines)
│       ├── test_compilation.py        ← Unit: dedup + relate (50 lines)
│       ├── test_wiki_generation.py    ← Unit: markdown output (50 lines)
│       └── test_bootstrap_integration.py ← E2E: real project (100 lines)
│
├── docs/
│   └── MCP_BOOTSTRAP_SPEC.md          ✅ (Already written)
│
├── examples/
│   └── bootstrap_example.md           ← NEW (Example output)
│
├── scripts/
│   └── test-bootstrap.sh              ← NEW (Real project test)
│
└── SPRINT_1_IMPLEMENTATION_PLAN.md    ← You are here
```

**Total new code:** ~1000 lines Python (split across 4 modules)

---

## Daily Standup (What Marcus Reports)

### Monday (Start of Week 5)
*"Starting Sprint 1. Building ingest_engine.py (git + docs + code analysis). Target: by EOD Wed, have 50-200 memories from git history."*

### Tuesday
*"Git analyzer working. Parsing commits, extracting decisions, scoring confidence. Next: docs analyzer for README + ARCHITECTURE.md."*

### Wednesday
*"Ingest engine complete. 157 memories extracted from FaqZap git (6-month history). Next: dedup + relationships."*

### Thursday
*"Compilation working. Dedup reduced 200 memories → 157. 143 relationships created. Now: wiki generation."*

### Friday
*"Sprint 1 COMPLETE. Bootstrap tool working end-to-end. FaqZap bootstrap: 157 memories, 143 relationships, 18.5 seconds. Wiki generated, Obsidian compatible. All tests passing. Ready for Sprint 2: wiki compilation + optimized export."*

---

## Definition of Done (DOD)

For Sprint 1 to be "complete":

- [ ] `ingest_engine.py` reads git + docs + code
- [ ] `bootstrap_project.py` orchestrates ingest → deduplicate → relate
- [ ] `wiki_generator.py` creates markdown files
- [ ] Unit tests passing (100%)
- [ ] Integration test on real project (FaqZap)
- [ ] Bootstrap completes in <30s
- [ ] 50-200 memories created per project
- [ ] wiki/ directory Obsidian-compatible
- [ ] Documentation updated (examples, MCP spec)
- [ ] No Phase 1 regressions

---

## Risks & Mitigations

| Risk | Mitigation |
|---|---|
| **Ingest takes >30s** | Profile code, optimize regex, parallelize threads |
| **Confidence scores wrong** | Start conservative (0.5 baseline), tune based on manual review |
| **Wiki markdown invalid** | Test in Obsidian early (Wed EOD), fix formatting |
| **Dedup algorithm misses dupes** | Manual review first 3 projects, adjust threshold |
| **Memory explosion** | Cap max_memories=200 per project, filter low-confidence |

---

## What Happens Monday (Week 6, Sprint 2)

```
Sprint 1 = Raw memories + wiki markdown
Sprint 2 = Wiki optimization + Obsidian integration
  ├─ Optimize index.md structure
  ├─ Create concept page synthesis
  ├─ Verify Obsidian graph view
  ├─ Performance tuning
  └─ Release v0.2.0
```

---

**Last Updated:** 2026-04-13  
**Owner:** Marcus  
**Start:** Monday 2026-04-21  
**Status:** Ready to implement
