#!/usr/bin/env python3
"""
Interactive review tool for making final keep/delete decisions.
Walks through files by category and lets you mark actions.
"""

import os
import json
import shutil
from datetime import datetime

ANALYSIS_FILE = 'analysis_results.json'
CLEAN_DIR = 'clean_drafts'
DECISIONS_FILE = 'review_decisions.json'

# Action directories
KEEP_DIR = 'final_keep'
ARCHIVE_DIR = 'final_archive'
DELETE_DIR = 'final_delete'

def load_analysis():
    with open(ANALYSIS_FILE, 'r') as f:
        return json.load(f)

def load_decisions():
    """Load previous decisions if they exist"""
    if os.path.exists(DECISIONS_FILE):
        with open(DECISIONS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_decisions(decisions):
    with open(DECISIONS_FILE, 'w') as f:
        json.dump(decisions, f, indent=2)

def get_file_preview(category, filename, max_lines=20):
    """Show preview of file content"""
    path = os.path.join(CLEAN_DIR, category, filename)
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()[:max_lines]
            return ''.join(lines)
    except:
        return "(Could not read file)"

def review_category(category, files_metadata, decisions):
    """Interactively review all files in a category"""

    print(f"\n{'='*80}")
    print(f"REVIEWING CATEGORY: {category}")
    print(f"Total files: {len(files_metadata)}")
    print(f"{'='*80}\n")

    for idx, (filename, metadata) in enumerate(files_metadata.items(), 1):
        # Skip if already reviewed
        if filename in decisions:
            continue

        print(f"\n--- File {idx}/{len(files_metadata)} ---")
        print(f"Filename: {metadata.get('suggested_filename', filename)}")
        print(f"Summary: {metadata.get('summary', 'N/A')}")
        print(f"Importance: {metadata.get('importance', 'N/A')}")
        print(f"Subcategory: {metadata.get('subcategory', 'N/A')}")
        print(f"\n--- PREVIEW ---")
        print(get_file_preview(category, filename))
        print(f"--- END PREVIEW ---\n")

        # Get decision
        while True:
            choice = input(
                "Action? [K]eep / [A]rchive / [D]elete / [S]kip / [Q]uit: "
            ).strip().upper()

            if choice in ['K', 'A', 'D', 'S', 'Q']:
                break
            print("Invalid choice. Please enter K, A, D, S, or Q.")

        if choice == 'Q':
            print("\n⏸️  Pausing review. Progress saved.")
            return False  # Signal to stop

        if choice == 'S':
            continue  # Skip this file

        # Record decision
        action_map = {'K': 'keep', 'A': 'archive', 'D': 'delete'}
        decisions[filename] = {
            'action': action_map[choice],
            'category': category,
            'original_filename': filename,
            'suggested_filename': metadata.get('suggested_filename', filename),
            'reviewed_at': datetime.now().isoformat()
        }

        # Save after each decision
        save_decisions(decisions)

    return True  # Continue to next category

def execute_decisions():
    """Apply all decisions by moving files to final directories"""

    decisions = load_decisions()

    if not decisions:
        print("❌ No decisions found. Run interactive review first.")
        return

    # Create final directories
    for dir_path in [KEEP_DIR, ARCHIVE_DIR, DELETE_DIR]:
        os.makedirs(dir_path, exist_ok=True)

    print(f"\n📦 Executing {len(decisions)} file decisions...")

    stats = {'keep': 0, 'archive': 0, 'delete': 0}

    for filename, decision in decisions.items():
        action = decision['action']
        category = decision['category']
        src = os.path.join(CLEAN_DIR, category, filename)

        # Determine destination
        if action == 'keep':
            dst_dir = KEEP_DIR
        elif action == 'archive':
            dst_dir = ARCHIVE_DIR
        else:  # delete
            dst_dir = DELETE_DIR

        # Create category subdirectory
        category_dir = os.path.join(dst_dir, category)
        os.makedirs(category_dir, exist_ok=True)

        # Use suggested filename
        new_name = decision['suggested_filename']
        dst = os.path.join(category_dir, new_name)

        # Handle collisions
        if os.path.exists(dst):
            base, ext = os.path.splitext(new_name)
            dst = os.path.join(category_dir, f"{base}_{filename}{ext}")

        # Move file
        if os.path.exists(src):
            shutil.copy2(src, dst)
            stats[action] += 1

    print(f"\n✅ Execution complete!")
    print(f"   KEEP: {stats['keep']} files → {KEEP_DIR}/")
    print(f"   ARCHIVE: {stats['archive']} files → {ARCHIVE_DIR}/")
    print(f"   DELETE: {stats['delete']} files → {DELETE_DIR}/")
    print(f"\n💡 Review the DELETE folder before permanently removing files.")

def main():
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == '--execute':
        execute_decisions()
        return

    analysis = load_analysis()
    decisions = load_decisions()

    # Group by category
    by_category = {}
    for filename, metadata in analysis.items():
        category = metadata.get('category', 'Unsorted')
        if category not in by_category:
            by_category[category] = {}
        by_category[category][filename] = metadata

    # Review priority order
    priority_order = [
        'Config',  # Review credentials first (security)
        'Note',    # Business notes
        'Snippet', # Code snippets
        'Log',     # Logs
        'Trash_Candidates',  # Pre-flagged trash
    ]

    print("🔍 INTERACTIVE FILE REVIEW")
    print("=" * 80)
    print(f"Total files to review: {len(analysis)}")
    print(f"Already reviewed: {len(decisions)}")
    print(f"Remaining: {len(analysis) - len(decisions)}")
    print("\nCategories:")
    for cat, files in sorted(by_category.items(), key=lambda x: -len(x[1])):
        print(f"  - {cat}: {len(files)} files")

    print("\n" + "=" * 80)
    input("Press Enter to start review...")

    # Review each category
    for category in priority_order:
        if category not in by_category:
            continue

        files = by_category[category]
        should_continue = review_category(category, files, decisions)

        if not should_continue:
            break

    # Final summary
    print("\n" + "=" * 80)
    print("REVIEW COMPLETE")
    print("=" * 80)
    print(f"\nDecisions made: {len(decisions)}/{len(analysis)}")

    action_counts = {}
    for dec in decisions.values():
        action = dec['action']
        action_counts[action] = action_counts.get(action, 0) + 1

    for action, count in action_counts.items():
        print(f"  {action.upper()}: {count} files")

    print(f"\nRun with --execute flag to apply decisions:")
    print(f"  python3 interactive_review.py --execute")

if __name__ == "__main__":
    main()
