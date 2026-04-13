"""
MemoryGraph Phase 2: Project Bootstrap Tool

Modules:
- ingest_engine: GitAnalyzer, DocsAnalyzer, CodeSignalAnalyzer
- bootstrap_project: Main orchestrator (ingest → deduplicate → relate → store)
- wiki_generator: Markdown file generation
- utils: Helpers (dedup, scoring, confidence calculation)
"""

__version__ = "0.2.0"
__phase__ = "Phase 2: Project Bootstrap"
