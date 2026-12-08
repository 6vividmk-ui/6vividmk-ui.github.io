"""피드(data/n)를 상품 원본(data/c)에 맞춘다 — 2026-12-08 개선 #1.

관리자 '이동'(게시판 옮기기)·'수정'은 data/c 청크와 검색 색인은 고치지만,
이미 쌓여 있던 data/n 피드 청크는 그대로 두는 경우가 있었다(2026-12-07 이동 11건).
그래서 지갑 탭·ALL ITEMS 에는 '샤넬 파우치'(지갑)로, 상세·검색에는 '샤넬 가방'으로 보였다.

- 하는 일: data/n 의 상품 행을 data/c 값(s·x·n·b·c·g·z)에 맞춘다.
  그룹(s)이 바뀐 상품은 옛 그룹 청크에서 빼서 새 그룹 청크의 시각(t) 자리에 넣는다.
- 건드리지 않는 것: 사진(m)·겉표지(cv)·업로드 시각(t)·상품번호(d), data/c 자체
- 위치 색인(data/pi)은 바뀐 상품만 새 위치로 고친다.

사용: python3 tools/sync_feed_from_c.py [--data data] [--dry]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

FIELDS = ('s', 'x', 'n', 'b', 'c', 'g', 'z')


def sort_chunks(paths):
    def key(p):
        m = re.search(r"-(\d+)\.json$", p)
        return int(m.group(1)) if m else -1
    return sorted(paths, key=key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    d = args.data

    c = {}
    for p in sorted(glob.glob(os.path.join(d, 'c', '*.json'))):
        for it in json.load(open(p, encoding='utf-8')):
            dd = str(it.get('d') or '').strip()
            if dd:
                c[dd] = it

    # 1) 그룹이 바뀐 행은 옛 청크에서 빼고 새 그룹으로 옮긴다
    moves, updated = [], 0
    for p in sort_chunks(glob.glob(os.path.join(d, 'n', '*-*.json'))):
        name = os.path.basename(p)
        if name.startswith('all-'):
            continue
        rows = json.load(open(p, encoding='utf-8'))
        keep = []
        changed = False
        for r in rows:
            dd = str(r.get('d') or '').strip()
            src = c.get(dd)
            if not src:
                keep.append(r)
                continue
            new_s = src.get('s')
            if new_s and r.get('s') != new_s:
                moves.append((dd, r, new_s))
                changed = True
                continue
            if any(str(r.get(f) or '') != str(src.get(f) or '') for f in FIELDS):
                for f in FIELDS:
                    if f != 's':
                        r[f] = src.get(f)
                changed = True
                updated += 1
            keep.append(r)
        if changed and not args.dry:
            json.dump(keep, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # 2) ALL ITEMS 청크는 자리 그대로 필드만 맞춘다
    for p in sort_chunks(glob.glob(os.path.join(d, 'n', 'all-*.json'))):
        rows = json.load(open(p, encoding='utf-8'))
        changed = False
        for r in rows:
            src = c.get(str(r.get('d') or '').strip())
            if not src:
                continue
            if any(str(r.get(f) or '') != str(src.get(f) or '') for f in FIELDS):
                for f in FIELDS:
                    r[f] = src.get(f)
                changed = True
        if changed and not args.dry:
            json.dump(rows, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # 3) 옮긴 행을 새 그룹 청크의 t 자리에 넣는다
    by_group = {}
    for dd, r, new_s in moves:
        by_group.setdefault(new_s, []).append((dd, r))
    placed = {}
    for g, items in by_group.items():
        paths = sort_chunks(glob.glob(os.path.join(d, 'n', '%s-*.json' % g)))
        chunks = [json.load(open(p, encoding='utf-8')) for p in paths]
        for dd, r in items:
            t = r.get('t') or 0
            done = False
            for idx, rows in enumerate(chunks):
                if not rows or (rows[-1].get('t') or 0) <= t:
                    at = len(rows)
                    for k, row in enumerate(rows):
                        if (row.get('t') or 0) < t:
                            at = k
                            break
                    rows.insert(at, r)
                    placed[dd] = ('%s-%d' % (g, idx), idx)
                    done = True
                    break
            if not done:
                chunks[-1].append(r)
                placed[dd] = ('%s-%d' % (g, len(chunks) - 1), len(chunks) - 1)
        if not args.dry:
            for p, rows in zip(paths, chunks):
                json.dump(rows, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # 4) 위치 색인(pi) 고치기 — 옮긴 상품만
    if placed:
        cat_chunk = {}
        for p in glob.glob(os.path.join(d, 'c', '*.json')):
            base = os.path.basename(p)[:-5]
            slug, _, ch = base.rpartition('-')
            for it in json.load(open(p, encoding='utf-8')):
                dd = str(it.get('d') or '').strip()
                if dd in placed:
                    cat_chunk[dd] = (slug, int(ch or 0))
        files = sorted(glob.glob(os.path.join(d, 'pi', '*.json')))
        data = {p: json.load(open(p, encoding='utf-8')) for p in files}
        fixed = 0
        for p, mp in data.items():
            for key, loc in mp.items():
                dd = str(key[1:]) if str(key).startswith('c') and str(key)[1:] in placed else (str(key) if str(key) in placed else None)
                if dd is None or not isinstance(loc, list) or len(loc) < 4:
                    continue
                slug, ch = cat_chunk.get(dd, (None, None))
                newg = placed[dd][1]
                if slug and (loc[0] != slug or loc[1] != ch or loc[3] != newg):
                    loc[0], loc[1], loc[3] = slug, ch, newg
                    fixed += 1
        if not args.dry:
            for p, mp in data.items():
                json.dump(mp, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('위치 색인 %d칸 수정' % fixed)

    print('게시판 이동 %d건 · 필드만 맞춘 행 %d건%s' % (len(moves), updated, ' (dry-run)' if args.dry else ''))
    for dd, r, s in moves:
        print('  %s %s → %s' % (dd, r.get('n'), s))
    return 0


if __name__ == '__main__':
    sys.exit(main())
