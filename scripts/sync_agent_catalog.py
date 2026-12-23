"""Inserta el catálogo real de agentes en los prompts que asignan agentes (AI-DLC).

El planificador y el líder de Inception deben asignar solo agentes que existen. Leer
.kiro/agents/ no sirve cuando la suite está instalada globalmente (~/.kiro/agents en
Kiro, plugin en Claude Code), así que el catálogo va dentro del prompt, generado desde
los .kiro/agents/<slug>.json, entre los marcadores <!-- agent-catalog:start/end -->.
Si el bloque no existe, se agrega antes de "### Rules".

Uso (desde la raíz del repo):
  python3 scripts/sync_agent_catalog.py .          # actualiza
  python3 scripts/sync_agent_catalog.py . --check  # falla si está desactualizado
Después ejecuta scripts/generate_claude_agents.py para regenerar el plugin.
"""
import json
import os
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else "."
CHECK = "--check" in sys.argv[2:]
KIRO_DIR = os.path.join(REPO, ".kiro", "agents")
TARGETS = ["aidlc-workflow-planner", "aidlc-inception-lead"]
START = "<!-- agent-catalog:start (generado por scripts/sync_agent_catalog.py; no editar) -->"
END = "<!-- agent-catalog:end -->"


def catalog():
    rows = []
    for f in sorted(os.listdir(KIRO_DIR)):
        if not f.endswith(".json"):
            continue
        with open(os.path.join(KIRO_DIR, f), encoding="utf-8") as fh:
            cfg = json.load(fh)
        desc = " ".join(cfg["description"].split()).replace("|", "/")
        rows.append(f"| `{f[:-5]}` | {desc} |")
    return "\n".join(
        [
            START,
            "### Agent Catalog (authoritative)",
            "",
            "These are all the agents of the suite. Assign only slugs from this table; do not "
            "look for agent files on disk (the suite may be installed globally). In Claude Code "
            "each slug runs as the subagent `itera-agent-suite:<slug>`. If a needed specialty is "
            "missing, say so in the plan instead of inventing an agent.",
            "",
            "| Slug | Use For |",
            "|------|---------|",
            *rows,
            END,
        ]
    )


def main():
    block = catalog()
    stale = []
    for slug in TARGETS:
        path = os.path.join(KIRO_DIR, slug, "agent.md")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if START in text:
            head, rest = text.split(START, 1)
            if END not in rest:
                sys.exit(f"{slug}: falta {END}")
            new = head + block + rest.split(END, 1)[1]
        else:
            if text.count("\n### Rules\n") != 1:
                sys.exit(f"{slug}: no encuentro un único '### Rules' para insertar el catálogo")
            new = text.replace("\n### Rules\n", "\n" + block + "\n\n### Rules\n")
        if new != text:
            stale.append(slug)
            if not CHECK:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(new)
    if CHECK and stale:
        sys.exit(f"Catálogo desactualizado en: {stale}. Ejecuta: python3 scripts/sync_agent_catalog.py .")
    print(f"OK: catálogo de agentes {'al día' if CHECK else 'actualizado'} en {TARGETS}")


if __name__ == "__main__":
    main()
