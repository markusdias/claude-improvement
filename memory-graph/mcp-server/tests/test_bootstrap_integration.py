"""
Integration test: Full bootstrap pipeline (ingest → compile → wiki)
Tests against real project (FaqZap)
"""

import sys
import tempfile
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from bootstrap_project import bootstrap_project
from wiki_generator import WikiGenerator


def test_bootstrap_faqzap_retroactive():
    """Test full bootstrap on FaqZap project (retroactive mode)"""

    project_path = Path('/Volumes/HDextMacMini/projetos-DEV/faqzap')

    assert project_path.exists(), f"FaqZap not found at {project_path}"
    assert (project_path / '.git').exists(), "FaqZap is not a git repo"

    # Run bootstrap
    result = bootstrap_project(
        str(project_path),
        mode='retroactive',
        max_memories=200,
        save_wiki=True
    )

    # Assertions
    assert result['status'] == 'success', f"Bootstrap failed: {result}"
    assert result['memories_summary']['total'] > 0, "No memories created"
    assert result['memories_summary']['total'] <= 200, "Memory cap exceeded"
    assert result['relationships_summary']['total'] >= 0, "Relationship count invalid"
    assert result['duration_seconds'] < 30, f"Bootstrap too slow: {result['duration_seconds']}s"

    # Check memory distribution
    assert result['memories_summary']['by_confidence']['high'] > 0, "No high-confidence memories"
    assert sum(result['memories_summary']['by_confidence'].values()) == result['memories_summary']['total']

    print(f"✅ Bootstrap test passed")
    print(f"  - {result['memories_summary']['total']} memories created")
    print(f"  - {result['relationships_summary']['total']} relationships")
    print(f"  - Duration: {result['duration_seconds']}s")
    print(f"  - Confidence: High={result['memories_summary']['by_confidence']['high']}, "
          f"Medium={result['memories_summary']['by_confidence']['medium']}")

    return True


def test_wiki_generation():
    """Test wiki markdown generation"""

    from ingest_engine import GitAnalyzer, DocsAnalyzer, CodeSignalAnalyzer
    from bootstrap_project import BootstrapCompiler

    project_path = Path('/Volumes/HDextMacMini/projetos-DEV/faqzap')

    if not project_path.exists():
        print("⚠️  FaqZap not found, skipping wiki test")
        return True

    # Ingest
    git_mems = GitAnalyzer(str(project_path), depth_months=3).analyze()
    docs_mems = DocsAnalyzer(str(project_path)).analyze()
    code_mems = CodeSignalAnalyzer(str(project_path)).analyze()

    all_mems = git_mems + docs_mems + code_mems

    if not all_mems:
        print("⚠️  No memories extracted, skipping wiki test")
        return True

    # Compile
    compiler = BootstrapCompiler()
    unique_mems = compiler.deduplicate_memories(all_mems)
    relationships = compiler.extract_relationships(unique_mems)

    # Generate wiki (in temporary directory)
    with tempfile.TemporaryDirectory() as tmpdir:
        wiki_gen = WikiGenerator('faqzap', tmpdir)

        wiki_files = wiki_gen.generate(
            unique_mems,
            relationships,
            {'duration_seconds': 5.0}
        )

        # Assertions
        assert 'index.md' in wiki_files, "Missing index.md"
        assert 'log.md' in wiki_files, "Missing log.md"
        assert len(wiki_files) > 2, f"Not enough wiki files: {len(wiki_files)}"

        # Check file content
        index_content = wiki_files['index.md']
        assert 'By Domain' in index_content, "Index missing 'By Domain' section"
        assert 'Confidence Distribution' in index_content, "Index missing confidence section"

        # Check concept pages exist
        concept_pages = [f for f in wiki_files.keys() if f.startswith('concepts/')]
        assert len(concept_pages) > 0, "No concept pages generated"

        print(f"✅ Wiki generation test passed")
        print(f"  - {len(wiki_files)} files generated")
        print(f"  - {len(concept_pages)} concept pages")
        print(f"  - index.md size: {len(index_content)} bytes")

    return True


def test_memory_by_source():
    """Verify memories are extracted from all sources"""

    project_path = Path('/Volumes/HDextMacMini/projetos-DEV/faqzap')

    if not project_path.exists():
        print("⚠️  FaqZap not found, skipping source test")
        return True

    from ingest_engine import GitAnalyzer, DocsAnalyzer, CodeSignalAnalyzer

    git_mems = GitAnalyzer(str(project_path), depth_months=3).analyze()
    docs_mems = DocsAnalyzer(str(project_path)).analyze()
    code_mems = CodeSignalAnalyzer(str(project_path)).analyze()

    assert len(git_mems) > 0, "No git memories extracted"
    assert len(docs_mems) > 0, "No docs memories extracted"
    # code_mems may be 0 or more (less critical)

    print(f"✅ Memory extraction test passed")
    print(f"  - Git: {len(git_mems)} memories")
    print(f"  - Docs: {len(docs_mems)} memories")
    print(f"  - Code: {len(code_mems)} memories")

    return True


if __name__ == '__main__':
    print("="*60)
    print("Running integration tests for bootstrap_project")
    print("="*60)

    try:
        test_memory_by_source()
        test_bootstrap_faqzap_retroactive()
        test_wiki_generation()

        print("\n" + "="*60)
        print("✅ All tests passed!")
        print("="*60)

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
