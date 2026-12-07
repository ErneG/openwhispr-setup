# OpenWhispr setup: fast local speech-to-text + accurate AI cleanup

This setup turns speech into clean text about 1.5 s after you stop talking. A local NVIDIA Parakeet model does the speech-to-text on your computer (macOS or Windows). A small, cheap cloud model (Gemini 3.5 Flash-Lite through OpenRouter) fixes punctuation, filler words and domain terms.

Measured with OpenWhispr v1.12.2 on macOS (Apple Silicon), English dictation. Every step also covers Windows; see [Limits](#limits-of-this-guide).

## Quick start

1. Do Steps 0 to 3 below by hand (install, models and settings).
2. Give your coding agent (Claude Code, Codex or similar) this instruction:
   > Clone https://github.com/ErneG/openwhispr-setup and follow `skills/openwhispr-prompt-builder/SKILL.md`.

   It reads your past dictations and agent conversations on your computer, finds your terms and how they get misheard, and writes a cleanup prompt and a dictionary for you to paste (Steps 4 and 5).
3. Do Step 6 (live check).

Claude Code users can also install the skill: copy `skills/openwhispr-prompt-builder` into `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`).

Commands below use `python3`. On Windows, use `py` instead (install Python 3 from python.org or `winget install Python.Python.3.12` if `py` is missing).

## Repo contents

| Path | What |
|---|---|
| `README.md` | This guide |
| `docs/findings.md` | The research: delay causes, models compared, error mining, method |
| `skills/openwhispr-prompt-builder/SKILL.md` | Agent instructions that build your personal prompt and dictionary |
| `templates/speaker-rules.txt` | The rules block you add to the cleanup prompt |
| `examples/dictionary-example.txt` | Example dictionary entries |
| `scripts/get_default_prompt.py` | Prints OpenWhispr's default cleanup prompt (macOS, Windows, Linux) |
| `scripts/check_files.py` | Checks your prompt and dictionary before you paste them |
| `tests/`, `.github/workflows/` | Script tests, run in CI on Windows and macOS |

## Results

Measured on 85 real dictations from one English speaker. WER = word error rate (lower is better).

| Setup | WER | Domain terms right | Delay after you stop (median / p90) |
|---|---|---|---|
| Cohere Transcribe (local) + Gemini 3.1 Flash-Lite | 23.3% | 50/60 | 3.45 s / 8.44 s |
| **Parakeet Unified EN + Gemini 3.5 Flash-Lite (this guide)** | **9.6%** | **54/60** | **1.55 s / 3.19 s** |
| Nemotron Streaming EN + Gemini 3.5 Flash-Lite | 14.8% | 53/60 | 1.06 s / 1.28 s |

Cost: about $0.64 per 1000 dictations. Full research, other models tested and method: [docs/findings.md](docs/findings.md).

## What you need

- macOS (Apple Silicon or Intel) or Windows 10/11 (x64). Linux builds exist too; this guide does not cover them.
- About 650 MB of free disk space for the speech model.
- An OpenRouter account with a few dollars of credit and an API key (openrouter.ai → Keys).

## Step 0: Install OpenWhispr

