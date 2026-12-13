#!/usr/bin/env bash
# Werdens OS — bouw de .deb-pakketten van de vijf Werdens Media-apps.
#
#   ./build-debs.sh [--repo-map DIR]
#
# Draait overal waar cargo staat; geen root nodig. De .deb's komen in
# packages/ terecht en worden door build-iso.sh op de ISO gezet.
#
# Elke app bouwt zijn eigen .deb met `packaging/linux/package.sh --formats deb`.
# Dat script wil nfpm (https://nfpm.goreleaser.com); staat dat er niet, dan pakt
# dit script de terugvalroute: de release-binary plus de bestanden uit
# packaging/linux/ in elkaar zetten met dpkg-deb, dat op elke Debian staat.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${REPO_ROOT:-$(cd "$HERE/.." && pwd)}"
OUT="$HERE/packages"
VERSION="${WERDENS_VERSION:-0.1.0}"

# app-id : repo-map
APPS=(
  "werdenstekst:werdens-tekst"
  "werdensreken:werdens-reken"
  "werdenspresentatie:werdens-presentatie"
  "werdenspdf:werdens-pdf"
  "werdenskantoor:werdens-kantoor"
)

mkdir -p "$OUT"
echo "Werdens OS: .deb's bouwen (versie $VERSION)"

for entry in "${APPS[@]}"; do
  id="${entry%%:*}"
  dir="$REPO_ROOT/${entry##*:}"
  [[ -d "$dir" ]] || { echo "overgeslagen: $dir bestaat niet" >&2; continue; }

  echo "== $id ($dir)"
  if command -v nfpm >/dev/null; then
    # De weg die upstream ook loopt: package.sh doet de opbouw en de naamgeving.
    ( cd "$dir" && WERDENS_VERSION="$VERSION" packaging/linux/package.sh --formats deb ) || {
      echo "package.sh faalde voor $id" >&2
      continue
    }
    find "$dir/dist" -name "*${VERSION}*_*.deb" -o -name "*${VERSION}*-*.deb" 2>/dev/null | while read -r deb; do
      cp -v "$deb" "$OUT/"
    done
  else
    echo "  nfpm ontbreekt; gebruik de dpkg-deb-terugvalroute"
    ( cd "$dir" && cargo build --release -p "$id" )
    "$HERE/make-deb.sh" "$dir" "$id" "$VERSION" "$OUT"
  fi
done

echo
echo "Klaar. Pakketten in $OUT:"
ls -1 "$OUT"/*.deb 2>/dev/null || echo "  (geen — zie de meldingen hierboven)"
