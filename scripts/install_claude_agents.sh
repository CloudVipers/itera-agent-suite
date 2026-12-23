#!/usr/bin/env bash
# Alternativa al plugin: copia los subagentes de Claude Code a una carpeta de agentes.
#   ./scripts/install_claude_agents.sh                 → ~/.claude/agents (global, nombres sin prefijo)
#   ./scripts/install_claude_agents.sh <repo>/.claude/agents   → solo ese proyecto
# Sobrescribe los archivos con el mismo nombre (avisa cuáles). Para actualizar, vuelve a ejecutarlo.
# Lo recomendado es el plugin (/plugin install), que se actualiza solo y no choca con otros agentes.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/plugins/itera-agent-suite/agents"
DEST="${1:-$HOME/.claude/agents}"

python3 "$ROOT/scripts/generate_claude_agents.py" "$ROOT" --check
mkdir -p "$DEST"

overwritten=0
for f in "$SRC"/*.md; do
  name="$(basename "$f")"
  if [ -e "$DEST/$name" ] && ! cmp -s "$f" "$DEST/$name"; then
    echo "sobrescribe: $DEST/$name"
    overwritten=$((overwritten + 1))
  fi
  cp "$f" "$DEST/$name"
done
echo "$(ls "$SRC"/*.md | wc -l) subagentes copiados a $DEST ($overwritten sobrescritos). Reinicia Claude Code o usa /agents."
