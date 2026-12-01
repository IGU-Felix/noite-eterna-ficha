#!/bin/sh
set -eu

APP_DIR=/opt/noite-eterna
CONFIG_HOME=${XDG_CONFIG_HOME:-"$HOME/.config"}
DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
CONFIG_DIR="$CONFIG_HOME/noite-eterna"
DATA_DIR="$DATA_HOME/noite-eterna"
VENV_DIR="$DATA_DIR/venv"
REQUIREMENTS="$APP_DIR/bot-desktop/requirements.txt"

mkdir -p "$CONFIG_DIR" "$DATA_DIR" "$DATA_DIR/banco de dados"
export NOITE_ETERNA_DATA_DIR="$CONFIG_DIR"
export NOITE_ETERNA_DATABASE_DIR="$DATA_DIR/banco de dados"

if [ ! -x "$VENV_DIR/bin/python" ]; then
    python3 -m venv "$VENV_DIR"
fi

REQUIREMENTS_HASH=$(sha256sum "$REQUIREMENTS" | cut -d ' ' -f 1)
if [ ! -f "$VENV_DIR/.requirements-sha256" ] ||
    [ "$(cat "$VENV_DIR/.requirements-sha256")" != "$REQUIREMENTS_HASH" ]; then
    "$VENV_DIR/bin/python" -m pip install --upgrade pip
    "$VENV_DIR/bin/python" -m pip install -r "$REQUIREMENTS"
    printf '%s\n' "$REQUIREMENTS_HASH" > "$VENV_DIR/.requirements-sha256"
fi

cd "$APP_DIR"
exec "$VENV_DIR/bin/python" "$APP_DIR/bot-desktop/main.py"
