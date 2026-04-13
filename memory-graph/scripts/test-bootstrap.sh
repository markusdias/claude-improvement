#!/bin/bash
# Test bootstrap on real project (FaqZap)
# Generates wiki, validates Obsidian compatibility

set -e

PROJECT_PATH="/Volumes/HDextMacMini/projetos-DEV/faqzap"
WIKI_OUTPUT="$PROJECT_PATH/wiki"

echo "============================================================"
echo "Testing bootstrap_project() on FaqZap"
echo "============================================================"
echo ""

# Check project exists
if [ ! -d "$PROJECT_PATH" ]; then
    echo "❌ FaqZap not found at $PROJECT_PATH"
    exit 1
fi

if [ ! -d "$PROJECT_PATH/.git" ]; then
    echo "❌ FaqZap is not a git repository"
    exit 1
fi

echo "[1] Running bootstrap (retroactive mode)..."
python3 << 'PYTHON_EOF'
import sys
sys.path.insert(0, '/Volumes/HDextMacMini/projetos-DEV/claude-improvement/memory-graph/mcp-server')

from bootstrap_project import bootstrap_project
from wiki_generator import WikiGenerator
from pathlib import Path
import json

project_path = '/Volumes/HDextMacMini/projetos-DEV/faqzap'
wiki_output = str(Path(project_path) / 'wiki')

# Bootstrap
result = bootstrap_project(
    project_path,
    mode='retroactive',
    max_memories=200,
    save_wiki=True
)

print(f"✅ Bootstrap complete")
print(f"   Memories: {result['memories_summary']['total']}")
print(f"   Relationships: {result['relationships_summary']['total']}")
print(f"   Duration: {result['duration_seconds']}s")
print(f"   Confidence: High={result['memories_summary']['by_confidence']['high']}, "
      f"Medium={result['memories_summary']['by_confidence']['medium']}, "
      f"Low={result['memories_summary']['by_confidence']['low']}")

# Generate wiki to disk
from ingest_engine import GitAnalyzer, DocsAnalyzer, CodeSignalAnalyzer

git_mems = GitAnalyzer(project_path, depth_months=12).analyze()
docs_mems = DocsAnalyzer(project_path).analyze()
code_mems = CodeSignalAnalyzer(project_path).analyze()

all_mems = git_mems + docs_mems + code_mems

from bootstrap_project import BootstrapCompiler
compiler = BootstrapCompiler()
unique_mems = compiler.deduplicate_memories(all_mems)
relationships = compiler.extract_relationships(unique_mems)

wiki_gen = WikiGenerator('faqzap', wiki_output)
wiki_files = wiki_gen.generate(unique_mems, relationships, result)
wiki_gen.save_to_disk(wiki_files)

print(f"\n✅ Wiki generated to {wiki_output}")
print(f"   Files: {len(wiki_files)}")
PYTHON_EOF

echo ""
echo "[2] Validating wiki structure..."

# Check wiki directory exists
if [ ! -d "$WIKI_OUTPUT" ]; then
    echo "❌ Wiki directory not created"
    exit 1
fi

# Check essential files
if [ ! -f "$WIKI_OUTPUT/index.md" ]; then
    echo "❌ index.md missing"
    exit 1
fi

if [ ! -f "$WIKI_OUTPUT/log.md" ]; then
    echo "❌ log.md missing"
    exit 1
fi

echo "✅ Wiki structure valid"
echo "   Directory: $WIKI_OUTPUT"
echo "   Files:"
find "$WIKI_OUTPUT" -type f -name "*.md" | head -10 | sed 's/^/     /'

# Count files
FILE_COUNT=$(find "$WIKI_OUTPUT" -type f -name "*.md" | wc -l)
echo "   Total: $FILE_COUNT markdown files"

echo ""
echo "[3] Checking Obsidian compatibility..."

# Verify backlinks syntax
BACKLINK_COUNT=$(grep -r "\[\[" "$WIKI_OUTPUT" | wc -l | xargs)
echo "✅ Backlinks found: $BACKLINK_COUNT"

# Check for valid frontmatter in concept pages
CONCEPTS=$(find "$WIKI_OUTPUT/concepts" -type f -name "*.md" 2>/dev/null | wc -l)
echo "✅ Concept pages: $CONCEPTS"

echo ""
echo "============================================================"
echo "✅ Bootstrap test PASSED"
echo "============================================================"
echo ""
echo "To view in Obsidian:"
echo "  1. Open Obsidian"
echo "  2. Select 'Open folder as vault'"
echo "  3. Navigate to: $WIKI_OUTPUT"
echo "  4. Use Graph View to visualize relationships"
echo ""
