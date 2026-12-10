"""Build index.html from the cached Boğaziçi course schedule."""
import argparse
import html as H
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path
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


# Match the building codes used by the classroom picker; keep both source caches verbatim.
OFFICE_CODES = {
    'ETA-B': 'ET B', 'ETB': 'ET B', 'ET B': 'ET B',
    'HKB': 'HB', 'HKC': 'HC', 'NATUK BIRKAN': 'NB', 'WASHBURN HALL': 'İB', 'IIBF': 'İB', 'IB': 'İB',
    'PSB': 'SH', 'PSIKOLOJI-SOSYOLOJI BINASI': 'SH',
    **{code: code for code in 'BM EF HB HC JF KB M NB SH TB'.split()},
}


def office_label(location):
    def format_room(part):
        part = ' '.join(part.split())
        if sloane := re.fullmatch(r'(?:Office: Room )?(\d+), Second Floor, Sloane? Hall', part, re.I):
            return f'SH {sloane[1]} (2. kat)'
        room = re.sub(r'^(?:Kuzey|Güney) Kampüs(?:ü)?[\s,-]+', '', part)
        room = re.sub(r'^Natuk Birkan Binası \(([^()]+)\)$', r'Natuk Birkan \1', room, flags=re.I)
        room = re.sub(r'^Hisar Kampüs(?:ü)? B Blok \((HKB \d+)\)$', r'\1', room, flags=re.I)
        if match := re.fullmatch(r'([^\d]+?)[ -]*(\d[\d A-Z-]*)', room):
            building, number = match.groups()
            if code := OFFICE_CODES.get(building.upper().replace('İ', 'I')):
                number = re.sub(r'(?<=\d) (?=[A-Z]$)', '', number)
                return code + ('' if code == 'ET B' else ' ') + number
        return part

    return ' / '.join(map(format_room, location.split('/')))


def term_data(term):
    """{'rooms': room -> busy 'M3' keys, 'teach': instructor -> [[day, slot, room, course], ...],
    'depts': department name -> instructors listed on that department's schedule page}"""
    deps = sorted(set(re.findall(r"sch\.asp\?[^\"']*", get(BASE + 'schdepsel.asp', {'semester': term}))))
    query = lambda q: urllib.parse.parse_qs(urllib.parse.urlsplit(H.unescape(q)).query)
    codes = {}
    for q in deps:  # sch.asp?donem=...&kisaadi=CMPE&bolum=COMPUTER+ENGINEERING; "... WITH THESIS" variants share a code
        a = query(q)
        code, name = a['kisaadi'][0].strip(), a['bolum'][0].strip().title()
        if code not in codes or len(name) < len(codes[code]):
            codes[code] = name
    with ThreadPoolExecutor(12) as ex:
        pages = list(ex.map(lambda q: get(BASE + H.unescape(q)), deps))
    busy, teach, depts = {}, {}, {}
    for q, page in zip(deps, pages):
        dept = depts.setdefault(codes[query(q)['kisaadi'][0].strip()], set())
        course = ''
        for tr in re.findall(r'<tr class="schtd[^"]*">(.*?)</tr>', page, re.S):
            td = [H.unescape(re.sub(r'<[^>]*>', '', t)).replace('\xa0', ' ').strip()
                  for t in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
            # Lab and P.S. rows have no code; they belong to the course row above them.
            if td[0]:
                course = re.sub(r'^([A-Z]+)\s*', r'\1 ', td[0])
            label = course if td[0] else f'{course} {td[2]}'
            teacher = '' if 'STAFF' in td[6] else td[6]
            if teacher:
                dept.add(teacher)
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
                names = list(dict.fromkeys(filter(None, map(norm, room.split(',')))))
                for p in names:
                    busy[p].add(f'{day}{slot}')
                meeting = [day, slot, ', '.join(names), label]
                if teacher and meeting not in teach.setdefault(teacher, []):  # repeated lab rows list the same slot twice
                    teach[teacher].append(meeting)
    return {'rooms': {r: sorted(v) for r, v in sorted(busy.items())},
            'teach': dict(sorted(teach.items())),
            # only instructors with class hours, since the others have nothing to show
            'depts': {d: sorted(t & teach.keys()) for d, t in sorted(depts.items()) if t & teach.keys()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch-schedule', '--fetch', action='store_true',
                        help='refresh data.json from the public course schedule')
    parser.add_argument('--fetch-offices', action='store_true',
                        help='refresh offices.json from public faculty profiles (slow)')
    args = parser.parse_args(argv)

    cache = Path('data.json')
    if args.fetch_schedule:
        data = {t: term_data(t) for t in TERMS}
        cache.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    elif cache.is_file():
        data = json.loads(cache.read_text(encoding='utf-8'))
    else:
        parser.error('data.json is missing; run with --fetch-schedule')

    office_cache = Path('offices.json')
    if args.fetch_offices:
        from offices import fetch_offices, match_offices

        instructors = set().union(*(term['teach'] for term in data.values()))
        offices = match_offices(fetch_offices(), instructors)
        office_cache.write_text(json.dumps(offices, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(len(offices), 'public office listings saved to offices.json')
    else:
        offices = json.loads(office_cache.read_text(encoding='utf-8')) if office_cache.is_file() else {}

    directory_cache = Path('burehber_offices.json')
    if directory_cache.is_file():
        offices.update(json.loads(directory_cache.read_text(encoding='utf-8')))

    for t, v in data.items():
        v['offices'] = {name: office_label(offices[name]) for name in v['teach'] if name in offices}
        print(t, len(v['rooms']), 'rooms,', len(v['teach']), 'instructors,', len(v['offices']), 'offices')
    terms = '\n'.join(f'<label><input class="visually-hidden" type="radio" name="term" value="{t}"{" checked" * (i == 0)}><span>{t}</span></label>'
                      for i, t in enumerate(TERMS))
    page = (Path('template.html').read_text(encoding='utf-8').replace('__TERMS__', terms)
            .replace('__DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')))
    Path('index.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    main()
