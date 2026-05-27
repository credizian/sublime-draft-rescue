#!/usr/bin/env python3
"""
Refine the 'Note' category into meaningful subcategories.
Helps prioritize which notes to save vs archive.
"""

import os
import json
import re
from collections import defaultdict

ANALYSIS_FILE = 'analysis_results.json'
RAW_DIR = 'raw_drafts'

# Subcategory keywords
SUBCATEGORIES = {
    'Email_Draft': ['email', 'draft email', 'follow-up', 'outreach', 'message to'],
    'Business_Plan': ['roadmap', 'strategy', 'pitch', 'proposal', 'plan', 'priorities'],
    'Documentation': ['guide', 'overview', 'setup', 'steps', 'workflow', 'tutorial'],
    'Personal': ['therapy', 'reflection', 'diary', 'emotions', 'ishita', 'kritika', 'personal'],
    'Contact_Info': ['contact', 'email list', 'phone', 'contacts'],
    'Research_Links': ['links', 'resources', 'urls', 'references'],
    'Meeting_Notes': ['meeting', 'notes on', 'discussion', 'questions list'],
    'Client_Work': ['client', 'customer', 'user', 'feedback', 'complaint'],
    'Finance': ['tax', 'expense', 'pricing', 'budget', 'finance', 'payment'],
    'Product_Ideas': ['feature', 'idea', 'concept', 'app idea'],
}

def load_analysis():
    with open(ANALYSIS_FILE, 'r') as f:
        return json.load(f)

def get_file_content(filename):
    path = os.path.join(RAW_DIR, filename)
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()[:1000]  # First 1000 chars
    except:
        return ""

def categorize_note(filename, metadata, content):
    """Assign subcategory to a Note based on content analysis"""

    summary = metadata.get('summary', '').lower()
    content_lower = content.lower()
    combined = f"{filename} {summary} {content_lower}"

    # Score each subcategory
    scores = {}
    for subcat, keywords in SUBCATEGORIES.items():
        score = sum(1 for keyword in keywords if keyword in combined)
        if score > 0:
            scores[subcat] = score

    if not scores:
        return 'Note_General'

    # Return highest scoring subcategory
    return max(scores.items(), key=lambda x: x[1])[0]

def recategorize_notes():
    """Recategorize all 'Note' files into subcategories"""

    analysis = load_analysis()

    # Find all Note files
    note_files = {
        filename: metadata
        for filename, metadata in analysis.items()
        if metadata.get('category') == 'Note'
    }

    print(f"📝 Found {len(note_files)} Note files to recategorize")

    # Recategorize
    recategorized = defaultdict(list)

    for filename, metadata in note_files.items():
        content = get_file_content(filename)
        subcat = categorize_note(filename, metadata, content)

        recategorized[subcat].append({
            'filename': filename,
            'summary': metadata.get('summary', 'N/A'),
            'importance': metadata.get('importance', 0),
            'suggested_filename': metadata.get('suggested_filename', filename)
        })

        # Update analysis file
        analysis[filename]['subcategory'] = subcat

    # Save updated analysis
    with open(ANALYSIS_FILE, 'w') as f:
        json.dump(analysis, f, indent=2)

    # Generate report
    report = [
        "# Note Recategorization Report",
        "",
        f"**Total Notes Analyzed**: {len(note_files)}",
        "",
        "## Distribution by Subcategory",
        ""
    ]

    # Sort by count (most to least)
    sorted_subcats = sorted(recategorized.items(), key=lambda x: len(x[1]), reverse=True)

    for subcat, items in sorted_subcats:
        report.append(f"### {subcat.replace('_', ' ')} ({len(items)} files)")
        report.append("")
        report.append("| Filename | Summary | Importance |")
        report.append("|----------|---------|------------|")

        for item in sorted(items, key=lambda x: -x['importance']):
            report.append(
                f"| `{item['suggested_filename']}` | {item['summary']} | {item['importance']} |"
            )

        report.append("")
        report.append("---")
        report.append("")

    # Summary table
    report.append("## Summary Table")
    report.append("")
    report.append("| Subcategory | Count | % of Notes |")
    report.append("|-------------|-------|------------|")

    for subcat, items in sorted_subcats:
        pct = (len(items) / len(note_files)) * 100
        report.append(f"| {subcat.replace('_', ' ')} | {len(items)} | {pct:.1f}% |")

    report.append("")

    # Recommendations
    report.append("## Recommendations")
    report.append("")
    report.append("### High Priority (Review First)")
    report.append("- **Business_Plan**: Strategic documents - archive important ones")
    report.append("- **Documentation**: Keep if still relevant, delete outdated")
    report.append("- **Client_Work**: Review for open issues, archive closed work")
    report.append("")
    report.append("### Medium Priority")
    report.append("- **Email_Draft**: Most can be deleted unless unsent")
    report.append("- **Meeting_Notes**: Archive old ones, keep recent actionable notes")
    report.append("- **Research_Links**: Consolidate into a single bookmark file")
    report.append("")
    report.append("### Low Priority (Consider Deleting)")
    report.append("- **Personal**: Move to personal vault if needed, otherwise delete")
    report.append("- **Contact_Info**: Consolidate into one contact list, delete rest")
    report.append("- **Note_General**: Review case-by-case")
    report.append("")

    with open('note_recategorization_report.md', 'w') as f:
        f.write('\n'.join(report))

    print(f"\n✅ Recategorization complete!")
    print(f"📄 Report saved to note_recategorization_report.md")
    print(f"💾 Updated analysis saved to {ANALYSIS_FILE}")
    print(f"\n📊 Subcategory breakdown:")
    for subcat, items in sorted_subcats[:5]:  # Top 5
        print(f"   {subcat.replace('_', ' ')}: {len(items)} files")

if __name__ == "__main__":
    print("🔄 Recategorizing Note files...")
    recategorize_notes()
