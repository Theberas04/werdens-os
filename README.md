# Werdens OS

**Debian 13 + KDE Plasma, met de Werdens Media-office-apps er standaard op.**

Eén commando op je Proxmox-host maakt een container, laat die de vijf Werdens
Media-apps bouwen, en haalt er een opstartbare live-ISO van Werdens OS uit.

![Werdens OS](docs/werdens-os.png)

`Debian 13` · `KDE Plasma` · `Calamares` · `LibreOffice als vangnet` ·
eigen huisstijl van Werdens Media

## Draaien

Op de Proxmox-host, als root:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Theberas04/werdens-os/main/werdens-os.sh)"
```

Daarna staat de ISO in `/root/werdens-os/live-image-amd64.hybrid.iso`. Op een
USB-stick:

```bash
dd if=/root/werdens-os/live-image-amd64.hybrid.iso of=/dev/sdX bs=4M status=progress oflag=sync
```

Of uitproberen in Proxmox als VM:

```bash
qm create 900 --name werdens-os-test --memory 4096 --cores 2 --net0 virtio,bridge=vmbr0
qm importdisk 900 /root/werdens-os/live-image-amd64.hybrid.iso local-lvm
```

### Knoppen

| Variabele | Standaard | Waarom je hem zou zetten |
|---|---|---|
| `CORES=8` | `6` | De Rust-builds zijn zwaar; meer cores is sneller. |
| `RAM=12288` | `8192` | Meer geheugen als de linker omvalt. |
| `DISK=48` | `32` | De container heeft bron + build + chroot + ISO nodig. |
| `CTID=150` | eerste vrije vanaf 130 | Als je een vast ID wilt. |
| `ISO_MAP=/srv/iso` | `/root` | Waar de ISO op de host moet komen. |

## Wat er op de ISO staat

- **KDE Plasma** (`kde-plasma-desktop`, `kde-standard`, SDDM) — zoals afgesproken.
- **De vijf Werdens Media-apps**, uit eigen `.deb`-pakketten:
  Werdens Kantoor (hub), Werdens Tekst, Werdens Reken, Werdens Presentatie,
  Werdens PDF.
- **LibreOffice + Nederlandse taalsteun** als vangnet, tot de Werdens-apps uit
  alpha zijn.
- **Calamares** als installer, met het Werdens Media-merk.
- **Eigen huisstijl**: achtergrond, `PRETTY_NAME="Werdens OS (op Debian GNU/Linux)"`,
  eigen SDDM-achtergrond.

## Hoe het werkt

1. `werdens-os.sh` (op de host) maakt een **privileged** Debian 13-container.
   Privileged omdat `live-build` in de container moet kunnen mounten en chrooten;
   dat lukt niet in een unprivileged container.
2. `guest-build.sh` wordt door de host de container in geduwd (`pct push`) en daar
   gestart — een verse Debian-container heeft nog geen `curl`. Het script
   installeert `live-build`, `debootstrap`, `xorriso`, `squashfs-tools` en Rust,
   haalt de vijf repo's op, en bouwt.
3. De `.deb`'s komen uit `build/build-debs-sequential.sh`: één app tegelijk,
   met opruimen tussendoor, zodat het ook op een krappe schijf past.
4. `build/build-iso.sh` zet de `.deb`'s in de chroot, laat een hook ze
   installeren, en rolt de hybride ISO.
5. De host haalt de ISO er met `pct pull` uit.

## Repo-indeling

```
werdens-os.sh          host: container maken, bouwen, ISO eruit halen
guest-build.sh         container: repo's halen, .deb's bouwen, ISO rollen
build/
  README.md            de bouwkit in detail
  build-debs.sh        .deb's bouwen (nfpm als het er is, anders dpkg-deb)
  build-debs-sequential.sh   idem, één voor één, met opruimen
  make-deb.sh          de dpkg-deb-route
  build-iso.sh         lb config + lb build
  auto/config          de live-build-opties
  config/              pakketlijst, hooks, Calamares-merk, achtergrond
  make-wallpaper.py    maakt de achtergrond
```

## Eerlijk over de status

- **Deze kit is nog nooit van begin tot eind gedraaid.** De Hermes-agent kon het
  niet: geen root en te weinig schijf. Reken op één of twee rondjes voordat alles
  klopt, met name Calamares (de modulevolgorde komt uit
  `calamares-settings-debian`) en de SDDM-themanaam.
- **De Werdens Media-apps zijn alpha.** Daarom staat LibreOffice er standaard naast.
- **De apps zijn niet ondertekend.** Geen Windows- of macOS-signing; op Linux
  maakt dat niet uit.
- **De ISO is ~1,4 GB** en de build duurt 1 tot 3 uur, afhankelijk van de host.

## Herkomst

De vijf apps zijn forks van de ArtCraft-suite (Apache-2.0) met een eigen naam,
huisstijl en catalogus. Elke repo heeft een `ATTRIBUTION.md` met de volledige
herkomst. De eigen huisstijl is van Werdens Media; de rest van de code en assets
blijft onder de licentie van de oorspronkelijke makers.
