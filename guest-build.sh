#!/usr/bin/env bash
#
# WERDENS-OS-GUEST-BUILD
#
# Draait ín de container (als root). Haalt de vijf Werdens Media-repo's op,
# bouwt er .deb-pakketten van, en maakt daar de Werdens OS live-ISO van.
#
# Wordt normaal door werdens-os.sh op de Proxmox-host gestart, maar kan ook los:
#   bash guest-build.sh
#
# Omgevingsvariabelen: WERDENS_DIR (waar de repo's komen) VERSION
#
# Alles komt ook in /root/werdens-build.log te staan.
#
set -uo pipefail

REPO="${REPO:-Theberas04/werdens-os}"
BRANCH="${BRANCH:-main}"
WERDENS_DIR="${WERDENS_DIR:-/root/werdens}"
VERSION="${VERSION:-0.1.0}"
LOG="${LOG:-/root/werdens-build.log}"

# De vijf apps, en de repo-map zoals build-debs-sequential.sh die verwacht.
APPS=(
  "werdens-kantoor"
  "werdens-tekst"
  "werdens-reken"
  "werdens-presentatie"
  "werdens-pdf"
)

FOUTEN=0
zeg()   { printf '%s\n' "$*"; }
stap()  { printf '\n\033[1m== %s\033[0m\n' "$*"; }
ok()    { printf '  \033[32mok\033[0m   %s\n' "$*"; }
let_op(){ printf '  \033[33mlet op\033[0m %s\n' "$*"; }
fout()  { printf '  \033[31m[fout]\033[0m %s\n' "$*"; FOUTEN=$((FOUTEN + 1)); }

# Alles wat hierna komt gaat ook naar het logbestand.
exec > >(tee -a "$LOG") 2>&1

stap "Controles in de container"

[ "$(id -u)" -eq 0 ] && ok "root" || { fout "dit script moet als root draaien (nu uid $(id -u))"; exit 1; }

if [ ! -d /proc/1/root ]; then
    fout "geen werkende /proc — draait dit wel in een container?"
fi

DF_VRIJ="$(df -Pk / | awk 'NR==2 {print int($4/1024/1024)}')"
if [ "$DF_VRIJ" -lt 18 ]; then
    fout "te weinig vrije schijf: ${DF_VRIJ} GB, er is minimaal 18 GB nodig"
    zeg "     geef de container meer schijf (DISK=40 bash werdens-os.sh) of ruim op"
    exit 1
fi
ok "${DF_VRIJ} GB vrij"

stap "Bouwstenen installeren"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
    live-build debootstrap squashfs-tools xorriso \
    syslinux-common isolinux syslinux-efi grub-efi-amd64-bin grub-pc-bin mtools \
    git curl ca-certificates gnupg file xz-utils zstd \
    build-essential pkg-config libasound2-dev libssl-dev \
    libx11-dev libxcursor-dev libxrandr-dev libxi-dev libxkbcommon-dev \
    libwayland-dev libgl1-mesa-dev libegl1-mesa-dev \
    libfontconfig1-dev libfreetype6-dev \
    >/dev/null
for cmd in lb debootstrap mksquashfs xorriso git cargo; do
    command -v "$cmd" >/dev/null 2>&1 && ok "$cmd" || let_op "$cmd nog niet aanwezig"
done

stap "Rust installeren"
if ! command -v cargo >/dev/null 2>&1; then
    if curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable >/dev/null 2>&1; then
        ok "rustup geïnstalleerd"
    else
        fout "rustup installeren mislukt"
        exit 1
    fi
fi
# shellcheck disable=SC1091
. "$HOME/.cargo/env"
ok "cargo $(cargo --version 2>/dev/null | awk '{print $2}')"

stap "Werdens-repo's ophalen"
mkdir -p "$WERDENS_DIR"
for app in "${APPS[@]}"; do
    if [ -d "$WERDENS_DIR/$app/.git" ]; then
        if ( cd "$WERDENS_DIR/$app" && git fetch -q origin && git reset -q --hard origin/main ); then
            ok "$app bijgewerkt"
        else
            fout "$app bijwerken mislukt"
        fi
    elif git clone -q --depth 1 "https://github.com/Theberas04/$app.git" "$WERDENS_DIR/$app"; then
        ok "$app opgehaald"
    else
        fout "$app ophalen mislukt (staat de repo publiek?)"
    fi
done

KIT="$WERDENS_DIR/werdens-os/build"
if [ -d "$KIT" ]; then
    ( cd "$WERDENS_DIR/werdens-os" && git fetch -q origin && git reset -q --hard origin/main ) 2>/dev/null
    ok "bouwkit bijgewerkt"
else
    if git clone -q "https://github.com/$REPO.git" "$WERDENS_DIR/werdens-os"; then
        KIT="$WERDENS_DIR/werdens-os/build"
        ok "bouwkit opgehaald"
    else
        fout "bouwkit ophalen mislukt"
        exit 1
    fi
fi
[ -x "$KIT/build-debs-sequential.sh" ] || chmod +x "$KIT"/*.sh "$KIT"/config/hooks/*.hook.chroot "$KIT"/auto/config 2>/dev/null

[ "$FOUTEN" -eq 0 ] || { zeg ""; zeg "Stop: $FOUTEN fout(en) hierboven."; exit 1; }

stap "De vijf .deb-pakketten bouwen (dit is het langste stuk)"
zeg "  de release-builds zijn zwaar: reken op 1 tot 2 uur voor alle vijf"
if ! "$KIT/build-debs-sequential.sh" "$WERDENS_DIR"; then
    DEBS="$(ls -1 "$KIT"/packages/*.deb 2>/dev/null | wc -l)"
    if [ "$DEBS" -eq 0 ]; then
        fout "geen enkele .deb gebouwd — zie de fouten hierboven"
        exit 1
    fi
    let_op "niet alle vijf de apps zijn gelukt ($DEBS van 5)"
    zeg "     ontbrekend: $(for a in "${APPS[@]}"; do
        ls "$KIT"/packages/"${a//-/}"_*.deb >/dev/null 2>&1 || printf '%s ' "$a"
    done)"
    zeg "     de ISO wordt wel gerold, met de pakketten die er zijn"
fi
ok "$(ls -1 "$KIT"/packages/*.deb 2>/dev/null | wc -l) pakket(ten) in $KIT/packages"

stap "De Werdens OS ISO bouwen"
if ! ( cd "$KIT" && ./build-iso.sh ); then
    fout "de ISO bouwen is mislukt"
    exit 1
fi

ISO="$(ls -1 "$KIT"/live-image-*.hybrid.iso 2>/dev/null | head -1)"
[ -n "$ISO" ] || { fout "geen ISO gevonden"; exit 1; }
ok "$ISO ($(du -h "$ISO" | cut -f1))"

stap "Klaar"
zeg "  De host haalt de ISO hier op met: pct pull <CTID> $ISO /root/"
zeg "  Op USB:  dd if=$(basename "$ISO") of=/dev/sdX bs=4M status=progress oflag=sync"
exit 0
