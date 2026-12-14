# Werdens OS

**Debian 13 + KDE Plasma, met de Werdens Media-apps er standaard op.**

![Werdens OS opstartscherm](docs/boot-splash.png)

![Debian 13](https://img.shields.io/badge/Debian-13%20trixie-A80030?style=flat-square&logo=debian&logoColor=white)
![KDE Plasma](https://img.shields.io/badge/KDE-Plasma-1D99F3?style=flat-square&logo=kde&logoColor=white)
![architectuur](https://img.shields.io/badge/arch-amd64-555?style=flat-square)
![ISO-bouw](https://github.com/Theberas04/werdens-os/actions/workflows/iso.yml/badge.svg)
![licentie](https://img.shields.io/badge/licentie-alle%20rechten%20voorbehouden-555?style=flat-square)

Een live-ISO met daarop Debian 13, KDE Plasma als bureaublad, en de vijf Werdens
Media-apps: Werdens Kantoor (hub), Werdens Tekst, Werdens Reken, Werdens
Presentatie en Werdens PDF. LibreOffice staat er als vangnet naast, tot de
Werdens-apps uit alpha zijn.

De ISO wordt in **GitHub Actions** gebouwd. Een runner is een volledige VM met
echte root, dus `live-build` kan daar mounten en chrooten — wat in een container
zonder privileges, of in een user-namespace, niet lukt.

## De ISO ophalen

**Via GitHub Actions** (aanbevolen):

```bash
gh workflow run debs.yml --repo Theberas04/werdens-os    # de vijf .deb's, ~1u15
gh workflow run iso.yml  --repo Theberas04/werdens-os    # de ISO, ~20 min
gh run download --repo Theberas04/werdens-os -n werdens-os-iso
```

Of via de **Actions-tab**: open de nieuwste `Werdens OS ISO`-run en download het
artifact `werdens-os-iso`. Dat is `live-image-amd64.hybrid.iso`, ongeveer 3 GB.
Artifacts blijven 30 dagen staan.

**Of zelf bouwen op een Proxmox-host** — één commando dat een container maakt, de
vijf apps als `.deb` bouwt en er de ISO van rolt:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Theberas04/werdens-os/main/werdens-os.sh)"
```

### Knoppen

| Variabele | Standaard | Waarom je hem zou zetten |
|---|---|---|
| `CORES=8` | `6` | De Rust-builds zijn zwaar; meer cores is sneller. |
| `RAM=12288` | `8192` | Meer geheugen als de linker omvalt. |
| `DISK=48` | `32` | De container heeft bron + build + chroot + ISO nodig. |
| `CTID=150` | eerste vrije vanaf 130 | Als je een vast ID wilt. |
| `ISO_MAP=/srv/iso` | `/root` | Waar de ISO op de host moet komen. |

## Op een USB-stick of in een VM

```bash
# USB-stick
dd if=live-image-amd64.hybrid.iso of=/dev/sdX bs=4M status=progress oflag=sync

# uitproberen in Proxmox
qm create 900 --name werdens-os-test --memory 4096 --cores 2 --net0 virtio,bridge=vmbr0
qm importdisk 900 live-image-amd64.hybrid.iso local-lvm
```

De ISO is hybride: hij start zowel met BIOS als met UEFI.

## Wat er op staat

- **KDE Plasma** — `kde-plasma-desktop`, `kde-standard`, SDDM, Dolphin, Konsole,
  Kate, Ark, Spectacle, Systemsettings.
- **De vijf Werdens Media-apps**, uit eigen `.deb`-pakketten.
- **LibreOffice** met Nederlandse taalsteun als vangnet.
- **Calamares** als installer, met het Werdens-merk.
- **Eigen huisstijl** — opstartscherm, menutitel, achtergrond,
  `PRETTY_NAME="Werdens OS (op Debian GNU/Linux)"`, SDDM-achtergrond.

## Schermafbeeldingen

| Opstartmenu | Bureaublad |
|---|---|
| ![Opstartmenu](docs/boot-menu.png) | ![Bureaublad](docs/desktop.png) |

De achtergrond die er standaard op staat:

![Achtergrond](docs/werdens-os.png)

## Repo-indeling

```
werdens-os.sh              host: container maken, bouwen, ISO eruit halen
guest-build.sh             container: repo's halen, .deb's bouwen, ISO rollen
.github/workflows/
  debs.yml                 de vijf .deb-pakketten bouwen (artifact)
  iso.yml                  de ISO rollen van die .deb's (artifact)
build/
  README.md                de bouwkit in detail
  build-debs-sequential.sh .deb's, één app tegelijk, met opruimen tussendoor
  build-iso.sh             lb config + lb build
  auto/config              de live-build-opties
  make-splash.py           het opstartscherm
  make-wallpaper.py        de achtergrond
  config/                  pakketlijst, hooks, archieflijsten, Calamares-merk
docs/                      de afbeeldingen hierboven
```

## Eerlijk over de status

- **De Werdens Media-apps zijn alpha.** Daarom staat LibreOffice er standaard naast.
- **De ISO is nog niet op echte hardware getest.** Hij start wel op in QEMU, en de
  opstartschermen en de desktop zijn nagerekend.
- **De apps zijn niet ondertekend.** Op Linux maakt dat niet uit.
- **De ISO is ~3 GB** en de volledige bouw duurt 1 tot 2 uur, waarvan het
  compileren van de vijf Rust-apps het leeuwendeel is.

## Herkomst

De vijf apps zijn forks van de ArtCraft-suite (Apache-2.0) met een eigen naam,
huisstijl en catalogus. Elke app-repo heeft een `ATTRIBUTION.md` met de volledige
herkomst. De eigen huisstijl is van Werdens Media; de rest van de code en assets
blijft onder de licentie van de oorspronkelijke makers.
