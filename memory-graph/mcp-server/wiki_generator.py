"""
Wiki Generator: Convert memories to Obsidian-ready markdown files
Generates: index.md, log.md, concepts/*.md, entities/*.md, decisions/*.md, warnings/*.md
"""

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

    # ============ Concept Pages ============

    def _generate_concept_pages(self) -> Dict[str, str]:
        """Generate one markdown file per domain"""
        concept_files = {}
        domains = self._group_by_domain()

        for domain, memories in domains.items():
            # Sort by confidence
            sorted_mems = sorted(memories, key=lambda m: m.confidence, reverse=True)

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

            # Summary
            lines.append(f"**{len(sorted_mems)} memories** in this concept area.\n")

            # Key memories
            lines.append("## Key Memories\n")
            for mem in sorted_mems[:10]:  # Top 10 by confidence
                confidence_badge = self._confidence_badge(mem.confidence)
                # Escape special chars
                title = mem.title.replace('[', '\\[').replace(']', '\\]')
                lines.append(
                    f"- {title} {confidence_badge} `{mem.type}`"
                )

            if len(sorted_mems) > 10:
                lines.append(f"- ... and {len(sorted_mems) - 10} more")

            lines.append("")

            # Related concepts
            related = self._find_related_domains(domain)
            if related:
                lines.append("## Related Concepts\n")
                for rel_domain in related:
                    lines.append(f"- [[concepts/{rel_domain}]]")
                lines.append("")

            concept_files[f'concepts/{domain}.md'] = '\n'.join(lines)

        return concept_files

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
        if not warning_mems:
            return warning_files

        lines = []
        lines.append("# Known Issues & Warnings\n")
        lines.append("Items that need attention or follow-up.\n")

        for mem in sorted(warning_mems, key=lambda m: m.confidence, reverse=True):
            lines.append(f"## {mem.title}\n")
            lines.append(mem.content)
            lines.append("")

        warning_files['warnings/issues.md'] = '\n'.join(lines)
        return warning_files

    # ============ Helper Methods ============

    def _group_by_domain(self) -> Dict[str, List[Memory]]:
        """Group memories by domain tags"""
        domains = defaultdict(list)

        for mem in self.memories:
            # Use first non-generic tag as domain
            for tag in mem.tags:
                if tag not in ['git', 'readme', 'documentation', 'general', 'docs']:
                    domains[tag].append(mem)
                    break
            else:
                # Fallback to first tag or "general"
                tag = mem.tags[0] if mem.tags else 'general'
                domains[tag].append(mem)

        return domains

    def _find_related_domains(self, domain: str) -> List[str]:
        """Find domains that share memories"""
        related = set()

        for rel in self.relationships:
            if domain in rel.get('description', ''):
                # Extract other domains from relationship
                for mem in self.memories:
                    if mem.title in rel.get('description', ''):
                        for tag in mem.tags:
                            if tag != domain and tag not in ['git', 'docs']:
                                related.add(tag)

        return sorted(list(related))[:3]  # Top 3 related domains

    def _confidence_badge(self, confidence: float) -> str:
        """Generate confidence badge"""
        if confidence >= 0.8:
            return "🟢 high"
        elif confidence >= 0.5:
            return "🟡 medium"
        else:
            return "🔴 low"
