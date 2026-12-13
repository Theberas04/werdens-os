#!/usr/bin/env bash
#
# WERDENS-OS
#
# Draait op de Proxmox-host (als root). Maakt een container, laat die de vijf
# Werdens Media-apps bouwen en er een live-ISO van Werdens OS van maken, en
# haalt de ISO terug naar de host.
#
#   bash -c "$(curl -fsSL https://raw.githubusercontent.com/Theberas04/werdens-os/main/werdens-os.sh)"
#
# Of lokaal:
#   bash werdens-os.sh
#
# Omgevingsvariabelen:
#   CTID=131                 vast container-ID (standaard: eerste vrije vanaf 130)
#   CORES=6 RAM=8192 DISK=32 (meer cores = sneller; de Rust-builds zijn zwaar)
#   BRIDGE=vmbr0  TEMPLATE_STORAGE=local  ROOTFS_STORAGE=local-lvm
#   ISO_MAP=/root            waar de ISO op de host komt
#
# LET OP: deze container is PRIVILEGED (--unprivileged 0). live-build mount en
# chroot in de container, en dat lukt niet in een unprivileged container. Dat is
# de enige reden; de andere kits van Tom kunnen wel unprivileged blijven.
#
set -uo pipefail

REPO="${REPO:-Theberas04/werdens-os}"
BRANCH="${BRANCH:-main}"
RAW="${REPO_RAW:-https://raw.githubusercontent.com/$REPO/$BRANCH}"

CTID="${CTID:-}"
CORES="${CORES:-6}"
RAM="${RAM:-8192}"
DISK="${DISK:-32}"
BRIDGE="${BRIDGE:-vmbr0}"
TEMPLATE_STORAGE="${TEMPLATE_STORAGE:-local}"
ROOTFS_STORAGE="${ROOTFS_STORAGE:-local-lvm}"
DEBIAN="${DEBIAN:-13}"
ISO_MAP="${ISO_MAP:-/root}"
HOSTNAME_CT="${HOSTNAME_CT:-werdens-os-build}"

FOUTEN=0
zeg()   { printf '%s\n' "$*"; }
stap()  { printf '\n\033[1m== %s\033[0m\n' "$*"; }
ok()    { printf '  \033[32mok\033[0m   %s\n' "$*"; }
let_op(){ printf '  \033[33mlet op\033[0m %s\n' "$*"; }
fout()  { printf '  \033[31m[fout]\033[0m %s\n' "$*"; FOUTEN=$((FOUTEN + 1)); }

# ---------------------------------------------------------------- controles

stap "Controles op de host"

if [ "$(id -u)" -ne 0 ]; then
    fout "dit script moet als root op de Proxmox-host draaien (nu uid $(id -u))"
    exit 1
fi
ok "root"

for cmd in pct pveam curl; do
    if command -v "$cmd" >/dev/null 2>&1; then ok "$cmd"; else fout "$cmd ontbreekt — draai dit op de Proxmox-host"; fi
done
[ "$FOUTEN" -eq 0 ] || { zeg ""; zeg "Stop: dit is geen Proxmox-host."; exit 1; }

HERVATTEN=0
if [ -n "$CTID" ]; then
    if pct status "$CTID" >/dev/null 2>&1; then
        ok "container $CTID bestaat al — ik hervat in plaats van hem opnieuw te maken"
        HERVATTEN=1
    else
        ok "container-ID $CTID (vast)"
    fi
else
    for i in $(seq 130 199); do
        if ! pct status "$i" >/dev/null 2>&1; then CTID="$i"; break; fi
    done
    [ -n "$CTID" ] || { fout "geen vrij container-ID tussen 130 en 199 — geef er zelf een mee: CTID=200 bash ..."; exit 1; }
    ok "container-ID $CTID (vrij gevonden)"
fi

# ---------------------------------------------------------------- template

if [ "$HERVATTEN" -eq 1 ]; then
    stap "Bestaande container $CTID hervatten"
    if pct status "$CTID" | grep -q running; then
        ok "draait al"
    elif pct start "$CTID" >/dev/null 2>&1; then
        ok "gestart"
    else
        fout "container $CTID wil niet starten"; exit 1
    fi
else

stap "Debian $DEBIAN-template"

TEMPLATE="$(pveam list "$TEMPLATE_STORAGE" 2>/dev/null | awk '{print $1}' \
    | grep -E "^${TEMPLATE_STORAGE}:vztmpl/debian-${DEBIAN}-standard_.*_amd64\.tar\.(zst|gz)$" | head -1)"

if [ -z "$TEMPLATE" ]; then
    zeg "  geen debian-${DEBIAN}-template in $TEMPLATE_STORAGE; nu ophalen"
    pveam update >/dev/null 2>&1 || let_op "pveam update gaf een fout, toch verder"
    NAAM="$(pveam available --section system 2>/dev/null | awk '{print $2}' \
        | grep -E "^debian-${DEBIAN}-standard_.*_amd64\.tar\.(zst|gz)$" | head -1)"
    if [ -z "$NAAM" ]; then
        fout "geen debian-${DEBIAN}-template beschikbaar via pveam"
        exit 1
    fi
    if pveam download "$TEMPLATE_STORAGE" "$NAAM" >/dev/null 2>&1; then
        TEMPLATE="$TEMPLATE_STORAGE:vztmpl/$NAAM"
        ok "opgehaald: $NAAM"
    else
        fout "pveam download mislukt voor $NAAM"
        exit 1
    fi
