# -*- coding: utf-8 -*-
"""신발 2차 10건(S9 선택) 1번 비비드 반영 — 2026-12-31.

미니앱 «신발 분류 정리 · 2차 (부츠 경계 55건)» (488eb9cb-934f-4966-a6d6-73e306503051)에서
S9님이 고른 10건만 반영한다.

- 신발 세부분류 확정 7건 (sub 변경 4 · 유지 3):
    37_30  (475861, s-bv)      부츠        (기존 부츠 — 유지)
    39_103 (496986, s-chanel)  운동화      (기존 부츠 → 변경)
    39_1075(468204, s-chanel)  부츠        (기존 부츠 — 유지)
    39_1079(468200, s-chanel)  부츠        (기존 부츠 — 유지)
    39_1773(469307, s-chanel)  샌들/슬리퍼 (기존 구두/로퍼 → 변경)
    39_2238(500641, s-chanel)  운동화      (기존 부츠 → 변경)
    48_528 (471252, s-miu-miu) 구두/로퍼   (기존 샌들/슬리퍼 → 변경)
- 삭제 3건 (deleted.json·data/deleted.json·data/deleted-ids.json 앞에 추가,
  c/n/s-shoes/t/pi/p 스텁·매니페스트·ambiguous 정리):
    37_32  (475859, s-bv)
    39_1077(468202, s-chanel)
    39_485 (492323, s-chanel)
- 미선택 45건과 다른 항목(21_2510·21_4298 등)은 건드리지 않는다.
- 기존 deleted.json·edited.json·moved.json 기록은 보존한다(추가·병합만).
저장소 루트에서 실행: python3 tools/apply_batch3.py
"""
import datetime
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.getcwd()
DATA = os.path.join(ROOT, 'data')

