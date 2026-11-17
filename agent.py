import os
import ast
import json
import time
from pathlib import Path

import anthropic
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# pydantic models to keep the parsed AST data structured
class FunctionInfo(BaseModel):
    name: str
    args: list[str]
    docstring: str
    signature: str

class ClassInfo(BaseModel):
    name: str
    docstring: str
    methods: list[FunctionInfo]

class FileInfo(BaseModel):
    filename: str
    module_doc: str
    functions: list[FunctionInfo]
    classes: list[ClassInfo]
    imports: list[str]


def parse_file(source_code, filename):
    """use ast to pull out functions, classes, docstrings from a python file"""
    try:
        tree = ast.parse(source_code)
    except SyntaxError as e:
        return FileInfo(filename=filename, module_doc=f"syntax error: {e}",
                        functions=[], classes=[], imports=[])

    module_doc = ast.get_docstring(tree) or ""
    functions = []
    classes = []
    imports = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and node.col_offset == 0:
            for alias in node.names:
                imports.append(alias.name)

        elif isinstance(node, ast.ImportFrom) and node.col_offset == 0:
            imports.append(f"from {node.module or '?'} import ...")

        elif isinstance(node, ast.FunctionDef) and node.col_offset == 0:
            args = [a.arg for a in node.args.args]
            sig = f"def {node.name}({', '.join(args)})"
            functions.append(FunctionInfo(
                name=node.name,
                args=args,
                docstring=ast.get_docstring(node) or "",
                signature=sig
            ))

        elif isinstance(node, ast.ClassDef) and node.col_offset == 0:
            methods = []
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    args = [a.arg for a in item.args.args]
                    methods.append(FunctionInfo(
                        name=item.name,
                        args=args,
                        docstring=ast.get_docstring(item) or "",
                        signature=f"def {item.name}({', '.join(args)})"
                    ))
            classes.append(ClassInfo(
                name=node.name,
                docstring=ast.get_docstring(node) or "",
                methods=methods
            ))

    # dedupe imports
    imports = list(dict.fromkeys(imports))

    return FileInfo(
        filename=filename,
        module_doc=module_doc,
        functions=functions,
        classes=classes,
        imports=imports
    )


# ---- tool functions the agent can call ----

def list_python_files(project_dir):
    files = sorted(Path(project_dir).rglob("*.py"))
    result = []
    for f in files:
        rel = str(f.relative_to(project_dir))
        if "__pycache__" not in rel and ".venv" not in rel:
            result.append(rel)
    return json.dumps({"files": result, "count": len(result)})


def read_file(project_dir, filepath):
    full_path = Path(project_dir) / filepath
    if not full_path.exists():
        return json.dumps({"error": f"file not found: {filepath}"})
    content = full_path.read_text(encoding="utf-8")
    return json.dumps({"filepath": filepath, "content": content})


def parse_python(project_dir, filepath):
    full_path = Path(project_dir) / filepath
    if not full_path.exists():
        return json.dumps({"error": f"file not found: {filepath}"})
    source = full_path.read_text(encoding="utf-8")
    info = parse_file(source, filepath)
    return info.model_dump_json()


def write_doc(output_dir, filename, content):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / filename
    dest.write_text(content, encoding="utf-8")
    return json.dumps({"written": str(dest), "size": len(content)})


# ---- tool schemas ----

TOOLS = [
    {
        "name": "list_python_files",
        "description": "list all .py files in the project directory",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_dir": {"type": "string"}
            },
            "required": ["project_dir"]
        }
    },
    {
        "name": "read_file",
        "description": "read the raw contents of a file",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_dir": {"type": "string"},
                "filepath": {"type": "string"}
            },
            "required": ["project_dir", "filepath"]
        }
    },
    {
        "name": "parse_python",
        "description": "parse a python file with ast and return its functions, classes, and docstrings as structured data",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_dir": {"type": "string"},
                "filepath": {"type": "string"}
            },
            "required": ["project_dir", "filepath"]
        }
    },
    {
        "name": "write_doc",
        "description": "write a markdown documentation file to the output directory",
        "input_schema": {
            "type": "object",
            "properties": {
                "output_dir": {"type": "string"},
                "filename": {"type": "string"},
                "content": {"type": "string"}
            },
            "required": ["output_dir", "filename", "content"]
        }
    }
]


SYSTEM = """You are a documentation agent. Your job is to read a Python project and write markdown docs for every module.

Steps:
1. Call list_python_files to see what's in the project
2. For each .py file: call parse_python to get its structure (functions, classes, docstrings)
3. Call write_doc to write a .md file for each module
4. At the end call write_doc to write a README.md that indexes everything

Make docs clear and useful. Include function signatures, what each function does, and any args worth explaining.
Don't stop until every file has been documented and the README is written."""


def run_agent(project_dir, output_dir="./generated_docs"):
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    messages = [{
        "role": "user",
        "content": f"document the project at: {project_dir}\nwrite all docs to: {output_dir}"
    }]

    # stats tracking
    total_in = 0
    total_out = 0
    tool_calls = 0
    docs_written = 0
    t_start = time.time()

    iteration = 0
    max_iter = 25  # safety cap

    while iteration < max_iter:
        iteration += 1

        response = client.messages.create(
            model="claude-haiku-5-5",
            max_tokens=16000,  # thinking counts against this, and write_doc inputs are whole files
            system=SYSTEM,
            tools=TOOLS,
            messages=messages
        )

        total_in += response.usage.input_tokens
        total_out += response.usage.output_tokens

        print(f"[{iteration}] stop={response.stop_reason} | tokens in/out: {response.usage.input_tokens}/{response.usage.output_tokens}")

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            for block in response.content:
                if block.type == "text":
                    print(f"\nagent finished:\n{block.text}")
            break

        if response.stop_reason == "tool_use":
            results = []

            for block in response.content:
                if block.type != "tool_use":
                    continue

                tool_calls += 1
                name = block.name
                inp = block.input
                print(f"  tool: {name}")

                if name == "list_python_files":
                    out = list_python_files(inp["project_dir"])
                elif name == "read_file":
                    out = read_file(inp["project_dir"], inp["filepath"])
                elif name == "parse_python":
                    out = parse_python(inp["project_dir"], inp["filepath"])
                elif name == "write_doc":
                    out = write_doc(inp["output_dir"], inp["filename"], inp["content"])
                    docs_written += 1
                else:
                    out = json.dumps({"error": f"unknown tool: {name}"})

                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": out
                })

            messages.append({"role": "user", "content": results})

    elapsed = round(time.time() - t_start, 1)
    # haiku 5.5 pricing (prompts under 100K tokens): $0.10/M input, $0.50/M output
    cost = round((total_in / 1e6) * 0.10 + (total_out / 1e6) * 0.50, 4)

    print(f"\ndone in {elapsed}s")
    print(f"docs written: {docs_written} | tool calls: {tool_calls}")
    print(f"tokens: {total_in} in / {total_out} out | est. cost: ${cost}")


if __name__ == "__main__":
    import sys
    project = sys.argv[1] if len(sys.argv) > 1 else "./sample_project"
    output = sys.argv[2] if len(sys.argv) > 2 else "./generated_docs"
    print(f"documenting {project} -> {output}\n")
    run_agent(project, output)