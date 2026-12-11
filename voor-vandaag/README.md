# Voor Vandaag (OA) – PWA

Een eenvoudige, rustige web-app (PWA) die elke dag automatisch één inspirerende
tekst toont, gebaseerd op het document *OA Voor Vandaag*.

## Functionaliteit

- Opent automatisch met de tekst van **vandaag** (datum in `Europe/Amsterdam`)
- Bladeren met **Gisteren / Morgen** (knoppen, pijltjestoetsen of vegen)
- **Overzicht** van alle dagen, gegroepeerd per maand
- **Favorieten** (hartje), bewaard in `localStorage`, met filter in het overzicht
- Rustige typografie (serief-lettertype voor de leestekst), licht en donker
  thema via de systeeminstelling
- **Offline bruikbaar**: service worker cachet de app en alle teksten
- Installeerbaar als app (manifest + iconen)

## Gebruik

Statische site — host de map `voor-vandaag/` op elke webserver (of HTTPS):

```bash
cd voor-vandaag
python3 -m http.server 8000
# open http://localhost:8000
```

Voor installatie als PWA en de service worker is HTTPS vereist (behalve op
`localhost`).

## Structuur

| Bestand | Doel |
| --- | --- |
| `index.html` | App-shell met dagweergave, overzicht en navigatiebalk |
| `styles.css` | Opmaak, licht/donker thema, rustige typografie |
| `app.js` | Logica: vandaag bepalen, bladeren, favorieten, overzicht |
| `data/voor-vandaag.json` | 358 dagen: `datum` (MM-DD), `titel`, `tekst`, plus `citaat`, `auteur` en `voornemen` |
| `manifest.webmanifest` | PWA-manifest |
| `sw.js` | Service worker (cache-first, offline) |
| `icons/` | App-iconen (192/512, maskable, apple-touch) |
| `tools/parse_docx.py` | Parser: Word-document → `data/voor-vandaag.json` |

## Bronmateriaal opnieuw parsen

```bash
python3 tools/parse_docx.py "OA Voor Vandaag.docx" data/voor-vandaag.json
```

Na een nieuwe parsingsronde de versie in `sw.js` verhogen
(`CACHE_NAAM = 'voor-vandaag-v2'`) zodat clients de nieuwe data ophalen.

## Kanttekeningen bij de data

- Het document bevat **358 van de 365 dagen**: voor 1–6, 8 en 10 augustus staat
  geen tekst in het bronmateriaal. De app toont dan een vriendelijke melding;
  bladeren kan gewoon verder.
- 29 februari zit in de data; in niet-schrikkeljaren toont de app die dag op
  28 februari.
