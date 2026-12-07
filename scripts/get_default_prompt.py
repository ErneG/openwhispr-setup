#!/usr/bin/env python3
"""Print OpenWhispr's default cleanup prompt (the text in Prompt Studio -> View).

Usage:
  python3 scripts/get_default_prompt.py [--lang en] [--asar PATH]

Works on macOS, Windows and Linux with Python 3 only (no Node needed).
It reads the prompt straight out of the installed app's app.asar file.
"""
import argparse
import json
import os
import struct
import sys


def candidate_asar_paths():
    home = os.path.expanduser("~")
    local = os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local"))
    program_files = [os.environ.get(v) for v in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)")]
    paths = [
        # macOS
        "/Applications/OpenWhispr.app/Contents/Resources/app.asar",
        os.path.join(home, "Applications", "OpenWhispr.app", "Contents", "Resources", "app.asar"),
        # Windows: per-user install (default), then all-users install
        os.path.join(local, "Programs", "OpenWhispr", "resources", "app.asar"),
        os.path.join(local, "Programs", "open-whispr", "resources", "app.asar"),
    ]
    paths += [os.path.join(p, "OpenWhispr", "resources", "app.asar") for p in program_files if p]
    # Linux: deb/rpm installs
    paths += ["/opt/OpenWhispr/resources/app.asar", "/usr/lib/open-whispr/resources/app.asar"]
    return paths


def read_asar_file(asar_path, inner_path):
    """Read one file from an Electron .asar archive."""
    with open(asar_path, "rb") as f:
        # Header: Chromium pickle. Bytes 4-8 = size of the header pickle.
        _, header_pickle_size = struct.unpack("<II", f.read(8))
        header_pickle = f.read(header_pickle_size)
        json_len = struct.unpack("<I", header_pickle[4:8])[0]
        header = json.loads(header_pickle[8 : 8 + json_len].decode("utf-8"))
        node = header
        for part in inner_path.split("/"):
            node = node["files"][part]
        if node.get("unpacked"):
            with open(os.path.join(asar_path + ".unpacked", *inner_path.split("/")), "rb") as u:
                return u.read()
        f.seek(8 + header_pickle_size + int(node["offset"]))
        return f.read(int(node["size"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lang", default="en", help="OpenWhispr UI language code (default: en)")
    parser.add_argument("--asar", help="path to OpenWhispr's app.asar if it is not found automatically")
    args = parser.parse_args()

    paths = [args.asar] if args.asar else candidate_asar_paths()
    asar = next((p for p in paths if p and os.path.isfile(p)), None)
    if not asar:
        sys.exit("OpenWhispr app.asar not found. Pass it with --asar PATH. Looked in:\n  " + "\n  ".join(p for p in paths if p))
    try:
        data = read_asar_file(asar, f"src/locales/{args.lang}/prompts.json")
    except KeyError:
        sys.exit(f"No prompts for language '{args.lang}' in {asar}. Try --lang en.")
    prompt = json.loads(data.decode("utf-8"))["cleanupPrompt"]
    sys.stdout.reconfigure(encoding="utf-8")
    print(prompt)


if __name__ == "__main__":
    main()
