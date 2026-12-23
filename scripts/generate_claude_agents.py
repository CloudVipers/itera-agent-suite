"""Genera los subagentes de Claude Code a partir de los agentes de Kiro.

Fuente única: .kiro/agents/<slug>.json (descripción y herramientas) y
.kiro/agents/<slug>/agent.md (prompt). Salida: el plugin de Claude Code en
plugins/itera-agent-suite/agents/<slug>.md, con frontmatter YAML.

Herramientas Kiro → Claude Code:
  read     → Read, Grep, Glob
  write    → Write, Edit
  shell    → Bash
  web      → WebFetch, WebSearch
  subagent → Agent (lanza los demás agentes de la suite; solo el orquestador lo tiene)

Las reglas finas de permisos de Kiro (allow/ask/deny por ruta o comando) no
tienen equivalente en el frontmatter de un subagente: en Claude Code aplican
los permisos de la sesión del usuario (settings.json / modo de permisos).

Uso (desde la raíz del repo):
  python3 scripts/generate_claude_agents.py .          # genera
  python3 scripts/generate_claude_agents.py . --check  # falla si hay diferencias
"""
import json
import os
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else "."
CHECK = "--check" in sys.argv[2:]
KIRO_DIR = os.path.join(REPO, ".kiro", "agents")
PLUGIN = "itera-agent-suite"
OUT_DIR = os.path.join(REPO, "plugins", PLUGIN, "agents")

TOOL_MAP = {
    "read": ["Read", "Grep", "Glob"],
    "write": ["Write", "Edit"],
    "shell": ["Bash"],
    "web": ["WebFetch", "WebSearch"],
    "subagent": ["Agent"],
}

# Referencias de los prompts a la ruta de Kiro: se aclaran para Claude Code.
REWRITES = [
    (
        "All agents live in `.kiro/agents/<slug>/agent.md`.",
        "All agents live in `.kiro/agents/<slug>/agent.md` (Kiro). In Claude Code they are "
        f"subagents named `{PLUGIN}:<slug>`: dispatch each task with the Agent tool and "
        f"`subagent_type: \"{PLUGIN}:<slug>\"`, giving each one a self-contained prompt (the "
        "goal, the files or paths, the context from earlier agents and the expected output), "
        "since it does not see this conversation. Launch independent tasks in parallel in the "
        "same turn. If the Agent tool is not available in this session, return the plan "
        "(agents, order, parallel groups, gates) so the main conversation dispatches it.",
    ),
    (
        "exists in `.kiro/agents/`",
        f"exists in the suite (`.kiro/agents/` in Kiro, `{PLUGIN}:<slug>` in Claude Code)",
    ),
    (
        "real agent slug in `.kiro/agents/`",
        f"real agent slug of the suite (`.kiro/agents/` in Kiro, `{PLUGIN}:<slug>` in Claude Code)",
    ),
]


def tools_for(kiro_tools, slug):
    out = []
    for t in kiro_tools:
        if t not in TOOL_MAP:
            sys.exit(f"{slug}: herramienta Kiro desconocida '{t}' (agrégala a TOOL_MAP)")
        for name in TOOL_MAP[t]:
            if name not in out:
                out.append(name)
    return out


def render(slug):
    with open(os.path.join(KIRO_DIR, f"{slug}.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    if cfg.get("name") != slug:
        sys.exit(f"{slug}.json: name '{cfg.get('name')}' no coincide con el archivo")
    prompt_ref = cfg.get("prompt", "")
    if prompt_ref != f"file://./{slug}/agent.md":
        sys.exit(f"{slug}.json: prompt inesperado '{prompt_ref}'")
    with open(os.path.join(KIRO_DIR, slug, "agent.md"), encoding="utf-8") as f:
        body = f.read()
    for old, new in REWRITES:
        body = body.replace(old, new)
    desc = " ".join(cfg["description"].split())
    tools = tools_for(cfg.get("tools", []), slug)
    # json.dumps produce un escalar YAML entre comillas dobles válido (dos puntos, #, etc.).
    lines = [
        "---",
        f"name: {slug}",
        f"description: {json.dumps(desc, ensure_ascii=False)}",
        f"tools: {', '.join(tools)}",
        "model: inherit",
        "---",
        "",
    ]
    return "\n".join(lines) + body.rstrip("\n") + "\n"


def main():
    slugs = sorted(f[:-5] for f in os.listdir(KIRO_DIR) if f.endswith(".json"))
    dirs = sorted(
        d for d in os.listdir(KIRO_DIR) if os.path.isfile(os.path.join(KIRO_DIR, d, "agent.md"))
    )
    if slugs != dirs:
        sys.exit(
            "JSON y carpetas no coinciden. Sin JSON: "
            f"{sorted(set(dirs) - set(slugs))}; sin agent.md: {sorted(set(slugs) - set(dirs))}"
        )
    expected = {f"{s}.md": render(s) for s in slugs}
    os.makedirs(OUT_DIR, exist_ok=True)
    current = {f for f in os.listdir(OUT_DIR) if f.endswith(".md")}
    stale = sorted(current - set(expected))
    changed = []
    for name, content in expected.items():
        path = os.path.join(OUT_DIR, name)
        old = None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                old = f.read()
        if old != content:
            changed.append(name)
            if not CHECK:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
    if CHECK:
        if changed or stale:
            sys.exit(
                f"Desactualizado: {len(changed)} por regenerar, {len(stale)} sobrantes. "
                "Ejecuta: python3 scripts/generate_claude_agents.py ."
            )
        print(f"OK: {len(expected)} subagentes al día")
        return
    for name in stale:
        os.remove(os.path.join(OUT_DIR, name))
    print(f"{len(expected)} subagentes ({len(changed)} escritos, {len(stale)} eliminados) en {OUT_DIR}")


if __name__ == "__main__":
    main()
