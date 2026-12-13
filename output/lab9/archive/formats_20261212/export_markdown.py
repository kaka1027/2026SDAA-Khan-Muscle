"""导出当前 Lab 9 正文、完整数据字典与等价 PlantUML 图。"""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from html import unescape

from lxml import html


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "submission_20261212"
TARGET = ROOT.parent.parent / "Lab9_Database_Design.md"
DIAGRAMS = ROOT / "plantuml"
DIAGRAMS.mkdir(exist_ok=True)

specification = importlib.util.spec_from_file_location("lab9_build", SOURCE / "build.py")
build = importlib.util.module_from_spec(specification)
specification.loader.exec_module(build)
tables = build.read_schema()

definitions = []


def capture(number, heading, caption, entries, relations, height, schema):
    definitions.append((number, heading, caption, entries, relations))
    return ""


build.figure = capture
build.diagrams(tables)


def plantuml_source(number, entries, relations):
    lines = [
        f"@startuml lab9_er_{number}",
        "!pragma layout smetana",
        "skinparam backgroundColor white",
        "skinparam defaultFontName Microsoft YaHei",
        "skinparam shadowing false",
        "skinparam linetype ortho",
        "hide circle",
        "hide methods",
        "",
    ]
    for name, _, _, visible_fields, external in entries:
        table = tables[name]
        color = "#F1F3F3" if external else "#EEF4F3"
        lines.append(f'entity "{table["title"]}\\n{name}" as {name} {color} {{')
        field_map = {field[0]: field for field in table["fields"]}
        for field_name in visible_fields:
            field = field_map[field_name]
            markers = [marker for marker in ("PK", "FK", "UQ") if marker in field[3]]
            annotation = f' <<{", ".join(markers)}>>' if markers else ""
            lines.append(f"  {field_name} : {field[1]}{annotation}")
        lines.extend(["}", ""])
    for relation in relations:
        left, _, left_count, right, _, right_count, *_ = relation
        lines.append(f'{left} "{left_count}" -- "{right_count}" {right}')
    lines.extend(["", "@enduml", ""])
    return "\n".join(lines)


sources = [
    plantuml_source(number, entries, relations)
    for number, _, _, entries, relations in definitions
]
for number, source in enumerate(sources):
    (DIAGRAMS / f"er-{number}.puml").write_text(source, encoding="utf-8")


def inline(node):
    value = node.text or ""
    for child in node:
        if child.tag == "br":
            value += "<br>"
        elif child.tag == "code":
            value += f"`{inline(child)}`"
        elif child.tag in ("strong", "b"):
            value += f"**{inline(child)}**"
        elif child.tag in ("em", "i"):
            value += f"*{inline(child)}*"
        elif child.tag == "a":
            value += f'[{inline(child)}]({child.get("href", "")})'
        else:
            value += inline(child)
        value += child.tail or ""
    return re.sub(r"\s+", " ", value).strip()


def markdown_table(node):
    rows = []
    for row in node.xpath("./thead/tr | ./tbody/tr | ./tr"):
        rows.append([inline(cell).replace("|", "\\|") for cell in row])
    lines = ["| " + " | ".join(rows[0]) + " |",
             "| " + " | ".join(["---"] * len(rows[0])) + " |"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows[1:])
    return "\n".join(lines)


figure_index = 0


def blocks(node):
    global figure_index
    if node.tag in ("script", "style", "svg"):
        return []
    if node.tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return [f'{"#" * int(node.tag[1])} {inline(node)}']
    if node.tag == "p":
        return [inline(node)]
    if node.tag == "table":
        return [markdown_table(node)]
    if node.tag in ("ol", "ul"):
        items = []
        for number, child in enumerate(node, start=1):
            prefix = f"{number}." if node.tag == "ol" else "-"
            items.append(f"{prefix} {inline(child)}")
        return ["\n".join(items)]
    if node.tag == "figure":
        result = []
        for child in node:
            if child.tag == "svg":
                result.append(f"```plantuml\n{sources[figure_index].rstrip()}\n```")
                figure_index += 1
            elif child.tag == "figcaption":
                result.append(inline(child))
            else:
                result.extend(blocks(child))
        return result
    result = []
    for child in node:
        result.extend(blocks(child))
    return result


source_path = SOURCE / "lab9.html"
document = html.fromstring(source_path.read_text(encoding="utf-8"))
main = document.xpath("//body/main")[0]
output = "\n\n".join(blocks(main)) + "\n"
assert figure_index == 7
assert len(tables) == 40
assert sum(len(table["fields"]) for table in tables.values()) == 369
assert output.count("```plantuml\n") == 7

# 每条当前正文和每个表格单元格均须存在，去掉的只有标记和空白。
def normalize(value):
    value = unescape(value).replace("\\|", "|")
    return re.sub(r"[\s`*]", "", value)


normalized_output = normalize(output)
checked_texts = 0
for node in main.xpath(".//p | .//h1 | .//h2 | .//h3 | .//td | .//th | .//li | .//figcaption"):
    if node.xpath("ancestor::svg"):
        continue
    expected = normalize("".join(node.itertext()))
    assert expected in normalized_output, (node.tag, expected[:150])
    checked_texts += 1

# 从生成代码反读关系，逐条核对左右实体及两个线端的基数。
cardinalities = []
for definition, source in zip(definitions, sources, strict=True):
    number, heading, caption, entries, relations = definition
    parsed = re.findall(r'^(\w+) "([^"]+)" -- "([^"]+)" (\w+)$', source, re.MULTILINE)
    expected = [(relation[0], relation[2], relation[5], relation[3]) for relation in relations]
    assert parsed == expected, number
    for entry in entries:
        assert f"as {entry[0]} " in source
    cardinalities.append({"figure": number, "entities": len(entries), "relations": len(relations)})

TARGET.write_text(output, encoding="utf-8")
print(f"Exported {TARGET}")

# 用现有 VS Code PlantUML 和 Java 运行实际语法检查并保存渲染证据。
extensions = Path(os.environ["USERPROFILE"]) / ".vscode/extensions"
java = next(extensions.glob("redhat.java-*/jre/*/bin/java.exe"))
jar = next(extensions.glob("jebbs.plantuml-*/plantuml.jar"))
for number, source in enumerate(sources):
    process = subprocess.run(
        [str(java), "-jar", str(jar), "-charset", "UTF-8", "-tsvg", "-pipe"],
        input=source.encode("utf-8"), capture_output=True, check=False,
    )
    assert process.returncode == 0, (number, process.stderr.decode("utf-8", errors="replace"))
    rendered = process.stdout.decode("utf-8")
    assert "<svg" in rendered and "Syntax Error" not in rendered, number
    (DIAGRAMS / f"er-{number}.svg").write_bytes(process.stdout)
    print(f"Validated PlantUML er-{number}")

validation = {
    "source": str(source_path),
    "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
    "output": str(TARGET),
    "output_sha256": hashlib.sha256(TARGET.read_bytes()).hexdigest(),
    "tables": len(tables),
    "fields": sum(len(table["fields"]) for table in tables.values()),
    "text_blocks_checked": checked_texts,
    "plantuml_figures": len(sources),
    "entity_and_cardinality_checks": cardinalities,
    "plantuml_syntax_and_render": "PASS",
}
(ROOT / "markdown_validation.json").write_text(
    json.dumps(validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("All text, tables, fields, diagram entities and cardinalities verified.")


if __name__ == "__main__":
    sys.stdout.flush()
