
import json
import os
import shutil

ANALYSIS_FILE = 'analysis_results.json'
RAW_DIR = 'raw_drafts'
CLEAN_DIR = 'clean_drafts'

def generate_report():
    if not os.path.exists(ANALYSIS_FILE):
        print("No analysis results found.")
        analysis = {}
    else:
        with open(ANALYSIS_FILE, 'r') as f:
            analysis = json.load(f)

    # Prepare Clean Directory
    if os.path.exists(CLEAN_DIR):
        shutil.rmtree(CLEAN_DIR)
    os.makedirs(CLEAN_DIR)
        
    categories = set(item.get('category', 'Unsorted') for item in analysis.values())
    for cat in categories:
        os.makedirs(os.path.join(CLEAN_DIR, cat), exist_ok=True)
    
    os.makedirs(os.path.join(CLEAN_DIR, 'Unsorted'), exist_ok=True)
    os.makedirs(os.path.join(CLEAN_DIR, 'Trash_Candidates'), exist_ok=True)

    report_lines = [
        "# Sublime Text Draft Reconciliation Report",
        "",
        f"**Total Drafts Found**: {len(os.listdir(RAW_DIR))}",
        f"**Analyzed**: {len(analysis)}",
        "",
        "## 🚀 Action Items",
        "- **Review & Save**: Check the `Useable Notes/` folder.",
        "- **Delete**: The `Trash_Candidates/` folder contains {len([v for v in analysis.values() if v.get('category')=='Trash' or v.get('importance',3)<=1])} items identified as junk.",
        "",
        "## 📂 Categorized Drafts",
        "| Category | New Name | Summary | Priority |",
        "|---|---|---|---|"
    ]

    # Process Analyzed
    sorted_items = sorted(analysis.items(), key=lambda x: (x[1].get('category', 'z'), -x[1].get('importance', 0)))
    
    for filename, result in sorted_items:
        category = result.get('category', 'Note')
        importance = result.get('importance', 3)
        summary = result.get('summary', 'No summary')
        method = result.get('method', 'ai')
        new_name = result.get('suggested_filename', filename)
        
        # Sanitize new_name
        new_name = new_name.replace('/', '_').replace('\\', '_').replace(' ', '_').replace('|', '')
        if not new_name.strip(): new_name = filename
        
        # Handle Trash/Low Priority
        target_dir = os.path.join(CLEAN_DIR, category)
        if importance <= 1 or category.lower() == 'trash':
            target_dir = os.path.join(CLEAN_DIR, 'Trash_Candidates')
        elif category.lower() == 'unsorted' or method == 'fail':
             target_dir = os.path.join(CLEAN_DIR, 'Unsorted')

        
        src = os.path.join(RAW_DIR, filename)
        dst = os.path.join(target_dir, new_name)
        
        # Handle collision
        if os.path.exists(dst) and src != dst: 
            base, ext = os.path.splitext(new_name)
            dst = os.path.join(target_dir, f"{base}_{filename}{ext}")

        if os.path.exists(src):
            shutil.copy2(src, dst)
            # Only add to table if NOT trash/unsorted to keep report clean
            if target_dir not in [os.path.join(CLEAN_DIR, 'Trash_Candidates'), os.path.join(CLEAN_DIR, 'Unsorted')]:
                report_lines.append(f"| {category} | `{os.path.basename(dst)}` | {summary} | {importance} |")

    # Process Unanalyzed
    report_lines.append("\n## Unsorted Drafts")
    report_lines.append("The following files were not yet analyzed by AI and are in `clean_drafts/Unsorted/`:")
    
    processed_files = set(analysis.keys())
    all_files = [f for f in os.listdir(RAW_DIR) if f != 'summary.md' and not f.startswith('.')]
    
    for f in all_files:
        if f not in processed_files:
            src = os.path.join(RAW_DIR, f)
            dst = os.path.join(CLEAN_DIR, 'Unsorted', f)
            if os.path.exists(src):
                shutil.copy2(src, dst)
            report_lines.append(f"- {f}")

    with open('reconciliation_report.md', 'w') as f:
        f.write('\n'.join(report_lines))
        
    print(f"Report generated: reconciliation_report.md")
    print(f"Clean workspace created at: {CLEAN_DIR}/")

if __name__ == "__main__":
    generate_report()
