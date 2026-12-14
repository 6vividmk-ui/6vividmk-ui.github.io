"""숨긴 중복 상품을 원래 자리로 되돌린다 — tools/hide_duplicates.py 의 반대 동작 (2026-12-09 개선 #2).

data/duplicates.json 에는 숨긴 상품의 레코드와 **각 파일에서의 원래 위치**가 함께 들어 있다.
이 도구는 그 위치에 그대로 다시 넣는다.

- 되돌리는 파일: data/c/*.json · data/n/*.json · data/s-*.json · data/pi/*.json
- 건드리지 않는 파일: data/edited.json · data/deleted.json · data/moved.json · data/merged.json
- 되돌린 뒤에는 python3 tools/sync_meta.py --data data 를 한 번 더 돌려 숫자를 맞춘다.

사용: python3 tools/restore_duplicates.py [--data data] [--dry]
      python3 tools/restore_duplicates.py --only 475496,475494   (일부만 되돌리기)

되돌리기 파일은 지우지 않는다(다시 숨길 때 새로 만들어진다).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from collections import defaultdict


def load(p):
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def dump(p, obj):
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--only', default='')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    d = args.data
    src = os.path.join(d, 'duplicates.json')
    if not os.path.exists(src):
        print('data/duplicates.json 이 없습니다 — 되돌릴 것이 없습니다.')
        return 1
    dup = load(src)
    only = set(x.strip() for x in args.only.split(',') if x.strip())
    items = [r for r in dup.get('items') or [] if not only or str(r.get('d')) in only]
    if not items:
        print('되돌릴 상품이 없습니다.')
        return 0

    # 파일별로 (위치, 레코드) 를 모아 **원래 위치 순서(작은 값부터)** 로 끼워 넣는다.
    #   작은 자리부터 넣어야 그 뒤 자리가 한 칸씩 밀려 원래 자리와 맞는다.
    inserts = defaultdict(list)
    s_inserts = defaultdict(list)
    pi_inserts = defaultdict(list)
    for r in items:
        dd = str(r.get('d'))
        for p in r.get('pos') or []:
            clean = {k: v for k, v in r.items()
                     if k not in ('pos', 'srow', 'pin', 'kept', 'sameName', 'photos')}
            inserts[p['f']].append((int(p['i']), clean))
        sr = r.get('srow')
        if sr:
            s_inserts[sr['f']].append((int(sr['i']), sr['row']))
        for x in r.get('pin') or []:
            pi_inserts[x['f']].append((x['k'], x['val']))

    print('되돌릴 상품 %d건 · 파일 %d개' % (len(items), len(inserts) + len(s_inserts) + len(pi_inserts)))
    if args.dry:
        for f, lst in list(inserts.items())[:6]:
            print('  %s: +%d' % (f, len(lst)))
        print('(dry-run — 파일 쓰지 않음)')
        return 0

    for f, lst in inserts.items():
        path = os.path.join(d, f)
        rows = load(path)
        for idx, rec in sorted(lst, key=lambda x: x[0]):
            rows.insert(min(idx, len(rows)), rec)
        dump(path, rows)
    for f, lst in s_inserts.items():
        path = os.path.join(d, f)
        rows = load(path)
        for idx, row in sorted(lst, key=lambda x: x[0]):
            rows.insert(min(idx, len(rows)), row)
        dump(path, rows)
    for f, lst in pi_inserts.items():
        path = os.path.join(d, f)
        obj = load(path)
        if not isinstance(obj, dict):
            continue
        for k, v in lst:
            obj[k] = v
        dump(path, obj)

    print('되돌림 완료 — python3 tools/sync_meta.py --data %s 로 숫자를 맞추세요.' % d)
    return 0


if __name__ == '__main__':
    sys.exit(main())
