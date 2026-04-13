"""
Wiki Generator: Convert memories to Obsidian-ready markdown files
Generates: index.md, log.md, concepts/*.md, entities/*.md, decisions/*.md, warnings/*.md
"""

import re
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime
from collections import defaultdict

from ingest_engine import Memory


class WikiGenerator:
    """Generates markdown wiki from memories"""

    def __init__(self, project_id: str, wiki_output_path: str):
        self.project_id = project_id
        self.wiki_output_path = Path(wiki_output_path)
        self.memories = []
        self.relationships = []

    def generate(
        self,
        memories: List[Memory],
        relationships: List[Dict],
        bootstrap_metadata: Dict
    ) -> Dict[str, str]:
        """
        Generate all wiki files

        Returns:
            Dict[filepath] = markdown_content
        """
        self.memories = memories
        self.relationships = relationships

        wiki_files = {}

        # Master index
        wiki_files['index.md'] = self._generate_index()

        # Log
        wiki_files['log.md'] = self._generate_log(bootstrap_metadata)

        # Concept pages (one per domain)
        concepts = self._generate_concept_pages()
        wiki_files.update(concepts)

        # Entity pages
        entities = self._generate_entity_pages()
        wiki_files.update(entities)

        # Decision pages
        decisions = self._generate_decision_pages()
        wiki_files.update(decisions)

        # Warning pages
        warnings = self._generate_warning_pages()
        wiki_files.update(warnings)

        return wiki_files

    def save_to_disk(self, wiki_files: Dict[str, str]) -> None:
        """Write all wiki files to disk"""
        self.wiki_output_path.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        (self.wiki_output_path / 'concepts').mkdir(exist_ok=True)
        (self.wiki_output_path / 'entities').mkdir(exist_ok=True)
        (self.wiki_output_path / 'decisions').mkdir(exist_ok=True)
        (self.wiki_output_path / 'warnings').mkdir(exist_ok=True)

        for filepath, content in wiki_files.items():
            full_path = self.wiki_output_path / filepath
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content, encoding='utf-8')

    def generate_incremental(self, new_memories: List[Memory]) -> List[str]:
        """
        Incremental wiki generation: update only concept pages affected by new memories.
        Called during sync to avoid regenerating entire wiki.
        Requires self.memories to be pre-loaded with all memories (old + new).

        Args:
            new_memories: List of newly ingested memories

        Returns:
            List of updated filepaths (e.g., ['concepts/api.md', 'concepts/database.md'])
        """
        if not new_memories:
            return []

        self.wiki_output_path.mkdir(parents=True, exist_ok=True)
        (self.wiki_output_path / 'concepts').mkdir(exist_ok=True)

        updated_files = []

        # Extract affected domains from new memories
        affected_domains = set()
        for mem in new_memories:
            for tag in mem.tags:
                if tag not in ['git', 'readme', 'documentation', 'general', 'docs']:
                    affected_domains.add(tag)
                    break
            else:
                # Fallback to first tag or "general"
                tag = mem.tags[0] if mem.tags else 'general'
                affected_domains.add(tag)

        # Regenerate concept pages for affected domains only
        for domain in affected_domains:
            # Get all memories for this domain (from self.memories)
            domain_memories = [m for m in self.memories if domain in m.tags]
            concept_content = self._generate_concept_page(domain, domain_memories)
            filepath = f'concepts/{domain}.md'
            full_path = self.wiki_output_path / filepath
            full_path.write_text(concept_content, encoding='utf-8')
            updated_files.append(filepath)

        # Append to log.md (don't regenerate from scratch)
        self._append_to_log(new_memories)

        return sorted(updated_files)

    # ============ Index Generation ============

    def _generate_index(self) -> str:
        """Generate index.md (master catalog)"""
        lines = []
        lines.append(f"# {self.project_id.title()} Knowledge Base\n")
        lines.append(f"**Last updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # Group memories by domain
        domains = self._group_by_domain()

        lines.append("## By Domain\n")
        for domain in sorted(domains.keys()):
            count = len(domains[domain])
            lines.append(f"- **{domain.title()}** ({count} memories) [[concepts/{domain}]]")
        lines.append("")

        # Group memories by type
        types = defaultdict(list)
        for mem in self.memories:
            types[mem.type].append(mem)

        lines.append("## By Type\n")
        for mem_type in sorted(types.keys()):
            count = len(types[mem_type])
            lines.append(f"- **{mem_type.title()}** ({count} memories)")
        lines.append("")

        # Confidence breakdown
        high = sum(1 for m in self.memories if m.confidence >= 0.8)
        medium = sum(1 for m in self.memories if 0.5 <= m.confidence < 0.8)
        low = sum(1 for m in self.memories if m.confidence < 0.5)

        lines.append("## Confidence Distribution\n")
        lines.append(f"- **High (0.8+):** {high} memories")
        lines.append(f"- **Medium (0.5-0.8):** {medium} memories")
        lines.append(f"- **Low (<0.5):** {low} memories")
        lines.append("")

        # Navigation
        lines.append("## Navigation\n")
        lines.append("- [[concepts/]] - Grouped by domain")
        lines.append("- [[entities/]] - Tech stack, team, services")
        lines.append("- [[decisions/]] - Architecture decisions")
        lines.append("- [[warnings/]] - Issues, TODOs, risks")
        lines.append("- [[log.md]] - Bootstrap history")

        return '\n'.join(lines)

    # ============ Log Generation ============

    def _generate_log(self, bootstrap_metadata: Dict) -> str:
        """Generate log.md (append-only ingest log)"""
        lines = []
        lines.append("# Bootstrap Log\n")
        lines.append("Append-only record of bootstrap operations.\n")

        # Entry for this bootstrap
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        lines.append(f"## [{timestamp}] bootstrap | {self.project_id}")
        lines.append(f"- Memories created: {len(self.memories)}")
        lines.append(f"- Relationships: {len(self.relationships)}")
        lines.append(f"- Duration: {bootstrap_metadata.get('duration_seconds', 'N/A')}s")
        lines.append("")

        # Source breakdown
        sources = defaultdict(int)
        for mem in self.memories:
            sources[mem.source] += 1

        lines.append("### Sources Analyzed")
        for source, count in sorted(sources.items()):
            lines.append(f"- {source}: {count} memories")

        return '\n'.join(lines)

    def _append_to_log(self, new_memories: List[Memory]) -> None:
        """
        Append a new sync entry to log.md (append-only pattern).
        Preserves existing log and adds new entry at the end.
        """
        log_path = self.wiki_output_path / 'log.md'

        # Read existing log if it exists
        existing_content = ""
        if log_path.exists():
            existing_content = log_path.read_text(encoding='utf-8')

        # Create new sync entry
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        new_entry = f"## [{timestamp}] sync | {self.project_id}"
        new_entry += f"\n- Memories ingested: {len(new_memories)}"

        # Count sources in new memories
        sources = defaultdict(int)
        for mem in new_memories:
            sources[mem.source] += 1

        new_entry += "\n- Sources:"
        for source, count in sorted(sources.items()):
            new_entry += f"\n  - {source}: {count} memories"

        # Append to existing log
        updated_log = existing_content + "\n" + new_entry + "\n"
        log_path.write_text(updated_log, encoding='utf-8')

    # ============ Concept Pages ============

    def _generate_concept_pages(self) -> Dict[str, str]:
        """Generate one markdown file per domain (enriched with synthesis)"""
        concept_files = {}
        domains = self._group_by_domain()

        for domain, memories in domains.items():
            concept_files[f'concepts/{domain}.md'] = self._generate_concept_page(domain, memories)

        return concept_files

    def _generate_concept_page(self, domain: str, domain_memories: List[Memory]) -> str:
        """
        Generate a single concept page for a domain.
        Used both in full generation and incremental updates.

        Args:
            domain: Domain name
            domain_memories: List of memories for this domain

        Returns:
            Markdown content for the concept page
        """
        # Sort by confidence
        sorted_mems = sorted(domain_memories, key=lambda m: m.confidence, reverse=True)

        if not sorted_mems:
            return f"# {domain.title()}\n\n_No memories for this domain yet._\n"

        lines = []

        # Frontmatter
        avg_confidence = sum(m.confidence for m in sorted_mems) / len(sorted_mems)
        lines.append("---")
        lines.append(f"tags: [{domain}]")
        lines.append(f"memories: {len(sorted_mems)}")
        lines.append(f"confidence: {avg_confidence:.2f}")
        lines.append(f"updated: {datetime.now().strftime('%Y-%m-%d')}")
        lines.append("---\n")

        # Title
        lines.append(f"# {domain.title()}\n")

        # Domain synthesis (1-2 paragraphs based on top memories)
        synthesis = self._synthesize_domain(domain, sorted_mems[:5])
        if synthesis:
            lines.append(synthesis)
            lines.append("")

        # Key insights (top 5 memories with actual content)
        lines.append("## Key Insights\n")
        for i, mem in enumerate(sorted_mems[:5], 1):
            confidence_badge = self._confidence_badge(mem.confidence)
            title = mem.title.replace('[', '\\[').replace(']', '\\]')

            lines.append(f"### {i}. {title}")
            lines.append(f"*Type:* `{mem.type}` | *Confidence:* {confidence_badge}\n")

            # Include actual content (first ~300 chars or until first break)
            content_preview = self._extract_content_preview(mem.content, max_chars=300)
            if content_preview:
                lines.append(content_preview)
                lines.append("")

        # Summary stats
        decision_count = len([m for m in sorted_mems if m.type == 'decision'])
        pattern_count = len([m for m in sorted_mems if m.type == 'pattern'])

        lines.append("## Summary\n")
        lines.append(f"- **Total memories:** {len(sorted_mems)}")
        lines.append(f"- **Decisions:** {decision_count}")
        lines.append(f"- **Patterns:** {pattern_count}")
        lines.append(f"- **Average confidence:** {avg_confidence:.1%}\n")

        # Related concepts (improved backlink detection)
        related = self._find_related_domains_by_tag_overlap(domain)
        if related:
            lines.append("## Related Concepts\n")
            for rel_domain in related:
                lines.append(f"- [[concepts/{rel_domain}]]")
            lines.append("")

        return '\n'.join(lines)

    def _generate_entity_pages(self) -> Dict[str, str]:
        """Generate entity pages (tech stack, team, services)"""
        entity_files = {}

        # Tech stack entity
        tech_mems = [m for m in self.memories if m.type == 'technology']
        if tech_mems:
            lines = []
            lines.append("# Tech Stack\n")

            for mem in tech_mems:
                lines.append(f"## {mem.title}\n")
                lines.append(mem.content)
                lines.append("")

            entity_files['entities/tech-stack.md'] = '\n'.join(lines)

        # Deployment/Infrastructure
        deploy_mems = [m for m in self.memories if 'deploy' in m.tags]
        if deploy_mems:
            lines = []
            lines.append("# Deployment & Infrastructure\n")

            for mem in deploy_mems[:5]:
                lines.append(f"## {mem.title}\n")
                lines.append(mem.content[:200])
                lines.append("")

            entity_files['entities/deployment.md'] = '\n'.join(lines)

        return entity_files

    def _generate_decision_pages(self) -> Dict[str, str]:
        """Generate decision pages (ADR-style)"""
        decision_files = {}

        decision_mems = [m for m in self.memories if m.type == 'decision']
        if not decision_mems:
            return decision_files

        lines = []
        lines.append("# Architecture Decisions\n")

        for mem in sorted(decision_mems, key=lambda m: m.confidence, reverse=True):
            # Create ADR-style format
            date = mem.metadata.get('date', 'Unknown').split(' ')[0] if 'date' in mem.metadata else 'Unknown'
            title = mem.title.replace('[', '\\[').replace(']', '\\]')

            lines.append(f"## {title}")
            lines.append(f"**Date:** {date}")
            lines.append(f"**Confidence:** {self._confidence_badge(mem.confidence)}\n")
            lines.append(mem.content)
            lines.append("")

        decision_files['decisions/architecture.md'] = '\n'.join(lines)
        return decision_files

    def _generate_warning_pages(self) -> Dict[str, str]:
        """Generate warning pages (known issues, TODOs, risks)"""
        warning_files = {}

        warning_mems = [m for m in self.memories if m.type == 'warning']

        lines = []
        lines.append("# Known Issues & Warnings\n")
        lines.append("Items that need attention or follow-up.\n")

        if not warning_mems:
            lines.append("✅ No warnings detected.\n")
        else:
            for mem in sorted(warning_mems, key=lambda m: m.confidence, reverse=True):
                lines.append(f"## {mem.title}\n")
                lines.append(mem.content)
                lines.append("")

        warning_files['warnings/issues.md'] = '\n'.join(lines)
        return warning_files

    # ============ Helper Methods ============

    # Tags that identify the SOURCE of a memory, not its domain.
    # Memories whose tags consist only of these are either merged into 'general'
    # or, if they share a meaningful content keyword, remapped to a content domain.
    _SOURCE_TAGS = frozenset([
        'git', 'readme', 'documentation', 'general', 'docs',
        'changelog', 'releases', 'history',
        'rules', 'preferences', 'guidelines',
    ])

    # Tag normalization: aliases → canonical domain name (Problema 6)
    _TAG_ALIASES = {
        'deployment': 'deploy',
        'infra': 'deploy',
        'infrastructure': 'deploy',
        'db': 'database',
        'messaging': 'whatsapp',
        'frontend': 'ui',
        'backend': 'api',
        'nodejs': 'tech-stack',
        'dependencies': 'tech-stack',
    }

    def _normalize_tag(self, tag: str) -> str:
        """Map alias tags to canonical domain names."""
        return self._TAG_ALIASES.get(tag, tag)

    def _group_by_domain(self) -> Dict[str, List[Memory]]:
        """Group memories by domain tags.

        Two improvements over the original:
        1. Expanded source-tag filter (Problema 5): tags like 'readme', 'rules',
           'documentation' identify the SOURCE, not the domain. Memories with only
           source tags fall into 'general' instead of creating spurious pages.
        2. Tag normalization (Problema 6): 'deployment' → 'deploy', 'db' → 'database',
           etc., preventing duplicate concept pages for the same domain.
        """
        domains = defaultdict(list)

        for mem in self.memories:
            assigned = False
            # Try each tag in order; use the first non-source tag (normalized)
            for tag in mem.tags:
                if tag not in self._SOURCE_TAGS:
                    canonical = self._normalize_tag(tag)
                    domains[canonical].append(mem)
                    assigned = True
                    break

            if not assigned:
                # All tags are source tags → fall into 'general'
                domains['general'].append(mem)

        return domains

    def _find_related_domains(self, domain: str) -> List[str]:
        """Find domains that share memories (relationship-based)"""
        related = set()

        for rel in self.relationships:
            if domain in rel.get('description', ''):
                # Extract other domains from relationship
                for mem in self.memories:
                    if mem.title in rel.get('description', ''):
                        for tag in mem.tags:
                            if tag != domain and tag not in ['git', 'docs']:
                                related.add(tag)

        return sorted(list(related))[:3]

    def _find_related_domains_by_tag_overlap(self, domain: str) -> List[str]:
        """Find domains that share tag overlap (more reliable than relationships)"""
        domain_memories = [m for m in self.memories if domain in m.tags]
        if not domain_memories:
            return []

        related_count = defaultdict(int)
        for mem in domain_memories:
            for tag in mem.tags:
                if tag != domain and tag not in ['git', 'readme', 'documentation', 'general', 'docs']:
                    related_count[tag] += 1

        # Sort by overlap count and return top 3
        sorted_related = sorted(related_count.items(), key=lambda x: x[1], reverse=True)
        return [tag for tag, count in sorted_related[:3]]

    # Conventional commit prefixes to strip from titles for cleaner display
    _COMMIT_PREFIX_RE = re.compile(
        r'^(?:feat|fix|chore|docs|test|perf|refactor|style|ci|ux|security|build)'
        r'(?:\([^)]*\))?:\s*',
        re.IGNORECASE
    )

    def _clean_title(self, title: str) -> str:
        """Strip conventional commit prefix and truncate for inline use."""
        cleaned = self._COMMIT_PREFIX_RE.sub('', title).strip()
        # Truncate long titles at a natural break point
        if len(cleaned) > 60:
            cut = cleaned[:57]
            last_space = cut.rfind(' ')
            cleaned = cut[:last_space] + '…' if last_space > 40 else cut + '…'
        return cleaned

    def _synthesize_domain(self, domain: str, top_memories: List) -> Optional[str]:
        """Generate a narrative synthesis using real memory titles (not boilerplate).

        Example output:
          **Whatsapp** has 12 memories. Recent topics: blacklist blocking without
          DDI (fix), human-simulator behavior (feat), blocked numbers via Conversas.
        """
        if not top_memories:
            return None

        total_mems = len(self.memories)
        domain_count = sum(1 for m in self.memories if domain in m.tags)

        # Count types across ALL domain memories (not just top 5)
        all_domain_mems = [m for m in self.memories if domain in m.tags]
        type_counts = defaultdict(int)
        for m in all_domain_mems:
            type_counts[m.type] += 1

        # Build type breakdown string, e.g. "8 fixes, 3 decisions, 1 context"
        type_parts = []
        for mem_type in ['decision', 'pattern', 'warning', 'context', 'learning', 'technology']:
            count = type_counts.get(mem_type, 0)
            if count:
                # Use friendly plural labels
                label = {'decision': 'decision', 'pattern': 'fix/pattern', 'warning': 'warning',
                         'context': 'context', 'learning': 'learning', 'technology': 'technology'}.get(mem_type, mem_type)
                type_parts.append(f"{count} {label}{'s' if count > 1 else ''}")

        # Extract clean topic snippets from top memories (avoid repeating domain name)
        topic_snippets = []
        for mem in top_memories[:4]:
            snippet = self._clean_title(mem.title)
            if snippet and snippet.lower() not in domain.lower():
                topic_snippets.append(snippet)

        # Compose synthesis sentence
        type_summary = ', '.join(type_parts) if type_parts else f'{domain_count} entries'
        topics_str = ''
        if topic_snippets:
            topics_str = f" Top topics: {'; '.join(topic_snippets[:3])}."

        return (
            f"## Overview\n\n"
            f"**{domain.title()}** — {domain_count} memories ({type_summary}).{topics_str}"
        )

    def _extract_content_preview(self, content: str, max_chars: int = 300) -> str:
        """Extract meaningful preview of memory content"""
        if not content:
            return ""

        # Remove extra whitespace
        cleaned = ' '.join(content.split())

        # Trim to max_chars, breaking at word boundary
        if len(cleaned) > max_chars:
            trimmed = cleaned[:max_chars]
            # Find last space to avoid cutting off words
            last_space = trimmed.rfind(' ')
            if last_space > max_chars * 0.8:  # Only if we don't lose too much
                trimmed = trimmed[:last_space]
            trimmed += "..."
        else:
            trimmed = cleaned

        return trimmed

    def _confidence_badge(self, confidence: float) -> str:
        """Generate confidence badge"""
        if confidence >= 0.8:
            return "🟢 high"
        elif confidence >= 0.5:
            return "🟡 medium"
        else:
            return "🔴 low"
