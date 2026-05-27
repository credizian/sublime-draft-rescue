#!/usr/bin/env python3
"""
Quick statistics dashboard for draft reconciliation status.
Run this anytime to see current state and progress.
"""

import os
import json
from collections import Counter, defaultdict

ANALYSIS_FILE = 'analysis_results.json'
RAW_DIR = 'raw_drafts'
CLEAN_DIR = 'clean_drafts'

def load_analysis():
    if os.path.exists(ANALYSIS_FILE):
        with open(ANALYSIS_FILE, 'r') as f:
            return json.load(f)
    return {}

def get_file_size(path):
    """Get file size in KB"""
    try:
        return os.path.getsize(path) / 1024
    except:
        return 0

def print_section(title):
    """Print section header"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def main():
    analysis = load_analysis()

    # Header
    print("\n" + "█"*70)
    print("  📊 SUBLIME TEXT DRAFT RECONCILIATION - STATUS DASHBOARD")
    print("█"*70)

    # Overall Stats
    print_section("OVERALL STATISTICS")

    total_raw = len([f for f in os.listdir(RAW_DIR) if not f.startswith('.')])
    total_analyzed = len(analysis)
    pct_analyzed = (total_analyzed / total_raw * 100) if total_raw > 0 else 0

    print(f"  Total drafts extracted:     {total_raw:>6}")
    print(f"  Successfully analyzed:      {total_analyzed:>6} ({pct_analyzed:.1f}%)")
    print(f"  Pending analysis:           {total_raw - total_analyzed:>6}")

    # Category Breakdown
    print_section("CATEGORY BREAKDOWN")

    categories = Counter(meta.get('category', 'Unknown') for meta in analysis.values())

    print(f"  {'Category':<20} {'Count':<8} {'Percentage':<12} {'Bar'}")
    print(f"  {'-'*20} {'-'*8} {'-'*12} {'-'*30}")

    for category, count in categories.most_common():
        pct = (count / total_analyzed * 100) if total_analyzed > 0 else 0
        bar = '█' * int(pct / 2)  # Scale to 50 chars max
        print(f"  {category:<20} {count:<8} {pct:>5.1f}%       {bar}")

    # Importance Distribution
    print_section("IMPORTANCE DISTRIBUTION")

    importance_counts = Counter(meta.get('importance', 0) for meta in analysis.values())

    print(f"  {'Level':<12} {'Count':<8} {'Percentage':<12} {'Meaning'}")
    print(f"  {'-'*12} {'-'*8} {'-'*12} {'-'*30}")

    importance_labels = {
        5: 'Critical (must keep)',
        4: 'Important (review)',
        3: 'Useful (maybe keep)',
        2: 'Low value (consider delete)',
        1: 'Trash (delete)',
        0: 'Unscored'
    }

    for level in [5, 4, 3, 2, 1, 0]:
        count = importance_counts.get(level, 0)
        pct = (count / total_analyzed * 100) if total_analyzed > 0 else 0
        label = importance_labels.get(level, 'Unknown')
        print(f"  {level} ⭐{' '*(10-len(str(level)))} {count:<8} {pct:>5.1f}%       {label}")

    # Analysis Method
    print_section("ANALYSIS METHOD")

    methods = Counter(meta.get('method', 'unknown') for meta in analysis.values())

    method_labels = {
        'batch_ai': 'Batch AI (Ollama)',
        'ai': 'Single AI',
        'heuristic': 'Pattern matching',
        'fail': 'Failed analysis',
        'unknown': 'Unknown'
    }

    for method, count in methods.most_common():
        pct = (count / total_analyzed * 100) if total_analyzed > 0 else 0
        label = method_labels.get(method, method)
        print(f"  {label:<30} {count:>4} files ({pct:>5.1f}%)")

    # Subcategories (if exists)
    subcats = [meta.get('subcategory') for meta in analysis.values() if meta.get('subcategory')]
    if subcats:
        print_section("NOTE SUBCATEGORIES")

        subcat_counts = Counter(subcats)

        for subcat, count in subcat_counts.most_common(10):  # Top 10
            pct = (count / len(subcats) * 100) if len(subcats) > 0 else 0
            print(f"  {subcat.replace('_', ' '):<30} {count:>4} ({pct:>5.1f}%)")

        if len(subcat_counts) > 10:
            print(f"  ... and {len(subcat_counts) - 10} more")

    # Generic Filenames (needs attention)
    print_section("FILES NEEDING ATTENTION")

    generic_patterns = ['draft_', 'Config_draft_', 'Snippet_draft_', 'Note_draft_']
    generic_files = []

    for filename, meta in analysis.items():
        suggested = meta.get('suggested_filename', filename)
        if any(pattern in suggested for pattern in generic_patterns):
            generic_files.append((filename, meta.get('category', 'Unknown')))

    if generic_files:
        print(f"  ⚠️  Files with generic names: {len(generic_files)}")
        print(f"  These likely need AI re-analysis for better naming\n")
        for f, cat in generic_files[:5]:
            print(f"    - {f} ({cat})")
        if len(generic_files) > 5:
            print(f"    ... and {len(generic_files) - 5} more")
    else:
        print(f"  ✅ All files have descriptive names!")

    # Trash Candidates
    trash_candidates = [
        (filename, meta)
        for filename, meta in analysis.items()
        if meta.get('importance', 3) <= 1 or meta.get('category') == 'Trash'
    ]

    print(f"\n  🗑️  Trash candidates: {len(trash_candidates)}")
    if trash_candidates:
        total_size = sum(get_file_size(os.path.join(RAW_DIR, f)) for f, _ in trash_candidates)
        print(f"  Total size: {total_size:.1f} KB")

    # Storage Stats
    print_section("STORAGE STATISTICS")

    raw_size = sum(
        get_file_size(os.path.join(RAW_DIR, f))
        for f in os.listdir(RAW_DIR)
        if not f.startswith('.')
    )

    if os.path.exists(CLEAN_DIR):
        clean_size = sum(
            get_file_size(os.path.join(root, f))
            for root, _, files in os.walk(CLEAN_DIR)
            for f in files
        )
    else:
        clean_size = 0

    print(f"  Raw drafts size:     {raw_size:>8.1f} KB")
    print(f"  Clean drafts size:   {clean_size:>8.1f} KB")
    print(f"  Analysis metadata:   {get_file_size(ANALYSIS_FILE):>8.1f} KB")

    # Recommendations
    print_section("NEXT STEPS")

    steps = []

    if total_analyzed < total_raw:
        steps.append(f"  [ ] Analyze {total_raw - total_analyzed} remaining files: python3 batch_analyze.py")

    if generic_files:
        steps.append(f"  [ ] Re-analyze {len(generic_files)} files with generic names")

    if trash_candidates:
        steps.append(f"  [ ] Review {len(trash_candidates)} trash candidates")

    steps.append(f"  [ ] Run duplicate detection: python3 find_duplicates.py")
    steps.append(f"  [ ] Run enhanced trash scan: python3 smart_trash_detector.py")
    steps.append(f"  [ ] Recategorize notes: python3 recategorize_notes.py")
    steps.append(f"  [ ] Start interactive review: python3 interactive_review.py")

    for step in steps:
        print(step)

    # Footer
    print("\n" + "█"*70)
    print("  📌 See ACTION_CHECKLIST.md for full cleanup workflow")
    print("█"*70 + "\n")

if __name__ == "__main__":
    main()
