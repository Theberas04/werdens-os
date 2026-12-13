#!/usr/bin/env bash
# Werdens OS — bouw de live-ISO.
#
#   sudo ./build-iso.sh            # volledige ISO
#   sudo ./build-iso.sh --refresh  # ook lb clean + verse apt-cache
#
# Wat je nodig hebt (op de machine die dit draait, niet in de LXC):
#   apt-get install live-build debootstrap squashfs-tools xorriso \
#                   syslinux-common isolinux grub-efi-amd64-bin mtools
#   ~10 GB vrije schijf, en root.
#
# Verwacht resultaat: build/live-image-amd64.hybrid.iso (~1,4 GB), op te starten
# in QEMU/VirtualBox/Proxmox en op een USB-stick.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

[[ "$(id -u)" -eq 0 ]] || { echo "error: draai dit als root (live-build heeft mount/rechten nodig)" >&2; exit 1; }
for tool in lb debootstrap mksquashfs xorriso; do
  command -v "$tool" >/dev/null || { echo "error: $tool ontbreekt — zie de kop van dit script" >&2; exit 1; }
done

# De .deb's van de vijf apps moeten klaarstaan in packages/.
if ! ls packages/*.deb >/dev/null 2>&1; then
  echo "Geen .deb's in packages/ — eerst ./build-debs.sh draaien." >&2
  exit 1
fi
echo "Werdens-apps die meegaan:"
ls -1 packages/*.deb | sed 's|.*/|  |'

# live-build ziet ze als bestanden in de chroot.
mkdir -p config/includes.chroot/opt/werdens/packages
cp -f packages/*.deb config/includes.chroot/opt/werdens/packages/

if [[ "${1:-}" == "--refresh" ]]; then
  lb clean --purge
fi

echo "== lb config"
lb config

echo "== lb build (dit duurt 20-60 minuten)"
lb build

echo
echo "Klaar:"
ls -lh "$HERE"/live-image-*.hybrid.iso 2>/dev/null || echo "  (geen ISO gevonden — zie de uitvoer hierboven)"
