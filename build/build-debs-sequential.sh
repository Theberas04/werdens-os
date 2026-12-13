#!/usr/bin/env bash
# Werdens OS — bouw de vijf .deb's één voor één en ruim tussendoor op.
#
# Voor machines met weinig vrije schijf: elke app bouwt, levert zijn .deb af, en
# daarna gaat target/release weg zodat de volgende ruimte heeft.
#
#   ./build-debs-sequential.sh [repo-map]
set -u

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# De repo-map is de map met de vijf Werdens-repo's naast elkaar. Die staat niet
# per se direct boven deze map (de kit kan ook los gekopieerd zijn).
REPO_ROOT="${1:-}"
if [[ -z "$REPO_ROOT" ]]; then
  for candidate in "$HERE/.." "$HERE/../.." "$HERE/../../.."; do
    candidate="$(cd "$candidate" 2>/dev/null && pwd)" || continue
    if [[ -d "$candidate/werdens-kantoor" ]]; then REPO_ROOT="$candidate"; break; fi
  done
fi
[[ -n "$REPO_ROOT" ]] || { echo "error: geef de map met de vijf Werdens-repo's mee, bijv. $0 /home/hermes" >&2; exit 1; }
echo "repo-map: $REPO_ROOT"
VERSION="${WERDENS_VERSION:-0.1.0}"
OUT="$HERE/packages"
mkdir -p "$OUT"

# Kleinste eerst, zodat een fout snel zichtbaar is.
APPS=(
  "werdenspresentatie:werdens-presentatie"
  "werdensreken:werdens-reken"
  "werdenstekst:werdens-tekst"
  "werdenspdf:werdens-pdf"
  "werdenskantoor:werdens-kantoor"
)

fail=0
for entry in "${APPS[@]}"; do
  id="${entry%%:*}"
  dir="$REPO_ROOT/${entry##*:}"
  echo
  echo "=== $id  ($dir)"
  [[ -d "$dir" ]] || { echo "overgeslagen: $dir bestaat niet"; fail=1; continue; }

  if ! ( cd "$dir" && cargo build --release -p "$id" ); then
    echo "BUILD FAALDE: $id"
    fail=1
    continue
  fi

  if ! "$HERE/make-deb.sh" "$dir" "$id" "$VERSION" "$OUT"; then
    echo "PAKKET MAKEN FAALDE: $id"
    fail=1
  fi

  # Ruimte voor de volgende.
  rm -rf "$dir/target/release"
  df -h / | tail -1
done

echo
echo "=== resultaat"
ls -1 "$OUT"/*.deb 2>/dev/null || echo "  (geen .deb's)"
[[ "$fail" -eq 0 ]] && echo "alles gelukt" || echo "met fouten — zie hierboven"
exit "$fail"
