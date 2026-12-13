#!/usr/bin/env bash
# Werdens OS — maak één .deb met dpkg-deb, zonder nfpm en zonder root.
#
#   ./make-deb.sh <repo-map> <app-id> <versie> <uit-map>
#
# Bootst na wat packaging/linux/package.sh met nfpm doet: dezelfde bestanden op
# dezelfde plekken, alleen het control-bestand wordt hier geschreven in plaats
# van door nfpm gegenereerd.
set -euo pipefail

REPO="$1"; ID="$2"; VERSION="$3"; OUT="$4"
APP_ID="nl.werdensmedia.$ID"
HERE="$REPO/packaging/linux"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
STAGE="$WORK/root"
ARCH="$(dpkg --print-architecture)"
DEB_VERSION="${VERSION/-/\~}"   # 0.2.0-rc.1 -> 0.2.0~rc.1, zodat pre-releases voor de release sorteren

install -Dm755 "$REPO/target/release/$ID" "$STAGE/usr/bin/$ID"
[[ -x "$REPO/target/release/$ID-cli" ]] && install -Dm755 "$REPO/target/release/$ID-cli" "$STAGE/usr/bin/$ID-cli"
strip "$STAGE/usr/bin/"* 2>/dev/null || true

[[ -f "$HERE/$APP_ID.desktop" ]] && install -Dm644 "$HERE/$APP_ID.desktop" "$STAGE/usr/share/applications/$APP_ID.desktop"
[[ -f "$HERE/$APP_ID.mime.xml" ]] && install -Dm644 "$HERE/$APP_ID.mime.xml" "$STAGE/usr/share/mime/packages/$APP_ID.xml"
if [[ -f "$HERE/$APP_ID.metainfo.xml.in" ]]; then
  mkdir -p "$STAGE/usr/share/metainfo"
  sed -e "s|@VERSION@|$VERSION|g" -e "s|@DATE@|$(date -u +%Y-%m-%d)|g" \
    "$HERE/$APP_ID.metainfo.xml.in" >"$STAGE/usr/share/metainfo/$APP_ID.metainfo.xml"
fi
[[ -d "$REPO/assets/app-icon/hicolor" ]] && cp -R "$REPO/assets/app-icon/hicolor" "$STAGE/usr/share/icons/"

mkdir -p "$STAGE/usr/share/doc/$ID"
for doc in LICENSE-MIT LICENSE-APACHE NOTICE; do
  [[ -f "$REPO/$doc" ]] && install -Dm644 "$REPO/$doc" "$STAGE/usr/share/doc/$ID/$doc"
done

mkdir -p "$STAGE/DEBIAN"
cat >"$STAGE/DEBIAN/control" <<EOF
Package: $ID
Version: $DEB_VERSION
Section: office
Priority: optional
Architecture: $ARCH
Maintainer: Werdens Media <media@werdens.nl>
Homepage: https://github.com/Theberas04/werdens-kantoor
Description: Werdens Media's office app (part of Werdens OS)
 De Nederlandstalige office-app van Werdens OS. Native (Rust + egui), offline,
 en onderdeel van de Werdens Media-suite naast Werdens Kantoor.
Depends: libc6 (>= 2.35), libgcc-s1, libxkbcommon0, libvulkan1 | libegl1
Recommends: libwayland-client0, libx11-6, libxkbcommon-x11-0, libxcursor1, libxi6, libxrandr2, mesa-vulkan-drivers, xdg-desktop-portal
EOF

mkdir -p "$OUT"
dpkg-deb --root-owner-group --build "$STAGE" "$OUT/${ID}_${DEB_VERSION}_${ARCH}.deb" >/dev/null
echo "  -> $OUT/${ID}_${DEB_VERSION}_${ARCH}.deb"
