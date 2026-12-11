#!/usr/bin/env python3
"""Parseer "OA Voor Vandaag.docx" naar data/voor-vandaag.json.

Gebruik:
    python3 tools/parse_docx.py <pad-naar-docx> [uitvoer.json]

De koppen in het document hebben de vorm "1 januari, Voor Vandaag (OA)".
Per dag wordt opgeslagen: datum (MM-DD), titel, tekst (alinea's gescheiden
door \\n\\n), eventueel citaat, auteur en voornemen (het "Voor vandaag:"-deel).
"""
import html
import json
import re
import sys
import zipfile

MONTHS = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli',
          'augustus', 'september', 'oktober', 'november', 'december']
MONTH_NUM = {m: i + 1 for i, m in enumerate(MONTHS)}
# 'aug' komt in het document ook afgekort voor (bijv. "1 aug, Voor Vandaag (OA)")
MONTH_ALIASES = {'aug': 'augustus'}
SEPARATOR_RE = re.compile(r'^[-\u2013\u2014\s]+$')
HEAD_RE = re.compile(
    r'^\s*(\d{1,2})\s+(' + '|'.join(MONTHS + list(MONTH_ALIASES)) + r')\s*,\s*Voor Vandaag(?:\s*\(OA\))?\s*',
    re.I)
VD_RE = re.compile(r'voor\s+vandaag\s*:', re.I)
NAME_RE = re.compile(
    r"^(?:\(auteur onbekend\)|[A-Z][\w'’\-\.]+(?: [A-Z][\w'’\-\.]+){0,3})\.?$")

# Dagen waar de auteursnaam zonder streepje midden in een alinea staat.
# datum -> (citaat, auteur, begin van de lopende tekst)
FIXUPS = {
    '03-17': ('Zo eenvoudig onthouding is, zo moeilijk is matiging.',
              'Samuel Johnson', 'Besluiten om vanavond'),
    '06-07': ('Alle wetenschap die ik bezit, kan een ander ook verwerven, maar mijn hart is uniek.',
              'Johann Wolfgang von Goethe', 'Wat ik in de boeken lees'),
    '06-26': ('Het is beter een kaars aan te steken dan de duisternis te vervloeken.',
              'Chinees spreekwoord', 'Mijn komst bij OA'),
    '07-03': ('Ik zal niet meer bang zijn te genieten van de mooie dingen of geloven dat wat ik aan de wereld geef, de wereld ook aan mij zal geven.',
              'Alleen voor Vandaag', 'Hoe is het mogelijk bang'),
    '07-06': ('Als je niet naar de weg wilt vragen, zul je verdwalen.',
              'Maleis spreekwoord', 'Als ik zou weten wat ik moest doen'),
    '07-07': ('Als iedereen dezelfde kant uit trok, zou de wereld kapseizen.',
              'Joods gezegde', 'Met recht wordt er gezegd'),
    '07-15': ('De waarheid zal u bevrijden.',
              'uit het Evangelie volgens Johannes', 'Noem ik een verslaving'),
    '07-18': ('Tussen twee stoelen zit er één op de grond.',
              'Frans gezegde', 'Nee, ik weet niet altijd de weg'),
    '07-19': ('Men ontdekt geen nieuwe landen zonder voor lief te nemen dat het zicht op de eigen kust voor lange tijd verloren gaat.',
              'André Gide', 'OA is een nieuwe manier van leven'),
    '07-27': ('Hij die zich laat dragen weet niet hoe ver het lopen is naar de stad.',
              'Nigeriaans spreekwoord', 'Afhankelijkheid is zacht en wollig'),
    '07-29': ('Afzwering is een doordringende deugd. Het loslaten. Een aanwezigheid voor een verwachting.',
              None, 'Vertrouwen hebben in dit programma'),
    '08-26': ('De honden blaffen, maar de karavaan gaat voort.',
              'Arabisch spreekwoord', 'Klachten; ik heb er een heleboel'),
    '08-20': ('Het hart bezit een natuurlijk goed fatsoen; een eigenschap verwant aan liefde. Het is de bron van de puurste barmhartigheid in het uiterlijke gedrag.',
              'Johan Wolfgang van Goethe', 'Hoffelijkheid van het hart mag afstandelijk lijken'),
}


