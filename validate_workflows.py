#!/usr/bin/env python3
"""Валидатор n8n-воркфлоу.

Проверяет, что каждый JSON-воркфлоу:
  1. корректно парсится как JSON;
  2. содержит обязательные поля n8n (nodes, connections);
  3. у каждого узла есть type, name, position, typeVersion;
  4. все ссылки в connections указывают на существующие узлы;
  5. нет дублирующихся имён узлов.

Запуск:  python validate_workflows.py
Код выхода 0 — все воркфлоу валидны, 1 — есть ошибки.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REQUIRED_TOP = ("nodes", "connections")
REQUIRED_NODE = ("type", "name", "position", "typeVersion")


def validate_workflow(path: Path) -> list[str]:
    """Вернуть список ошибок (пустой — воркфлоу валиден)."""
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"невалидный JSON: {exc}"]

    if not isinstance(data, dict):
        return ["корень файла — не объект"]

    for field in REQUIRED_TOP:
        if field not in data:
            errors.append(f"нет обязательного поля '{field}'")
    if errors:
        return errors

    nodes = data.get("nodes")
    connections = data.get("connections")
    if not isinstance(nodes, list) or not nodes:
        errors.append("nodes — непустой массив")
    if not isinstance(connections, dict):
        errors.append("connections — объект")
    if errors:
        return errors

    names: set[str] = set()
    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"узел #{i} — не объект")
            continue
        for field in REQUIRED_NODE:
            if field not in node:
                errors.append(f"узел #{i} ({node.get('name','?')}): нет поля '{field}'")
        name = node.get("name")
        if not name:
            errors.append(f"узел #{i}: пустое имя")
        elif name in names:
            errors.append(f"дублирующееся имя узла: '{name}'")
        else:
            names.add(name)
        pos = node.get("position")
        if not (isinstance(pos, list) and len(pos) == 2):
            errors.append(f"узел '{node.get('name','?')}': position — [x, y]")

    # Проверка ссылок в connections.
    for src, conns in connections.items():
        if src not in names:
            errors.append(f"connections: источник '{src}' — нет такого узла")
            continue
        if not isinstance(conns, dict) or "main" not in conns:
            errors.append(f"connections['{src}']: нет 'main'")
            continue
        for output in conns["main"]:
            if not isinstance(output, list):
                errors.append(f"connections['{src}'].main: элемент — не массив")
                continue
            for link in output:
                if not isinstance(link, dict) or "node" not in link:
                    errors.append(f"connections['{src}']: ссылка без 'node'")
                    continue
                if link["node"] not in names:
                    errors.append(
                        f"connections['{src}']: цель '{link['node']}' — нет такого узла"
                    )

    return errors


def main() -> int:
    wf_dir = Path(__file__).parent / "workflows"
    if not wf_dir.is_dir():
        print(f"[validate] нет каталога workflows: {wf_dir}")
        return 1

    files = sorted(wf_dir.glob("*.json"))
    if not files:
        print("[validate] нет JSON-воркфлоу")
        return 1

    all_ok = True
    for f in files:
        errs = validate_workflow(f)
        if errs:
            all_ok = False
            print(f"[FAIL] {f.name}:")
            for e in errs:
                print(f"        - {e}")
        else:
            print(f"[OK]   {f.name}")

    if all_ok:
        print(f"\n[validate] все {len(files)} воркфлоу валидны.")
        return 0
    print("\n[validate] есть ошибки — см. выше.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())