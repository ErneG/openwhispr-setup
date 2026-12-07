---
name: openwhispr-prompt-builder
description: Build a personal OpenWhispr cleanup prompt and dictionary from the user's own past dictations and agent conversations. Use when the user asks to tune, personalize or fix OpenWhispr dictation terms.
---

# Build a personal OpenWhispr cleanup prompt and dictionary

You are a trusted agent on the user's own computer. The user has set up OpenWhispr with the models in this repo's `README.md` (Steps 0 to 3) (Parakeet Unified EN for speech-to-text, Gemini 3.5 Flash-Lite through OpenRouter for cleanup). Your job: mine the user's own past text for the terms they say and the ways the speech model mishears them, then write two copy-paste-ready files:

1. `openwhispr-cleanup-prompt.txt`: the app's cleanup prompt with a speaker-specific rules block added.
2. `openwhispr-dictionary.txt`: 50 to 150 dictionary entries with mishearing hints.

Why this works: in our test, hint-style dictionary entries raised correct domain terms from 60/70 to 67/70, and the rules block cut word errors from 10.8% to 10.0%. The gain comes from the user's own vocabulary, so every entry must come from evidence in their data.

## Rules

- Read data only. Copy every database to a temp folder with Python's `sqlite3` backup API (`src.backup(dst)`; it works while the app runs, on macOS and Windows), then open the copy read-only. Change nothing in the apps.
- Use Python 3 for scripts so they run on macOS and Windows. On Windows the command is `py`; in this file read `python3` as `py` there.
- The user's text stays on this computer. Only send it to the model provider you already run on.
- The output files hold terms and short hints only, never sentences from the user's text.
- Skip secrets (keys, tokens, passwords) and private details (health, money, addresses) in everything you read and write.
- Use a cheap fast sub-agent model (for example Claude Haiku) for the chunk reading in Step 2. Do the merge, the ranking and the writing yourself.
- Budget: 60 tool calls. Final report to the user: 25 lines max.

## Step 1: Collect the corpus

First detect the OS. Find each source below that exists. Note the row count of each. In Python, build paths with `os.path.expanduser` and `os.environ["APPDATA"]`.