def paragraph_text(par):
    out = []
    for m in re.finditer(r'<w:t[^>]*>(.*?)</w:t>|<w:br[^>]*/>', par, re.S):
        if m.group(0).startswith('<w:br'):
            out.append('\n')
        else:
            out.append(html.unescape(m.group(1)))
    return ''.join(out)


def clean(s):
    if SEPARATOR_RE.match(s):
        return ''
    s = s.replace('\u00a0', ' ')
    return re.sub(r'[ \t]+', ' ', s).strip()


def split_days(xml):
    days = []
    current = None
    for par in re.findall(r'<w:p[ >].*?</w:p>', xml, re.S):
        first = True
        for line in paragraph_text(par).split('\n'):
            s = line.strip()
            if first and HEAD_RE.match(s):
                m = HEAD_RE.match(s)
                mo = MONTH_ALIASES.get(m.group(2).lower(), m.group(2).lower())
                d, mo = int(m.group(1)), mo
                rest = s[m.end():].strip()
                current = {'d': d, 'm': mo, 'lines': [rest] if rest else []}
                days.append(current)
            elif current is not None:
                current['lines'].append(s)
            first = False
    return days


def parse_day(day):
    lines = [clean(l) for l in day['lines']]
    while lines and not lines[0]:
        lines.pop(0)

    citaat, auteur = None, None
    qbuf = []
    split_at = None
    for i, line in enumerate(lines[:12]):
        if not line:
            continue
        dm = re.match(r'^[-\u2013\u2014]\s*(.+?)\s*$', line)
        if dm and qbuf:
            auteur = dm.group(1).strip(' .')
            split_at = i + 1
            break
        if qbuf and len(line) < 45 and NAME_RE.match(line):
            auteur = None if 'onbekend' in line.lower() else line.strip(' .')
            split_at = i + 1
            break
        if VD_RE.search(line):
            break
        qbuf.append(line)
    if split_at is not None and qbuf:
        citaat = ' '.join(qbuf)
        lines = lines[split_at:]

    voornemen = None
    body = []
    for line in lines:
        mvd = VD_RE.search(line)
        if mvd and voornemen is None:
            rest = line[mvd.end():].strip(' :–-—')
            if rest:
                voornemen = rest
            continue
        body.append(line)

    paragraphs, cur = [], []
    for line in body:
        if not line:
            if cur:
                paragraphs.append(' '.join(cur))
                cur = []
        else:
            cur.append(line)
    if cur:
        paragraphs.append(' '.join(cur))

    key = f"{MONTH_NUM[day['m']]:02d}-{day['d']:02d}"
    if key in FIXUPS:
        fixed_citaat, fixed_auteur, body_start = FIXUPS[key]
        merged = '\n\n'.join(p for p in paragraphs if p)
        if citaat and body_start and body_start in citaat:
            merged = citaat[citaat.index(body_start):] + '\n\n' + merged
        elif citaat and merged.startswith(citaat):
            merged = merged[len(citaat):].lstrip(' .')
            if body_start and not merged.startswith(body_start):
                pos = merged.find(body_start)
                merged = merged[pos:] if pos >= 0 else merged
        elif body_start and body_start in merged:
            merged = merged[merged.index(body_start):]
        citaat, auteur = fixed_citaat, fixed_auteur
        paragraphs = [p for p in merged.split('\n\n') if p]

    return {
        'datum': key,
        'titel': f"{day['d']} {day['m']}",
        'tekst': '\n\n'.join(p for p in paragraphs if p),
        'citaat': citaat,
        'auteur': auteur,
        'voornemen': voornemen,
    }


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else 'data/voor-vandaag.json'
    with zipfile.ZipFile(src) as z:
        xml = z.read('word/document.xml').decode('utf-8')
    entries = [parse_day(d) for d in split_days(xml)]
    entries.sort(key=lambda e: e['datum'])
    with open(dst, 'w', encoding='utf-8') as f:
        json.dump(entries, f, ensure_ascii=False, indent=1)
        f.write('\n')
    empty = [e['titel'] for e in entries if not e['tekst']]
    print(f'{len(entries)} dagen geschreven naar {dst}')
    if empty:
        print('DAGEN ZONDER TEKST:', ', '.join(empty))


if __name__ == '__main__':
    main()
