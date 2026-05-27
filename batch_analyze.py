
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
BATCH_SIZE = 5

def load_results():
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_results(results):
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(results, f, indent=2)

def analyze_batch(files_batch):
    # Construct prompt
    prompt_content = ""
    for idx, f in enumerate(files_batch):
        path = os.path.join(INPUT_DIR, f)
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f_obj:
                content = f_obj.read()[:500].replace('\n', ' ') # concise
                prompt_content += f"--- FILE: {f} ---\n{content}\n\n"
        except:
            prompt_content += f"--- FILE: {f} ---\n(Error reading content)\n\n"

    prompt = f"""
    You are an expert file organizer. Analyze these {len(files_batch)} text snippets from a developer's workspace.
    For EACH file, determine:
    1. CATEGORY: [Note, Snippet, Config, Trash, Log]
    2. SUMMARY: (Max 10 words)
    3. IMPORTANCE: (1-5)
    4. FILENAME: (Suggested name)

    INPUT FILES:
    {prompt_content}

    OUTPUT FORMAT (Strictly one line per file):
    filename | category | importance | summary | suggested_filename
    
    EXAMPLE OUTPUT:
    draft_01.txt | Note | 3 | Meeting notes about API | api_meeting_notes.md
    draft_02.py | Snippet | 4 | Python regex helper | regex_helper.py
    
    YOUR RESPONSE:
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
        
        return data['response'], duration
    except Exception as e:
        print(f"Batch Error: {e}")
        return None, 0

def parse_response(response_text, batch_files):
    parsed = {}
    lines = response_text.strip().split('\n')
    
    for line in lines:
        parts = [p.strip() for p in line.split('|')]
        if len(parts) >= 5:
            fname = parts[0]
            # Valid filename check
            if fname in batch_files:
                parsed[fname] = {
                    "category": parts[1],
                    "importance": int(re.sub(r'\D', '', parts[2])) if re.sub(r'\D', '', parts[2]) else 3,
                    "summary": parts[3],
                    "suggested_filename": parts[4],
                    "method": "batch_ai"
                }
    return parsed

def main():
    results = load_results()
    all_files = sorted([f for f in os.listdir(INPUT_DIR) if f != 'summary.md' and not f.startswith('.')])
    
    to_process = [f for f in all_files if f not in results]
    print(f"Remaining files to process: {len(to_process)}")
    
    # Chunking
    batches = [to_process[i:i + BATCH_SIZE] for i in range(0, len(to_process), BATCH_SIZE)]
    print(f"Total batches: {len(batches)}")
    
    for i, batch in enumerate(batches):
        print(f"Processing Batch {i+1}/{len(batches)}: {batch}")
        
        raw_response, duration = analyze_batch(batch)
        if raw_response:
            batch_results = parse_response(raw_response, batch)
            
            # Merge results
            for k, v in batch_results.items():
                results[k] = v
                print(f"  -> {k}: [{v['category']}] {v['summary']}")
            
            # Save every batch
            save_results(results)
            
            # Fallback for unparsed in batch (mark as Manual Review)
            for f in batch:
                if f not in results:
                    results[f] = {"category": "Unsorted", "summary": "Batch Parse Failed", "importance": 1, "suggested_filename": f, "method": "fail"}
                    save_results(results)
        else:
            print("  Batch failed completely.")

if __name__ == "__main__":
    main()
