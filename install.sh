#!/usr/bin/env bash
# tg-news-plugin installer
# Run once from the plugin directory: bash install.sh

set -e

PLUGIN_DIR="$(cd "$(dirname "$0")" && pwd)"
SKILLS_DST="$HOME/.claude/skills"

echo "=== tg-news-plugin installer ==="
echo "Plugin dir: $PLUGIN_DIR"
echo ""

# ── 1. Virtual environment ──────────────────────────────────────────────────
echo "[1/4] Creating Python virtual environment..."
python3 -m venv "$PLUGIN_DIR/.venv"
"$PLUGIN_DIR/.venv/bin/pip" install -q --upgrade pip
"$PLUGIN_DIR/.venv/bin/pip" install -q -r "$PLUGIN_DIR/requirements.txt"
echo "      OK — .venv created, deps installed"

# ── 2. Preferences config ───────────────────────────────────────────────────
echo "[2/4] Setting up preferences config..."
PREFS="$PLUGIN_DIR/preferences.toml"
if [ ! -f "$PREFS" ]; then
    cp "$PLUGIN_DIR/preferences.example.toml" "$PREFS"
    echo ""
    echo "  ⚠️  ACTION REQUIRED: edit $PREFS"
    echo "       Set your topics and min_score"
    echo ""
else
    echo "      OK — preferences.toml already exists"
fi

# ── 3. Skills → ~/.claude/skills/ (with __PLUGIN_DIR__ substituted) ─────────
echo "[3/4] Installing skills to $SKILLS_DST..."
mkdir -p "$SKILLS_DST"
for skill_dir in "$PLUGIN_DIR/skills"/*/; do
    skill_name="$(basename "$skill_dir")"
    mkdir -p "$SKILLS_DST/$skill_name"
    # Replace __PLUGIN_DIR__ placeholder with actual path
    sed "s|__PLUGIN_DIR__|$PLUGIN_DIR|g" "$skill_dir/SKILL.md" > "$SKILLS_DST/$skill_name/SKILL.md"
    echo "      /$skill_name → installed"
done

# ── 4. SessionStart hook → ~/.claude/settings.json ──────────────────────────
echo "[4/4] Registering SessionStart hook..."
"$PLUGIN_DIR/.venv/bin/python" "$PLUGIN_DIR/install_hook.py"

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo "=== Installation complete ==="
echo ""
echo "Next steps:"
echo "  1. Configure telerag MCP server (see CLAUDE.md → 'Настройка telerag')"
echo "  2. Edit preferences: $PREFS"
echo "  3. Restart Claude Code (hooks loaded at startup)"
echo "  4. Run /tg-news-status to verify"
echo ""
