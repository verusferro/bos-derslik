"""Fetch office fields from public Boğaziçi faculty profiles."""
import html
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from unicodedata import combining, normalize


def profile(i):
    with urllib.request.urlopen(f'https://bogazici.edu.tr/en/personel/x/{i}', timeout=30) as r:
        page = r.read().decode('utf-8', 'replace')
    name = re.search(r'<div class="person-name">\s*(.*?)\s*</div>', page, re.S)
    office = re.search(r'<strong>Office :</strong>\s*(.*?)\s*</a>', page, re.S)
    if name and office and (room := html.unescape(office[1]).strip()):
        return {'id': i, 'name': ' '.join(html.unescape(name[1]).split()), 'office': room}


def fetch_offices(ids=range(1, 8501)):
    # ponytail: scan known public ID range; use an official profile index if one becomes available.
    pool = ThreadPoolExecutor(8)
    try:
        return [entry for entry in pool.map(profile, ids) if entry]
    finally:
        pool.shutdown(cancel_futures=True)


def name_parts(name):
    folded = ''.join(ch for ch in normalize('NFKD', name.upper()) if not combining(ch))
    return tuple(re.findall(r'[^\W_]+', folded))


def match_offices(profiles, instructors):
    roster, candidates = defaultdict(list), defaultdict(set)
    for name in instructors:
        roster[name_parts(name)].append(name)
    titles = set('PROFESSOR ASSOCIATE ASSISTANT RESEARCH INSTRUCTOR LECTURER ASSOC ASST RES ASSIST PROF DR PHD MSC PI DEPARTMENT CHAIR LECT STUDENT'.split())
    for profile in profiles:
        room = profile['office']
        if not room or not re.search(r'\d', room):
            continue
        parts = name_parts(profile['name'])
        while parts and parts[0] in titles:
            parts = parts[1:]
        names = roster.get(parts, ())
        if len(names) == 1:
            candidates[names[0]].add(room)
    return {name: next(iter(rooms)) for name, rooms in sorted(candidates.items()) if len(rooms) == 1}
