"""검색 색인(s-*.json) 누락 상품 복구 — 2026-12-07 개선 #1.

상품 원본(data/c/<slug>-<n>.json)에는 있는데 검색 색인(data/s-*.json)에 없는 상품을
정확히 찾아 색인에 한 줄씩 추가한다.

- 기준은 data/c(상세·카테고리 화면이 읽는 원본) — 관리자 '이동'은 data/c 의 청크·슬러그를 바꾼다.
- 삭제된 상품(data/deleted-ids.json)은 넣지 않는다(손님 화면에서도 숨겨진다).
- 건드리는 것: data/s-<group>.json 의 행 추가 (그리고 meta.updated 는 tools/sync_meta.py 가)
- 건드리지 않는 것: 상품명·사진·겉표지·data/c·data/n·edited/deleted/moved·p/ 스텁
- 순서: 검색 결과는 색인 순서대로 나오므로, 각 행을 t(업로드시각) 내림차순 위치에 넣는다.

사용: python3 tools/fix_search_index.py [--data data] [--dry]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

GROUP_OF_SLUG_PREFIX = {'c-': 'clothes', 's-': 'shoes', 'w-': 'wallet', 'j-': 'jewelry',
                        'h-': 'hat', 'b-': 'belt', 'wt-': 'watch'}


def sort_chunks(paths):
    def key(p):
        m = re.search(r"-(\d+)\.json$", p)
        return int(m.group(1)) if m else -1
    return sorted(paths, key=key)


def group_key_of_file(path):
    """data/c 파일 이름 → 색인 파일 키(s-bag.json 등). 가방은 접두어가 없다."""
    base = os.path.basename(path)[:-5]
    slug, _, chunk = base.rpartition('-')
    for pre, grp in GROUP_OF_SLUG_PREFIX.items():
        if slug.startswith(pre):
            return grp
    return 'bag'


def load_products(data_dir):
    out = []
    for p in glob.glob(os.path.join(data_dir, 'c', '*.json')):
        g = group_key_of_file(p)
        m = re.search(r"-(\d+)\.json$", p)
        chunk = int(m.group(1)) if m else 0
        for it in json.load(open(p, encoding='utf-8')):
            out.append((g, chunk, it))
    return out


def load_pi(data_dir):
    pi = {}
    for p in glob.glob(os.path.join(data_dir, 'pi', '*.json')):
        pi.update(json.load(open(p, encoding='utf-8')))
    return pi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    data_dir = args.data

    prods = load_products(data_dir)
    try:
        deleted = set(str(x) for x in json.load(open(os.path.join(data_dir, 'deleted-ids.json'), encoding='utf-8'))['ids'])
    except Exception:
        deleted = set()
    pi = load_pi(data_dir)

    files = {os.path.basename(p)[2:-5]: p for p in glob.glob(os.path.join(data_dir, 's-*.json'))}
    rows = {k: json.load(open(p, encoding='utf-8')) for k, p in files.items()}
    have = set()
    for rr in rows.values():
        for r in rr:
            d = str(r[3]).strip() if len(r) > 3 else ''
            if d:
                have.add(d)

    total = 0
    skipped_deleted = 0
    missing = []
    tmap = {}
    for g, chunk, it in prods:
        d = str(it.get('d') or '').strip()
        if not d:
            continue
        tmap[d] = it.get('t') or 0
        total += 1
        if d in have:
            continue
        if d in deleted:
            skipped_deleted += 1
            continue
        missing.append((g, chunk, it))

    print('상품 %d · 색인 %d행 · 누락 %d (삭제라 건너뜀 %d)'
          % (total, sum(len(v) for v in rows.values()), len(missing), skipped_deleted))

    added = {}
    for g, chunk, it in missing:
        if g not in rows:
            print('  ! 그룹 %s 없음 — 건너뜀 %s' % (g, it.get('d')))
            continue
        i = it.get('i') or ''
        loc = pi.get(i) or pi.get('c' + str(it.get('d') or ''))
        feedA = int(loc[2]) if loc and loc[2] not in (None, '') else -1
        feedG = int(loc[3]) if loc and loc[3] not in (None, '') else -1
        row = [it.get('n') or '', it.get('b') or '', it.get('c') or '', str(it.get('d') or ''),
               it.get('x') or '', i, chunk, feedA, feedG, '']
        added.setdefault(g, []).append((float(it.get('t') or 0), row))

    for g, add in added.items():
        rr = rows[g]
        times = []
        for r in rr:
            d = str(r[3]).strip() if len(r) > 3 else ''
            times.append(float(tmap.get(d, 0.0)))
        add.sort(key=lambda x: -x[0])
        merged, j = [], 0
        for t, row in add:
            while j < len(rr) and times[j] >= t:
                merged.append(rr[j]); j += 1
            merged.append(row)
        merged.extend(rr[j:])
        rows[g] = merged
        print('  %s: +%d → %d행' % (g, len(add), len(merged)))

    if args.dry:
        print('(dry-run — 파일 쓰지 않음)')
        return 0

    for g, rr in rows.items():
        p = files[g]
        body = json.dumps(rr, ensure_ascii=False, separators=(',', ':'))
        if body != open(p, encoding='utf-8').read():
            open(p, 'w', encoding='utf-8').write(body)
            print('wrote', p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
