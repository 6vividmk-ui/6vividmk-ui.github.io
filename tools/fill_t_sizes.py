#!/usr/bin/env python3
"""data/t/<청크>.json 의 `_s`(사이즈 표)를 data/c 원본 기준으로 다시 채운다 (2026-12-17).

data/t 는 목록·검색 줄의 겉표지와 사이즈를 청크 다운로드 없이 채우기 위한 파일이다.
겉표지가 나중에 추가된 사이즈(z)보다 먼저 만들어져 `_s` 가 비어 있는 청크가 있어,
검색 결과(#/s/...)에서 사이즈 칸이 빈 채로 남았다.

- 겉표지 항목은 건드리지 않는다(사진 순서·겉표지 규칙 유지).
- `_s` 만 data/c 의 z 값으로 새로 만든다. 사이즈가 없는 상품은 키를 넣지 않는다.
- 내용이 달라지는 파일만 다시 쓴다.
"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'c')
DST = os.path.join(ROOT, 'data', 't')


def main():
    changed = []
    gained = 0
    for path in sorted(glob.glob(os.path.join(SRC, '*.json'))):
        name = os.path.basename(path)
        tpath = os.path.join(DST, name)
        if not os.path.exists(tpath):
            continue
        with open(path, encoding='utf-8') as f:
            rows = json.load(f) or []
        sizes = {}
        for p in rows:
            pid = p.get('i')
            if pid and p.get('z'):
                sizes[pid] = p['z']
        with open(tpath, encoding='utf-8') as f:
            cur = json.load(f)
        old = cur.get('_s') if isinstance(cur.get('_s'), dict) else {}
        if old == sizes:
            continue
        out = dict(cur)
        out['_s'] = sizes
        with open(tpath, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        add = len([k for k in sizes if k not in old])
        gained += add
        changed.append((name, len(old), len(sizes), add))
    print('changed shards: %d, newly filled sizes: %d' % (len(changed), gained))
    for c in changed:
        print('  %-24s _s %d -> %d (+%d)' % c)


if __name__ == '__main__':
    main()