else
    ok "al aanwezig: $TEMPLATE"
fi

# ---------------------------------------------------------------- container

stap "Container $CTID aanmaken"

if ! pct create "$CTID" "$TEMPLATE" \
        --hostname "$HOSTNAME_CT" \
        --cores "$CORES" --memory "$RAM" --swap 1024 \
        --rootfs "$ROOTFS_STORAGE:$DISK" \
        --net0 "name=eth0,bridge=$BRIDGE,ip=dhcp" \
        --unprivileged 0 \
        --features nesting=1 \
        --onboot 0 \
        --description "Werdens OS ISO-bouwer (aangemaakt door werdens-os.sh)" >/dev/null 2>&1; then
    fout "pct create mislukt"
    zeg "  --- pct create uitvoer ---"
    pct create "$CTID" "$TEMPLATE" --cores "$CORES" --memory "$RAM" \
        --rootfs "$ROOTFS_STORAGE:$DISK" --net0 "name=eth0,bridge=$BRIDGE,ip=dhcp" \
        --unprivileged 0 2>&1 | sed 's/^/     /'
    exit 1
fi
ok "container $CTID ($CORES cores, ${RAM} MB, ${DISK} GB, privileged)"

stap "Container starten"
if pct start "$CTID" >/dev/null 2>&1; then
    ok "gestart"
else
    fout "container $CTID wil niet starten"
    zeg "  --- pct config ---"; pct config "$CTID" 2>&1 | sed 's/^/     /'
    zeg "  --- pct start uitvoer ---"; pct start "$CTID" 2>&1 | sed 's/^/     /'
    zeg "     Opruimen kan met: pct destroy $CTID"
    exit 1
fi

zeg "  wachten tot de container op is"
for _ in $(seq 1 60); do
    pct exec "$CTID" -- test -f /etc/debian_version >/dev/null 2>&1 && break
    sleep 2
done

IP="$(pct exec "$CTID" -- ip -4 -o addr show eth0 2>/dev/null | awk '{print $4}' | cut -d/ -f1 | head -1)"
[ -n "$IP" ] && ok "IP-adres $IP" || let_op "nog geen IP-adres op eth0"

fi  # einde aanmaken-of-hervatten

# ---------------------------------------------------------------- bouwen

stap "Bouwen in de container (dit duurt 1 tot 3 uur)"

zeg "  het bouwscript gaat via de host naar binnen (een verse container heeft nog geen curl)"
GAST="$(mktemp)"
if ! curl -fsSL "$RAW/guest-build.sh" -o "$GAST"; then
    fout "guest-build.sh ophalen op de host mislukt"
    rm -f "$GAST"
    exit 1
fi
if ! pct push "$CTID" "$GAST" /root/guest-build.sh --perms 0755; then
    fout "het bouwscript de container in krijgen mislukt"
    rm -f "$GAST"
    exit 1
fi
rm -f "$GAST"
ok "bouwscript in de container"

if ! pct exec "$CTID" -- bash /root/guest-build.sh; then
    fout "het bouwen in de container is mislukt"
    zeg "  logs: pct exec $CTID -- tail -n 200 /root/werdens-build.log"
    zeg "  opnieuw proberen: pct exec $CTID -- bash /root/guest-build.sh"
    exit 1
fi
ok "container klaar"

# ---------------------------------------------------------------- ISO eruit

stap "ISO naar de host halen"
ISO_IN_CT="$(pct exec "$CTID" -- bash -lc 'ls -1 /root/werdens-os/build/live-image-*.hybrid.iso 2>/dev/null | head -1')"

if [ -z "$ISO_IN_CT" ]; then
    fout "geen ISO gevonden in de container"
    zeg "  kijk mee met: pct exec $CTID -- tail -n 100 /root/werdens-build.log"
    exit 1
fi

mkdir -p "$ISO_MAP"
NAAM="$(basename "$ISO_IN_CT")"
if pct pull "$CTID" "$ISO_IN_CT" "$ISO_MAP/$NAAM" >/dev/null 2>&1; then
    ok "$ISO_MAP/$NAAM ($(du -h "$ISO_MAP/$NAAM" | cut -f1))"
else
    fout "ISO ophalen mislukt"
    zeg "  handmatig: pct pull $CTID $ISO_IN_CT $ISO_MAP/$NAAM"
    exit 1
fi

# ---------------------------------------------------------------- klaar

stap "Klaar"
zeg "  ISO:        $ISO_MAP/$NAAM"
zeg "  op USB:     dd if=$ISO_MAP/$NAAM of=/dev/sdX bs=4M status=progress oflag=sync"
zeg "  in Proxmox: qm create 900 --name werdens-os-test --memory 4096 --cores 2 --net0 virtio,bridge=$BRIDGE"
zeg "              qm importdisk 900 $ISO_MAP/$NAAM local-lvm"
zeg "  container:  pct exec $CTID -- bash        (om opnieuw te bouwen)"
zeg "  opruimen:   pct destroy $CTID"
zeg ""
zeg "  Let op: de Werdens Media-apps zijn nog alpha; LibreOffice staat er daarom"
zeg "  standaard naast op de ISO."
exit 0
