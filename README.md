# Autonomous Documentation Agent

An AI agent that reads a Python project, parses every module with AST analysis, and writes markdown documentation for each file — without any manual input. Also includes a GitHub Action that runs automatically on PRs and posts the generated docs as a comment.

Built with Python, the Anthropic tool use API, and Pydantic.

---

## How it works

---

## GitHub Action

The workflow in `.github/workflows/auto-doc.yml` triggers on any PR that changes `.py` files. It:
1. Detects which files changed in the PR
2. Runs the agent on just those files
3. Posts the generated docs as a collapsible comment on the PR

To enable it: add your `ANTHROPIC_API_KEY` to the repo under **Settings → Secrets → Actions**.

---

## Setup

```bash
git clone https://github.com/yerramsettianish0427/autonomous-doc-agent.git
cd autonomous-doc-agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# add your Anthropic key
```

## Run on the sample project

```bash
python agent.py ./sample_project ./generated_docs
```

## Run on any project

```bash
python agent.py /path/to/project ./output_docs
```

---

## Example output

Running on `sample_project/data_processor.py` writes `generated_docs/data_processor.md`:

```markdown
# data_processor.py

Sample data processing utilities including loading, filtering, stats, and normalization.

## Classes

### Record
A single data record with name, value, and optional tag.

## Functions

### load_records(filepath)
Load records from a CSV file. Skips comment lines starting with `#`.

### filter_by_tag(records, tag)
Return only records matching the given tag.

### compute_stats(records)
Returns count, mean, median, stdev, min, max over record values.

### normalize(records)
Min-max normalize values to [0, 1]. Returns a new list.
```

---

## Files
---

## Stack

- **LLM + tool use** — Anthropic Claude 3.5 Haiku
- **Structured validation** — Pydantic v2
- **AST parsing** — Python `ast` module
- **CI** — GitHub Actions

---

Built by Anish R. Yerramsetti — Data Engineering + Mathematics @ Texas A&M