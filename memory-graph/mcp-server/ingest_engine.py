"""
Ingest Engine: Extract memories from project sources
- GitAnalyzer: Parse git history (commits, decisions, patterns)
- DocsAnalyzer: Parse documentation (README, ARCHITECTURE, CHANGELOG, etc)
- CodeSignalAnalyzer: Extract signals from code (tech stack, TODOs, config)

Output: List[Memory] objects ready for deduplication + relationship extraction
"""

import subprocess
import json
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import re


@dataclass
class Memory:
    """Represents a single memory extracted from project sources"""
    type: str  # decision, pattern, warning, context, technology, learning
    title: str  # Brief title
    content: str  # Full text
    tags: List[str]  # Domain tags (auth, api, deploy, etc)
    confidence: float  # 0.3-1.0
    source: str  # git, readme, docs, config, code_comment
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        self.metadata['source_type'] = self.source
        self.metadata['type'] = self.type


class GitAnalyzer:
    """Analyzes git history to extract decisions and patterns"""

    def __init__(self, project_path: str, depth_months: int = 3, since_commit: Optional[str] = None):
        self.project_path = project_path
        self.depth_months = depth_months
        self.since_commit = since_commit  # For sync mode: "abc123..HEAD" or similar
        self.commit_type_map = {
            'feat': 'decision',
            'feature': 'decision',
            'fix': 'pattern',
            'refactor': 'pattern',
            'chore': 'context',
            'docs': 'context',
            'test': 'pattern',
            'perf': 'pattern',
            'security': 'warning',
        }

    def analyze(self) -> List[Memory]:
        """Parse git log and extract memories"""
        memories = []
        try:
            commits = self._get_commits()
            for commit in commits:
                memory = self._parse_commit(commit)
                if memory:
                    memories.append(memory)
        except Exception as e:
            print(f"⚠️  GitAnalyzer error: {e}")

        return memories

    def _get_commits(self) -> List[Dict]:
        """Run git log and parse commits

        If since_commit is set (sync mode), only get commits since that hash.
        Otherwise, get last N months of commits (bootstrap mode).
        """
        try:
            # Build git log command
            if self.since_commit:
                # Sync mode: get only commits since a specific hash
                # Format: {hash}..HEAD includes all commits after hash
                git_range = self.since_commit
                cmd = f"git log {git_range} --format='%H|%ae|%ad|%s|%b' --date=iso"
            else:
                # Bootstrap mode: get last N months
                cmd = (
                    "git log --format='%H|%ae|%ad|%s|%b' --date=iso "
                    f"--since='{self.depth_months} months ago'"
                )

            result = subprocess.run(
                cmd,
                shell=True,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                return []

            commits = []
            for line in result.stdout.strip().split('\n\n'):
                if line.strip():
                    parts = line.split('|', 4)
                    if len(parts) >= 4:
                        commits.append({
                            'hash': parts[0],
                            'author': parts[1],
                            'date': parts[2],
                            'subject': parts[3],
                            'body': parts[4] if len(parts) > 4 else ''
                        })
            return commits
        except Exception as e:
            print(f"⚠️  Failed to run git log: {e}")
            return []

    def _parse_commit(self, commit: Dict) -> Optional[Memory]:
        """Convert commit to memory"""
        subject = commit['subject']
        body = commit['body']
        full_text = f"{subject}\n\n{body}" if body else subject

        # Extract commit type (feat:, fix:, etc)
        commit_type = 'context'  # default
        for key, memory_type in self.commit_type_map.items():
            if subject.lower().startswith(f"{key}:"):
                commit_type = memory_type
                break

        # Extract domains from subject + body
        domains = self._extract_domains(full_text)

        # Confidence scoring
        confidence = self._score_confidence(commit_type, domains, body)

        return Memory(
            type=commit_type,
            title=subject,
            content=full_text,
            tags=domains + ['git'],
            confidence=confidence,
            source='git',
            metadata={
                'date': commit['date'],
                'hash': commit['hash'],
                'author': commit['author']
            }
        )

    def _extract_domains(self, text: str) -> List[str]:
        """Extract domain keywords from text"""
        domain_keywords = {
            'auth': ['auth', 'session', 'jwt', 'oauth', 'login', 'password'],
            'api': ['api', 'endpoint', 'route', 'http', 'rest'],
            'deploy': ['deploy', 'docker', 'kubernetes', 'infrastructure', 'prod'],
            'database': ['db', 'database', 'sql', 'postgres', 'mongo', 'redis'],
            'testing': ['test', 'unit', 'integration', 'e2e'],
            'performance': ['perf', 'cache', 'optimize', 'latency', 'throughput'],
            'ui': ['ui', 'component', 'frontend', 'react', 'vue'],
        }

        text_lower = text.lower()
        found_domains = set()

        for domain, keywords in domain_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    found_domains.add(domain)
                    break

        return list(found_domains) if found_domains else ['general']

    def _score_confidence(self, commit_type: str, domains: List[str], body: str) -> float:
        """Score confidence of extracted memory"""
        confidence = 0.5  # base

        # Boost for commit type
        if commit_type in ['decision', 'pattern']:
            confidence += 0.2

        # Boost for domain clarity
        if len(domains) > 0 and domains != ['general']:
            confidence += 0.1

        # Boost for detailed body
        if body and len(body) > 100:
            confidence += 0.1

        # Boost for conventional commit format
        if body:
            confidence += 0.05

        return min(confidence, 1.0)


class DocsAnalyzer:
    """Analyzes documentation files (README, ARCHITECTURE, CHANGELOG, etc)"""

    def __init__(self, project_path: str):
        self.project_path = project_path

    def analyze(self) -> List[Memory]:
        """Analyze all documentation files"""
        memories = []

        memories.extend(self._analyze_readme())
        memories.extend(self._analyze_architecture())
        memories.extend(self._analyze_changelog())
        memories.extend(self._analyze_claude_md())
        memories.extend(self._analyze_docs_dir())

        return memories

    def _read_file(self, filename: str) -> Optional[str]:
        """Safely read a file"""
        try:
            path = Path(self.project_path) / filename
            if path.exists():
                return path.read_text(encoding='utf-8')
        except Exception as e:
            print(f"⚠️  Failed to read {filename}: {e}")
        return None

    def _analyze_readme(self) -> List[Memory]:
        """Extract memories from README.md"""
        content = self._read_file('README.md')
        if not content:
            return []

        memories = []

        # Extract overview/purpose
        if content:
            lines = content.split('\n')
            first_sections = '\n'.join(lines[:50])  # First 50 lines

            memory = Memory(
                type='context',
                title='Project Overview (from README)',
                content=first_sections,
                tags=['readme', 'documentation'],
                confidence=0.85,
                source='readme'
            )
            memories.append(memory)

        return memories

    def _analyze_architecture(self) -> List[Memory]:
        """Extract memories from ARCHITECTURE.md"""
        content = self._read_file('ARCHITECTURE.md')
        if not content:
            return []

        memories = []

        memory = Memory(
            type='decision',
            title='Architecture Design (from ARCHITECTURE.md)',
            content=content[:1000],  # First 1000 chars
            tags=['architecture', 'design', 'patterns'],
            confidence=0.9,
            source='docs'
        )
        memories.append(memory)

        return memories

    def _analyze_changelog(self) -> List[Memory]:
        """Extract memories from CHANGELOG.md"""
        content = self._read_file('CHANGELOG.md')
        if not content:
            return []

        memories = []

        # Parse changelog version entries
        versions = re.findall(r'## \[(v[\d.]+)\].*?(?=## \[|$)', content, re.DOTALL)[:5]

        for version_content in versions:
            lines = version_content.split('\n')[:20]
            memory = Memory(
                type='learning',
                title=f'Release History: {lines[0] if lines else "unknown"}',
                content='\n'.join(lines),
                tags=['changelog', 'releases', 'history'],
                confidence=0.8,
                source='docs'
            )
            memories.append(memory)

        return memories

    def _analyze_claude_md(self) -> List[Memory]:
        """Extract memories from CLAUDE.md (project rules/preferences)"""
        content = self._read_file('CLAUDE.md')
        if not content:
            return []

        memories = []

        # Extract rules/preferences
        memory = Memory(
            type='context',
            title='Project Rules & Preferences (CLAUDE.md)',
            content=content[:500],
            tags=['rules', 'preferences', 'guidelines'],
            confidence=0.9,
            source='docs'
        )
        memories.append(memory)

        return memories

    def _analyze_docs_dir(self) -> List[Memory]:
        """Analyze docs/ directory"""
        docs_path = Path(self.project_path) / 'docs'
        memories = []

        if not docs_path.exists():
            return memories

        try:
            for doc_file in list(docs_path.glob('*.md'))[:5]:  # First 5 docs
                content = doc_file.read_text(encoding='utf-8')
                title = doc_file.stem.replace('_', ' ').title()

                memory = Memory(
                    type='context',
                    title=f'Documentation: {title}',
                    content=content[:500],
                    tags=['documentation', 'docs'],
                    confidence=0.8,
                    source='docs'
                )
                memories.append(memory)
        except Exception as e:
            print(f"⚠️  Failed to analyze docs/: {e}")

        return memories


class CodeSignalAnalyzer:
    """Analyzes code signals: dependencies, config, TODOs, patterns"""

    def __init__(self, project_path: str):
        self.project_path = project_path

    def analyze(self) -> List[Memory]:
        """Extract code signal memories"""
        memories = []

        memories.extend(self._extract_dependencies())
        memories.extend(self._extract_deployment_signals())
        memories.extend(self._extract_code_annotations())

        return memories

    def _extract_dependencies(self) -> List[Memory]:
        """Parse package.json / requirements.txt for tech stack (handles monorepos)"""
        memories = []

        # Try package.json (Node.js) - root + monorepo packages
        all_deps = set()

        # Root package.json
        pkg_path = Path(self.project_path) / 'package.json'
        if pkg_path.exists():
            try:
                pkg_json = json.loads(pkg_path.read_text())
                # Try dependencies first, then devDependencies (monorepo roots often have only devDeps)
                deps = list(pkg_json.get('dependencies', {}).keys())
                if not deps:
                    deps = list(pkg_json.get('devDependencies', {}).keys())
                all_deps.update(deps[:20])
            except Exception as e:
                print(f"⚠️  Failed to parse root package.json: {e}")

        # Monorepo packages (common patterns: apps/*, packages/*)
        for pattern in ['apps', 'packages']:
            pattern_path = Path(self.project_path) / pattern
            if pattern_path.exists():
                for subdir in pattern_path.iterdir():
                    if subdir.is_dir():
                        sub_pkg = subdir / 'package.json'
                        if sub_pkg.exists():
                            try:
                                sub_json = json.loads(sub_pkg.read_text())
                                sub_deps = list(sub_json.get('dependencies', {}).keys())
                                all_deps.update(sub_deps[:20])
                            except Exception:
                                pass

        if all_deps:
            deps_list = sorted(list(all_deps))[:20]
            memory = Memory(
                type='technology',
                title='Tech Stack (Node.js dependencies)',
                content=f"Key dependencies: {', '.join(deps_list)}",
                tags=['tech-stack', 'dependencies', 'nodejs'],
                confidence=0.95,
                source='config',
                metadata={'dep_count': len(deps_list)}
            )
            memories.append(memory)

        # Try requirements.txt (Python)
        req_path = Path(self.project_path) / 'requirements.txt'
        if req_path.exists():
            try:
                reqs = req_path.read_text().split('\n')[:15]
                reqs = [r.strip() for r in reqs if r.strip()]
                memory = Memory(
                    type='technology',
                    title='Tech Stack (Python dependencies)',
                    content=f"Key dependencies: {', '.join(reqs)}",
                    tags=['tech-stack', 'dependencies', 'python'],
                    confidence=0.95,
                    source='config'
                )
                memories.append(memory)
            except Exception as e:
                print(f"⚠️  Failed to parse requirements.txt: {e}")

        return memories

    def _extract_deployment_signals(self) -> List[Memory]:
        """Parse Dockerfile / docker-compose for deployment strategy"""
        memories = []

        # Check Dockerfile
        dockerfile_path = Path(self.project_path) / 'Dockerfile'
        if dockerfile_path.exists():
            try:
                content = dockerfile_path.read_text()
                memory = Memory(
                    type='context',
                    title='Deployment Strategy (Dockerfile)',
                    content=content[:500],
                    tags=['deployment', 'docker', 'infrastructure'],
                    confidence=0.85,
                    source='config'
                )
                memories.append(memory)
            except Exception as e:
                print(f"⚠️  Failed to parse Dockerfile: {e}")

        # Check docker-compose
        for dc_file in ['docker-compose.yml', 'docker-compose.yaml']:
            dc_path = Path(self.project_path) / dc_file
            if dc_path.exists():
                try:
                    content = dc_path.read_text()
                    memory = Memory(
                        type='context',
                        title='Service Configuration (docker-compose)',
                        content=content[:500],
                        tags=['deployment', 'services', 'infrastructure'],
                        confidence=0.85,
                        source='config'
                    )
                    memories.append(memory)
                    break
                except Exception as e:
                    print(f"⚠️  Failed to parse docker-compose: {e}")

        return memories

    def _extract_code_annotations(self) -> List[Memory]:
        """Find TODOs, FIXMEs, and other annotations (deferred to Phase 3)"""
        # Phase 2: Skip code annotation extraction (timeout issues in monorepos)
        # Phase 3: Implement efficient annotation parsing
        return []
