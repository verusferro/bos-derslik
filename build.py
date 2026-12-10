"""Build index.html from Boğaziçi course schedules.

Usage: python3 build.py            reuse data.json (downloads only if it is missing)
       python3 build.py --fetch    download the schedules again into data.json
"""
import html as H, json, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

TERMS = ['2026/2027-1', '2026/2027-2']
BASE = 'https://registration.boun.edu.tr/scripts/'


def get(url, data=None):
    with urllib.request.urlopen(url, data=data and urllib.parse.urlencode(data).encode(), timeout=60) as r:
        return r.read().decode('iso8859-9')


def splits(s, n):
    """All ways to read an hour string like '111213' as n slot numbers in 1..14."""
    if n == 0:
        return [[]] if s == '' else []
    return [[int(s[:k])] + rest for k in (1, 2)
            if len(s) >= k and s[0] != '0' and 1 <= int(s[:k]) <= 14
            for rest in splits(s[k:], n - 1)]


def norm(room):
    room = room.replace('TBA', '').strip().rstrip('.').replace(' (LAB)', '').upper()
    return None if room in ('', 'N/A', 'LAB') else room


def term_data(term):
    deps = sorted(set(re.findall(r"sch\.asp\?[^\"']*", get(BASE + 'schdepsel.asp', {'semester': term}))))
    with ThreadPoolExecutor(12) as ex:
        pages = list(ex.map(lambda q: get(BASE + H.unescape(q)), deps))
    busy = {}
    for page in pages:
        for tr in re.findall(r'<tr class="schtd[^"]*">(.*?)</tr>', page, re.S):
            td = [H.unescape(re.sub(r'<[^>]*>', '', t)).replace('\xa0', ' ').strip()
                  for t in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
            days, hours, rooms = td[7], td[8], [x.strip() for x in td[11].split('|')]
            for x in rooms:
                for p in filter(None, map(norm, x.split(','))):
                    busy.setdefault(p, set())
            d = re.findall(r'Th|St|Su|M|T|W|F', days)
            cands = splits(hours, len(d))
            if not cands:
                continue
            slots = max(cands, key=lambda h: len(set(zip(d, h))))  # prefer no repeated day+slot
            for i, (day, slot) in enumerate(zip(d, slots)):
                room = rooms[0] if len(set(rooms)) == 1 else rooms[i] if i < len(rooms) else ''
                for p in filter(None, map(norm, room.split(','))):
                    busy[p].add(f'{day}{slot}')
    return {r: sorted(v) for r, v in sorted(busy.items())}


if '--fetch' in sys.argv or not os.path.exists('data.json'):
    data = {t: term_data(t) for t in TERMS}
    with open('data.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
else:
    data = json.load(open('data.json', encoding='utf-8'))
for t, v in data.items():
    print(t, len(v), 'rooms')
terms = '\n'.join(f'<label><input class="visually-hidden" type="radio" name="term" value="{t}"{" checked" * (i == 0)}><span>{t}</span></label>'
                  for i, t in enumerate(TERMS))
page = (open('template.html', encoding='utf-8').read().replace('__TERMS__', terms)
        .replace('__DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))
open('index.html', 'w', encoding='utf-8').write(page)