| Source | Where | What it gives |
|---|---|---|
| OpenWhispr history | macOS `~/Library/Application Support/open-whispr/transcriptions.db`; Windows `%APPDATA%\open-whispr\transcriptions.db`. Table `transcriptions`: `raw_text` (speech model output) and `text` (cleaned), rows with `deleted_at IS NULL` | **Mishearings**: compare `raw_text` with `text` |
| OpenWhispr dictionary | same database, table `custom_dictionary`, column `word`, rows with `deleted_at IS NULL` | Terms the user already added |
| Wispr Flow history (if used) | macOS `~/Library/Application Support/Wispr Flow/flow.sqlite`; Windows: look under `%APPDATA%\Wispr Flow\` and `%LOCALAPPDATA%` for `flow.sqlite`. Open the copy with `?immutable=1`. Table `History`: `asrText`, `formattedText`, `editedText` | **Mishearings**: `editedText` holds the user's own corrections, the best evidence |
| Agent conversations | `~/.claude/projects/**/*.jsonl` and `~/.codex/sessions/**/*.jsonl`, user messages only (Windows: same folders under `%USERPROFILE%`) | **Vocabulary**: correct spellings of the user's projects, tools, people |
| Project names | folder names under the user's code folder (for example `~/Documents/GitHub`, `~/code`, `%USERPROFILE%\source\repos`) | **Vocabulary**: repo and product names |

Done when: you have a table of sources with row counts, and at least one mishearing source (OpenWhispr or Wispr Flow) or you have told the user none exists. Without a mishearing source, the dictionary holds plain spellings only (no "misheard as" hints).

## Step 2: Extract terms in chunks

Split the corpus into chunks of about 25,000 characters. Keep mishearing pairs together (raw text next to its cleaned or edited text). Give each chunk to a sub-agent with this brief:

> From the text below, list terms a general speech-to-text model would get wrong for this speaker: product and company names, tools, project and repo names, people's names, acronyms, ticket prefixes (pattern like ABC-123), version strings, units, and compound words the speaker writes as one word. Where you see a pair (raw speech text vs corrected text), list each wrong form next to the right term. Skip common English words, secrets and private details. Output JSON only: `[{"term": "...", "kind": "product|tool|project|person|acronym|ticket_prefix|version|unit|compound", "misheard_as": ["..."], "count": N}]`. Max 80 items.

Done when: every chunk has returned JSON, and you have checked that the chunk count matches what you sent.

## Step 3: Merge, check, rank

1. Merge by term (ignore case). Add up counts. Join the `misheard_as` lists.
2. Check each term against the corpus with a text search. Drop a term you cannot find. Drop a misheard form that never appears in a `raw_text` or `asrText` field.
3. Add mishearings the sub-agents missed: for each top term, search the raw speech text for near forms (split words such as "post hog", sound-alikes such as "cloud" for "Claude").
4. Rank by count. Keep terms the user says at least twice, plus all ticket prefixes and repo names.
5. Find the rule material for the prompt:
   - **Compounds**: word pairs in raw text that appear as one word in cleaned text (for example "back end" → "backend"). Keep the top 10 to 15.
   - **Codes**: ticket prefixes and version patterns ("V one" → V1).
   - **Units**: units the user says.
   - **Domain line**: one line on what the user dictates about (for example "a product designer; dictations are about design reviews, tickets and client email").

Done when: you have a ranked term list of 50 to 150 entries, each with its count, and the rule material above.

## Step 4: Write the dictionary

Write `openwhispr-dictionary.txt`, one entry per line, most frequent first:

```
Term (short context; misheard as A or B)
```

- Add the context part only when it helps the cleanup model decide: people ("a person"), prefixes ("ticket prefix; as in ABC-123"), or terms that are also normal words.
- For a term that is also a normal word, say when to keep the normal word. Example: `Claude (AI model by Anthropic; misheard as cloud; keep "cloud" for cloud hosting)`.
- Each entry is 100 characters or fewer, with no comma and no backslash. Use "or" and ";".

Done when: `python3 scripts/check_files.py` (run in Step 5) reports no DICTIONARY ERROR, and the line count is 50 to 150.

## Step 5: Write the cleanup prompt

1. Get the base prompt, in this order:
   - If the user already uses a custom cleanup prompt, ask them to copy it from **Prompt Studio → Customize** and use that.
   - Otherwise run `python3 scripts/get_default_prompt.py --lang <ui language>` (default `en`). It finds the installed app on macOS and Windows (`--asar PATH` if it does not) and prints the same text as **Prompt Studio → View**.
2. Insert the block from `templates/speaker-rules.txt` on the line just above the line that starts with `OUTPUT: exactly`. Fill the `<...>` parts from Step 3. Delete a line whose material you did not find.

3. Keep the base prompt otherwise unchanged. It must still contain `{{agentName}}`.
4. Keep the term list out of the prompt. The app appends the dictionary to the prompt by itself, under "Custom Dictionary (use these exact spellings when they appear in the text):".

Done when: `python3 scripts/check_files.py openwhispr-cleanup-prompt.txt openwhispr-dictionary.txt` prints PASS.

## Step 6: Optional spot check

Only if the user gives an OpenRouter key for this. Never print or save the key.

Pick 10 OpenWhispr rows with domain terms, from rows you did not use for the rules. For each `raw_text`, call OpenRouter `google/gemini-3.5-flash-lite` with `reasoning: {"effort": "minimal"}`, system = the new prompt + "\n\nCustom Dictionary (use these exact spellings when they appear in the text):\n" + the dictionary lines, user = `<transcript>\n{raw_text}\n</transcript>\n\nOutput only the cleaned transcript.` Count the terms fixed and any sentence dropped. Cost: well under $0.05.

Done when: you report terms fixed per 10 rows and dropped sentences (target: 0).

## Step 7: Hand over

1. Show the user the full term list with counts. Ask them to strike names or terms they do not want sent to the cleanup provider. Apply their changes to both files.
2. Give the user the paste steps:
   - **Prompt Studio → Customize**: select all, paste `openwhispr-cleanup-prompt.txt`, save.
   - **Dictionary → Import words**: pick `openwhispr-dictionary.txt` (it is a file picker; pasted text does not work). Optional first: **Clear all** to remove old auto-learned words.
   - Check **Settings → Language Model → Dictation Cleanup**: Reasoning effort **Minimal**, Disable thinking **off**.
3. Delete your temp copies of the databases.

Final report (25 lines max): sources and row counts, number of terms and rules, the top 15 terms with their misheard forms, spot check result (if run), file paths, and the paste steps.
