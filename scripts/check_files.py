#!/usr/bin/env python3
"""Check an OpenWhispr cleanup prompt and dictionary file before you paste or import them.

Usage: python3 scripts/check_files.py PROMPT_FILE DICTIONARY_FILE
Exit code 0 = both files pass.
"""
import re
import sys

MAX_LEN = 100  # OpenWhispr drops longer dictionary entries


def check_prompt(path):
    text = open(path, encoding="utf-8").read()
    errors = []
    if "{{agentName}}" not in text:
        errors.append("missing the {{agentName}} placeholder")
    rules = text.find("SPEAKER-SPECIFIC RULES")
    output = text.find("OUTPUT: exactly")
    if rules == -1:
        errors.append("missing the SPEAKER-SPECIFIC RULES block")
    if output == -1:
        errors.append('missing the "OUTPUT: exactly" line from the base prompt')
    if rules != -1 and output != -1 and rules > output:
        errors.append('the SPEAKER-SPECIFIC RULES block must sit above "OUTPUT: exactly"')
    left = re.findall(r"<[a-z][^<>\n]{0,200}>", text.replace("<transcript>", ""))
    if left:
        errors.append(f"unfilled placeholders: {left[:5]}")
    return errors


def check_dictionary(path):
    lines = [l.rstrip("\n") for l in open(path, encoding="utf-8")]
    entries = [l.strip() for l in lines if l.strip()]
    errors, warnings = [], []
    for n, entry in enumerate(entries, 1):
        if len(entry) > MAX_LEN:
            errors.append(f"entry {n} is {len(entry)} characters (max {MAX_LEN}): {entry[:40]}...")
        if "," in entry:
            errors.append(f"entry {n} has a comma: {entry[:40]}")
        if "\\" in entry:
            errors.append(f"entry {n} has a backslash: {entry[:40]}")
    seen = set()
    for entry in entries:
        key = entry.lower()
        if key in seen:
            warnings.append(f"duplicate entry: {entry[:40]}")
        seen.add(key)
    if not 20 <= len(entries) <= 300:
        warnings.append(f"{len(entries)} entries; 50 to 150 works best")
    return errors, warnings, len(entries)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    p_errors = check_prompt(sys.argv[1])
    d_errors, d_warnings, count = check_dictionary(sys.argv[2])
    for e in p_errors:
        print(f"PROMPT ERROR: {e}")
    for e in d_errors:
        print(f"DICTIONARY ERROR: {e}")
    for w in d_warnings:
        print(f"DICTIONARY WARNING: {w}")
    ok = not p_errors and not d_errors
    print(f"{'PASS' if ok else 'FAIL'}: prompt {'ok' if not p_errors else 'has errors'}, dictionary {count} entries")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
