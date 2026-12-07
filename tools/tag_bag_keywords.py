"""가방 품목 검색 키워드 반영 — 2026-12-07 개선 #2.

s-bag.json 의 검색 전용 칸 r[9] 에만 가방 품목어(토트백·숄더백·크로스백·백팩·버킷백·클러치·호보백)를 넣는다.
- 상품명(r[0])·사진(m)·겉표지(cv)·data/c·data/n·edited/deleted/moved·p/ 스텁은 건드리지 않는다.
- 지은님이 관리자창에서 직접 고친 상품(edited.json)은 제외한다.
- 근거: 스즈웨고 원본 게시글 제목(판매자가 쓴 '托特·水桶·双肩·斜挎·口盖包' 등) → bag_labels_final.json

사용: python3 tools/tag_bag_keywords.py --labels /workspace/work/vivid_kw/bag_labels_final.json
"""
import argparse
import json
import os
import re
import sys

# 가방 칸으로 옮겨졌지만 실제로는 가방이 아닌 상품(지갑·파우치 등)에는 품목어를 붙이지 않는다
NOT_BAG = re.compile(r'지갑|파우치|월렛|WOC|카드지갑|머플러|벨트|모자|스카프', re.I)


def load_edited(repo):
    p = os.path.join(repo, 'edited.json')
    ids = set()
    if os.path.exists(p):
        ed = json.load(open(p, encoding='utf-8'))
        for k, v in (ed.get('items') or {}).items():
            if isinstance(v, dict):
                if v.get('d'):
                    ids.add(str(v['d']).strip())
                if v.get('i'):
                    ids.add(str(v['i']))
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--labels', required=True)
    ap.add_argument('--repo', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--data', default='')
    args = ap.parse_args()
    repo = args.repo
    data = args.data or os.path.join(repo, 'data')
    labels = json.load(open(args.labels, encoding='utf-8'))
    edited = load_edited(repo)

    path = os.path.join(data, 's-bag.json')
    rows = json.load(open(path, encoding='utf-8'))
    per = {}
    updated = skipped = 0
    for r in rows:
        if len(r) < 10:
            r.extend([''] * (10 - len(r)))
        d = str(r[3]).strip()
        i = str(r[5] or '')
        if d in edited or i in edited:
            skipped += 1
            continue
        if NOT_BAG.search(str(r[0] or '')):
            cur = str(r[9] or '').strip()
            if cur:
                r[9] = ''
            continue
        lab = labels.get(d)
        if not lab:
            continue
        cur = str(r[9] or '').strip()
        parts = cur.split()
        if lab in parts:
            continue
        r[9] = (cur + ' ' + lab).strip() if cur else lab
        updated += 1
        per[lab] = per.get(lab, 0) + 1
    body = json.dumps(rows, ensure_ascii=False, separators=(',', ':'))
    if body != open(path, encoding='utf-8').read():
        open(path, 'w', encoding='utf-8').write(body)
    print('s-bag rows %d · 태그 추가 %d · 이미 있음/라벨없음 · edited 제외 %d' % (len(rows), updated, skipped))
    print('  ', sorted(per.items(), key=lambda x: -x[1]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
