# Autonomous Documentation Agent

An agent that reads a Python project, parses each module with Python's `ast`, and has Claude write a markdown doc for each file plus an index README. There's also a GitHub Action that runs it on the changed files in a PR and posts the docs as a comment.

Built with Python, Anthropic tool use, and Pydantic.

## How it works

`agent.py` gives Claude four tools: `list_python_files`, `read_file`, `parse_python` (AST summary of functions, classes and docstrings, validated with Pydantic) and `write_doc`. Claude calls them in a loop until every file is documented, capped at 25 turns. At the end it prints the token count and an estimated cost.

## GitHub Action

The workflow in `.github/workflows/auto-doc.yml` triggers on any PR that changes `.py` files. It:
1. Detects which files changed in the PR
2. Runs the agent on just those files
3. Posts the generated docs as a collapsible comment on the PR

To enable it, add your `ANTHROPIC_API_KEY` under Settings > Secrets > Actions.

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

## Stack

- Claude Haiku 5.5 with tool use
- Pydantic v2 for the parsed structure
- Python `ast` for parsing
- GitHub Actions

Built by Anish R. Yerramsetti, Data Engineering and Mathematics, Texas A&M
