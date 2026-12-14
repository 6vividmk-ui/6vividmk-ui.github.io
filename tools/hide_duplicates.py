"""사진이 100% 같은 중복 상품을 '숨김' 처리한다 — 2026-12-09 개선 #2 (지은님 승인 "최신 1건만 남기기").

삭제가 아니라 분리다. 상품 레코드는 그대로 보존해 되돌릴 수 있게 data/duplicates.json 에 남기고,
목록·검색·카테고리 피드에서만 걷어낸다.

- 기준: 상품 사진 배열(m)이 순서까지 완전히 같은 묶음 (사진 3장 이상만 본다 — 1~2장짜리는
  같은 사진을 쓰는 다른 상품일 수 있어 건드리지 않는다)
- 남기는 것: 그 묶음에서 가장 최근에 올라온 1건(t 최대, 같으면 상품번호 큰 쪽)
- 숨기는 것: 나머지 전부
- 건드리는 파일: data/c/*.json(상품 원본) · data/n/*.json(피드) · data/s-*.json(검색 색인)
  · data/pi/*.json(위치 색인)
- 절대 건드리지 않는 파일: data/edited.json · data/deleted.json · data/deleted-ids.json
  · data/moved.json · data/merged.json · data/restore-*.json (관리자 수동 내역)
- 새로 쓰는 파일: data/duplicates.json(숨긴 상품 전체 + 어느 상품으로 합쳤는지) ·
  data/duplicates-ids.json(되돌리기용 번호 목록)

사용: python3 tools/hide_duplicates.py [--data data] [--dry] [--min-photos 3]
되돌리기: tools/restore_duplicates.py (data/duplicates.json 을 읽어 data/c·n·s·pi 에 도로 넣는다)
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import sys
from collections import Counter


def load(p):
    with open(p, encoding='utf-8') as fh:
        return json.load(fh)


def dump(p, obj):
    with open(p, 'w', encoding='utf-8') as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(',', ':'))


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.') + \
        '%03dZ' % (datetime.datetime.now(datetime.timezone.utc).microsecond // 1000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--min-photos', type=int, default=3)
    ap.add_argument('--include-name-diff', action='store_true',
                    help='이름이 다른 묶음도 숨긴다 (기본: 이름이 다른 묶음은 검토 대상으로 남겨 둔다)')
    args = ap.parse_args()
    d = args.data

    c_files = sorted(glob.glob(os.path.join(d, 'c', '*.json')))
    n_files = sorted(glob.glob(os.path.join(d, 'n', '*.json')))
    s_files = sorted(glob.glob(os.path.join(d, 's-*.json')))
    pi_files = sorted(glob.glob(os.path.join(d, 'pi', '*.json')))

    deleted_ids = set(str(x) for x in load(os.path.join(d, 'deleted-ids.json'))['ids'])
    edited = load(os.path.join(d, 'edited.json')) if os.path.exists(os.path.join(d, 'edited.json')) else {}
    moved = load(os.path.join(d, 'moved.json')) if os.path.exists(os.path.join(d, 'moved.json')) else {}
    edited_ids = set(str(k) for k in (edited.get('items') or {}).keys()) if isinstance(edited, dict) else set()

    # ---- 1. 상품 원본에서 사진 배열 서명으로 묶기 ----
    rows_by_file = {}
    all_rows = []
    for p in c_files:
        rows = load(p)
        rows_by_file[p] = rows
        all_rows.extend(rows)

    def photos(r):
        m = r.get('m') or []
        return tuple(m) if isinstance(m, list) else ()

    groups = {}
    for r in all_rows:
        rid = str(r.get('d') or '').strip()
        if not rid or rid in deleted_ids:
            continue
        sig = photos(r)
        if len(sig) < args.min_photos:
            continue
        groups.setdefault(sig, []).append(r)

    dup_groups = [g for g in groups.values() if len(g) > 1]
    held = []
    if not args.include_name_diff:
        kept_groups = []
        for g in dup_groups:
            if len({str(x.get('n') or '') for x in g}) > 1:
                held.append(g)          # 이름이 다르면 모델명 판정이 틀렸을 수 있어 손대지 않는다
            else:
                kept_groups.append(g)
        dup_groups = kept_groups
    hidden_ids, kept_rows, hidden_rows, pairs = set(), [], [], []

    for g in dup_groups:
        # 최신 1건 유지 — t 최대, 같으면 상품번호가 큰 쪽
        def sort_key(r):
            return (int(r.get('t') or 0), int(str(r.get('d') or '0') or 0))
        ordered = sorted(g, key=sort_key, reverse=True)
        keep = ordered[0]
        rest = ordered[1:]
        kept_rows.append(keep)
        pairs.append({'kept': str(keep.get('d')), 'keptName': keep.get('n'), 'photos': len(photos(keep)),
                      'hidden': [str(x.get('d')) for x in rest],
                      'sameName': len({str(x.get('n') or '') for x in g}) == 1})
        for r in rest:
            rid = str(r.get('d') or '').strip()
            if not rid or rid in hidden_ids:
                continue
            hidden_ids.add(rid)
            rec = dict(r)
            rec['kept'] = str(keep.get('d'))
            rec['sameName'] = len({str(x.get('n') or '') for x in g}) == 1
            rec['photos'] = len(photos(r))
            hidden_rows.append(rec)

    # 관리자 수정본(edited)에 들어 있는 상품은 숨기지 않는다 — 지은님이 직접 손본 내역 우선
    protected = hidden_ids & edited_ids
    if protected:
        hidden_ids -= protected
        hidden_rows = [r for r in hidden_rows if str(r.get('d')) not in protected]
        pairs = [p for p in pairs if not (set(p['hidden']) & protected)]

    hidden_i = set(str(r.get('i') or '') for r in hidden_rows)

    # ---- 되돌리기용: 각 파일에서의 정확한 자리를 함께 적어 둔다 ----
    pos_by_d, srow_by_d, pi_by_key = {}, {}, {}
    def note(dd, f, idx):
        pos_by_d.setdefault(dd, []).append({'f': os.path.relpath(f, d), 'i': idx})
    for p, rows in rows_by_file.items():
        for idx, r in enumerate(rows):
            dd = str(r.get('d') or '').strip()
            if dd in hidden_ids:
                note(dd, p, idx)
    for p in n_files:
        rows = load(p)
        for idx, r in enumerate(rows):
            dd = str(r.get('d') or '').strip()
            if dd in hidden_ids:
                note(dd, p, idx)
    for p in s_files:
        rows = load(p)
        for idx, r in enumerate(rows):
            dd = str(r[3] if len(r) > 3 else '')
            if dd in hidden_ids:
                srow_by_d[dd] = {'f': os.path.relpath(p, d), 'i': idx, 'row': r}
    pi_keys = set(hidden_i) | set('c' + dd for dd in hidden_ids)
    for p in pi_files:
        obj = load(p)
        if not isinstance(obj, dict):
            continue
        for k, v in obj.items():
            if k in pi_keys:
                pi_by_key.setdefault(k, []).append({'f': os.path.relpath(p, d), 'k': k, 'val': v})
    for rec in hidden_rows:
        dd = str(rec.get('d'))
        rec['pos'] = pos_by_d.get(dd, [])
        if dd in srow_by_d:
            rec['srow'] = srow_by_d[dd]
        ks = [kk for kk in (str(rec.get('i') or ''), 'c' + dd) if kk in pi_by_key]
        if ks:
            rec['pin'] = [x for kk in ks for x in pi_by_key[kk]]

    print('사진 세트 중복 묶음 %d개 · 숨김 대상 %d건 (유지 %d건)' % (len(pairs), len(hidden_ids), len(kept_rows)))
    if protected:
        print('  관리자 수정본 보호로 제외 %d건: %s' % (len(protected), ','.join(sorted(protected))[:200]))
    cats = Counter(str(r.get('c') or '') for r in hidden_rows)
    brands = Counter(str(r.get('b') or '') for r in hidden_rows)
    print('  대분류:', ', '.join('%s %d' % (k, v) for k, v in cats.most_common()))
    print('  브랜드:', ', '.join('%s %d' % (k, v) for k, v in brands.most_common(10)))
    print('  이름이 다른 묶음: %d개' % sum(1 for p in pairs if not p['sameName']))
    if held:
        hn = sum(len(g) for g in held)
        print('  검토 대상으로 남긴 이름-다른 묶음: %d개 묶음 %d건 (건드리지 않음)' % (len(held), hn))

    if not hidden_ids:
        print('숨길 중복 상품이 없습니다.')
        return 0
    if args.dry:
        print('(dry-run — 파일 쓰지 않음)')
        return 0

    # ---- 2. 중복 목록 파일 (되돌리기용 원본 보존) ----
    stamp = now_iso()
    dump(os.path.join(d, 'duplicates.json'),
         {'updated': stamp, 'count': len(hidden_rows), 'groups': len(pairs), 'items': hidden_rows})
    dump(os.path.join(d, 'duplicates-ids.json'),
         {'updated': stamp, 'count': len(hidden_ids), 'ids': sorted(hidden_ids)})

    # ---- 3. 피드·원본·색인에서 걷어내기 ----
    removed_c = removed_n = removed_s = removed_pi = 0
    for p, rows in rows_by_file.items():
        keep = [r for r in rows if str(r.get('d') or '').strip() not in hidden_ids]
        if len(keep) != len(rows):
            removed_c += len(rows) - len(keep)
            dump(p, keep)
    for p in n_files:
        rows = load(p)
        keep = [r for r in rows if str(r.get('d') or '').strip() not in hidden_ids]
        if len(keep) != len(rows):
            removed_n += len(rows) - len(keep)
            dump(p, keep)
    for p in s_files:
        rows = load(p)
        keep = [r for r in rows if str(r[3] if len(r) > 3 else '') not in hidden_ids]
        if len(keep) != len(rows):
            removed_s += len(rows) - len(keep)
            dump(p, keep)
    for p in pi_files:
        obj = load(p)
        if not isinstance(obj, dict):
            continue
        keep = {k: v for k, v in obj.items() if k not in pi_keys}
        if len(keep) != len(obj):
            removed_pi += len(obj) - len(keep)
            dump(p, keep)

    print('걷어낸 행 — 원본 data/c %d · 피드 data/n %d · 검색 색인 data/s %d · 위치 색인 data/pi %d'
          % (removed_c, removed_n, removed_s, removed_pi))
    print('적은 파일: data/duplicates.json (%d건) · data/duplicates-ids.json' % len(hidden_rows))
    return 0


if __name__ == '__main__':
    sys.exit(main())
