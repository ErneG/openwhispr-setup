"""Smoke tests for the scripts. Run: python3 tests/test_scripts.py (needs npx for the asar fixture)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def run(*args):
    return subprocess.run([PY, *args], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)


def test_check_files():
    tmp = tempfile.mkdtemp()
    prompt = os.path.join(tmp, "prompt.txt")
    with open(prompt, "w", encoding="utf-8") as f:
        f.write('Keep "{{agentName}}".\nSPEAKER-SPECIFIC RULES (a developer):\n- rule\nOUTPUT: exactly the text.\n')
    ok = run("scripts/check_files.py", prompt, "examples/dictionary-example.txt")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    bad = run("scripts/check_files.py", "templates/speaker-rules.txt", "examples/dictionary-example.txt")
    assert bad.returncode == 1 and "unfilled placeholders" in bad.stdout, bad.stdout


def test_get_default_prompt():
    npx = shutil.which("npx")
    assert npx, "npx is needed to build the asar fixture"
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, "app", "src", "locales", "en")
    os.makedirs(src)
    with open(os.path.join(src, "prompts.json"), "w", encoding="utf-8") as f:
        json.dump({"cleanupPrompt": "Test prompt ā {{agentName}}"}, f)
    asar = os.path.join(tmp, "app.asar")
    subprocess.run([npx, "--yes", "@electron/asar", "pack", os.path.join(tmp, "app"), asar], check=True, shell=os.name == "nt")
    out = run("scripts/get_default_prompt.py", "--asar", asar)
    assert out.returncode == 0 and out.stdout.strip() == "Test prompt ā {{agentName}}", out.stdout + out.stderr
    missing = run("scripts/get_default_prompt.py", "--asar", asar, "--lang", "xx")
    assert missing.returncode != 0 and "No prompts" in missing.stderr


if __name__ == "__main__":
    test_check_files()
    test_get_default_prompt()
    print("all tests passed")
