# sublime-draft-rescue

A toolkit to extract, categorize, dedupe, and triage the unsaved drafts living in your Sublime Text session file — using a **local LLM** (Ollama) so nothing leaves your machine.

If you've ever had hundreds of unsaved buffers in Sublime Text and put off cleaning them up because there's no good tool, this is that tool.

## Why this exists

Sublime Text's `Session.sublime_session` file holds every unsaved buffer indefinitely. Over years, that adds up: hundreds of drafts mixed into one opaque file — meeting notes, code snippets, half-written posts, throwaway test data, real config fragments. The official way to clean it up is "open every buffer and decide one at a time." That's hours of work for most people, and the answer is usually "I'll do it later" forever.

This toolkit automates the workflow that would otherwise eat a weekend:

- **Extract** every unsaved buffer to its own file
- **Heuristically triage** the obvious ones (empty, test data, log paste)
- **AI-categorize** the rest via a local LLM (Ollama / Gemma) — no cloud calls, no leakage
- **Detect duplicates** semantically (near-duplicates across categories)
- **Identify safe-to-delete** files with a confidence score
- **Walk you through** an interactive keep/archive/delete review

The two-tier approach (cheap heuristic + targeted LLM) is the design choice that makes it tractable on hundreds of files.

## Why local LLM, not cloud

Your unsaved buffers contain whatever you were typing — quick credentials, half-drafted private messages, internal company notes, financial info, addresses. Sending that to a cloud API would be the opposite of cleanup. Ollama runs the model on your machine; nothing leaves.

## Quick start

```bash
# 1. Install Ollama and pull a model
brew install ollama
ollama pull gemma3:27b   # or any model you prefer; ~16GB for gemma3:27b

# 2. Clone this repo
git clone https://github.com/credizian/sublime-draft-rescue.git
cd sublime-draft-rescue

# 3. Copy your Sublime Text session file (location varies by OS)
mkdir -p data
# macOS:
cp "$HOME/Library/Application Support/Sublime Text/Local/Session.sublime_session" data/
# Linux:
# cp "$HOME/.config/sublime-text/Local/Session.sublime_session" data/
# Windows:
# copy "%APPDATA%\Sublime Text\Local\Session.sublime_session" data\

# 4. Run the pipeline
python3 extract_session.py        # extracts buffers → raw_drafts/
python3 triage_drafts.py          # fast heuristic categorization
python3 batch_analyze.py          # AI-powered categorization (the slow step)
python3 find_duplicates.py        # semantic dedup
python3 smart_trash_detector.py   # confidence-scored trash detection
python3 generate_report.py        # writes reconciliation_report.md
python3 interactive_review.py     # walk through results
```

> **Heads up:** `Session.sublime_session` is your live config. The pipeline always works on a COPY in `data/` — your Sublime config is never touched.

## What it produces

After a full run on a moderately-overloaded session, you'll get:

```
raw_drafts/                 # one file per extracted buffer
clean_drafts/               # AI-renamed, sorted by category
analysis_results.json       # full metadata per file (category, importance, summary, suggested name)
duplicate_report.md         # near-duplicates grouped
reconciliation_report.md    # full action recommendations
```

Categories the tool detects: `Note`, `Snippet`, `Config`, `Trash`, `Log`, `Code`, `Empty`.

## Sample input

See `samples/` for ten representative drafts that show the kinds of content the tool handles — meeting notes, curl commands, Python snippets, log pastes, throwaway test data, link dumps. Drop these into `raw_drafts/` to dry-run the categorizer before pointing it at your real session.

## Scripts

| Script | Purpose |
|---|---|
| `extract_session.py` | Parse `Session.sublime_session` → one file per buffer in `raw_drafts/` |
| `triage_drafts.py` | Fast heuristic categorization (no LLM call) |
| `batch_analyze.py` | Send buffers to Ollama in batches; record category + importance + suggested filename |
| `find_duplicates.py` | Detect semantic near-duplicates (~85%+ similarity) |
| `smart_trash_detector.py` | Identify safe-to-delete files with confidence scoring |
| `generate_report.py` | Write `clean_drafts/` + `reconciliation_report.md` |
| `interactive_review.py` | Guided keep/archive/delete prompt loop |
| `show_stats.py` | Current state summary across `analysis_results.json` |
| `recategorize_notes.py` | Re-run categorization with adjusted prompts |
| `analyze_drafts.py` | Standalone per-file analysis (testing/debugging) |
| `test_ollama.py` | Verify Ollama is reachable on `localhost:11434` |

## Configuration

`batch_analyze.py` defaults: `gemma3:27b` model, batches of 5 files, Ollama at `http://localhost:11434`. Edit the constants at the top of the file to use a different model (e.g. `llama3.1:8b` for a lighter machine) or a remote Ollama instance.

## Recommended workflow

1. **Backup first.** Copy your `Session.sublime_session` somewhere safe before running anything.
2. **Run the pipeline.** Let it categorize.
3. **Read `reconciliation_report.md`.** Get the overview — counts per category, suggested deletions, duplicate groups.
4. **Skim the `Trash` and `Empty` categories first.** These are usually safe bulk deletes.
5. **Use `interactive_review.py` for the rest.** It batches related items so you make 1 decision per ~3 files, not per file.

On a session with ~250 drafts, expect a full pipeline to take 30-60 minutes (most of which is the batch LLM step). Interactive review is another 30-60 minutes — but it replaces what would otherwise be 4-6 hours of manual triage.

## License

MIT — see [LICENSE](./LICENSE).
