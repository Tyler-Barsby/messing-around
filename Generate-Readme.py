import re
import ast
import os
from pathlib import Path

FILES_MD       = "files.md"
README_FILE    = "README.md"
PROJECT_NAME   = "messing-around"
REPO_URL       = "https://github.com/Tyler-Barsby/messing-around/blob/main"
ASSETS_DIR     = "Assets"
SCANNED_MARKER = "✓"

SECTION_MARKERS = {
    "Root":       "<!-- section:root -->",
    "Python":     "<!-- section:python -->",
    "JavaScript": "<!-- section:javascript -->",
}


def read_files_md_with_metadata(md_file):
    if not os.path.exists(md_file):
        print(f"Config file not found: {md_file}")
        return None, None

    with open(md_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    entries = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        raw_entry = re.sub(r"^[*\-]\s*", "", stripped)
        already_scanned = raw_entry.startswith(SCANNED_MARKER)
        filename = raw_entry.lstrip(SCANNED_MARKER).strip()

        entries.append({
            "filename": filename,
            "already_scanned": already_scanned,
            "line_index": i,
        })

    return entries, lines


def mark_file_as_scanned_in_md(md_file, line_index, all_lines):
    line = all_lines[line_index]
    stripped = line.strip()
    list_prefix_match = re.match(r"^(\s*[*\-]\s*)", stripped)

    if list_prefix_match:
        prefix = list_prefix_match.group(1)
        rest = stripped[len(prefix):]
        if not rest.startswith(SCANNED_MARKER):
            all_lines[line_index] = f"{prefix}{SCANNED_MARKER} {rest}\n"
    else:
        if not stripped.startswith(SCANNED_MARKER):
            all_lines[line_index] = f"{SCANNED_MARKER} {stripped}\n"

    with open(md_file, "w", encoding="utf-8") as f:
        f.writelines(all_lines)


def resolve_filepath(filename):
    if os.path.isfile(filename):
        return filename

    suffix = Path(filename).suffix.lower()
    if suffix == ".py":
        candidate = os.path.join("Python", filename)
    elif suffix in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"):
        candidate = os.path.join("JavaScript", filename)
    else:
        candidate = filename

    return candidate if os.path.isfile(candidate) else None


def determine_section_for_filepath(filepath):
    parts = Path(filepath).parts
    parent = parts[0].lower() if len(parts) > 1 else ""
    if parent == "python":
        return "Python"
    elif parent == "javascript":
        return "JavaScript"
    return "Root"


def extract_docstring_from_python_node(node):
    return ast.get_docstring(node) or ""


def parse_functions_from_python_source(source_code):
    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return parse_python_functions_with_regex(source_code)

    functions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append({
                "name": node.name,
                "description": extract_docstring_from_python_node(node),
                "line_number": node.lineno,
            })
    return sorted(functions, key=lambda f: f["line_number"])


def parse_python_functions_with_regex(source_code):
    matches = re.finditer(r"^(?:async\s+)?def\s+(\w+)\s*\(", source_code, re.MULTILINE)
    return [{"name": m.group(1), "description": "", "line_number": m.start()} for m in matches]


def extract_jsdoc_above_position(source_code, position):
    preceding = source_code[:position].rstrip()
    if not preceding.endswith("*/"):
        return ""
    start = preceding.rfind("/**")
    if start == -1:
        return ""
    raw = preceding[start + 3:-2]
    lines = [re.sub(r"^\s*\*\s?", "", l) for l in raw.splitlines()]
    return " ".join(l for l in lines if l).strip()


def parse_functions_from_javascript_source(source_code):
    patterns = [
        re.compile(r"(?:^|[\n;{])\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(", re.MULTILINE),
        re.compile(r"(?:^|[\n;])\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:\(|function)", re.MULTILINE),
        re.compile(r"^\s+(?:async\s+)?(\w+)\s*\([^)]*\)\s*\{", re.MULTILINE),
    ]

    discovered = {}
    for pattern in patterns:
        for match in pattern.finditer(source_code):
            name = match.group(1)
            if name not in discovered:
                discovered[name] = {
                    "name": name,
                    "description": extract_jsdoc_above_position(source_code, match.start()),
                    "line_number": match.start(),
                }
    return sorted(discovered.values(), key=lambda f: f["line_number"])


def detect_language_and_parse_functions(filepath):
    suffix = Path(filepath).suffix.lower()
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        source_code = f.read()

    if suffix == ".py":
        return parse_functions_from_python_source(source_code)
    elif suffix in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"):
        return parse_functions_from_javascript_source(source_code)
    else:
        result = parse_functions_from_python_source(source_code)
        return result or parse_functions_from_javascript_source(source_code)


def build_function_markdown_block(function_data):
    name = function_data["name"]
    description = function_data["description"].strip()
    image_slug = re.sub(r"[^\w]", "_", name).lower()

    return "\n".join([
        f"#### {name}()",
        description if description else f"_Add a description for `{name}` here._",
        f'![{name} function](/{ASSETS_DIR}/{image_slug}.png "{name}")\n',
    ])


def build_file_section_markdown(filepath):
    filename = Path(filepath).name
    file_link = f"{REPO_URL.rstrip('/')}/{filename}"

    functions = detect_language_and_parse_functions(filepath)
    print(f"  Found {len(functions)} function(s): {[f['name'] for f in functions]}")

    blocks = [
        f"## [{filename}]({file_link})\n",
        "_Add a description for this script here._\n",
    ]
    for fn in functions:
        blocks.append(build_function_markdown_block(fn))

    return "\n".join(blocks)


def ensure_readme_has_section_markers():
    if not os.path.exists(README_FILE):
        with open(README_FILE, "w", encoding="utf-8") as f:
            f.write(f"# {PROJECT_NAME}\n")

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    additions = ""
    for marker in SECTION_MARKERS.values():
        if marker not in content:
            additions += f"\n{marker}\n"

    if additions:
        with open(README_FILE, "a", encoding="utf-8") as f:
            f.write(additions)


def append_content_after_section_marker(section_name, new_content):
    marker = SECTION_MARKERS[section_name]

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if marker not in content:
        print(f"  [warn] Section marker for '{section_name}' not found.")
        return

    insert_position = content.find(marker) + len(marker)
    updated = content[:insert_position] + "\n\n" + new_content + content[insert_position:]

    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(updated)


def run():
    entries, all_lines = read_files_md_with_metadata(FILES_MD)
    if entries is None:
        return

    pending = [e for e in entries if not e["already_scanned"]]

    if not pending:
        print("No new files to process — all entries are already marked as scanned.")
        return

    ensure_readme_has_section_markers()

    for entry in pending:
        filename = entry["filename"]
        filepath = resolve_filepath(filename)

        if not filepath:
            print(f"  [skip] Could not find: {filename}")
            continue

        print(f"Scanning {filepath}...")
        section_name = determine_section_for_filepath(filepath)
        new_markdown = build_file_section_markdown(filepath)

        append_content_after_section_marker(section_name, new_markdown)
        mark_file_as_scanned_in_md(FILES_MD, entry["line_index"], all_lines)

        print(f"  Appended under [{section_name}] and marked as scanned.")

    print(f"\nDone. README updated: {README_FILE}")


run()