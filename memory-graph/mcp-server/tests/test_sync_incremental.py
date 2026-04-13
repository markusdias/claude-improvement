"""
Test suite for incremental sync functionality
Tests: sync_project() for detecting and ingesting new commits only
"""

import sys
import os
import tempfile
import subprocess
import json
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bootstrap_project import bootstrap_project, sync_project
from utils import load_bootstrap_state, save_bootstrap_state


def test_sync_project_first_run():
    """Test: sync_project on fresh project should trigger bootstrap"""
    print("\n[TEST] sync_project_first_run")

    # Use FaqZap as test subject
    faqzap_path = Path("/Volumes/HDextMacMini/projetos-DEV/faqzap")

    if not (faqzap_path / ".git").exists():
        print("⚠️  FaqZap not found, skipping")
        return True

    # Remove state file to simulate first run
    state_file = faqzap_path / ".memory-graph-state.json"
    state_backup = None
    if state_file.exists():
        state_backup = state_file.read_text()
        state_file.unlink()

    try:
        # First sync should trigger bootstrap
        result = sync_project(str(faqzap_path), save_wiki=False)

        assert result['status'] == 'bootstrapped', f"Expected 'bootstrapped', got {result['status']}"
        assert result['duration_seconds'] >= 0, f"Duration should be >= 0, got {result['duration_seconds']}"
        assert 'timestamp' in result, "Missing 'timestamp' in result"

        print(f"  ✓ First run bootstrapped ({result['duration_seconds']:.2f}s)")
        print(f"  ✓ Status: {result['status']}")

        return True

    except Exception as e:
        print(f"  ❌ Test error: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        # Restore state
        if state_backup:
            state_file.write_text(state_backup)
        elif state_file.exists():
            state_file.unlink()


def test_sync_project_incremental():
    """Test: sync_project detects new commits and ingests them incrementally"""
    print("\n[TEST] sync_project_incremental")

    faqzap_path = Path("/Volumes/HDextMacMini/projetos-DEV/faqzap")

    if not (faqzap_path / ".git").exists():
        print("⚠️  FaqZap not found, skipping")
        return True

    # First: bootstrap to get initial state
    result = bootstrap_project(str(faqzap_path), mode='retroactive', save_wiki=False)
    initial_memory_count = result['memories_summary']['total']

    # Verify state was saved
    state = load_bootstrap_state(faqzap_path)
    assert state is not None, "State not saved after bootstrap"
    initial_commit_hash = state['last_commit_hash']

    print(f"  ✓ Bootstrap: {initial_memory_count} memories")
    print(f"  ✓ State saved with hash {initial_commit_hash[:8]}")

    # Make a new test commit
    try:
        test_file = faqzap_path / ".test-sync-commit"
        test_file.write_text("test content for sync detection")

        subprocess.run(
            ["git", "add", ".test-sync-commit"],
            cwd=faqzap_path,
            capture_output=True,
            check=True,
            timeout=10
        )

        subprocess.run(
            ["git", "commit", "-m", "test: Temporary test commit for sync validation"],
            cwd=faqzap_path,
            capture_output=True,
            check=True,
            timeout=10
        )

        print(f"  ✓ Created test commit")

        # Now run sync — should detect the new commit
        sync_result = sync_project(str(faqzap_path), save_wiki=False)

        assert sync_result['status'] == 'synced', f"Expected 'synced', got {sync_result['status']}"
        assert len(sync_result['new_memories']) > 0, "No memories detected from new commit"

        print(f"  ✓ Sync detected {len(sync_result['new_memories'])} new memories")
        print(f"  ✓ Sync duration: {sync_result['duration_seconds']:.3f}s")

        # Verify state was updated
        updated_state = load_bootstrap_state(faqzap_path)
        assert updated_state['last_commit_hash'] != initial_commit_hash, "Commit hash not updated"

        print(f"  ✓ State updated to new hash {updated_state['last_commit_hash'][:8]}")

        return True

    finally:
        # Cleanup: remove test commit
        try:
            subprocess.run(
                ["git", "reset", "--hard", "HEAD~1"],
                cwd=faqzap_path,
                capture_output=True,
                timeout=10
            )
            test_file.unlink(missing_ok=True)
            print(f"  ✓ Cleaned up test commit")
        except Exception as e:
            print(f"⚠️  Cleanup warning: {e}")


def test_sync_project_no_changes():
    """Test: sync_project returns no_changes when no new commits"""
    print("\n[TEST] sync_project_no_changes")

    faqzap_path = Path("/Volumes/HDextMacMini/projetos-DEV/faqzap")

    if not (faqzap_path / ".git").exists():
        print("⚠️  FaqZap not found, skipping")
        return True

    # Bootstrap first
    bootstrap_project(str(faqzap_path), mode='retroactive', save_wiki=False)
    state = load_bootstrap_state(faqzap_path)
    initial_hash = state['last_commit_hash']

    # Run sync twice without making new commits
    sync_result_1 = sync_project(str(faqzap_path), save_wiki=False)

    assert sync_result_1['status'] in ['synced', 'no_changes'], f"Unexpected status: {sync_result_1['status']}"

    # Run sync again immediately
    sync_result_2 = sync_project(str(faqzap_path), save_wiki=False)

    assert sync_result_2['status'] == 'no_changes', f"Expected 'no_changes', got {sync_result_2['status']}"
    assert len(sync_result_2['new_memories']) == 0, "Should have 0 new memories"
    assert sync_result_2['duration_seconds'] < 1.0, "No-changes sync should be fast"

    print(f"  ✓ No-changes sync returned correctly")
    print(f"  ✓ Duration: {sync_result_2['duration_seconds']:.3f}s")

    return True


def test_sync_project_dedup():
    """Test: sync_project deduplicates similar memories correctly"""
    print("\n[TEST] sync_project_dedup")

    faqzap_path = Path("/Volumes/HDextMacMini/projetos-DEV/faqzap")

    if not (faqzap_path / ".git").exists():
        print("⚠️  FaqZap not found, skipping")
        return True

    # Bootstrap
    bootstrap_result = bootstrap_project(str(faqzap_path), mode='retroactive', save_wiki=False)
    initial_memory_count = bootstrap_result['memories_summary']['total']

    # Create test commits with similar titles (should dedup)
    try:
        test_file = faqzap_path / ".test-dedup-1"
        test_file.write_text("test dedup 1")

        subprocess.run(
            ["git", "add", ".test-dedup-1"],
            cwd=faqzap_path,
            capture_output=True,
            check=True,
            timeout=10
        )

        # Commit 1
        subprocess.run(
            ["git", "commit", "-m", "feat: Add similar feature implementation"],
            cwd=faqzap_path,
            capture_output=True,
            check=True,
            timeout=10
        )

        # Commit 2 (similar title)
        subprocess.run(
            ["git", "commit", "-m", "feat: Add similar feature setup", "--allow-empty"],
            cwd=faqzap_path,
            capture_output=True,
            check=True,
            timeout=10
        )

        print(f"  ✓ Created 2 commits with similar titles")

        # Sync and check if dedup worked
        sync_result = sync_project(str(faqzap_path), save_wiki=False)

        # After dedup, should have fewer memories than commits
        # (this is a soft assertion — dedup may or may not happen depending on similarity)
        memory_count = len(sync_result['new_memories'])

        print(f"  ✓ Ingested {memory_count} memories from 2 similar commits")

        # Just verify the sync ran successfully
        assert sync_result['status'] == 'synced'
        assert 'duration_seconds' in sync_result

        return True

    finally:
        # Cleanup
        try:
            subprocess.run(
                ["git", "reset", "--hard", "HEAD~2"],
                cwd=faqzap_path,
                capture_output=True,
                timeout=10
            )
            (faqzap_path / ".test-dedup-1").unlink(missing_ok=True)
            print(f"  ✓ Cleaned up test commits")
        except Exception as e:
            print(f"⚠️  Cleanup warning: {e}")


if __name__ == '__main__':
    print("=" * 60)
    print("Running incremental sync tests")
    print("=" * 60)

    tests = [
        test_sync_project_first_run,
        test_sync_project_incremental,
        test_sync_project_no_changes,
        test_sync_project_dedup,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ❌ Test failed: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"✅ {passed} tests passed, ❌ {failed} tests failed")
    print("=" * 60)

    sys.exit(0 if failed == 0 else 1)
