"""삭제된 상품의 잔여 행을 피드(data/n)·상품 원본(data/c)에서 걷어낸다 — 2026-12-08 개선 #1.

관리자 삭제는 data/deleted.json · deleted-ids.json · 검색 색인은 고치지만,
이미 쌓여 있던 data/c 청크와 data/n 피드 청크에는 그 상품 행이 그대로 남는 경우가 있었다.
그래서 홈 총계(피드 행 수)와 검색 색인 행 수가 삭제분만큼 어긋났다(2026-12-08 기준 87행).

- 지우는 것: data/c/*.json · data/n/*.json 에서 상품번호(d)가 deleted-ids.json 에 있는 행
- 남기는 것: data/deleted.json(복구용 원본 전체) · 색인에 원래 없는 것이 정상
- 손님 화면에서는 이미 숨겨져 있던 상품이라 보이는 결과는 바뀌지 않고, 숫자만 실제와 맞는다.

사용: python3 tools/purge_deleted_rows.py [--data data] [--dry]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    d = args.data

    ids = set(str(x) for x in json.load(open(os.path.join(d, 'deleted-ids.json'), encoding='utf-8'))['ids'])
    files = sorted(glob.glob(os.path.join(d, 'c', '*.json'))) + sorted(glob.glob(os.path.join(d, 'n', '*.json')))
    total_removed, touched = 0, 0
    for p in files:
        rows = json.load(open(p, encoding='utf-8'))
        keep = [r for r in rows if str(r.get('d') or '').strip() not in ids]
        removed = len(rows) - len(keep)
        if removed:
            touched += 1
            total_removed += removed
            if args.dry:
                print('  %s: -%d' % (os.path.relpath(p, d), removed))
            else:
                json.dump(keep, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('삭제분 잔여 행 %d개를 %d개 파일에서 걷어냄%s' % (total_removed, touched, ' (dry-run)' if args.dry else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
