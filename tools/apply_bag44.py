# -*- coding: utf-8 -*-
"""가방 애매 분류 정리 44건(S9 선택) 반영 — 2026-12-30.

삭제 9건 / 숄더·크로스·토트 21건 / 클러치 14건(sub) / data/ambiguous.json 정리.
기존 deleted.json·edited.json·moved.json 기록은 보존한다(추가·병합만).
저장소 루트에서 실행: python3 tools/apply_bag44.py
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

DEL = ['21_4885', '99_9092', '21_5693', '99_10977', '99_8978', '21_4385', '21_4319', '21_4321', '24_133']
SHOULDER = ['21_7737', '21_7738', '21_7717', '21_7718', '21_7724', '21_7725', '21_7719', '21_7715',
            '21_7710', '21_7714', '21_7740', '21_7741', '21_7743', '21_7744', '21_5139', '21_5190',
            '21_5191', '21_5192', '21_5221', '21_2545', '21_7584']
CLUTCH = ['1082_31', '21_4074', '21_5656', '21_5657', '21_5658', '21_5659', '21_5660', '21_5661',
          '21_5662', '21_5663', '21_5664', '21_5665', '21_5666', '21_5667']
UNTOUCHED = ['21_2510', '21_4298']
SUB_SH = '숄더·크로스·토트'
SUB_CL = '클러치'
ALL44 = DEL + SHOULDER + CLUTCH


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
    sbag_p = os.path.join(DATA, 's-bag.json')
    rows = jl(sbag_p)
    by_i = {str(r[5]): r for r in rows if r and len(r) > 5}
    for i in ALL44 + UNTOUCHED:
        if i not in by_i:
            raise SystemExit('검색 색인(data/s-bag.json)에서 상품을 찾지 못했습니다: ' + i)
    del_codes = [str(by_i[i][3]).strip() for i in DEL]
    del_set = set(DEL)
    del_code_set = set(del_codes)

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
    amb_obj = jl(os.path.join(DATA, 'ambiguous.json'))
    amb_items = amb_obj.get('items') or []
    amb_keys = set()
    for x in amb_items:
        amb_keys.add(str(x.get('i')))
        amb_keys.add(str(x.get('d')))

    for i in ALL44:
        if i in old_del_is or str(by_i[i][3]).strip() in old_del_keys:
            raise SystemExit('이미 삭제된 상품: ' + i)
    for i in UNTOUCHED:
        if i not in amb_keys:
            raise SystemExit('건드리지 않을 상품이 ambiguous.json에 없음: ' + i)

    print('BEFORE: deleted=%d edited=%d moved=%d ambiguous=%d ids=%d' % (
        len(del_items), len(ed_items), len(jl(os.path.join(ROOT, 'moved.json')).get('items') or []),
        len(amb_items), len(old_ids)))

    # ---- 삭제 9건: 청크 원본에서 스냅샷(deleted[0]와 같은 스키마) ----
    snaps = []
    for i in DEL:
        r = by_i[i]
        slug, chunk = str(r[4]), int(r[6] or 0)
        d = str(r[3]).strip()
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

    # ---- edited.json (35건 sub) ----
    def touch_edited(i, sub):
        r = by_i[i]
        d = str(r[3]).strip()
        prev = ed_items.get(d)
        if isinstance(prev, dict):
            rec = dict(prev)
            rec['d'] = str(prev.get('d') or d)
            rec['i'] = str(prev.get('i') or i)
            rec['x'] = prev.get('x') or str(r[4])
            rec['at'] = NOW
            rec['sub'] = sub
        else:
            rec = {'d': d, 'i': i, 'x': str(r[4]), 'at': NOW, 'sub': sub}
        ed_items[d] = rec

    for i in SHOULDER:
        touch_edited(i, SUB_SH)
    for i in CLUTCH:
        touch_edited(i, SUB_CL)
    new_ed = {'updated': NOW, 'items': ed_items}
    jw(os.path.join(ROOT, 'edited.json'), new_ed, indent=1)
    jw(os.path.join(DATA, 'edited.json'), new_ed, indent=1)

    # ---- 검색 색인(s-bag): 삭제 9행 제거 + 35건 sub ----
    sub_of = {}
    for i in SHOULDER:
        sub_of[i] = SUB_SH
    for i in CLUTCH:
        sub_of[i] = SUB_CL
    new_rows = []
    removed_rows = 0
    for r in rows:
        r = list(r)
        iid = str(r[5]) if len(r) > 5 else ''
        dd = str(r[3]).strip() if len(r) > 3 else ''
        if iid in del_set or dd in del_code_set:
            removed_rows += 1
            continue
        if iid in sub_of:
            while len(r) < 11:
                r.append('')
            r[10] = sub_of[iid]
        new_rows.append(r)
    jw(sbag_p, new_rows)
    print('s-bag: rows %d -> %d (removed %d)' % (len(rows), len(new_rows), removed_rows))

    # ---- ambiguous.json: 44건 제거 ----
    all44_i = set(ALL44)
    all44_d = set(del_codes) | set(str(by_i[i][3]).strip() for i in SHOULDER + CLUTCH)
    new_amb = []
    for x in amb_items:
        if str(x.get('i')) in all44_i or str(x.get('d')) in all44_d:
            continue
        new_amb.append(x)
    amb_obj['updated'] = NOW
    amb_obj['items'] = new_amb
    jw(os.path.join(DATA, 'ambiguous.json'), amb_obj)
    print('ambiguous: %d -> %d' % (len(amb_items), len(new_amb)))

    # ---- data/c · data/n 청크에서 삭제 9건 잔여 행 제거(purge와 같은 규칙, 이 9건만) ----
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

    # ---- data/t: 삭제 9건의 겉표지 칸만 빼기(다른 상품·순서는 그대로) ----
    t_removed = 0
    for p in sorted(glob.glob(os.path.join(DATA, 't', '*.json'))):
        m = jl(p)
        changed = False
        for i in DEL:
            if i in m:
                del m[i]
                t_removed += 1
                changed = True
        if changed:
            jw(p, m)
    print('t: removed %d' % t_removed)

    # ---- data/pi: 삭제 9건 위치 색인 제거 ----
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
    for i in DEL:
        dpath = os.path.join(ROOT, 'p', i)
        if os.path.isdir(dpath):
            shutil.rmtree(dpath)
        else:
            print('! p stub missing: ' + i)
    man_p = os.path.join(ROOT, 'p', '_manifest.json')
    man = jl(man_p)
    man_removed = 0
    for i in DEL:
        if i in man:
            del man[i]
            man_removed += 1
    jw(man_p, man)
    print('p manifest: removed %d' % man_removed)

    # ---- meta 총계·그룹·카테고리 개수만 삭제분큼 내리기(2821efd 도빌백 삭제 커밋과 같은 방식) ----
    meta_p = os.path.join(DATA, 'meta.json')
    meta = jl(meta_p)
    slug_cnt = {}
    for i in DEL:
        sl = str(by_i[i][4])
        slug_cnt[sl] = slug_cnt.get(sl, 0) + 1
    meta['total'] = int(meta.get('total') or 0) - len(DEL)
    for c in meta.get('categories') or []:
        if c.get('slug') in slug_cnt:
            c['count'] = max(0, int(c.get('count') or 0) - slug_cnt[c['slug']])
    for g in meta.get('groups') or []:
        if g.get('key') == 'bag':
            g['count'] = max(0, int(g.get('count') or 0) - len(DEL))
    jw(meta_p, meta)
    print('meta counts: total=%s bag=%s chanel=%s goyard=%s' % (
        meta['total'], [g['count'] for g in meta['groups'] if g['key'] == 'bag'],
        [c['count'] for c in meta['categories'] if c['slug'] == 'chanel'],
        [c['count'] for c in meta['categories'] if c['slug'] == 'goyard']))

    # ---- 경량 목록(data/l)·data/m·meta.light 재생성 → nx ----
    for tool in ['tools/build_light.py', 'tools/build_nav_index.py']:
        print('--- run', tool)
        r = subprocess.run([sys.executable, tool], cwd=ROOT)
        if r.returncode != 0:
            raise SystemExit('tool failed: ' + tool + ' rc=' + str(r.returncode))

    # ---- 결과 확인 ----
    rows2 = jl(sbag_p)
    by_i2 = {str(r[5]): r for r in rows2}
    for i in DEL:
        if i in by_i2:
            raise SystemExit('삭제 후에도 s-bag에 남음: ' + i)
    for i in SHOULDER:
        if by_i2[i][10] != SUB_SH:
            raise SystemExit('sub 불일치: ' + i + ' ' + str(by_i2[i][10]))
    for i in CLUTCH:
        if by_i2[i][10] != SUB_CL:
            raise SystemExit('sub 불일치: ' + i + ' ' + str(by_i2[i][10]))
    for i in UNTOUCHED:
        if i not in by_i2:
            raise SystemExit('건드리지 않을 상품 누락: ' + i)
    del2 = jl(os.path.join(ROOT, 'deleted.json'))
    ed2 = jl(os.path.join(ROOT, 'edited.json'))
    amb2 = jl(os.path.join(DATA, 'ambiguous.json'))
    meta2 = jl(os.path.join(DATA, 'meta.json'))
    print('AFTER: deleted=%d edited=%d moved=%d ambiguous=%d ids=%d total=%d light=%s' % (
        len(del2['items']), len(ed2['items']), len(jl(os.path.join(ROOT, 'moved.json')).get('items') or []),
        len(amb2['items']), len(jl(os.path.join(DATA, 'deleted-ids.json'))['ids']),
        meta2.get('total'), json.dumps(meta2.get('light'), ensure_ascii=False)[:200]))
    print('DONE')


if __name__ == '__main__':
    main()
