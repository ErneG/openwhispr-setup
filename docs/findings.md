# Findings: making OpenWhispr fast and accurate

Research behind the setup in the [README](../README.md). December 2026, OpenWhispr v1.12.2, macOS on Apple Silicon.

## Question

OpenWhispr took several seconds from the end of speech to pasted text. Wispr Flow takes about half a second. Where does the time go, and which local speech model + cleanup model gives the best mix of speed and accuracy?

## Answer

| | Before | After |
|---|---|---|
| Speech-to-text | Cohere Transcribe 03-2026 (local) | Parakeet Unified EN 0.6B (local) |
| Cleanup | Gemini 3.1 Flash-Lite | Gemini 3.5 Flash-Lite, reasoning `minimal`, custom prompt + hint dictionary |
| Word error rate | 23.3% | 9.6% |
| Domain terms right | 50/60 | 54/60 |
| Delay after stop, median / p90 | 3.45 s / 8.44 s | 1.55 s / 3.19 s |

Wispr Flow's own recorded delay on the same clips: 0.55 s median, 0.79 s p90. It stays faster.

## Where the delay came from

1. **Offline speech model.** Cohere decodes the whole recording only after you stop. Its decode time grows with clip length.
2. **Slow cleanup call.** Gemini 3.1 Flash-Lite added most of the rest.

Parakeet Unified is also offline, but much faster. Its decode time after stop:

| Clip length | Parakeet decode |
|---|---|
| under 5 s | 0.10 s |
| 5 to 30 s | 0.44 s |
| 30 to 90 s | 1.83 s |

The cleanup call with Gemini 3.5 Flash-Lite at reasoning `minimal`: 0.79 s median, 1.10 s p90. The app adds a fixed 120 ms paste delay on macOS.

## Speech model comparison

Same 85 clips, same cleanup (Gemini 3.5 Flash-Lite, minimal reasoning, hint dictionary).

| Speech model | Type | WER | Terms right | Delay median / p90 |
|---|---|---|---|---|
| Parakeet Unified EN 0.6B | offline | **9.6%** | **54/60** | 1.55 s / 3.19 s |
| Nemotron Speech Streaming EN 0.6B | streaming | 14.8% | 53/60 | **1.06 s / 1.28 s** |
| Cohere Transcribe 03-2026 (with old cleanup) | offline | 23.3% | 50/60 | 3.45 s / 8.44 s |

Streaming writes text while you speak, so only the last chunk and the cleanup run after you stop. It cannot use later words to fix earlier ones, so it makes about 50% more errors. The speed gap is small on short messages (about 0.3 s) and 1 to 2 s on long ones.

## Cleanup model comparison

All through OpenRouter, same prompt and dictionary, on Parakeet output.

| Model | Result | Price per 1M tokens (in / out) |
|---|---|---|
| **Gemini 3.5 Flash-Lite**, reasoning minimal | Best WER, keeps the speaker's wording | $0.30 / $2.50 |
| Gemini 3.1 Flash-Lite | Rewrites sentences: +7 to 8 WER points | $0.25 / $1.50 |
| Llama 3.3 70B (Groq) | Rewrites sentences: +7 to 8 WER points | $0.59 / $0.79 |
| gpt-oss-120b | Rewrites sentences: +7 to 8 WER points | |
| Qwen3 235B | Worse than the above | |
| Llama 4 Maverick | Worse than the above | |

Gemini 3.5 Flash-Lite cannot turn reasoning off. `reasoning: "none"` or `enabled: false` returns HTTP 400. `minimal` is the lowest working value.

Cost of the chosen setup: about $0.64 per 1000 dictations.

## What helps accuracy: error mining

344 recordings, split into 241 for building rules and 103 held out for scoring.

- Parakeet gets about 3 in 100 words wrong.
- Few errors repeat. The repeating types are split compounds ("back end"), a normal word heard for a product name ("cloud" for "Claude"), and spoken numbers, versions and units.
- There is no long tail of frequent errors to fix. 50 to 150 dictionary entries cover what repeats.

Held-out results (103 recordings):

| Setup | WER | Domain terms right |
|---|---|---|
| Parakeet only, no cleanup | 13.5% | 59/70 |
| + default cleanup prompt | 11.3% | 60/70 |
| + 56-entry hint dictionary | 11.0% | 67/70 |
| + 146-entry hint dictionary | 10.8% | 67/70 |
| + speaker rules in the prompt (chosen) | 10.0% (10.1% on a second run) | 67/70 |

Run-to-run noise: about 0.3 WER points.

Two things carried most of the gain:
1. **Hint-style dictionary entries**: `Term (context; misheard as A or B)`. They tell the cleanup model which wrong forms to fix, and when to keep a normal word.
2. **A short rules block**: compounds to join, spoken codes and units, and "never summarize or drop a sentence".

A prompt version that also trimmed filler phrases more aggressively scored 12.0% and was rejected: it dropped content.

## Method

- **Data**: 85 clips (60 random + 25 rich in domain terms) and 344 clips for error mining, from one speaker's Wispr Flow history (audio + corrected text). The data is private and not in this repo.
- **Reference text**: Wispr Flow's formatted transcript.
- **Speech models**: the sherpa-onnx WebSocket servers bundled in OpenWhispr (`sherpa-onnx-ws` for offline, `sherpa-onnx-online-ws` for streaming), with the same model files the app downloads.
- **Cleanup**: OpenRouter chat completions with the app's request format: system = prompt + dictionary, user = `<transcript>…</transcript>` + "Output only the cleaned transcript."
- **Scoring**: WER with `jiwer` after normalization (lowercase, punctuation removed, hyphens and slashes replaced with spaces). Domain terms: a fixed list checked for exact presence.
- **Delay**: speech model decode time after the last audio chunk + cleanup round trip, measured per clip.
- **Research cost**: about $1.15 in OpenRouter calls.

## Limits

- One speaker, English only, one microphone setup.
- The reference text is itself a cleaned transcript, so WER also counts style differences. Compare rows with each other, not with other benchmarks.
- macOS on Apple Silicon only.
