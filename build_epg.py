#!/usr/bin/env python3
"""Guida TV leggera per il launcher Orizzonte.

Scarica la guida XMLTV italiana di epgshare01, tiene solo i canali della TV
(channels.json) e i programmi delle prossime ore, e scrive epg.json:

  { "updated": <epoch s>, "ch": { "<chiave canale>": [[inizio, fine, "titolo", "categoria"], ...] } }

La chiave e' il nome del canale normalizzato (vedi norm), la stessa che il
launcher calcola dal nome che gli da' la TV.
"""
import calendar
import gzip
import io
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

SRC = 'https://epgshare01.online/epgshare01/epg_ripper_IT1.xml.gz'
BEFORE_S = 2 * 3600      # programmi gia' finiti da poco: non servono
AHEAD_S = 16 * 3600      # quante ore in avanti tenere

# Nomi della TV che non somigliano a quelli della guida: nome TV -> nome guida.
ALIAS = {
    '20mediaset': '20',
    'mediasetitalia2': 'italia2',
    'rainews24': 'rainews24',
    'cielo': 'cielo',
    'topcrime': 'topcrime',
    'giallo': 'giallo',
    'tgcom24': 'tgcom',
    'discovery': 'discoverychannel',
    'radioitaliatv': 'radioitalia',
    'r101': 'r101tv',
    'supertennis': 'supertennis',
}


def words(s):
    s = s.lower()
    s = re.sub(r'\.it$', '', s)          # id della guida: Rai.1.HD..101.it
    s = re.sub(r'\.\.\d+', '', s)
    s = s.replace('(provvisorio)', '')
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return [w for w in s.split() if w not in ('hd', 'fhd', 'uhd', 'tv')]


def norm(s):
    return ''.join(words(s))


def xmltv_time(v):
    # 20261211050000 +0000
    secs = calendar.timegm(time.strptime(v[:14], '%Y%m%d%H%M%S'))
    off = v[15:].strip()
    if off:
        sign = -1 if off[0] == '-' else 1
        secs -= sign * (int(off[1:3]) * 3600 + int(off[3:5]) * 60)
    return secs


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else 'epg.json'
    src = sys.argv[2] if len(sys.argv) > 2 else SRC
    tv_names = json.load(open('channels.json', encoding='utf-8'))

    if src.startswith('http'):
        req = urllib.request.Request(src, headers={'User-Agent': 'orizzonte-epg/1.0'})
        raw = urllib.request.urlopen(req, timeout=120).read()
    else:
        raw = open(src, 'rb').read()
    data = gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw

    now = int(time.time())
    lo, hi = now - BEFORE_S, now + AHEAD_S
    names = {}                       # id guida -> [chiavi]
    progs = {}                       # id guida -> [[inizio, fine, titolo, cat]]
    for _, el in ET.iterparse(io.BytesIO(data), events=('end',)):
        if el.tag == 'channel':
            cid = el.get('id')
            keys = {norm(cid)}
            for dn in el.findall('display-name'):
                if dn.text:
                    keys.add(norm(dn.text))
            names[cid] = [k for k in keys if k]
            el.clear()
        elif el.tag == 'programme':
            try:
                a, b = xmltv_time(el.get('start')), xmltv_time(el.get('stop'))
            except Exception:
                el.clear()
                continue
            if b > lo and a < hi:
                title = (el.findtext('title') or '').strip()
                cat = (el.findtext('category') or '').strip()
                if title:
                    progs.setdefault(el.get('channel'), []).append([a, b, title, cat])
            el.clear()

    # chiave della guida -> l'id con piu' programmi
    by_key = {}
    for cid, keys in names.items():
        n = len(progs.get(cid, []))
        if not n:
            continue
        for k in keys:
            if k not in by_key or n > len(progs[by_key[k]]):
                by_key[k] = cid

    out, missing = {}, []
    for name in tv_names:
        tw = words(name)
        key = ''.join(tw)
        if not key or key in out:
            continue
        cid = by_key.get(ALIAS.get(key, key))
        if not cid:
            # "Rai 3 TGR Sicilia" -> "Rai 3": la parte iniziale piu' lunga che la guida conosce
            for k in range(len(tw) - 1, 0, -1):
                cid = by_key.get(''.join(tw[:k]))
                if cid and len(''.join(tw[:k])) >= 3:
                    break
                cid = None
        if cid:
            out[key] = sorted(progs[cid])
        else:
            missing.append(name)

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump({'updated': now, 'ch': out}, f, ensure_ascii=False, separators=(',', ':'))
    print('canali con guida: %d, senza: %d' % (len(out), len(missing)))
    if '-v' in sys.argv:
        print('senza guida:', ', '.join(missing))


if __name__ == '__main__':
    main()
