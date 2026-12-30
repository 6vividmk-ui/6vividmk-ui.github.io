# -*- coding: utf-8 -*-
"""신발 60·의류 44건(S9 선택) 1번 비비드 반영 — 2026-12-31.

- 신발 60건: sub 확정 (운동화 24 · 샌들/슬리퍼 4 · 구두/로퍼 32)
- 의류 유지 11건: sub 확정 (하의 8 · 원피스 2 · 상의 1)
- 의류 삭제 33건(삭제 32 + 중복 13_266): deleted 처리(상품 데이터·색인·p 스텁·ambiguous 제거)
- 미선택 신발 17건·의류 11건, 가방 21_2510·21_4298 은 그대로 둔다.
- 기존 deleted.json·edited.json·moved.json 기록은 보존한다(추가·병합만).
저장소 루트에서 실행: python3 tools/apply_batch2.py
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

SHOES60 = [
    ('38_120', '475908', 's-celine', '운동화'),     ('38_175', '468407', 's-celine', '운동화'),     ('38_189', '468411', 's-celine', '운동화'),
    ('38_190', '468410', 's-celine', '운동화'),     ('38_192', '489537', 's-celine', '운동화'),     ('38_201', '468373', 's-celine', '운동화'),
    ('38_212', '495502', 's-celine', '운동화'),     ('38_25', '495504', 's-celine', '운동화'),     ('38_264', '455171', 's-celine', '운동화'),
    ('38_52', '491271', 's-celine', '운동화'),     ('38_55', '491270', 's-celine', '운동화'),     ('38_64', '489553', 's-celine', '구두/로퍼'),
    ('39_1029', '469786', 's-chanel', '샌들/슬리퍼'),     ('39_1030', '469788', 's-chanel', '샌들/슬리퍼'),     ('39_1031', '469789', 's-chanel', '샌들/슬리퍼'),
    ('39_1032', '469787', 's-chanel', '샌들/슬리퍼'),     ('39_1148', '464956', 's-chanel', '구두/로퍼'),     ('39_1647', '447296', 's-chanel', '구두/로퍼'),
    ('39_1648', '447298', 's-chanel', '구두/로퍼'),     ('39_1649', '447295', 's-chanel', '구두/로퍼'),     ('39_1650', '447297', 's-chanel', '구두/로퍼'),
    ('39_1651', '447294', 's-chanel', '구두/로퍼'),     ('39_1788', '434991', 's-chanel', '구두/로퍼'),     ('39_2085', '453108', 's-chanel', '구두/로퍼'),
    ('39_529', '487446', 's-chanel', '운동화'),     ('39_643', '484104', 's-chanel', '운동화'),     ('39_667', '484077', 's-chanel', '운동화'),
    ('39_728', '482196', 's-chanel', '구두/로퍼'),     ('39_729', '482195', 's-chanel', '구두/로퍼'),     ('39_980', '471642', 's-chanel', '구두/로퍼'),
    ('39_981', '471641', 's-chanel', '구두/로퍼'),     ('40_374', '468556', 's-dior', '구두/로퍼'),     ('40_375', '468555', 's-dior', '구두/로퍼'),
    ('40_376', '468554', 's-dior', '구두/로퍼'),     ('40_377', '468553', 's-dior', '구두/로퍼'),     ('40_378', '468552', 's-dior', '구두/로퍼'),
    ('40_379', '468551', 's-dior', '구두/로퍼'),     ('40_380', '468550', 's-dior', '구두/로퍼'),     ('40_604', '456446', 's-dior', '운동화'),
    ('40_875', '432515', 's-dior', '구두/로퍼'),     ('42_109', '445681', 's-hermes', '구두/로퍼'),     ('42_112', '445678', 's-hermes', '구두/로퍼'),
    ('42_115', '445675', 's-hermes', '구두/로퍼'),     ('43_8', '472170', 's-loewe', '운동화'),     ('45_265', '434612', 's-lv', '운동화'),
    ('45_271', '434620', 's-lv', '운동화'),     ('45_330', '501873', 's-lv', '운동화'),     ('48_1138', '496291', 's-miu-miu', '구두/로퍼'),
    ('48_1139', '496290', 's-miu-miu', '구두/로퍼'),     ('48_1140', '496289', 's-miu-miu', '구두/로퍼'),     ('48_145', '496267', 's-miu-miu', '구두/로퍼'),
    ('48_287', '481756', 's-miu-miu', '운동화'),     ('48_288', '481755', 's-miu-miu', '운동화'),     ('48_501', '476430', 's-miu-miu', '운동화'),
    ('48_502', '476429', 's-miu-miu', '운동화'),     ('48_943', '433637', 's-miu-miu', '운동화'),     ('99_10175', '432974', 's-chanel', '구두/로퍼'),
    ('99_10349', '432514', 's-dior', '구두/로퍼'),     ('99_9962', '433439', 's-celine', '구두/로퍼'),     ('99_9963', '433441', 's-celine', '구두/로퍼'),
]

CLOTHES_KEEP11 = [
    ('1061_1', '506714', 'c-miu-miu', '하의'),     ('1078_139', '507534', 'c-dior', '원피스'),     ('13_274', '478102', 'c-lv', '하의'),
    ('13_317', '482074', 'c-lv', '하의'),     ('15_543', '479366', 'c-miu-miu', '상의'),     ('17_138', '490009', 'c-prada', '하의'),
    ('6_4', '500477', 'c-chanel', '원피스'),     ('6_567', '484037', 'c-chanel', '하의'),     ('6_821', '477628', 'c-chanel', '하의'),
    ('7_361', '487676', 'c-dior', '하의'),     ('950_3', '503912', 'c-dior', '하의'),
]

CLOTHES_DEL33 = [
    ('1012_13', '505268'),     ('13_266', '478422'),     ('13_320', '482087'),
    ('17_232', '484564'),     ('17_269', '482029'),     ('17_301', '481159'),
    ('6_357', '490639'),     ('6_504', '487796'),     ('6_9051', '485078'),
    ('7_159', '495876'),     ('7_340', '490012'),     ('955_3', '503817'),
    ('955_4', '503816'),     ('99_8233', '493470'),     ('99_8252', '500918'),
    ('99_8312', '489996'),     ('99_8369', '495943'),     ('99_8371', '495937'),
    ('99_8377', '494325'),     ('99_8386', '493612'),     ('99_8407', '490374'),
    ('99_8437', '485327'),     ('99_8459', '475233'),     ('99_8461', '475825'),
    ('99_8473', '480532'),     ('99_8493', '487356'),     ('99_8644', '490716'),
    ('99_8695', '480549'),     ('99_8735', '475253'),     ('99_8777', '483990'),
    ('99_8787', '481728'),     ('99_8796', '476242'),     ('9_20', '474743'),
]


SHOES_UNSEL17 = ['48_146', '48_159', '48_272', '48_273', '48_599', '48_600', '48_601', '48_602', '48_603', '48_624', '48_625', '48_626', '48_627', '48_628', '48_71', '48_781', '48_782']
CLOTHES_UNSEL11 = ['1017_6', '10_208', '10_67', '15_41', '16_289', '17_311', '7_506', '99_8502', '99_8509', '99_8550', '99_8670']
KEEP_BAG = ['21_2510', '21_4298']
ALL104 = [x[0] for x in SHOES60] + [x[0] for x in CLOTHES_KEEP11] + [x[0] for x in CLOTHES_DEL33]
DEL33 = [x[0] for x in CLOTHES_DEL33]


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
    if len(SHOES60) != 60 or len(set(x[0] for x in SHOES60)) != 60:
        raise SystemExit('SHOES60 목록 오류')
    if len(CLOTHES_KEEP11) != 11 or len(set(x[0] for x in CLOTHES_KEEP11)) != 11:
        raise SystemExit('CLOTHES_KEEP11 목록 오류')
    if len(CLOTHES_DEL33) != 33 or len(set(x[0] for x in CLOTHES_DEL33)) != 33:
        raise SystemExit('CLOTHES_DEL33 목록 오류')
    if len(set(ALL104)) != 104:
        raise SystemExit('대상 104건이 고유하지 않음')

    shoes_p = os.path.join(DATA, 's-shoes.json')
    clothes_p = os.path.join(DATA, 's-clothes.json')
    rows_shoes = jl(shoes_p)
    rows_clothes = jl(clothes_p)
    sh_i = {str(r[5]): r for r in rows_shoes if r and len(r) > 5}
    cl_i = {str(r[5]): r for r in rows_clothes if r and len(r) > 5}
    for i, d, x, sub in SHOES60:
        if i not in sh_i:
            raise SystemExit('s-shoes에 없음: ' + i)
        r = sh_i[i]
        if str(r[3]).strip() != d or str(r[4]) != x:
            raise SystemExit('s-shoes 불일치: %s d=%s x=%s (기대 %s/%s)' % (i, r[3], r[4], d, x))
    for i, d, x, sub in CLOTHES_KEEP11:
        if i not in cl_i:
            raise SystemExit('s-clothes에 없음: ' + i)
        r = cl_i[i]
        if str(r[3]).strip() != d or str(r[4]) != x:
            raise SystemExit('s-clothes 불일치: %s d=%s x=%s (기대 %s/%s)' % (i, r[3], r[4], d, x))
    for i, d in CLOTHES_DEL33:
        if i not in cl_i:
            raise SystemExit('s-clothes에 없음(삭제): ' + i)
        r = cl_i[i]
        if str(r[3]).strip() != d:
            raise SystemExit('s-clothes 삭제 불일치: %s d=%s (기대 %s)' % (i, r[3], d))
    del_set = set(DEL33)
    del_code_set = set(d for _, d in CLOTHES_DEL33)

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
    amb_d = set(str(x.get('d')) for x in amb_items)

    for i, d in CLOTHES_DEL33:
        if i in old_del_is or d in old_del_keys:
            raise SystemExit('이미 삭제된 상품: ' + i)
    missing_amb = [x[0] for x in SHOES60] + [x[0] for x in CLOTHES_KEEP11] + DEL33
    missing_amb = [i for i in missing_amb if i not in amb_i]
    if missing_amb:
        raise SystemExit('ambiguous.json에 없는 대상: ' + ', '.join(missing_amb[:10]))
    for i in SHOES_UNSEL17 + CLOTHES_UNSEL11 + KEEP_BAG:
        if i not in amb_i:
            raise SystemExit('건드리지 않을 상품이 ambiguous.json에 없음: ' + i)

    moved_before = jl(os.path.join(ROOT, 'moved.json')).get('items') or []
    meta_before = jl(os.path.join(DATA, 'meta.json'))
    print('BEFORE: deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-shoes=%d s-clothes=%d total=%d' % (
        len(del_items), ed_count_before, len(moved_before), len(amb_items), len(old_ids),
        len(rows_shoes), len(rows_clothes), meta_before.get('total')))
    edited_overlap = [d for i, d, x, sub in SHOES60 + CLOTHES_KEEP11 if d in ed_items]
    if edited_overlap:
        print('note: edited 기존 레코드 병합 대상:', edited_overlap)

    # ---- 삭제 33건: 청크 원본에서 스냅샷(deleted[0]와 같은 스키마) ----
    snaps = []
    for i, d in CLOTHES_DEL33:
        r = cl_i[i]
        slug, chunk = str(r[4]), int(r[6] or 0)
        arr = jl(os.path.join(DATA, 'c', '%s-%d.json' % (slug, chunk)))
        p = None
        for it in arr:
            if str(it.get('i')) == i or str(it.get('d') or '').strip() == d:
                p = it
                break
        if p is None:
            raise SystemExit('data/c 청크에서 상품을 찾지 못했습니다: ' + i)
        snaps.append({
            'd': str(p.get('d') or d), 'i': str(p.get('i') or i), 'n': p.get('n') or '',
            'x': p.get('x') or slug, 's': p.get('s') or '', 'g': p.get('g') or '',
            'c': p.get('c') or '', 'b': p.get('b') or '', 'z': p.get('z') or '',
            'k': p.get('k') or [], 'm': list(p.get('m') or []), 't': p.get('t') or 0,
            'u': p.get('u') or '', 'kk': chunk, 'at': NOW,
        })
    new_del_items = list(snaps) + list(del_items)
    new_del = {'updated': NOW, 'items': new_del_items}
    for pth in [os.path.join(ROOT, 'deleted.json'), os.path.join(DATA, 'deleted.json')]:
        jw(pth, new_del, indent=1)

    new_ids = [s['d'] for s in snaps] + [x for x in old_ids if x not in set(s['d'] for s in snaps)]
    jw(os.path.join(DATA, 'deleted-ids.json'), {'updated': NOW, 'count': len(new_ids), 'ids': new_ids})

    # ---- edited.json (신발 60 + 의류 유지 11 = 71건 sub) ----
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

    for i, d, x, sub in SHOES60:
        touch_edited(i, d, x, sub)
    for i, d, x, sub in CLOTHES_KEEP11:
        touch_edited(i, d, x, sub)
    new_ed = {'updated': NOW, 'items': ed_items}
    jw(os.path.join(ROOT, 'edited.json'), new_ed, indent=1)
    jw(os.path.join(DATA, 'edited.json'), new_ed, indent=1)

    # ---- 검색 색인: s-shoes 60건 sub · s-clothes 33행 제거 + 11건 sub ----
    sh_sub = {x[0]: x[3] for x in SHOES60}
    cl_sub = {x[0]: x[3] for x in CLOTHES_KEEP11}
    new_shoes = []
    changed_shoes = 0
    for r in rows_shoes:
        r = list(r)
        iid = str(r[5]) if len(r) > 5 else ''
        if iid in sh_sub:
            while len(r) < 11:
                r.append('')
            if r[10] != sh_sub[iid]:
                changed_shoes += 1
            r[10] = sh_sub[iid]
        new_shoes.append(r)
    jw(shoes_p, new_shoes)
    print('s-shoes: rows %d -> %d (sub 바뀜 %d)' % (len(rows_shoes), len(new_shoes), changed_shoes))

    new_clothes = []
    removed_rows = 0
    changed_clothes = 0
    for r in rows_clothes:
        r = list(r)
        iid = str(r[5]) if len(r) > 5 else ''
        dd = str(r[3]).strip() if len(r) > 3 else ''
        if iid in del_set or dd in del_code_set:
            removed_rows += 1
            continue
        if iid in cl_sub:
            while len(r) < 11:
                r.append('')
            if r[10] != cl_sub[iid]:
                changed_clothes += 1
            r[10] = cl_sub[iid]
        new_clothes.append(r)
    if removed_rows != 33:
        raise SystemExit('s-clothes 삭제 행이 33이 아닙니다: %d' % removed_rows)
    jw(clothes_p, new_clothes)
    print('s-clothes: rows %d -> %d (removed %d, sub 바뀜 %d)' % (
        len(rows_clothes), len(new_clothes), removed_rows, changed_clothes))

    # ---- ambiguous.json: 104건 제거(미선택·가방 2건 보존) ----
    all104 = set(ALL104)
    all104_d = set(x[1] for x in SHOES60) | set(x[1] for x in CLOTHES_KEEP11) | del_code_set
    new_amb = []
    for x in amb_items:
        if str(x.get('i')) in all104 or str(x.get('d')) in all104_d:
            continue
        new_amb.append(x)
    if len(amb_items) - len(new_amb) != 104:
        raise SystemExit('ambiguous 제거 건수가 104가 아닙니다: %d' % (len(amb_items) - len(new_amb)))
    amb_obj['updated'] = NOW
    amb_obj['items'] = new_amb
    jw(os.path.join(DATA, 'ambiguous.json'), amb_obj)
    print('ambiguous: %d -> %d' % (len(amb_items), len(new_amb)))

    # ---- data/c · data/n 청크에서 삭제 33건 잔여 행 제거 ----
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

    purge_dir('c')
    purge_dir('n')

    # ---- data/t: 삭제 33건 겉표지 칸만 빼기 ----
    t_removed = 0
    for p in sorted(glob.glob(os.path.join(DATA, 't', '*.json'))):
        m = jl(p)
        changed = False
        for i in DEL33:
            if i in m:
                del m[i]
                t_removed += 1
                changed = True
        if changed:
            jw(p, m)
    print('t: removed %d' % t_removed)

    # ---- data/pi: 삭제 33건 위치 색인 제거 ----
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
    print('pi: removed %d' % pi_removed)

    # ---- p/{i} 스텁 + p/_manifest.json ----
    p_removed = 0
    for i in DEL33:
        dpath = os.path.join(ROOT, 'p', i)
        if os.path.isdir(dpath):
            shutil.rmtree(dpath)
            p_removed += 1
        else:
            print('! p stub missing: ' + i)
    man_p = os.path.join(ROOT, 'p', '_manifest.json')
    man = jl(man_p)
    man_removed = 0
    for i in DEL33:
        if i in man:
            del man[i]
            man_removed += 1
    jw(man_p, man)
    print('p stubs: removed %d dirs · manifest removed %d' % (p_removed, man_removed))

    # ---- meta 총계·그룹·카테고리 개수만 삭제분큼 내리기 ----
    meta_p = os.path.join(DATA, 'meta.json')
    meta = jl(meta_p)
    slug_cnt = {}
    for i, d in CLOTHES_DEL33:
        sl = str(cl_i[i][4])
        slug_cnt[sl] = slug_cnt.get(sl, 0) + 1
    meta['total'] = int(meta.get('total') or 0) - len(DEL33)
    for c in meta.get('categories') or []:
        if c.get('slug') in slug_cnt:
            c['count'] = max(0, int(c.get('count') or 0) - slug_cnt[c['slug']])
    for g in meta.get('groups') or []:
        if g.get('key') == 'clothes':
            g['count'] = max(0, int(g.get('count') or 0) - len(DEL33))
    jw(meta_p, meta)
    print('meta counts: total=%s clothes=%s' % (
        meta['total'], [g['count'] for g in meta['groups'] if g['key'] == 'clothes']))

    # ---- 경량 목록(data/l)·data/m·meta.light 재생성 → nx ----
    for tool in ['tools/build_light.py', 'tools/build_nav_index.py']:
        print('--- run', tool)
        r = subprocess.run([sys.executable, tool], cwd=ROOT)
        if r.returncode != 0:
            raise SystemExit('tool failed: ' + tool + ' rc=' + str(r.returncode))

    # ---- 결과 확인 ----
    rows2 = jl(shoes_p)
    by_i2 = {str(r[5]): r for r in rows2}
    for i, d, x, sub in SHOES60:
        if by_i2[i][10] != sub:
            raise SystemExit('s-shoes sub 불일치: %s %s' % (i, by_i2[i][10]))
    rows3 = jl(clothes_p)
    by_i3 = {str(r[5]): r for r in rows3}
    for i, d in CLOTHES_DEL33:
        if i in by_i3:
            raise SystemExit('삭제 후에도 s-clothes에 남음: ' + i)
    for i, d, x, sub in CLOTHES_KEEP11:
        if by_i3[i][10] != sub:
            raise SystemExit('s-clothes sub 불일치: %s %s' % (i, by_i3[i][10]))
    del2 = jl(os.path.join(ROOT, 'deleted.json'))
    ed2 = jl(os.path.join(ROOT, 'edited.json'))
    amb2 = jl(os.path.join(DATA, 'ambiguous.json'))
    meta2 = jl(os.path.join(DATA, 'meta.json'))
    amb_i2 = set(str(x.get('i')) for x in amb2['items'])
    for i in SHOES_UNSEL17 + CLOTHES_UNSEL11 + KEEP_BAG:
        if i not in amb_i2:
            raise SystemExit('보존 대상 누락: ' + i)
    if len(jl(os.path.join(ROOT, 'moved.json')).get('items') or []) != len(moved_before):
        raise SystemExit('moved.json 건수가 바뀜')
    if len(del2['items']) != len(del_items) + 33:
        raise SystemExit('deleted 건수 불일치')
    if len(ed2['items']) != ed_count_before + 71:
        raise SystemExit('edited 건수 불일치: %d' % len(ed2['items']))
    print('AFTER: deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-shoes=%d s-clothes=%d total=%d light=%s' % (
        len(del2['items']), len(ed2['items']), len(jl(os.path.join(ROOT, 'moved.json')).get('items') or []),
        len(amb2['items']), len(jl(os.path.join(DATA, 'deleted-ids.json'))['ids']),
        len(rows2), len(rows3), meta2.get('total'), json.dumps(meta2.get('light'), ensure_ascii=False)[:240]))
    # 삭제 33건이 c/n/t/pi/p에 남지 않았는지
    for folder in ['c', 'n']:
        for p in glob.glob(os.path.join(DATA, folder, '*.json')):
            for it in jl(p):
                if str(it.get('i')) in del_set or str(it.get('d') or '').strip() in del_code_set:
                    raise SystemExit('%s에 삭제분 잔존: %s' % (folder, it.get('i')))
    for p in glob.glob(os.path.join(DATA, 't', '*.json')):
        m = jl(p)
        for i in DEL33:
            if i in m:
                raise SystemExit('t에 삭제분 잔존: ' + i)
    for i in DEL33:
        if os.path.isdir(os.path.join(ROOT, 'p', i)):
            raise SystemExit('p 스텁 잔존: ' + i)
    print('DONE')


if __name__ == '__main__':
    main()
