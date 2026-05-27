#!/usr/bin/env python3
"""
Find semantic duplicates using similarity scoring.
Helps identify files that should be merged or deleted.
"""

import os
import json
from difflib import SequenceMatcher
from collections import defaultdict

ANALYSIS_FILE = 'analysis_results.json'
RAW_DIR = 'raw_drafts'
SIMILARITY_THRESHOLD = 0.85  # 85% similar = likely duplicate

def load_analysis():
    with open(ANALYSIS_FILE, 'r') as f:
        return json.load(f)

def get_file_content(filename):
    """Read file content for comparison"""
    path = os.path.join(RAW_DIR, filename)
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except:
        return ""

def similarity_ratio(content1, content2):
    """Calculate similarity between two strings"""
    return SequenceMatcher(None, content1, content2).ratio()

def find_duplicates():
    analysis = load_analysis()

    # Group by category first (only compare within same category)
    by_category = defaultdict(list)
    for filename, meta in analysis.items():
        category = meta.get('category', 'Unsorted')
        by_category[category].append(filename)

    duplicate_groups = []

    for category, files in by_category.items():
        print(f"\nScanning {category} ({len(files)} files)...")

        # Load all content once
        content_cache = {f: get_file_content(f) for f in files}

        # Compare each pair
        checked = set()
        for i, file1 in enumerate(files):
            if file1 in checked:
                continue

            group = [file1]
            content1 = content_cache[file1]

            for file2 in files[i+1:]:
                if file2 in checked:
                    continue

                content2 = content_cache[file2]
                similarity = similarity_ratio(content1, content2)

                if similarity >= SIMILARITY_THRESHOLD:
                    group.append(file2)
                    checked.add(file2)

            if len(group) > 1:
                # Found duplicates
                duplicate_groups.append({
                    'category': category,
                    'files': group,
                    'summaries': [analysis[f].get('summary', 'N/A') for f in group],
                    'importance': [analysis[f].get('importance', 0) for f in group]
                })
                checked.add(file1)

    return duplicate_groups

def generate_duplicate_report(duplicate_groups):
    """Create markdown report of duplicates"""

    report = [
        "# Duplicate Files Report",
        "",
        f"**Total duplicate groups found**: {len(duplicate_groups)}",
        "",
        "## Recommendations",
        "",
        "For each group below, consider:",
        "1. Keep the file with highest importance score",
        "2. Merge unique content from others into the keeper",
        "3. Delete the rest",
        "",
        "---",
        ""
    ]

    total_deletable = 0

    for idx, group in enumerate(duplicate_groups, 1):
        report.append(f"### Group {idx}: {group['category']}")
        report.append("")

        # Table of duplicates
        report.append("| File | Summary | Importance | Action |")
        report.append("|------|---------|------------|--------|")

        # Sort by importance (highest first)
        sorted_files = sorted(
            zip(group['files'], group['summaries'], group['importance']),
            key=lambda x: x[2],
            reverse=True
        )

        for i, (file, summary, importance) in enumerate(sorted_files):
            action = "**KEEP**" if i == 0 else "DELETE"
            if action == "DELETE":
                total_deletable += 1
            report.append(f"| `{file}` | {summary} | {importance} | {action} |")

        report.append("")
        report.append("---")
        report.append("")

    report.append(f"\n**Summary**: Keep {len(duplicate_groups)} files, delete {total_deletable} duplicates")

    with open('duplicate_report.md', 'w') as f:
        f.write('\n'.join(report))

    print(f"\n✅ Report saved to duplicate_report.md")
    print(f"📊 Found {len(duplicate_groups)} groups with {total_deletable} deletable duplicates")

if __name__ == "__main__":
    print("🔍 Searching for semantic duplicates...")
    duplicates = find_duplicates()

    if duplicates:
        generate_duplicate_report(duplicates)
    else:
        print("✅ No duplicates found!")
