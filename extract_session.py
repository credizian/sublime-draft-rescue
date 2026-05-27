
import json
import os
import hashlib

SESSION_FILE = 'data/Session.sublime_session'
OUTPUT_DIR = 'raw_drafts'

def extract_drafts():
    if not os.path.exists(SESSION_FILE):
        print(f"Error: {SESSION_FILE} not found.")
        return

    try:
        with open(SESSION_FILE, 'r', encoding='utf-8') as f:
            session_data = json.load(f)
    except json.JSONDecodeError:
        print("Error: Failed to decode JSON. The session file might be corrupted.")
        return

    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    buffers = []
    
    # Traverse keys to find buffers. 
    # Structure is usually windows -> [window] -> buffers
    if 'windows' in session_data:
        for window in session_data['windows']:
            if 'buffers' in window:
                buffers.extend(window['buffers'])
            elif 'file_history' in window:
                 # sometimes it's different in very old versions, but 'buffers' is standard for open files
                 pass

    # ST4 might have different structures or 'settings' -> 'new_window_settings' 
    # But usually 'windows' is the main key.
    
    print(f"Found {len(buffers)} buffers (opened files/drafts). Processing...")

    count = 0
    extracted_hashes = set()

    summary_lines = ["# Extracted Drafts Summary\n", "| ID | Size (chars) | Syntax | Hash |\n|---|---|---|---|\n"]

    for i, buf in enumerate(buffers):
        content = buf.get('contents', '')
        
        # We only care about unsaved drafts or files with unsaved changes.
        # If 'path' is present, it's a file on disk. 
        # If 'contents' is present AND different from disk, it's a dirty file.
        # If 'path' is NOT present, it's a pure draft.
        
        file_path = buf.get('path')
        
        # Filter: We want PURE DRAFTS (no path). 
        # Optionally we could include dirty files, but user asked for "drafts".
        # Let's check logic: "reconcile all my sublime text 4 drafts".
        # Usually this means "Untitled-1", "Untitled-2". These have no path.
        
        if file_path:
            continue
            
        if not content:
            continue
            
        # Deduplication
        content_hash = hashlib.md5(content.encode('utf-8')).hexdigest()
        if content_hash in extracted_hashes:
            print(f"Skipping duplicate draft (Buffer {i})")
            continue
        extracted_hashes.add(content_hash)
        
        # Metadata
        settings = buf.get('settings', {})
        syntax = settings.get('syntax', 'Plain Text')
        if syntax.endswith('.sublime-syntax') or syntax.endswith('.tmLanguage'):
            # e.g., "Packages/Python/Python.sublime-syntax" -> "Python"
            syntax = os.path.basename(syntax).split('.')[0]
        
        # Guess extension
        ext = '.txt'
        if 'Python' in syntax: ext = '.py'
        elif 'JSON' in syntax: ext = '.json'
        elif 'JavaScript' in syntax: ext = '.js'
        elif 'HTML' in syntax: ext = '.html'
        elif 'Markdown' in syntax: ext = '.md'
        elif 'SQL' in syntax: ext = '.sql'
        
        draft_filename = f"draft_{count:03d}{ext}"
        output_path = os.path.join(OUTPUT_DIR, draft_filename)
        
        with open(output_path, 'w', encoding='utf-8') as f_out:
            f_out.write(content)
            
        summary_lines.append(f"| {draft_filename} | {len(content)} | {syntax} | {content_hash[:8]} |")
        count += 1

    with open(os.path.join(OUTPUT_DIR, 'summary.md'), 'w') as f_sum:
        f_sum.writelines(summary_lines)

    print(f"Successfully extracted {count} unique drafts to '{OUTPUT_DIR}/'.")

if __name__ == "__main__":
    extract_drafts()