_ut = datetime.datetime.now(datetime.timezone.utc)
NOW = _ut.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (_ut.microsecond // 1000)

# (i, d, x, sub, 기존 sub)
SHOES_SET7 = [
    ('37_30', '475861', 's-bv', '부츠', '부츠'),
    ('39_103', '496986', 's-chanel', '운동화', '부츠'),
    ('39_1075', '468204', 's-chanel', '부츠', '부츠'),
    ('39_1079', '468200', 's-chanel', '부츠', '부츠'),
    ('39_1773', '469307', 's-chanel', '샌들/슬리퍼', '구두/로퍼'),
    ('39_2238', '500641', 's-chanel', '운동화', '부츠'),
    ('48_528', '471252', 's-miu-miu', '구두/로퍼', '샌들/슬리퍼'),
]

SHOES_DEL3 = [
    ('37_32', '475859', 's-bv', '부츠'),
    ('39_1077', '468202', 's-chanel', '부츠'),
    ('39_485', '492323', 's-chanel', '부츠'),
]

KEEP_BAG = ['21_2510', '21_4298']

ALL10 = [x[0] for x in SHOES_SET7] + [x[0] for x in SHOES_DEL3]
ALL10_D = [x[1] for x in SHOES_SET7] + [x[1] for x in SHOES_DEL3]
DEL3 = [x[0] for x in SHOES_DEL3]
DEL3_D = [x[1] for x in SHOES_DEL3]


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def jw(p, o, indent=None):
    if indent:
        s = json.dumps(o, ensure_ascii=False, indent=indent)
    else:
        s = json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def main():
    if len(SHOES_SET7) != 7 or len(set(x[0] for x in SHOES_SET7)) != 7:
        raise SystemExit('SHOES_SET7 목록 오류')
    if len(SHOES_DEL3) != 3 or len(set(x[0] for x in SHOES_DEL3)) != 3:
        raise SystemExit('SHOES_DEL3 목록 오류')
    if len(set(ALL10)) != 10:
        raise SystemExit('대상 10건이 고유하지 않음')

    shoes_p = os.path.join(DATA, 's-shoes.json')
    rows_shoes = jl(shoes_p)
    sh_i = {str(r[5]): r for r in rows_shoes if r and len(r) > 5}

    for i, d, x, sub, orig in SHOES_SET7:
        if i not in sh_i:
            raise SystemExit('s-shoes에 없음: ' + i)
        r = sh_i[i]
        if str(r[3]).strip() != d or str(r[4]) != x:
            raise SystemExit('s-shoes 불일치: %s d=%s x=%s (기대 %s/%s)' % (i, r[3], r[4], d, x))
        if str(r[10] if len(r) > 10 else '') != orig:
            raise SystemExit('s-shoes 기존 sub 불일치: %s %s (기대 %s)' % (i, r[10], orig))
    for i, d, x, orig in SHOES_DEL3:
        if i not in sh_i:
            raise SystemExit('s-shoes에 없음(삭제): ' + i)
        r = sh_i[i]
        if str(r[3]).strip() != d or str(r[4]) != x:
            raise SystemExit('s-shoes 삭제 불일치: %s d=%s x=%s (기대 %s/%s)' % (i, r[3], r[4], d, x))
        if str(r[10] if len(r) > 10 else '') != orig:
            raise SystemExit('s-shoes 삭제 기존 sub 불일치: %s %s (기대 %s)' % (i, r[10], orig))

    del_set = set(DEL3)
    del_code_set = set(DEL3_D)
    all_set = set(ALL10)
    all_d_set = set(ALL10_D)

    # ---- 지금 상태 확인 ----
    del_obj = jl(os.path.join(ROOT, 'deleted.json'))
    del_items = del_obj.get('items') or []
    old_del_keys = set()
    old_del_is = set()
    for x in del_items:
        if isinstance(x, dict):
            old_del_keys.add(str(x.get('d') or '').strip())
            old_del_is.add(str(x.get('i') or ''))
    ids_obj = jl(os.path.join(DATA, 'deleted-ids.json'))
    old_ids = [str(v) for v in (ids_obj.get('ids') or [])]

    ed_obj = jl(os.path.join(ROOT, 'edited.json'))
    ed_items = ed_obj.get('items') or {}
    ed_count_before = len(ed_items)
    amb_obj = jl(os.path.join(DATA, 'ambiguous.json'))
    amb_items = amb_obj.get('items') or []
    amb_i = set(str(x.get('i')) for x in amb_items)

    for i, d in [(x[0], x[1]) for x in SHOES_DEL3]:
        if i in old_del_is or d in old_del_keys or d in old_ids:
            raise SystemExit('이미 삭제된 상품: ' + i)
    for i, d in [(x[0], x[1]) for x in SHOES_SET7]:
        if i in old_del_is or d in old_del_keys or d in old_ids:
            raise SystemExit('확정 대상이 이미 삭제돼 있음: ' + i)
    for d in ALL10_D:
        if d in ed_items:
            raise SystemExit('edited.json에 이미 레코드가 있음: ' + d)
    missing_amb = [i for i in ALL10 if i not in amb_i]
    if missing_amb:
        raise SystemExit('ambiguous.json에 없는 대상: ' + ', '.join(missing_amb))
    for i in KEEP_BAG:
        if i not in amb_i:
            raise SystemExit('건드리지 않을 상품이 ambiguous.json에 없음: ' + i)

    moved_before = jl(os.path.join(ROOT, 'moved.json')).get('items') or []
    meta_before = jl(os.path.join(DATA, 'meta.json'))
    print('BEFORE: deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-shoes=%d total=%d' % (
        len(del_items), ed_count_before, len(moved_before), len(amb_items), len(old_ids),
        len(rows_shoes), meta_before.get('total')))

    # ---- 삭제 3건: 청크 원본에서 스냅샷(deleted[0]와 같은 스키마) ----
    snaps = []
    for i, d, x, orig in SHOES_DEL3:
        r = sh_i[i]
        slug, chunk = str(r[4]), int(r[6] or 0)
        arr = jl(os.path.join(DATA, 'c', '%s-%d.json' % (slug, chunk)))
        p = None
        for it in arr:
            if str(it.get('i')) == i or str(it.get('d') or '').strip() == d:
                p = it
                break
        if p is None:
            raise SystemExit('data/c 청크에서 상품을 찾지 못했습니다: ' + i)
        if str(p.get('d') or '').strip() != d or str(p.get('i')) != i:
            raise SystemExit('data/c 청크 상품 불일치: %s' % i)
        snaps.append({
            'd': str(p.get('d') or d), 'i': str(p.get('i') or i), 'n': p.get('n') or '',
            'x': p.get('x') or slug, 's': p.get('s') or '', 'g': p.get('g') or '',
            'c': p.get('c') or '', 'b': p.get('b') or '', 'z': p.get('z') or '',
            'k': p.get('k') or [], 'm': list(p.get('m') or []), 't': p.get('t') or 0,
            'u': p.get('u') or '', 'kk': chunk, 'at': NOW,
        })
    if [s['i'] for s in snaps] != DEL3:
        raise SystemExit('삭제 스냅샷 순서 오류')
    new_del_items = list(snaps) + list(del_items)
    new_del = {'updated': NOW, 'items': new_del_items}
    for pth in [os.path.join(ROOT, 'deleted.json'), os.path.join(DATA, 'deleted.json')]:
        jw(pth, new_del, indent=1)

    new_ids = [s['d'] for s in snaps] + [x for x in old_ids if x not in set(s['d'] for s in snaps)]
    jw(os.path.join(DATA, 'deleted-ids.json'), {'updated': NOW, 'count': len(new_ids), 'ids': new_ids})

    # ---- edited.json (신발 확정 7건 sub) ----
    def touch_edited(i, d, x, sub):
        prev = ed_items.get(d)
        if isinstance(prev, dict):
            rec = dict(prev)
            rec['d'] = str(prev.get('d') or d)
            rec['i'] = str(prev.get('i') or i)
            rec['x'] = str(prev.get('x') or x)
            rec['at'] = NOW
            rec['sub'] = sub
        else:
            rec = {'d': d, 'i': i, 'x': x, 'at': NOW, 'sub': sub}
        ed_items[d] = rec

    for i, d, x, sub, orig in SHOES_SET7:
        touch_edited(i, d, x, sub)
    new_ed = {'updated': NOW, 'items': ed_items}
    jw(os.path.join(ROOT, 'edited.json'), new_ed, indent=1)
    jw(os.path.join(DATA, 'edited.json'), new_ed, indent=1)

    # ---- 검색 색인: s-shoes 확정 7건 sub 갱신 · 삭제 3행 제거 ----
    sh_sub = {x[0]: x[3] for x in SHOES_SET7}
    new_shoes = []
    changed_shoes = 0
    removed_rows = 0
    for r in rows_shoes:
        r = list(r)
        iid = str(r[5]) if len(r) > 5 else ''
        dd = str(r[3]).strip() if len(r) > 3 else ''
        if iid in del_set or dd in del_code_set:
            removed_rows += 1
            continue
        if iid in sh_sub:
            while len(r) < 11:
                r.append('')
            if r[10] != sh_sub[iid]:
                changed_shoes += 1
            r[10] = sh_sub[iid]
        new_shoes.append(r)
    if removed_rows != 3:
        raise SystemExit('s-shoes 삭제 행이 3이 아닙니다: %d' % removed_rows)
    if changed_shoes != 4:
        raise SystemExit('s-shoes sub 값 변경이 4가 아닙니다: %d' % changed_shoes)
    jw(shoes_p, new_shoes)
    print('s-shoes: rows %d -> %d (removed %d, sub 바뀜 %d)' % (
        len(rows_shoes), len(new_shoes), removed_rows, changed_shoes))

    # ---- ambiguous.json: 10건 제거(미선택·가방 2건 보존) ----
    new_amb = []
    for x in amb_items:
        if str(x.get('i')) in all_set or str(x.get('d')) in all_d_set:
            continue
        new_amb.append(x)
    if len(amb_items) - len(new_amb) != 10:
        raise SystemExit('ambiguous 제거 건수가 10이 아닙니다: %d' % (len(amb_items) - len(new_amb)))
    amb_obj['updated'] = NOW
    amb_obj['items'] = new_amb
    jw(os.path.join(DATA, 'ambiguous.json'), amb_obj)
    print('ambiguous: %d -> %d' % (len(amb_items), len(new_amb)))

    # ---- data/c · data/n 청크에서 삭제 3건 잔여 행 제거 ----
    def purge_dir(sub):
        files = sorted(glob.glob(os.path.join(DATA, sub, '*.json')))
        total = 0
        touched = 0
        for p in files:
            arr = jl(p)
            if not isinstance(arr, list):
                continue
            keep = [it for it in arr if not (str(it.get('i')) in del_set or str(it.get('d') or '').strip() in del_code_set)]
            if len(keep) != len(arr):
                total += len(arr) - len(keep)
                touched += 1
                jw(p, keep)
        print('%s: removed %d rows from %d files' % (sub, total, touched))
        return total

    if purge_dir('c') != 3:
        raise SystemExit('data/c 제거 건수가 3이 아닙니다')
    if purge_dir('n') != 6:
        raise SystemExit('data/n 제거 건수가 6이 아닙니다')

    # ---- data/t: 삭제 3건 겉표지 칸만 빼기 ----
    t_removed = 0
    for p in sorted(glob.glob(os.path.join(DATA, 't', '*.json'))):
        m = jl(p)
        changed = False
        for i in DEL3:
            if i in m:
                del m[i]
                t_removed += 1
                changed = True
        if changed:
            jw(p, m)
    if t_removed != 3:
        raise SystemExit('t 제거 건수가 3이 아닙니다: %d' % t_removed)
    print('t: removed %d' % t_removed)

    # ---- data/pi: 삭제 3건 위치 색인 제거 ----
    pi_removed = 0
    for p in sorted(glob.glob(os.path.join(DATA, 'pi', '*.json'))):
        m = jl(p)
        changed = False
        for k in list(m.keys()):
            ks = str(k)
            if ks in del_set or ks in del_code_set or (ks.startswith('c') and ks[1:] in del_code_set):
                del m[k]
                changed = True
                pi_removed += 1
        if changed:
            jw(p, m)
    if pi_removed != 6:
        raise SystemExit('pi 제거 건수가 6이 아닙니다: %d' % pi_removed)
    print('pi: removed %d (i 3 + c코드 3)' % pi_removed)

    # ---- p/{i} 스텁 + p/_manifest.json ----
    p_removed = 0
    for i in DEL3:
        dpath = os.path.join(ROOT, 'p', i)
        if os.path.isdir(dpath):
            shutil.rmtree(dpath)
            p_removed += 1
        else:
            print('! p stub missing: ' + i)
    man_p = os.path.join(ROOT, 'p', '_manifest.json')
    man = jl(man_p)
    man_removed = 0
    for i in DEL3:
        if i in man:
            del man[i]
            man_removed += 1
    jw(man_p, man)
    print('p stubs: removed %d dirs · manifest removed %d' % (p_removed, man_removed))
    if p_removed != 3 or man_removed != 3:
        raise SystemExit('p 스텁/매니페스트 제거 건수가 3이 아닙니다')

    # ---- meta 총계·그룹·카테고리 개수만 삭제분큼 내리기 ----
    meta_p = os.path.join(DATA, 'meta.json')
    meta = jl(meta_p)
    slug_cnt = {}
    for i, d, x, orig in SHOES_DEL3:
        slug_cnt[x] = slug_cnt.get(x, 0) + 1
    meta['total'] = int(meta.get('total') or 0) - len(SHOES_DEL3)
    for c in meta.get('categories') or []:
        if c.get('slug') in slug_cnt:
            c['count'] = max(0, int(c.get('count') or 0) - slug_cnt[c['slug']])
    for g in meta.get('groups') or []:
        if g.get('key') == 'shoes':
            g['count'] = max(0, int(g.get('count') or 0) - len(SHOES_DEL3))
    jw(meta_p, meta)
    print('meta counts: total=%s shoes=%s cats=%s' % (
        meta['total'], [g['count'] for g in meta['groups'] if g['key'] == 'shoes'],
        [(c['slug'], c['count']) for c in meta['categories'] if c['slug'] in ('s-bv', 's-chanel', 's-miu-miu')]))

    # ---- 경량 목록(data/l)·data/m·meta.light 재생성 → nx ----
    for tool in ['tools/build_light.py', 'tools/build_nav_index.py']:
        print('--- run', tool)
        r = subprocess.run([sys.executable, tool], cwd=ROOT)
        if r.returncode != 0:
            raise SystemExit('tool failed: ' + tool + ' rc=' + str(r.returncode))

    # ---- 결과 확인 ----
    rows2 = jl(shoes_p)
    by_i2 = {str(r[5]): r for r in rows2}
    for i, d, x, sub, orig in SHOES_SET7:
        if by_i2[i][10] != sub:
            raise SystemExit('s-shoes sub 불일치: %s %s' % (i, by_i2[i][10]))
    for i in DEL3:
        if i in by_i2:
            raise SystemExit('삭제 후에도 s-shoes에 남음: ' + i)
    del2 = jl(os.path.join(ROOT, 'deleted.json'))
    ed2 = jl(os.path.join(ROOT, 'edited.json'))
    amb2 = jl(os.path.join(DATA, 'ambiguous.json'))
    meta2 = jl(os.path.join(DATA, 'meta.json'))
    amb_i2 = set(str(x.get('i')) for x in amb2['items'])
    for i in KEEP_BAG:
        if i not in amb_i2:
            raise SystemExit('보존 대상 누락: ' + i)
    for i in ALL10:
        if i in amb_i2:
            raise SystemExit('ambiguous에 반영 대상 잔존: ' + i)
    if len(jl(os.path.join(ROOT, 'moved.json')).get('items') or []) != len(moved_before):
        raise SystemExit('moved.json 건수가 바뀜')
    if len(del2['items']) != len(del_items) + 3:
        raise SystemExit('deleted 건수 불일치')
    if [x['i'] for x in del2['items'][:3]] != DEL3:
        raise SystemExit('deleted 앞 3건 순서 불일치')
    if len(ed2['items']) != ed_count_before + 7:
        raise SystemExit('edited 건수 불일치: %d' % len(ed2['items']))
    if len(amb2['items']) != len(amb_items) - 10:
        raise SystemExit('ambiguous 건수 불일치')
    if meta2.get('total') != int(meta_before.get('total') or 0) - 3:
        raise SystemExit('meta.total 불일치')
    print('AFTER: deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-shoes=%d total=%d light=%s' % (
        len(del2['items']), len(ed2['items']), len(jl(os.path.join(ROOT, 'moved.json')).get('items') or []),
        len(amb2['items']), len(jl(os.path.join(DATA, 'deleted-ids.json'))['ids']),
        len(rows2), meta2.get('total'), json.dumps(meta2.get('light', {}).get('sub', {}).get('shoes', {}), ensure_ascii=False)))
    # 삭제 3건이 c/n/t/pi/p에 남지 않았는지
    for folder in ['c', 'n']:
        for p in glob.glob(os.path.join(DATA, folder, '*.json')):
            for it in jl(p):
                if str(it.get('i')) in del_set or str(it.get('d') or '').strip() in del_code_set:
                    raise SystemExit('%s에 삭제분 잔존: %s' % (folder, it.get('i')))
    for p in glob.glob(os.path.join(DATA, 't', '*.json')):
        m = jl(p)
        for i in DEL3:
            if i in m:
                raise SystemExit('t에 삭제분 잔존: ' + i)
    for p in glob.glob(os.path.join(DATA, 'pi', '*.json')):
        m = jl(p)
        for i in DEL3:
            if i in m:
                raise SystemExit('pi에 삭제분 잔존: ' + i)
        for d in DEL3_D:
            if ('c' + d) in m:
                raise SystemExit('pi에 삭제분 c키 잔존: ' + d)
    for i in DEL3:
        if os.path.isdir(os.path.join(ROOT, 'p', i)):
            raise SystemExit('p 스텁 잔존: ' + i)
    man2 = jl(os.path.join(ROOT, 'p', '_manifest.json'))
    for i in DEL3:
        if i in man2:
            raise SystemExit('p/_manifest에 삭제분 잔존: ' + i)
    print('DONE')


if __name__ == '__main__':
    main()
