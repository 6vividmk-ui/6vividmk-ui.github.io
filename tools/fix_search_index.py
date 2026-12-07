"""검색 색인(s-*.json) 누락 상품 복구 — 2026-12-07 개선 #1.

피드(data/n/*.json)에는 있는데 검색 색인(data/s-*.json)에 없는 상품을 찾아,
피드·위치색인(data/pi)에 있는 값 그대로 한 줄씩 추가한다.

- 건드리는 것: data/s-<group>.json 의 행 추가(그리고 data/meta.json 의 updated)
- 건드리지 않는 것: 상품명·사진·겉표지·data/c·data/n·edited/deleted/moved·p/ 스텁
- 순서: 검색 결과는 색인 순서대로 나오므로, 각 행을 t(업로드시각) 내림차순 위치에 넣는다.
- 실행: python3 tools/fix_search_index.py [--data data] [--dry]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

GROUPS = ['bag', 'clothes', 'shoes', 'wallet', 'watch', 'jewelry', 'hat', 'belt']


def sort_chunks(paths):
    def key(p):
        m = re.search(r"-(\d+)\.json$", p)
        return int(m.group(1)) if m else -1
    return sorted(paths, key=key)


def load_feed(data_dir):
    items = []
    for p in sort_chunks(glob.glob(os.path.join(data_dir, 'n', 'all-*.json'))):
        items.extend(json.load(open(p)))
    return items


def load_pi(data_dir):
    pi = {}
    for p in glob.glob(os.path.join(data_dir, 'pi', '*.json')):
        pi.update(json.load(open(p)))
    return pi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    data_dir = args.data

    feed = load_feed(data_dir)
    pi = load_pi(data_dir)
    feed_by_id = {}
    for it in feed:
        d = str(it.get('d') or '').strip()
        if d:
            feed_by_id[d] = it

    files = {os.path.basename(p)[2:-5]: p for p in glob.glob(os.path.join(data_dir, 's-*.json'))}
    rows = {k: json.load(open(p)) for k, p in files.items()}
    have = set()
    for k, rr in rows.items():
        for r in rr:
            d = str(r[3]).strip() if len(r) > 3 else ''
            if d:
                have.add(d)

    missing = [it for it in feed if str(it.get('d') or '').strip() and str(it['d']).strip() not in have]
    print('feed %d · index rows %d · missing %d' % (len(feed), sum(len(v) for v in rows.values()), len(missing)))

    added = {}
    for it in missing:
        d = str(it['d']).strip()
        g = it.get('s')
        if g not in rows:
            print('  ! group %s 없음 — 건너뜀 %s' % (g, d))
            continue
        i = it.get('i') or ''
        loc = pi.get(i) or pi.get('c' + d)
        if not loc:
            print('  ! 위치 색인 없음 — 건너뜀 %s' % d)
            continue
        row = [it.get('n') or '', it.get('b') or '', it.get('c') or '', d, it.get('x') or '', i,
               int(loc[1] or 0), int(loc[2]) if loc[2] is not None and loc[2] != '' else -1,
               int(loc[3]) if loc[3] is not None and loc[3] != '' else -1, '']
        added.setdefault(g, []).append((float(it.get('t') or 0), row))

    for g, add in added.items():
        rr = rows[g]
        # 기존 행의 t (피드에서 조회, 없으면 0)
        times = []
        for r in rr:
            d = str(r[3]).strip() if len(r) > 3 else ''
            times.append(float(feed_by_id[d].get('t') or 0) if d in feed_by_id else 0.0)
        add.sort(key=lambda x: -x[0])
        merged = []
        j = 0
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
        cur = open(p, encoding='utf-8').read()
        if body != cur:
            open(p, 'w', encoding='utf-8').write(body)
            print('wrote', p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
