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
    type: str  # decision, pattern, warning, context, technology, learning, invariant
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

    # Keywords in a fix commit that indicate a critical/warning-level issue
    _CRITICAL_FIX_KEYWORDS = [
        'critico', 'crítico', 'critica', 'crítica', 'critical',
        'bug critico', 'bug crítico', 'vulnerabilidade', 'vulnerability',
        'segurança', 'security', 'regressão', 'regressao', 'regression',
        'silenciosamente', 'silently', 'data loss', 'perda de dados',
        'memory leak', 'null pointer', 'undefined is not', 'blocked',
    ]

    # Keywords in fix commits that indicate prescriptive rules (invariants)
    _INVARIANT_KEYWORDS = [
        'agora:', 'now:', 'deve:', 'must:', 'sempre', 'always',
        'nunca', 'never', 'antes de', 'before', 'após', 'after',
        'prevent', 'impede', 'garantir', 'ensure', 'validar', 'validate',
    ]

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

        # Check for prescriptive rules (invariants) in fix commits
        # These describe state that must be maintained, not just bugs that were fixed
        if commit_type == 'pattern' and subject.lower().startswith('fix:'):
            text_lower = full_text.lower()

            # Check for invariant markers first (higher priority)
            if any(kw in text_lower for kw in self._INVARIANT_KEYWORDS):
                commit_type = 'invariant'
            # Otherwise check for critical fix (warning)
            elif any(kw in text_lower for kw in self._CRITICAL_FIX_KEYWORDS):
                commit_type = 'warning'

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

    # Domain definitions: ordered from most specific to most generic.
    # The first domain that matches becomes the PRIMARY domain (used for wiki grouping).
    # All matches are stored as tags for cross-linking.
    _DOMAIN_DEFINITIONS = [
        # Project-specific integrations (highest priority — override generic matches)
        ('whatsapp', ['whatsapp', 'baileys', 'baileys/', 'wpp', 'connectwhatsapp', 'sendmessage', 'qrcode', 'qr code', 'bot connection', 'socket.io', 'disconnected']),
        ('ai',       ['openrouter', 'llm', 'openai', 'anthropic', 'claude', 'gpt-', 'prompt', 'completion', 'embedding', 'alucinacao', 'alucinação', 'anti-alucinação', 'contexto do negocio', 'grounding', 'source_items']),
        ('tenant',   ['tenant', 'multitenant', 'multi-tenant', 'workspace', 'subscription', 'billing', 'saas']),
        # Feature domains
        ('auth',     ['oauth', 'jwt', 'login', 'logout', 'signin', 'signup', 'credential', 'password', 'session token', 'auth middleware']),
        ('database', ['prisma', 'sqlite', 'postgres', 'mongo', 'redis', 'migration', 'schema', 'seed', 'orm', 'db push', 'query builder']),
        ('security', ['vulnerability', 'vulnerabilidade', 'xss', 'sql injection', 'csrf', 'sanitize', 'segurança']),
        ('testing',  ['jest', 'vitest', 'pytest', 'e2e test', 'unit test', 'integration test', 'test suite', 'spec file', 'mock ', 'coverage']),
        ('performance', ['perf', 'cache hit', 'optimize', 'latency', 'throughput', 'bundle size', 'lazy load']),
        # Generic feature areas
        ('ui',       ['component', 'nextjs', 'next.js', 'tailwind', 'react ', 'modal', 'kanban', 'drag', 'dnd-kit', 'layout', 'página', 'page component', 'frontend']),
        ('api',      ['endpoint', 'route ', 'http ', 'rest api', 'webhook', 'middleware', 'handler ', 'graphql', '/api/']),
        ('bot',      ['automation', 'automat', 'fluxo', 'trigger', 'cron job', 'queue', 'schedule']),
        ('deploy',   ['docker', 'dockerfile', 'easypanel', 'docker-compose', 'kubernetes', 'infrastructure', 'pipeline', 'staging', 'production env']),
        ('config',   ['.env', 'env var', 'dotenv', 'environment variable', 'configuração', 'settings']),
        # Catch-all for error/fix patterns (lowest priority)
        ('reliability', ['critical bug', 'regressão', 'bug critico', 'silently', 'null pointer', 'undefined is not']),
    ]

    def _extract_domains(self, text: str) -> List[str]:
        """Extract domain keywords from text.

        Uses ordered domain definitions (most specific → most generic) so that when
        multiple domains match, the more specific one is listed first. The wiki grouper
        uses the first tag, so this determines which concept page a memory lands in.

        Returns list of matched domains (ordered), or ['general'] if none found.
        """
        text_lower = text.lower()
        matched = []

        # Pass 1: ordered keyword matching — preserve specificity order
        for domain, keywords in self._DOMAIN_DEFINITIONS:
            for keyword in keywords:
                if keyword in text_lower:
                    matched.append(domain)
                    break  # Only match each domain once

        if matched:
            return matched

        # Pass 2: infer from conventional commit scope hint, e.g. "feat(api): ..."
        scope_match = re.search(r'\(([a-z0-9_-]+)\)', text_lower)
        if scope_match:
            scope = scope_match.group(1)
            known = {d for d, _ in self._DOMAIN_DEFINITIONS}
            # Normalize known aliases
            aliases = {'deployment': 'deploy', 'db': 'database', 'messaging': 'whatsapp', 'frontend': 'ui', 'backend': 'api'}
            candidate = aliases.get(scope, scope)
            if candidate in known:
                return [candidate]

        return ['general']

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

    # Known package → functional description mapping.
    # Add entries here as new packages appear across projects.
    # Key: package name (lowercase, exact match or prefix match with '/')
    KNOWN_PACKAGES = {
        # WhatsApp
        '@whiskeysockets/baileys': 'WhatsApp Web integration (bot connection)',
        # Database / ORM
        '@prisma/client': 'ORM for SQLite/Postgres database',
        'prisma': 'Prisma CLI (schema migrations)',
        # Next.js / React
        'next': 'Next.js 15 (web admin panel framework)',
        'react': 'React (UI rendering)',
        'react-dom': 'React DOM bindings',
        # State management
        '@tanstack/react-query': 'Server state management (API calls, caching)',
        '@tanstack/react-query-devtools': 'React Query devtools (development only)',
        # UI components
        '@radix-ui/react-alert-dialog': 'Radix UI — accessible alert dialogs',
        '@radix-ui/react-dialog': 'Radix UI — accessible modal dialogs',
        '@radix-ui/react-dropdown-menu': 'Radix UI — dropdown menus',
        '@radix-ui/react-label': 'Radix UI — form labels',
        '@radix-ui/react-select': 'Radix UI — select inputs',
        '@radix-ui/react-separator': 'Radix UI — visual separators',
        '@radix-ui/react-slot': 'Radix UI — slot composition primitive',
        '@radix-ui/react-switch': 'Radix UI — toggle switches',
        '@radix-ui/react-tooltip': 'Radix UI — tooltips',
        # Drag-and-drop
        '@dnd-kit/core': 'Drag-and-drop core (sortable lists)',
        '@dnd-kit/sortable': 'Drag-and-drop sortable preset',
        '@dnd-kit/utilities': 'Drag-and-drop utilities',
        # Styling
        'tailwind-merge': 'Tailwind CSS class merging utility',
        'tailwindcss': 'Tailwind CSS framework',
        'class-variance-authority': 'CVA — variant-based component styling',
        'clsx': 'Conditional CSS class helper',
        'lucide-react': 'Lucide icon library for React',
        # HTTP / API
        'axios': 'HTTP client for API requests',
        'express': 'Express.js — Node.js HTTP server',
        'cors': 'CORS middleware for Express',
        # Auth
        'bcryptjs': 'Password hashing (bcrypt)',
        'jsonwebtoken': 'JWT token generation/verification',
        # TypeScript / Build
        'typescript': 'TypeScript compiler',
        '@types/node': 'Node.js type definitions',
        '@types/react': 'React type definitions',
        # Testing
        'jest': 'Jest test runner',
        'vitest': 'Vitest test runner (Vite-based)',
        # Date handling
        'date-fns': 'Date utility library',
        # Misc
        'zod': 'Schema validation (TypeScript-first)',
        'dotenv': 'Environment variable loader (.env)',
        'uuid': 'UUID generation',
        'sharp': 'Image processing (resize, convert)',
        'qrcode': 'QR code generation',
    }

    def _describe_package(self, name: str) -> str:
        """Return functional description for a package, or the name itself as fallback."""
        # Exact match
        if name in self.KNOWN_PACKAGES:
            return self.KNOWN_PACKAGES[name]
        # Prefix match for scoped packages (e.g., @radix-ui/react-*)
        for known_pkg, desc in self.KNOWN_PACKAGES.items():
            if name.startswith(known_pkg + '/') or known_pkg.startswith(name + '/'):
                return desc
        return name  # Unknown package: use its name as-is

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
            # Build descriptive lines: "package — description" or just "package"
            described_lines = []
            for dep in deps_list:
                desc = self._describe_package(dep)
                if desc != dep:
                    described_lines.append(f"- **{dep}** — {desc}")
                else:
                    described_lines.append(f"- {dep}")
            content = "Key dependencies:\n" + '\n'.join(described_lines)
            memory = Memory(
                type='technology',
                title='Tech Stack (Node.js dependencies)',
                content=content,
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
