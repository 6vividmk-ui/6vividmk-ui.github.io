"""meta.json 의 총계·그룹 개수·updated 를 실제 피드(data/n)에 맞춘다 — 2026-12-07.

관리자 이동·삭제가 청크만 고치고 meta 개수를 두어서, 사이트 머리말 숫자와 검증이 어긋나 있었다.
상품 내용은 건드리지 않고 meta 의 숫자와 캐시 키(updated)만 맞춘다.

사용: python3 tools/sync_meta.py [--data data] [--no-touch-updated]
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys


def sort_chunks(paths):
    def key(p):
        m = re.search(r"-(\d+)\.json$", p)
        return int(m.group(1)) if m else -1
    return sorted(paths, key=key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--no-touch-updated', action='store_true')
    args = ap.parse_args()
    d = args.data
    mp = os.path.join(d, 'meta.json')
    meta = json.load(open(mp, encoding='utf-8'))

    all_items = []
    for p in sort_chunks(glob.glob(os.path.join(d, 'n', 'all-*.json'))):
        all_items.extend(json.load(open(p, encoding='utf-8')))
    changed = []
    if meta.get('total') != len(all_items):
        changed.append('total %s -> %d' % (meta.get('total'), len(all_items)))
        meta['total'] = len(all_items)

    for g in meta.get('groups') or []:
        key = g.get('key')
        items = []
        for p in sort_chunks(glob.glob(os.path.join(d, 'n', '%s-*.json' % key))):
            items.extend(json.load(open(p, encoding='utf-8')))
        n = len(items)
        if g.get('count') != n:
            changed.append('%s count %s -> %d' % (key, g.get('count'), n))
            g['count'] = n
        chunks = len(sort_chunks(glob.glob(os.path.join(d, 'n', '%s-*.json' % key))))
        if g.get('chunks') != chunks:
            changed.append('%s chunks %s -> %d' % (key, g.get('chunks'), chunks))
            g['chunks'] = chunks
        ts = [it.get('t') or 0 for it in items]
        if ts and g.get('latest') != max(ts):
            changed.append('%s latest %s -> %s' % (key, g.get('latest'), max(ts)))
            g['latest'] = max(ts)

    if not args.no_touch_updated:
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        changed.append('updated %s -> %s' % (meta.get('updated'), now))
        meta['updated'] = now

    with open(mp, 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, separators=(',', ':'))
    print('\n'.join(changed) or '변경 없음')
    return 0


if __name__ == '__main__':
    sys.exit(main())
