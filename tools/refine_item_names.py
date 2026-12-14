"""신발·의류 상품명을 실제 품목명으로 세분화 — 2026-12-08 개선 #3.

지금까지 신발 8,890건은 `샤넬 신발`, 의류 4,518건은 `샤넬 의류`처럼 브랜드+대분류 이름이었다.
검색 색인(data/s-*.json)의 마지막 칸(r[9])에는 이미 품목 태그(로퍼·뮬·부츠 / 자켓·패딩·니트)가
들어 있으므로, 그 태그를 이름에 붙여 `샤넬 로퍼`·`막스마라 코트`로 만든다.

- 건드리는 것: data/c/*.json · data/n/*.json 의 `n`, data/s-*.json 행의 r[0]
- 건드리지 않는 것: 사진(m·cv)·겉표지·카테고리(x·c)·사이즈(z)·상품번호(d)·
                  edited.json 에서 지은님이 이름을 직접 고친 상품
- 색상 단어·중국어·기호는 넣지 않는다(태그에 원래 없다).
- 이미 구체적인 이름(예: `프라다 앵클 부츠`)은 그대로 둔다.

사용: python3 tools/refine_item_names.py [--data data] [--dry]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

GROUP_KEY_OF_S = {'clothes': 'clothes', 'shoes': 'shoes'}
# 표기 통일(색상 아님 · 띄어쓰기만)
TAG_FIX = {'앵클부츠': '앵클 부츠', '트렌치코트': '트렌치 코트'}
# 색상 단어는 이름에 절대 넣지 않는다(고정 규칙). 태그에 색이 섞여 들어오면 그 태그는 버린다.
COLOR_WORDS = {'블랙', '화이트', '베이지', '브라운', '그레이', '레드', '블루', '그린', '핑크',
               '버건디', '카멜', '아이보리', '네이비', '실버', '골드', '크림', '오렌지', '퍼플',
               '옐로', '옐로우', '민트', '라벤더', '카키', '와인', '초코', '토프', '샌드', '버터'}


def clean_tag(tag):
    t = TAG_FIX.get(tag, tag).strip()
    if not t:
        return ''
    if any(w in COLOR_WORDS for w in t.replace('/', ' ').split()):
        return ''
    return t


def load_index(data_dir):
    """색인 행 → {상품번호: 품목태그(r[9])}"""
    tags = {}
    for p in sorted(glob.glob(os.path.join(data_dir, 's-*.json'))):
        for r in json.load(open(p, encoding='utf-8')):
            if not isinstance(r, list) or len(r) < 10:
                continue
            d = str(r[3] or '').strip()
            t = clean_tag(str(r[9] or '').strip())
            if d and t and d not in tags:
                tags[d] = t
    return tags


def plan(rows, tags, protected):
    """아이템 목록 → {상품번호: (옛이름, 새이름)}"""
    out = {}
    for it in rows:
        s = it.get('s')
        if s not in GROUP_KEY_OF_S:
            continue
        d = str(it.get('d') or '').strip()
        old = str(it.get('n') or '').strip()
        if not d or d in protected or d in out:
            continue
        suffix = ' 신발' if s == 'shoes' else ' 의류'
        if not old.endswith(suffix):
            continue                      # 이미 구체적인 이름은 그대로
        tag = tags.get(d, '')
        if not tag:
            continue                      # 태그가 없으면 브랜드+대분류 유지
        brand = old[:-len(suffix)].strip()
        if not brand:
            continue
        new = brand + ' ' + tag
        if new != old:
            out[d] = (old, new)
    return out


def rewrite_items(path, renames):
    rows = json.load(open(path, encoding='utf-8'))
    changed = 0
    for it in rows:
        r = renames.get(str(it.get('d') or '').strip())
        if r and str(it.get('n') or '').strip() == r[0]:
            it['n'] = r[1]
            changed += 1
    return rows, changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    d = args.data

    tags = load_index(d)
    edited = json.load(open(os.path.join(d, 'edited.json'), encoding='utf-8'))['items']
    protected = {str(k) for k, v in edited.items() if isinstance(v, dict) and v.get('n')}

    c_rows = []
    for p in sorted(glob.glob(os.path.join(d, 'c', '*.json'))):
        c_rows.extend(json.load(open(p, encoding='utf-8')))
    renames = plan(c_rows, tags, protected)

    from collections import Counter
    tagc = Counter(v[1].split(' ', 1)[-1] for v in renames.values())
    print('색인 품목 태그 %d개 · 이름을 바꿀 상품 %d건 (이름 직접 수정해 보호한 상품 %d건 제외)'
          % (len(tags), len(renames), len(protected)))
    print('  새 품목 분포:', ', '.join('%s %d' % (k, v) for k, v in tagc.most_common(40)))
    sample = list(renames.items())[:8]
    for dd, (o, n) in sample:
        print('  예: %s %s → %s' % (dd, o, n))

    if args.dry:
        print('(dry-run — 파일 쓰지 않음)')
        return 0

    if not renames:
        print('바꿀 이름이 없습니다')
        return 0

    total_items = 0
    for p in sorted(glob.glob(os.path.join(d, 'c', '*.json'))) + sorted(glob.glob(os.path.join(d, 'n', '*.json'))):
        rows, n = rewrite_items(p, renames)
        if n:
            json.dump(rows, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            total_items += n
    print('data/c · data/n 상품명 %d칸 수정' % total_items)

    rows_n = 0
    for p in sorted(glob.glob(os.path.join(d, 's-*.json'))):
        rows = json.load(open(p, encoding='utf-8'))
        n = 0
        for r in rows:
            rr = renames.get(str(r[3] or '').strip())
            if rr and str(r[0] or '').strip() == rr[0]:
                r[0] = rr[1]
                n += 1
        if n:
            json.dump(rows, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            rows_n += n
    print('검색 색인 이름 %d행 수정' % rows_n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
