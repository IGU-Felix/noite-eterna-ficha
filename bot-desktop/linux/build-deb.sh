#!/bin/sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
VERSION_TAG=${VERSION_TAG:-}
OUTPUT_DIR=${OUTPUT_DIR:-"$ROOT_DIR/dist"}

if ! printf '%s' "$VERSION_TAG" | grep -Eq '^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'; then
    printf '%s\n' "VERSION_TAG must use vMAJOR.MINOR.PATCH (for example v1.2.3)." >&2
    exit 1
fi

VERSION=${VERSION_TAG#v}
WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT HUP INT TERM
PACKAGE_ROOT="$WORK_DIR/package"
APP_DIR="$PACKAGE_ROOT/opt/noite-eterna"
DEBIAN_DIR="$PACKAGE_ROOT/DEBIAN"

mkdir -p \
    "$APP_DIR/server" \
    "$APP_DIR/dist" \
    "$APP_DIR/node_modules" \
    "$APP_DIR/bot-desktop/assets" \
    "$APP_DIR/bot-desktop/icons" \
    "$DEBIAN_DIR" \
    "$PACKAGE_ROOT/usr/bin" \
    "$PACKAGE_ROOT/usr/lib/noite-eterna" \
    "$PACKAGE_ROOT/usr/share/applications"

cp "$ROOT_DIR/package.json" "$ROOT_DIR/package-lock.json" "$APP_DIR/"
cp -a "$ROOT_DIR/server/." "$APP_DIR/server/"
cp -a "$ROOT_DIR/dist/." "$APP_DIR/dist/"
cp -a "$ROOT_DIR/node_modules/." "$APP_DIR/node_modules/"
touch "$APP_DIR/.release-prebuilt"
for file in main.py config.py music_service.py requirements.txt updates.py .env.example; do
    cp "$ROOT_DIR/bot-desktop/$file" "$APP_DIR/bot-desktop/"
done
cp -a "$ROOT_DIR/bot-desktop/assets/." "$APP_DIR/bot-desktop/assets/"
cp -a "$ROOT_DIR/bot-desktop/icons/." "$APP_DIR/bot-desktop/icons/"
printf '__version__ = "%s"\n' "$VERSION" > "$APP_DIR/bot-desktop/version.py"

curl --fail --location --retry 3 \
    --output "$PACKAGE_ROOT/usr/bin/cloudflared" \
    "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"

cat > "$DEBIAN_DIR/control" <<EOF
Package: noite-eterna
Version: $VERSION
Section: games
Priority: optional
Architecture: amd64
Depends: python3, python3-venv, python3-tk, nodejs, ffmpeg
Maintainer: IGU-Felix
Description: Aplicativo desktop da ficha Noite Eterna
 Bot Discord, ferramentas da ficha e acesso online.
EOF

cp "$ROOT_DIR/bot-desktop/linux/launch.sh" "$PACKAGE_ROOT/usr/lib/noite-eterna/launch.sh"
cp "$ROOT_DIR/bot-desktop/linux/restart.sh" "$PACKAGE_ROOT/usr/lib/noite-eterna/restart.sh"
cat > "$PACKAGE_ROOT/usr/bin/noite-eterna" <<'EOF'
#!/bin/sh
exec /usr/lib/noite-eterna/launch.sh
EOF
cat > "$PACKAGE_ROOT/usr/share/applications/noite-eterna.desktop" <<'EOF'
[Desktop Entry]
Name=Noite Eterna
Comment=Ficha local e bot de música
Exec=noite-eterna
Icon=/opt/noite-eterna/bot-desktop/assets/ne_ascii.png
Terminal=true
Type=Application
Categories=Game;
EOF

chmod 755 \
    "$PACKAGE_ROOT/usr/bin/noite-eterna" \
    "$PACKAGE_ROOT/usr/bin/cloudflared" \
    "$PACKAGE_ROOT/usr/lib/noite-eterna/launch.sh" \
    "$PACKAGE_ROOT/usr/lib/noite-eterna/restart.sh"
mkdir -p "$OUTPUT_DIR"
dpkg-deb --root-owner-group --build "$PACKAGE_ROOT" \
    "$OUTPUT_DIR/Noite-Eterna-Linux-amd64.deb"
