# -*- coding: utf-8 -*-
"""ambiguous.json 큐 정리: 이미 해결된 33건만 제거 — 2026-12-30.

- 제거: 이미 다른 카테고리로 이동 완료된 16건 + 고정규칙('안경·선글라스 통합')에 따라
  푸딩님 비서가 큐 제거 대상으로 확정한 belt 안경·선글라스 17건.
- 보존: 21_2510(지구본), 21_4298(참 미니백), 그 외 모든 항목·순서 그대로.
- 변경 파일: data/ambiguous.json 단 1개(updated 갱신 + items에서 33건 제거).
저장소 루트에서 실행: python3 tools/apply_amb33.py
"""
import datetime
import json
import os
import sys

ROOT = os.getcwd()
AMB_P = os.path.join(ROOT, 'data', 'ambiguous.json')

MOVED16 = [
    '99_8301', '99_9050', '21_895', '99_9253', '99_9254',
    '157_12378', '157_12386', '157_12384', '157_12143', '157_12098', '157_12096',
    '21_2641', '21_7736', '99_8975', '21_4868', '21_4907',
]
GLASSES17 = [
    '1086_33', '1086_47', '1086_419', '1086_423', '1086_422', '1086_421',
    '1086_413', '1086_239', '1086_324', '1086_59', '1086_58', '1086_36',
    '1086_207', '1086_547', '1086_535', '1086_353', '1086_497',
]
REMOVE33 = MOVED16 + GLASSES17
KEEP = ['21_2510', '21_4298']


def main():
    if len(REMOVE33) != 33 or len(set(REMOVE33)) != 33:
        raise SystemExit('제거 목록이 33개 고유 ID가 아닙니다: %d' % len(set(REMOVE33)))
    with open(AMB_P, encoding='utf-8') as f:
        obj = json.load(f)
    items = obj.get('items')
    if not isinstance(items, list):
        raise SystemExit('ambiguous.json items 형식 오류')

    before = len(items)
    by_i = {}
    for idx, x in enumerate(items):
        key = str(x.get('i'))
        if key in by_i:
            raise SystemExit('ambiguous.json에 중복 상품번호: ' + key)
        by_i[key] = (idx, x)

    missing = [i for i in REMOVE33 if i not in by_i]
    if missing:
        raise SystemExit('제거 대상이 ambiguous.json에 없습니다: ' + ', '.join(missing))
    keep_missing = [i for i in KEEP if i not in by_i]
    if keep_missing:
        raise SystemExit('보존 대상이 ambiguous.json에 없습니다: ' + ', '.join(keep_missing))

    # 제거 전 스냅샷 기록(39건 중 33건만 제거되는지 확인용)
    target_d = set(str(by_i[i][1].get('d')) for i in REMOVE33)
    rem_set = set(REMOVE33)
    new_items = [x for x in items if str(x.get('i')) not in rem_set]
    removed = before - len(new_items)
    if removed != 33:
        raise SystemExit('제거 건수가 33이 아닙니다: %d' % removed)
    if len(new_items) != before - 33:
        raise SystemExit('결과 건수 불일치')

    # 제거된 ID 중 다른 항목의 d와 겹치는지 확인(정보용)
    overlap_d = [str(by_i[i][1].get('d')) for i in REMOVE33
                 if sum(1 for x in items if str(x.get('d')) in target_d and str(x.get('i')) not in rem_set)]

    _ut = datetime.datetime.now(datetime.timezone.utc)
    now = _ut.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (_ut.microsecond // 1000)

    new_obj = {'updated': now, 'note': obj.get('note'), 'items': new_items}
    s = json.dumps(new_obj, ensure_ascii=False, separators=(',', ':'))
    with open(AMB_P, 'w', encoding='utf-8') as f:
        f.write(s)

    # 결과 재검증
    with open(AMB_P, encoding='utf-8') as f:
        chk = json.load(f)
    chk_i = set(str(x.get('i')) for x in chk['items'])
    for i in REMOVE33:
        if i in chk_i:
            raise SystemExit('제거 후에도 남음: ' + i)
    for i in KEEP:
        if i not in chk_i:
            raise SystemExit('보존 대상 누락: ' + i)
    # 제거 전 항목 중 남은 항목의 상대 순서가 그대로인지 확인
    remaining_before = [str(x.get('i')) for x in items if str(x.get('i')) not in rem_set]
    remaining_after = [str(x.get('i')) for x in chk['items']]
    if remaining_before != remaining_after:
        raise SystemExit('남은 항목의 순서가 바뀌었습니다')

    print('BEFORE items=%d  targets_found=33  keep_found=2  overlap_d=%d' % (before, len(overlap_d)))
    print('AFTER  items=%d  removed=%d  updated=%s' % (len(chk['items']), removed, now))
    print('DONE')


if __name__ == '__main__':
    main()
