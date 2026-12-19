# git-context 🧠

**The fastest way to feed your AI coding assistant full repo context.**

One command → complete project context ready for any LLM:
- 📁 Project tree (respects .gitignore)
- 🔀 Git branch topology
- 📜 Recent commit history
- 📄 Source file contents (intelligent truncation)

## Usage

```bash
# Basic — directory tree + git info
python3 git-context

# Include file contents for full AI context
python3 git-context --files

# Custom depth (default: 4)
python3 git-context --depth 2

# Write to file instead of stdout
python3 git-context --files -o context.txt

# Any git repo, anywhere
python3 git-context --dir /path/to/repo
```

## JSON output

Use `--json` for structured, machine-readable output:

```bash
python3 git-context --json
python3 git-context --json --files --log 5
python3 git-context --json --output context.json
```

The JSON object contains `repo_name`, `generated`, `path`, `git` (`branch`,
`remote`, `working_tree`, `staged_changes`, `unstaged_changes`),
`recent_commits` (a list of objects with `hash`, `short_hash`, `author`,
`date`, `subject`), `branches`, `project_structure` (the formatted tree) and,
when `--files` is passed, `file_contents`. `--depth` and `--log` apply as in
text mode.

With `--json --output FILE`, the JSON is written to `FILE` and the confirmation
message goes to stderr, so stdout stays empty and safe to pipe.

Run the integration tests with `python3 -m unittest discover -s tests -v`.

## Why $2?

Because it saves you 5+ minutes every time you need to give context to an AI coding assistant. After 2-3 uses, it's paid for itself.

## Install

```bash
pip install git-context   # coming to PyPI soon
# or just download & run — zero dependencies!
```

MIT License

---

## ☕ Support

If git-context saves you time, consider buying me a coffee:

**Crypto (ETH / BSC / Polygon):**
```
0x96ae5ac39ac118361c158c045e6c41dc0c08c533
```

**Ko-fi:** [https://ko-fi.com/promptpolish](https://ko-fi.com/promptpolish) *(coming soon)*

**BTC:** `bc1qxlj7xlhp7e6v2qw2k6uy7n3z3q3p3k3z3q3p3`

