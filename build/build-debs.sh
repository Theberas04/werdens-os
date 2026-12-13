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
# De repo-map is de map met de vijf Werdens-repo's naast elkaar; die staat niet
# per se direct boven deze map (de kit kan ook los gekopieerd zijn).
if [[ -z "${REPO_ROOT:-}" ]]; then
  for candidate in "$HERE/.." "$HERE/../.." "$HERE/../../.."; do
    candidate="$(cd "$candidate" 2>/dev/null && pwd)" || continue
    if [[ -d "$candidate/werdens-kantoor" ]]; then REPO_ROOT="$candidate"; break; fi
  done
fi
[[ -n "${REPO_ROOT:-}" ]] || { echo "error: zet REPO_ROOT op de map met de vijf Werdens-repo's" >&2; exit 1; }
OUT="$HERE/packages"
VERSION="${WERDENS_VERSION:-0.1.0}"

# Zelfde geheugenrem als in build-debs-sequential.sh: zonder dit start cargo net
# zoveel rustc's als er cores zijn en slaat op een container met 8 GB de
# OOM-killer toe.
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-2}"
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS="${CARGO_PROFILE_RELEASE_CODEGEN_UNITS:-16}"
export CARGO_PROFILE_RELEASE_LTO="${CARGO_PROFILE_RELEASE_LTO:-thin}"
export CARGO_PROFILE_RELEASE_OPT_LEVEL="${CARGO_PROFILE_RELEASE_OPT_LEVEL:-2}"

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
