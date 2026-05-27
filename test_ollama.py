
import urllib.request
import json

url = "http://localhost:11434/api/generate"
payload = {
    "model": "gemma3:27b",
    "prompt": "Hello! Are you working?",
    "stream": False
}

try:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as response:
        data = json.load(response)
        print("Response:", data['response'])
except Exception as e:
    print("Error:", e)
