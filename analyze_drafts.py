
import os
import json
import urllib.request
import urllib.error
import time
import re

INPUT_DIR = 'raw_drafts'
OUTPUT_FILE = 'analysis_results.json'
OLLAMA_URL = 'http://localhost:11434/api/generate'
MODEL = 'gemma3:27b'

def get_existing_results():
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_result(results):
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(results, f, indent=2)

def analyze_file(filename, content):
    # Truncate content for prompt efficiency
    preview = content[:1500]
    
    prompt = f"""
    Analyze the following file content (Sublime Text draft).
    
    Output exactly 4 lines with these keys: SUMMARY, CATEGORY, IMPORTANCE, FILENAME.
    
    - SUMMARY: <short description>
    - CATEGORY: <one of: Note, Snippet, Config, Trash, Log, Data>
    - IMPORTANCE: <1 to 5>
    - FILENAME: <suggested_filename.ext>
    
    CONTENT:
    {preview}
    
    RESPONSE:
    """
    
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False
    }
    
    try:
        start_t = time.time()
        req = urllib.request.Request(
            OLLAMA_URL, 
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        
        with urllib.request.urlopen(req) as response:
            data = json.load(response)
            
        duration = time.time() - start_t
        raw_output = data['response'].strip()
        
        # Regex Parse
        summary_match = re.search(r'SUMMARY:\s*(.+)', raw_output, re.IGNORECASE)
        category_match = re.search(r'CATEGORY:\s*(.+)', raw_output, re.IGNORECASE)
        importance_match = re.search(r'IMPORTANCE:\s*(\d)', raw_output, re.IGNORECASE)
        filename_match = re.search(r'FILENAME:\s*(.+)', raw_output, re.IGNORECASE)
        
        if category_match:
            category = category_match.group(1).strip()
        else:
            category = "Note" # Default
            
        if importance_match:
            importance = int(importance_match.group(1))
        else:
            importance = 3
            
        if summary_match:
            summary = summary_match.group(1).strip()
        else:
            summary = "No summary"
            
        if filename_match:
            s_filename = filename_match.group(1).strip()
        else:
            s_filename = filename

        return {
            "summary": summary,
            "category": category,
            "importance": importance,
            "suggested_filename": s_filename,
            "duration_sec": round(duration, 2)
        }

    except Exception as e:
        print(f"Error analyzing {filename}: {e}")
        return None

def main():
    if not os.path.exists(INPUT_DIR):
        print("Raw drafts directory not found.")
        return

    results = get_existing_results()
    files = [f for f in os.listdir(INPUT_DIR) if f != 'summary.md' and not f.startswith('.')]
    files.sort()
    
    print(f"Found {len(files)} drafts.")
    print(f"Already analyzed: {len(results)}")
    
    to_process = [f for f in files if f not in results]
    print(f"Remaining to process: {len(to_process)}")

    # Limit for this run (to avoid timeout in one tool call, we can run this repeatedly)
    # Let's try 5 first to verify speed
    BATCH_LIMIT = 50 
    
    processed_count = 0
    for filename in to_process:
        if processed_count >= BATCH_LIMIT:
            print(f"Batch limit {BATCH_LIMIT} reached. Stopping for now.")
            break
            
        print(f"Analyzing {filename}...")
        
        filepath = os.path.join(INPUT_DIR, filename)
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        analysis = analyze_file(filename, content)
        
        if analysis:
            results[filename] = analysis
            processed_count += 1
            save_result(results) # Save incrementally
            print(f"  -> [{analysis['category']}] {analysis['summary']}")
        else:
            print("  -> Failed.")

    print(f"Finished batch. Total analyzed: {len(results)}/{len(files)}")

if __name__ == "__main__":
    main()
