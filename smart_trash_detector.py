#!/usr/bin/env python3
"""
Enhanced trash detection with pattern matching and content analysis.
Identifies files that are safe to delete with high confidence.
"""

import os
import json
import re
from datetime import datetime

ANALYSIS_FILE = 'analysis_results.json'
RAW_DIR = 'raw_drafts'

# Deletion confidence levels
CONFIDENCE_HIGH = "HIGH"      # >95% sure - auto-delete recommended
CONFIDENCE_MEDIUM = "MEDIUM"  # 70-95% sure - review recommended
CONFIDENCE_LOW = "LOW"        # <70% sure - keep unless verified

def load_analysis():
    with open(ANALYSIS_FILE, 'r') as f:
        return json.load(f)

def get_file_content(filename):
    path = os.path.join(RAW_DIR, filename)
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except:
        return ""

def analyze_trash_confidence(filename, metadata, content):
    """
    Determine deletion confidence based on multiple heuristics.
    Returns (confidence_level, reason)
    """

    reasons = []
    content_lower = content.lower()
    summary = metadata.get('summary', '').lower()
    importance = metadata.get('importance', 3)

    # Rule 1: Already marked as low importance
    if importance <= 1:
        reasons.append("Importance score ≤1")

    # Rule 2: Empty or near-empty content
    if len(content.strip()) < 10:
        return CONFIDENCE_HIGH, "Empty or trivial content (<10 chars)"

    # Rule 3: Just an ID, number, or code
    if re.match(r'^[\w\-]{8,50}$', content.strip()):
        return CONFIDENCE_HIGH, "Single identifier/tracking number"

    # Rule 4: Expired credentials (old dates in filename/summary)
    old_year_patterns = ['2018', '2019', '2020', '2021', '2022']
    if any(year in filename or year in summary for year in old_year_patterns):
        if any(word in content_lower for word in ['credential', 'token', 'password', 'key', 'secret']):
            reasons.append("Likely expired credentials (old date)")

    # Rule 5: Test/sample data indicators
    test_indicators = ['test', 'sample', 'example', 'dummy', 'mock', 'placeholder']
    if any(word in content_lower[:200] for word in test_indicators):
        if any(word in summary for word in ['test', 'sample', 'example']):
            reasons.append("Test/sample data")

    # Rule 6: Just URLs or links
    lines = content.strip().split('\n')
    url_pattern = r'https?://'
    if len(lines) <= 5 and all(re.search(url_pattern, line) or len(line.strip()) == 0 for line in lines):
        return CONFIDENCE_MEDIUM, "Only contains URLs/links"

    # Rule 7: Duplicative content (filename suggests duplicate)
    if '_draft_' in filename and re.search(r'draft_\d{3}', filename):
        if 'valid json' in summary or 'code structure' in summary:
            reasons.append("Generic auto-generated name with no context")

    # Rule 8: Personal/diary entries (low work value)
    diary_keywords = ['therapy', 'reflection', 'emotional', 'diary', 'personal']
    if any(word in summary for word in diary_keywords) and importance <= 2:
        reasons.append("Personal reflection/diary (low work value)")

    # Rule 9: Random notes with trivial content
    trivial_patterns = [
        (r'^\d{1,3}$', "Just a number"),  # Single number
        (r'^[A-Z]{2,5}$', "Just an acronym"),  # Short acronym
        (r'^\d{4}-\d{2}-\d{2}$', "Just a date"),  # ISO date
    ]
    for pattern, desc in trivial_patterns:
        if re.match(pattern, content.strip()):
            return CONFIDENCE_HIGH, desc

    # Rule 10: Contact lists (you have many - keep only latest/best)
    if 'contact' in filename.lower() and 'list' in summary:
        reasons.append("Duplicate contact list (consolidate)")

    # Rule 11: Temporary API keys/tokens (look for 'temp', 'test', or short validity)
    if any(word in content_lower for word in ['temp', 'temporary', 'test api']):
        if any(word in content_lower for word in ['key', 'token', 'secret']):
            return CONFIDENCE_HIGH, "Temporary/test API key"

    # Decision logic
    if len(reasons) >= 3:
        return CONFIDENCE_HIGH, "; ".join(reasons[:3])
    elif len(reasons) >= 2:
        return CONFIDENCE_MEDIUM, "; ".join(reasons)
    elif len(reasons) == 1:
        return CONFIDENCE_LOW, reasons[0]
    else:
        return None, None  # Keep

def generate_enhanced_trash_report():
    """Create detailed trash recommendations"""

    analysis = load_analysis()

    trash_items = {
        CONFIDENCE_HIGH: [],
        CONFIDENCE_MEDIUM: [],
        CONFIDENCE_LOW: []
    }

    for filename, metadata in analysis.items():
        content = get_file_content(filename)
        confidence, reason = analyze_trash_confidence(filename, metadata, content)

        if confidence:
            trash_items[confidence].append({
                'filename': filename,
                'category': metadata.get('category', 'Unknown'),
                'summary': metadata.get('summary', 'N/A'),
                'importance': metadata.get('importance', 0),
                'reason': reason
            })

    # Generate report
    report = [
        "# Enhanced Trash Detection Report",
        "",
        f"**Analysis Date**: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "## Summary",
        f"- **HIGH confidence deletions**: {len(trash_items[CONFIDENCE_HIGH])} files",
        f"- **MEDIUM confidence deletions**: {len(trash_items[CONFIDENCE_MEDIUM])} files",
        f"- **LOW confidence deletions**: {len(trash_items[CONFIDENCE_LOW])} files",
        f"- **Total recommended for deletion**: {sum(len(v) for v in trash_items.values())} files",
        "",
        "---",
        ""
    ]

    for confidence in [CONFIDENCE_HIGH, CONFIDENCE_MEDIUM, CONFIDENCE_LOW]:
        items = trash_items[confidence]
        if not items:
            continue

        report.append(f"## {confidence} Confidence Deletions ({len(items)} files)")
        report.append("")

        if confidence == CONFIDENCE_HIGH:
            report.append("**Recommendation**: Safe to delete immediately")
        elif confidence == CONFIDENCE_MEDIUM:
            report.append("**Recommendation**: Quick review, then delete")
        else:
            report.append("**Recommendation**: Manual verification required")

        report.append("")
        report.append("| Filename | Category | Summary | Importance | Reason |")
        report.append("|----------|----------|---------|------------|--------|")

        for item in sorted(items, key=lambda x: x['importance']):
            report.append(
                f"| `{item['filename']}` | {item['category']} | {item['summary']} | "
                f"{item['importance']} | {item['reason']} |"
            )

        report.append("")
        report.append("---")
        report.append("")

    # Save report
    with open('enhanced_trash_report.md', 'w') as f:
        f.write('\n'.join(report))

    print(f"\n✅ Enhanced trash report saved to enhanced_trash_report.md")
    print(f"\n📊 Deletion candidates:")
    print(f"   HIGH:   {len(trash_items[CONFIDENCE_HIGH])} files")
    print(f"   MEDIUM: {len(trash_items[CONFIDENCE_MEDIUM])} files")
    print(f"   LOW:    {len(trash_items[CONFIDENCE_LOW])} files")
    print(f"   TOTAL:  {sum(len(v) for v in trash_items.values())} files")

if __name__ == "__main__":
    print("🗑️  Running enhanced trash detection...")
    generate_enhanced_trash_report()
