# Werdens OS — de ISO bouwen

Deze map maakt van Debian 13 (trixie) + KDE Plasma een eigen Werdens OS-image met
de vijf Werdens Media-apps er standaard op, LibreOffice als vangnet, en
Calamares als installer.

## Waarom dit op een andere machine draait dan de agent

De Hermes-LXC heeft **geen root** (`sudo` vraagt een wachtwoord) en **3,6 GB
vrije schijf**. `live-build` heeft root nodig (het mount en chroot) en ongeveer
10 GB. Daarom staat hier het complete bouwgereedschap in plaats van een kant-en-klare
ISO: op de Proxmox-host of een verse VM met één commando.

## In één keer

```bash
# op een Debian 13-machine met root en ~10 GB vrij:
sudo apt-get install live-build debootstrap squashfs-tools xorriso \
                     syslinux-common isolinux grub-efi-amd64-bin mtools

./build-debs.sh          # de vijf apps als .deb (geen root nodig)
sudo ./build-iso.sh      # de ISO (root nodig)

ls -lh live-image-amd64.hybrid.iso
```

`build-iso.sh` kopieert de `.deb`'s de chroot in, laat een hook ze installeren, en
zet de branding. Het resultaat start in QEMU/VirtualBox/Proxmox en op een USB-stick
(`dd if=live-image-amd64.hybrid.iso of=/dev/sdX bs=4M status=progress`).

## Wat erin zit

- **Bureaublad**: KDE Plasma (`kde-plasma-desktop`, `kde-standard`, SDDM).
- **Apps**: Werdens Kantoor (hub), Werdens Tekst, Werdens Reken,
  Werdens Presentatie, Werdens PDF — uit `packages/`.
- **Kantoor-vangnet**: LibreOffice + Nederlandse taalsteun, tot de Werdens-apps
  uit alpha zijn.
- **Installer**: Calamares, met het Werdens Media-merk.
- **Huisstijl**: eigen achtergrond, `PRETTY_NAME="Werdens OS (op Debian GNU/Linux)"`,
  eigen Calamares-merk.

## Bestanden

| Bestand | Wat het doet |
|---|---|
| `build-debs.sh` | Bouwt de vijf `.deb`'s in `packages/` (via nfpm als dat er is, anders met `dpkg-deb`). |
| `make-deb.sh` | De `dpkg-deb`-terugvalroute: dezelfde bestanden op dezelfde plekken als `packaging/linux/package.sh`. |
| `build-iso.sh` | Draait `lb config` + `lb build` en zet de `.deb`'s klaar in de chroot. |
| `auto/config` | De `lb config`-opties: trixie, hybride ISO, syslinux + GRUB-EFI, Nederlandse live-sessie. |
| `config/package-lists/werdenos.list.chroot` | Wat er standaard op staat. |
| `config/hooks/0100-werdens-apps.hook.chroot` | Installeert de `.deb`'s in de chroot. |
| `config/hooks/0200-werdens-branding.hook.chroot` | `os-release`, achtergrond, Calamares-merk. |
| `config/includes.chroot/etc/calamares/branding/werdens/` | Calamares' merk (`branding.desc`, `show.qml`, logo). |
| `make-wallpaper.py` | Maakt de achtergrond (en het Calamares-logo). |

## Aandachtspunten

- **Nog niet op echtheid getest.** De ISO is nooit gebouwd: daar was geen root en
  geen schijf voor. Reken op één of twee rondjes voordat alles klopt, met name
  Calamares (de modulevolgorde komt uit `calamares-settings-debian`) en de
  SDDM-themanaam.
- **De Werdens-apps zijn alpha.** LibreOffice staat er bewust naast.
- **De apps zijn niet ondertekend.** Windows- en macOS-signing is er niet; op
  Linux maakt dat niet uit, maar de `nightly-signing-policy.json` in de repo's
  beschrijft nog upstream's Azure-ondertekening en is voor ons een dode letter.
- **CI hangt aan upstream.** De workflows in de vijf repo's roepen
  `storytold/craft-common-actions@main` aan — herbruikbare workflows uit
  upstream's organisatie. Dat werkt zolang die repo publiek blijft, maar het is
  wel een afhankelijkheid van andermans infrastructuur.
