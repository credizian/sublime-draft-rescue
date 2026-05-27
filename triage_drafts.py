
import os
import json
import re

RAW_DIR = 'raw_drafts'
OUTPUT_FILE = 'analysis_results.json'

# Regex patterns for code detection
CODE_KEYWORDS = [
    r'\bdef\s+', r'\bclass\s+', r'\bimport\s+', r'\bfrom\s+', # Python
    r'\bfunction\s+', r'\bconst\s+', r'\blet\s+', r'\bvar\s+', # JS
    r'\bpublic\s+void\s+', r'\bprivate\s+', # Java/C#
    r'#include\s+', r'#define\s+', # C/C++
    r'\bSELECT\s+', r'\bFROM\s+', r'\bWHERE\s+', # SQL
    r'\bpackage\s+', r'\bnamespace\s+'
]

LOG_PATTERNS = [
    r'^\d{4}-\d{2}-\d{2}', # Date start
    r'^\[(INFO|DEBUG|ERROR|WARN)\]' # Log level
]

def load_results():
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_results(results):
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(results, f, indent=2)

def is_json(content):
    try:
        if content.strip().startswith(('{', '[')):
            json.loads(content)
            return True
    except:
        pass
    return False

def detect_code(content):
    score = 0
    for pattern in CODE_KEYWORDS:
        if re.search(pattern, content):
            score += 1
    
    # Check for structural chars
    width = len(content)
    if width > 0:
        structural = content.count(';') + content.count('{') + content.count('}') + content.count('(') + content.count(')')
        if structural / width > 0.05: # > 5% special chars
            score += 2
            
    return score >= 2 # Threshold

def detect_log(content):
    lines = content.splitlines()[:5] # Check first 5 lines
    for line in lines:
        for pattern in LOG_PATTERNS:
            if re.match(pattern, line):
                return True
    return False

def triage():
    results = load_results()
    files = os.listdir(RAW_DIR)
    
    count = 0
    for f in files:
        if f == 'summary.md' or f.startswith('.'): continue
        if f in results: continue # Already processed
        
        path = os.path.join(RAW_DIR, f)
        with open(path, 'r', encoding='utf-8', errors='ignore') as f_obj:
            content = f_obj.read()
            
        category = None
        summary = "Auto-detected"
        
        # 1. Junk / Empty
        if len(content.strip()) < 5:
            category = "Trash"
            summary = "Empty or negligible content"
            importance = 1
            
        # 2. JSON (Config/Data)
        elif is_json(content):
            category = "Config"
            summary = "Valid JSON data/config"
            importance = 3
            
        # 3. Logs
        elif detect_log(content):
            category = "Log"
            summary = "Log file patterns detected"
            importance = 2
            
        # 4. Code
        elif detect_code(content):
            category = "Snippet"
            summary = "Code structure/keywords detected"
            importance = 3
            
        if category:
            results[f] = {
                "category": category,
                "summary": summary,
                "importance": importance,
                "suggested_filename": f"{category}_{f}",
                "method": "heuristic"
            }
            count += 1
            print(f"[{category}] {f}")

    if count > 0:
        save_results(results)
    
    print(f"Triaged {count} files successfully.")

if __name__ == "__main__":
    triage()