OpenWhispr is free and open source (MIT): [github.com/OpenWhispr/openwhispr](https://github.com/OpenWhispr/openwhispr), [openwhispr.com](https://openwhispr.com).

Downloads: [latest release](https://github.com/OpenWhispr/openwhispr/releases/latest).

**macOS**
1. Download `OpenWhispr-<version>-arm64.dmg` (Apple Silicon) or `OpenWhispr-<version>.dmg` (Intel). Open it and drag OpenWhispr to Applications. Or use Homebrew: `brew install --cask openwhispr`.
2. Start OpenWhispr. The first-run setup asks for two permissions. Allow both:
   - **Microphone**: to hear you.
   - **Accessibility**: to paste the text at your cursor. Drag OpenWhispr into System Settings → Privacy & Security → Accessibility, then turn it on.

**Windows**
1. Download `OpenWhispr-Setup-<version>.exe` and run it. The installer is signed by Gizmo Labs Inc. Keep the default install folder unless you need another.
2. Start OpenWhispr from the Start menu. If it does not open a window, look for its icon in the system tray (the `^` arrow on the taskbar).
3. Microphone: Windows Settings → Privacy & security → Microphone. Turn on "Microphone access" and "Let desktop apps access your microphone". Windows needs no Accessibility permission.
4. The first time local transcription runs, Windows Firewall may ask about `sherpa-onnx-ws-win32-x64`. This is the local speech server; it only talks to OpenWhispr on your own computer. Either answer works.

**Both**
1. In the first-run setup, pick any options; Steps 1 to 3 below set the models.
2. Note your dictation hotkey (Settings → Hotkeys).

Check: in a text field, press the hotkey, say a few words, then press it again (or release it, if you chose hold mode). Text appears.

## Step 1: Speech to text (local)

1. Open OpenWhispr → **Settings → Speech to Text**.
2. Pick the mode **Local**.
3. Pick **NVIDIA** models, then **Parakeet Unified EN 0.6B**. Let it download (631 MB).

Check: dictate one sentence. Raw text appears without a cloud call.

Choice: if you dictate long messages (30 s or more) and speed matters more than accuracy, pick **Nemotron Speech Streaming EN 0.6B** instead. It writes text while you speak, so the delay stays near 1 s. It makes about 50% more word errors.

## Step 2: Cleanup model

1. **Settings → Language Model → Dictation Cleanup** tab.
2. Turn on **Enable text cleanup**.
3. Provider: **OpenRouter**. Paste your OpenRouter API key.
4. Model: search `gemini-3.5-flash-lite` and pick **Google Gemini 3.5 Flash Lite** (model ID `google/gemini-3.5-flash-lite`).
5. **Reasoning effort: Minimal.**
6. **Disable thinking output: off.**

Why steps 5 and 6 matter: this model cannot turn reasoning fully off. "None" or "Disable thinking" makes OpenRouter return an error (HTTP 400), and the app then pastes the raw, uncleaned text. "Minimal" is the fastest value that works. "Auto" lets the provider choose, which can be slower.

Check: in **Prompt Studio → Test**, run one sentence. You get cleaned text back, no error.

## Step 3: Tone & Style

**Settings → Tone & Style**: turn **Tones & voices** off. It adds extra style rules to the cleanup step. Our results were measured with it off. Turn it on later if you want per-app tones.

## Step 4: Cleanup prompt

Faster path for Steps 4 and 5: see Quick start. The manual steps below do the same by hand.

1. **Prompt Studio → View**: copy the default prompt.
2. **Prompt Studio → Customize**: paste it.
3. Find the line that starts with `OUTPUT: exactly`. Paste the block from [`templates/speaker-rules.txt`](templates/speaker-rules.txt) just above it. Replace every `<...>` part with your own words, or delete that line.
4. Keep the `{{agentName}}` placeholder that is already in the default prompt. The app needs it.
5. Check: save your prompt and dictionary as files and run `python3 scripts/check_files.py prompt.txt dictionary.txt`.
6. Save in Prompt Studio.

Or print it from the installed app: `python3 scripts/get_default_prompt.py` (add `--lang de` for another UI language).

What each rule fixed in our test:
- The dictionary rule lets the model use the hints from Step 5.
- The "one word" list fixes the most frequent Parakeet error type: split compounds ("back end").
- The codes and units lines fix spoken numbers and abbreviations.
- "Never summarize" stops the model from dropping sentences. A version that also trimmed filler phrases more aggressively made results worse (12.0% WER), so we did not use it.

## Step 5: Custom dictionary

The app adds your dictionary to the cleanup prompt. Entries with a hint about how a word gets misheard raised correct domain terms from 60/70 to 67/70 in our test.

1. Make a plain `.txt` file. One entry per line.
2. Use this format: `Word (short context; misheard as A or B)`.
3. Rules for each entry:
   - 100 characters or fewer (the app drops longer entries).
   - No commas and no backslash (`\`). Use "or" or ";" instead.
4. In the sidebar, open **Dictionary → Import words** and pick the file. "Import words" opens a file picker. It does not take pasted text.

Example entries: [`examples/dictionary-example.txt`](examples/dictionary-example.txt).

How to find your own entries:
- Dictate normally for a few days. Open **History** and note every word that came out wrong.
- Add company names, product names, people's names, ticket prefixes and acronyms you use.
- Expect few repeating errors. Parakeet gets about 3 in 100 words wrong, and most of those are one-off errors. A list of 50 to 150 entries is enough. You do not need hundreds.
- For a word that is also a normal word (cloud vs Claude), say in the hint when to keep the normal word.

Check: **Dictionary** shows the number of entries in your file.

## Step 6: Live check

Dictate 10 normal messages with your domain words in them. Look for:
- Short messages paste about 1 to 1.5 s after you stop.
- Your dictionary words come out right.
- No sentence is dropped or reworded.

If a word is still wrong, add a hint line for it and import the file again. The import skips entries that already exist.

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| Raw text pastes, toast "Cleanup failed" | Reasoning effort is None, or Disable thinking is on | Set Reasoning effort to Minimal, turn Disable thinking off |
| "OpenRouter account is out of credits" | No credit | Top up at openrouter.ai |
| Dictionary import adds fewer words than the file has | Entries over 100 characters, a backslash, or duplicates | Shorten or fix those lines |
| Long dictations feel slow | Parakeet starts work only after you stop (about 1.8 s for 30 to 90 s of audio) | Use Nemotron Speech Streaming EN 0.6B |
| Text is reworded too much | A different cleanup model, or Tone & Style is on | Use Gemini 3.5 Flash-Lite, turn Tone & Style off |
| Windows: no window after start | The app starts in the system tray | Click the tray icon (`^` arrow on the taskbar) |
| Windows: local transcription fails or the model "disappears" | Windows Defender or antivirus quarantined a bundled program | Add OpenWhispr to Settings → Virus & threat protection → Exclusions, then restart it |
| Windows: no text pasted into an app run as administrator | Windows blocks input from a normal app into an elevated app | Run the target app normally, or run OpenWhispr as administrator too |

## Limits of this guide

- Measured on one English speaker. Your error rate depends on your voice, microphone and vocabulary.
- Parakeet Unified EN is English only. Other languages were not tested.
- We measured on macOS (Apple Silicon) only. The Windows steps follow OpenWhispr's own docs and Windows build, which ships the same Parakeet and Nemotron models. Speed on Windows depends on your CPU: expect the speech step to take longer on older laptops.
- The cleanup step sends your transcript text (not audio) to OpenRouter and Google. For a fully offline setup, turn cleanup off: expect about 13.5% WER instead of 10%.
