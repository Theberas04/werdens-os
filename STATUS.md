# Werdens OS — status

Doel: Werdens OS = Debian 13 + KDE Plasma, met de Werdens Media-office-apps
(geforkt van ArtCraft) + Werdens Kantoor als hub + LibreOffice als vangnet.

## Fase 1 — forken (KLAAR)

Vijf repo's onder `Theberas04`, elk met de volledige upstream-historie
(`upstream` = storytold, `origin` = ons). Licentie: Apache-2.0. **Alle vijf
publiek** (Tom: gratis GitHub Actions).

| Ons repo | Upstream | Upstream-commit (basis) | Bestanden |
|---|---|---|---|
| Theberas04/werdens-kantoor | storytold/craft-launcher | de9c273300c315be39caf2cccabe9d59a9b82e60 | 483 |
| Theberas04/werdens-tekst | storytold/wordcraft | 7374341f4754ab27e21ed29d8810944c40e3990b | 1482 |
| Theberas04/werdens-reken | storytold/gridcraft | 607466faeaf4303b6c1f81481f7290665e64154d | 1028 |
| Theberas04/werdens-presentatie | storytold/deckcraft | 720c81d951b5e74f4c3d547334a27fc89d952405 | 730 |
| Theberas04/werdens-pdf | storytold/pdfcraft | 80acbd07015bf99c396e170c260bbf323f1605fe | 2027 |

## Fase 2 — rebrand (KLAAR: 5 van 5, allemaal bouwend op Linux)

| App (← upstream) | Machine-id | Commit | Bestanden herschreven |
|---|---|---|---|
| Werdens Presentatie (← DeckCraft) | `werdenspresentatie` | `708eeda2` | 551 |
| Werdens Tekst (← WordCraft) | `werdenstekst` | `4400a8905` | 848 |
| Werdens Reken (← GridCraft) | `werdensreken` | `6ed0bdbf` | 831 |
| Werdens PDF (← PdfCraft) | `werdenspdf` | `eca0857c8` | 1114 |
| Werdens Kantoor (← ArtCraft Launcher) | `werdenskantoor` | `95ef2f01` | 268 |

Elk: `tools/rebrand.py` idempotent (2e run = 0 wijzigingen, 0 resten),
`tools/make_brand.py` voor het eigen icoon/woordmerk, eigen update-identiteit,
**`cargo check` slaagt op Linux**, gepusht.

### Werdens Kantoor: eigen catalogus (KLAAR)

De hub haalde zijn app-lijst bij de build op van `getartcraft.com` en
verifieerde die met ArtCraft's Ed25519-sleutel. Nu:

- `tools/catalog.py` schrijft `crates/core/assets/werdens-catalog.toml` (onze
  vier apps), de losse handtekening en **onze eigen publieke sleutel**; de
  privésleutel staat buiten de repo (`~/.werdens-kantoor-catalog-key.pem`).
- `crates/core/build.rs` (uit `tools/build_catalog.rs.tmpl`) leest dat bestand
  lokaal: **geen netwerk, geen upstream-sleutel**.
- De hosted-catalogus blijft in de code maar activeert nooit (die URL bestaat
  niet); de ingebakken catalogus is de bron.

## README's (KLAAR)

Alle vijf repo's hebben een eigen, Nederlandstalige Werdens Media-README in
plaats van de upstream-readme.

## Nog te doen

- Werdens Kantoor: bij het opstarten probeert de hub nog zijn *hosted* catalogus
  op te halen (die URL wijst nu naar onze eigen repo, bestaat daar niet als
  TOML, en faalt) → hij logt een waarschuwing en gebruikt de ingebakken
  catalogus. Functioneel goed, maar netter is de fetch helemaal uitschakelen.
- `cargo test` per app: upstream-tests verwijzen nog naar upstream-apps
  (`SUITE.iter().find(|a| a.id == "photocraft")`, de ondertekende
  catalogus-fixture). `cargo check` is de gate; de tests zijn dat nog niet.
- Werdens PDF: `ATTRIBUTION.toml`/`ATTRIBUTION.md` verversen met
  `cargo xtask assets --write`.
- Werdens Kantoor: `packaging/icons.sh` verwacht nog upstream's viewBox in
  `docs/brand/werdensmedia-mark.svg`; dat script zit niet in de build.
- Werdens Presentatie: Windows-WiX ProgId bevat nu een spatie.
- De `.deb`-packaging en de Werdens OS ISO (`live-build` + Calamares).

## Belangrijke vondsten (bepalen de aanpak)

1. **Machine-id zonder koppelteken** — een koppelteken breekt Rust-crate-paden
   én de i18n word-ids (`module.camelCase`).
2. **camelCase-identifiers niet met een spatie vullen** — `ArtCraftApi` →
   `WerdensmediaApi`, `PdfCraftApp` → `WerdenspdfApp`, via een regex-lookahead
   vóór de gewone regels.
3. **Externe pakketten met de merknaam niet hernoemen** — craft-libs levert
   `craft-<merk>-format`; hernoemen = build-fout.
4. **Update-identiteit zit in craft-libs** — eigen `craft::update::app::App`
   declareren, als POST_PATCH in het script.
5. **`vendor/` overslaan** — byte-voor-byte third-party snapshot met SHA-tabel.
6. **Apps die `docs/brand/*` inbedden** — niet de map wissen, maar de bestanden
   opnieuw genereren (de hub leest er ook twee tray-PNG's).
7. **Merkbestanden een unieke sentinel geven** — `werdens-media-artwork`, niet
   "Werdens Media": dat laatste staat na de rebrand óók in upstream-bestanden.
8. **POST_PATCH moet idempotent zijn** — een invoeging waarvan de ankerregel
   blijft staan, landt anders elke run opnieuw.
9. **Launcher-catalogus** wordt bij de build opgehaald en is ed25519-ondertekend
   → eigen lokale catalogus + eigen sleutel nodig.
10. **Lokale build zonder root**: `/home/hermes/local-deps/env.sh` (sysroot met
    libasound2-dev + pkgconf) en de zig-shim voor C++ — zie de skill `werdens-os`.

## Volgende stappen

1. Stabiliteit: LibreOffice als oracle + corpusgate in CI.
2. De `.deb`-packaging van de vijf apps.
3. Werdens OS ISO: `live-build` op Debian 13 + KDE Plasma + Calamares.
