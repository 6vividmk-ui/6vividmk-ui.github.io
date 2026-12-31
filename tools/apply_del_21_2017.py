# -*- coding: utf-8 -*-
"""1번 비비드 중복 옛 상품 21_2017 (No.474511) 1건 삭제 — 2027-01-01.

S9님이 미니앱 «4연속 점검 수정건 · 21_2017 확인» (3eec9f33-b5df-4577-8b50-d399d3f128c0)에서
직접 선택한 1건만 반영한다.

- 삭제 대상 1건: 21_2017 (d 474511, x chanel, 샤넬가방, 가방, 2026-08-25 등록)
- 반드시 유지: 1088_88 (d 510807, 샤넬바게트, 37x22x15) — 데이터·s-bag·p 스텁 온전히 확인
- data/edited.json 의 기존 474511 기록({... at 2026-12-24 ... sub 숄더·크로스·토트})은 절대 덮어쓰지 않는다.
- data/moved.json 은 손대지 않는다.
- data/ambiguous.json 에 21_2017 이 있으면 제거(현재는 없음 → 파일 불변). 21_2510·21_4298 은 보존.
- data/deleted.json·data/deleted-ids.json: 새 항목을 맨 앞에 덧붙이고 기존 순서 보존.
- data/s-bag.json·data/c·data/n·data/t·data/pi·p/21_2017·p/_manifest.json 정리.
- tools/build_light.py · tools/build_nav_index.py 재실행, meta.json total/가방/샤넬 수만 내림(sync_meta.py 금지).
저장소 루트에서 실행: python3 tools/apply_del_21_2017.py
"""
import datetime
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.getcwd()
DATA = os.path.join(ROOT, 'data')

_ut = datetime.datetime.now(datetime.timezone.utc)
NOW = _ut.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (_ut.microsecond // 1000)

TI = '21_2017'
TD = '474511'
TX = 'chanel'

KEEP_I = '1088_88'
KEEP_D = '510807'
KEEP_BAG_AMB = ['21_2510', '21_4298']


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


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    # ---- 대상 확인: s-bag ----
    sbag_p = os.path.join(DATA, 's-bag.json')
    rows_bag = jl(sbag_p)
    hits = [r for r in rows_bag if str(r[5]) == TI or str(r[3]).strip() == TD]
    if len(hits) != 1:
        raise SystemExit('s-bag 대상 건수가 1이 아닙니다: %d' % len(hits))
    trow = hits[0]
    if str(trow[5]) != TI or str(trow[3]).strip() != TD or str(trow[4]) != TX:
        raise SystemExit('s-bag 대상 불일치: %r' % (trow,))
    if str(trow[2]) != '가방' or str(trow[1]) != 'CHANEL':
        raise SystemExit('s-bag 대상 그룹/브랜드 불일치: %r' % (trow,))
    chunk = int(trow[6] or 0)
    keep_rows = [r for r in rows_bag if str(r[5]) == KEEP_I and str(r[3]).strip() == KEEP_D]
    if len(keep_rows) != 1:
        raise SystemExit('유지 대상 1088_88 이 s-bag 에 1건이 아닙니다: %d' % len(keep_rows))
    keep_row = list(keep_rows[0])

    # ---- 대상 확인: data/c ----
    c_p = os.path.join(DATA, 'c', '%s-%d.json' % (TX, chunk))
    if not os.path.isfile(c_p):
        raise SystemExit('data/c 청크 없음: ' + c_p)
    c_arr = jl(c_p)
    c_hits = [(idx, it) for idx, it in enumerate(c_arr) if str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD]
    if len(c_hits) != 1:
        raise SystemExit('data/c 대상 건수가 1이 아닙니다: %d' % len(c_hits))
    c_idx, citem = c_hits[0]
    if str(citem.get('i')) != TI or str(citem.get('d') or '').strip() != TD or str(citem.get('x')) != TX:
        raise SystemExit('data/c 대상 불일치: %s' % json.dumps({k: citem.get(k) for k in ('i', 'd', 'x', 'n')}, ensure_ascii=False))

    # 유지 대상 1088_88: data/c 어디엔가 온전히 존재
    keep_c = []
    for p in sorted(glob.glob(os.path.join(DATA, 'c', '*.json'))):
        for it in jl(p):
            if str(it.get('i')) == KEEP_I:
                if str(it.get('d') or '').strip() != KEEP_D:
                    raise SystemExit('1088_88 코드 불일치: %r' % (it.get('d'),))
                keep_c.append((os.path.basename(p), str(it.get('n')), len(it.get('m') or [])))
    if len(keep_c) != 1:
        raise SystemExit('data/c 유지 대상 1088_88 이 1건이 아닙니다: %r' % (keep_c,))
    keep_c_info = keep_c[0]

    # ---- 지금 상태 확인 ----
    del_obj = jl(os.path.join(ROOT, 'deleted.json'))
    del_items = del_obj.get('items') or []
    if jl(os.path.join(DATA, 'deleted.json')) != del_obj:
        raise SystemExit('deleted.json 과 data/deleted.json 이 서로 다릅니다')
    old_del_is = set(str(x.get('i') or '') for x in del_items if isinstance(x, dict))
    old_del_ds = set(str(x.get('d') or '').strip() for x in del_items if isinstance(x, dict))
    ids_obj = jl(os.path.join(DATA, 'deleted-ids.json'))
    old_ids = [str(v) for v in (ids_obj.get('ids') or [])]
    if TI in old_del_is or TD in old_del_ds or TD in old_ids:
        raise SystemExit('이미 deleted.json/deleted-ids.json 에 있는 상품입니다: %s / %s' % (TI, TD))

    ed_p = os.path.join(ROOT, 'edited.json')
    ed_p2 = os.path.join(DATA, 'edited.json')
    ed_before_md5 = (md5(ed_p), md5(ed_p2))
    ed_obj = jl(ed_p)
    if ed_obj != jl(ed_p2):
        raise SystemExit('edited.json 과 data/edited.json 이 서로 다릅니다')
    ed_prev = ed_obj.get('items', {}).get(TD)
    if not isinstance(ed_prev, dict) or str(ed_prev.get('i')) != TI:
        raise SystemExit('edited.json 기존 474511 기록이 예상과 다릅니다: %r' % (ed_prev,))
    ed_prev_copy = json.loads(json.dumps(ed_prev, ensure_ascii=False))
    ed_count_before = len(ed_obj.get('items') or {})

    mv_p = os.path.join(ROOT, 'moved.json')
    mv_before_md5 = md5(mv_p)
    moved_before = len(jl(mv_p).get('items') or [])

    amb_p = os.path.join(DATA, 'ambiguous.json')
    amb_before_md5 = md5(amb_p)
    amb_obj = jl(amb_p)
    amb_items = amb_obj.get('items') or []
    amb_i = set(str(x.get('i')) for x in amb_items)
    amb_target = [x for x in amb_items if str(x.get('i')) == TI or str(x.get('d') or '').strip() == TD]
    if len(amb_target) > 1:
        raise SystemExit('ambiguous 에 대상이 2건 이상 있습니다')
    for k in KEEP_BAG_AMB:
        if k not in amb_i:
            print('! 참고: 보존 대상 %s 는 현재 ambiguous.json 에 없음(그대로 둠)' % k)
    amb_keep_before = {k: (k in amb_i) for k in KEEP_BAG_AMB}

    man_p = os.path.join(ROOT, 'p', '_manifest.json')
    man = jl(man_p)
    if TI not in man:
        raise SystemExit('p/_manifest.json 에 21_2017 이 없습니다')
    if KEEP_I not in man:
        raise SystemExit('p/_manifest.json 에 1088_88 이 없습니다')
    keep_man = man[KEEP_I]

    meta_p = os.path.join(DATA, 'meta.json')
    meta_before = jl(meta_p)
    total_before = int(meta_before.get('total') or 0)
    bag_before = [int(g.get('count') or 0) for g in meta_before.get('groups') or [] if g.get('key') == 'bag']
    chanel_before = [int(c.get('count') or 0) for c in meta_before.get('categories') or [] if c.get('slug') == TX]
    if len(bag_before) != 1 or len(chanel_before) != 1:
        raise SystemExit('meta 그룹/카테고리 구조 이상')
    light_before = meta_before.get('light', {}).get('sub', {}).get('bag', {})
    shoulder_before = int((light_before.get('shoulder') or {}).get('count') or 0)
    print('BEFORE: total=%d bag=%d chanel=%d deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-bag=%d shoulder=%d' % (
        total_before, bag_before[0], chanel_before[0], len(del_items), ed_count_before, moved_before,
        len(amb_items), len(old_ids), len(rows_bag), shoulder_before))

    # ---- deleted 스냅샷 (기존 스키마 d,i,n,x,s,g,c,b,z,k,m,t,u,kk,at) 맨 앞에 추가 ----
    snap = {
        'd': str(citem.get('d') or TD), 'i': str(citem.get('i') or TI), 'n': citem.get('n') or '',
        'x': citem.get('x') or TX, 's': citem.get('s') or '', 'g': citem.get('g') or '',
        'c': citem.get('c') or '', 'b': citem.get('b') or '', 'z': citem.get('z') or '',
        'k': citem.get('k') or [], 'm': list(citem.get('m') or []), 't': citem.get('t') or 0,
        'u': citem.get('u') or '', 'kk': chunk, 'at': NOW,
    }
    if snap['d'] != TD or snap['i'] != TI or snap['x'] != TX or not snap['m']:
        raise SystemExit('삭제 스냅샷 값이 이상합니다: %r' % (snap,))
    new_del = {'updated': NOW, 'items': [snap] + list(del_items)}
    for pth in [os.path.join(ROOT, 'deleted.json'), os.path.join(DATA, 'deleted.json')]:
        jw(pth, new_del, indent=1)
    new_ids = [TD] + [x for x in old_ids if x != TD]
    jw(os.path.join(DATA, 'deleted-ids.json'), {'updated': NOW, 'count': len(new_ids), 'ids': new_ids})

    # ---- data/s-bag.json: 대상 1행 제거 ----
    new_bag = [r for r in rows_bag if not (str(r[5]) == TI or str(r[3]).strip() == TD)]
    if len(rows_bag) - len(new_bag) != 1:
        raise SystemExit('s-bag 제거 행이 1이 아닙니다: %d' % (len(rows_bag) - len(new_bag)))
    jw(sbag_p, new_bag)

    # ---- data/ambiguous.json: 있으면 제거, 없으면 파일 불변 ----
    if amb_target:
        new_amb = [x for x in amb_items if not (str(x.get('i')) == TI or str(x.get('d') or '').strip() == TD)]
        if len(amb_items) - len(new_amb) != 1:
            raise SystemExit('ambiguous 제거 건수가 1이 아닙니다')
        amb_obj['updated'] = NOW
        amb_obj['items'] = new_amb
        jw(amb_p, amb_obj)
        print('ambiguous: %d -> %d' % (len(amb_items), len(new_amb)))
    else:
        print('ambiguous: 21_2017 없음 -> 파일 불변 (%d건)' % len(amb_items))

    # ---- data/c 청크에서 대상 1행 제거 ----
    new_c = [it for it in c_arr if not (str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD)]
    if len(c_arr) - len(new_c) != 1:
        raise SystemExit('data/c 제거 건수가 1이 아닙니다')
    jw(c_p, new_c)
    print('c/%s-%d.json: rows %d -> %d' % (TX, chunk, len(c_arr), len(new_c)))

    # ---- data/n 청크에서 대상 행 제거 (그룹 청크 + 전체 피드 청크 = 2행 기대) ----
    n_removed = 0
    n_touched = []
    for p in sorted(glob.glob(os.path.join(DATA, 'n', '*.json'))):
        arr = jl(p)
        if not isinstance(arr, list):
            continue
        keep = [it for it in arr if not (str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD)]
        if len(keep) != len(arr):
            n_removed += len(arr) - len(keep)
            n_touched.append('%s(%d)' % (os.path.basename(p), len(arr) - len(keep)))
            jw(p, keep)
    if n_removed != 2:
        raise SystemExit('data/n 제거 건수가 2가 아닙니다: %d (%s)' % (n_removed, n_touched))
    print('data/n: removed %d rows from %s' % (n_removed, ', '.join(n_touched)))

    # ---- data/t: 대상 겉표지 칸 제거 (1키 기대) ----
    t_removed = 0
    for p in sorted(glob.glob(os.path.join(DATA, 't', '*.json'))):
        m = jl(p)
        if isinstance(m, dict) and TI in m:
            del m[TI]
            t_removed += 1
            jw(p, m)
    if t_removed != 1:
        raise SystemExit('t 제거 건수가 1이 아닙니다: %d' % t_removed)
    print('data/t: removed %d key' % t_removed)

    # ---- data/pi: 상품번호 키(i) + c접두 키 제거 (2키 기대: 21_2017, c474511) ----
    pi_removed = 0
    pi_keys = []
    for p in sorted(glob.glob(os.path.join(DATA, 'pi', '*.json'))):
        m = jl(p)
        changed = False
        for k in list(m.keys()):
            ks = str(k)
            if ks == TI or ks == TD or (ks.startswith('c') and ks[1:] == TD):
                del m[k]
                changed = True
                pi_removed += 1
                pi_keys.append('%s:%s' % (os.path.basename(p), ks))
        if changed:
            jw(p, m)
    if pi_removed != 2:
        raise SystemExit('pi 제거 건수가 2가 아닙니다: %d (%s)' % (pi_removed, pi_keys))
    print('data/pi: removed %d (%s)' % (pi_removed, ', '.join(pi_keys)))

    # ---- p/21_2017 스텁 + p/_manifest.json ----
    dpath = os.path.join(ROOT, 'p', TI)
    if not os.path.isdir(dpath):
        raise SystemExit('p/21_2017 폴더가 없습니다')
    shutil.rmtree(dpath)
    del man[TI]
    jw(man_p, man)
    print('p: removed stub dir %s + manifest key' % TI)

    # ---- meta: total·가방·샤넬 수만 1 내리기 (updated/light/season 은 build_light 가 갱신) ----
    meta = jl(meta_p)
    meta['total'] = int(meta.get('total') or 0) - 1
    for c in meta.get('categories') or []:
        if c.get('slug') == TX:
            c['count'] = max(0, int(c.get('count') or 0) - 1)
    for g in meta.get('groups') or []:
        if g.get('key') == 'bag':
            g['count'] = max(0, int(g.get('count') or 0) - 1)
    jw(meta_p, meta)

    # ---- 경량 목록(data/l)·data/m·meta.light·season 재생성 → nx ----
    for tool in ['tools/build_light.py', 'tools/build_nav_index.py']:
        print('--- run', tool)
        r = subprocess.run([sys.executable, tool], cwd=ROOT)
        if r.returncode != 0:
            raise SystemExit('tool failed: ' + tool + ' rc=' + str(r.returncode))

    # ---- 결과 확인 ----
    del2 = jl(os.path.join(ROOT, 'deleted.json'))
    if del2 != jl(os.path.join(DATA, 'deleted.json')):
        raise SystemExit('deleted.json 두 파일 불일치')
    if len(del2['items']) != len(del_items) + 1:
        raise SystemExit('deleted 건수 불일치')
    if del2['items'][0].get('i') != TI or del2['items'][0].get('d') != TD or del2['items'][0].get('x') != TX:
        raise SystemExit('deleted 첫 항목 불일치')
    if del2['items'][1:] != del_items:
        raise SystemExit('deleted 기존 항목 순서/내용이 바뀜')
    ids2 = jl(os.path.join(DATA, 'deleted-ids.json'))
    if ids2['count'] != len(ids2['ids']) or ids2['ids'][0] != TD or ids2['ids'][1:] != [x for x in old_ids if x != TD]:
        raise SystemExit('deleted-ids 불일치')

    rows_bag2 = jl(sbag_p)
    if len(rows_bag2) != len(rows_bag) - 1:
        raise SystemExit('s-bag 건수 불일치')
    if any(str(r[5]) == TI or str(r[3]).strip() == TD for r in rows_bag2):
        raise SystemExit('s-bag 에 삭제 대상 잔존')
    keep_after = [r for r in rows_bag2 if str(r[5]) == KEEP_I]
    if len(keep_after) != 1 or keep_after[0] != keep_row:
        raise SystemExit('s-bag 유지 대상 1088_88 이 바뀌었습니다')

    if (md5(ed_p), md5(ed_p2)) != ed_before_md5:
        raise SystemExit('edited.json 이 바뀌었습니다')
    if jl(ed_p).get('items', {}).get(TD) != ed_prev_copy:
        raise SystemExit('edited.json 기존 474511 기록이 바뀌었습니다')
    if md5(mv_p) != mv_before_md5:
        raise SystemExit('moved.json 이 바뀌었습니다')
    if len(jl(mv_p).get('items') or []) != moved_before:
        raise SystemExit('moved.json 건수가 바뀜')

    amb2 = jl(amb_p)
    amb_i2 = set(str(x.get('i')) for x in amb2.get('items') or [])
    if not amb_target and md5(amb_p) != amb_before_md5:
        raise SystemExit('ambiguous.json 이 바뀌었습니다(대상 없음인데)')
    if amb_target and len(amb2.get('items') or []) != len(amb_items) - 1:
        raise SystemExit('ambiguous 건수 불일치')
    if TI in amb_i2:
        raise SystemExit('ambiguous 에 삭제 대상 잔존')
    for k, was in amb_keep_before.items():
        if (k in amb_i2) != was:
            raise SystemExit('ambiguous 보존 대상 상태가 바뀜: ' + k)

    # c / n / t / pi 잔존 확인 + 1088_88 유지 확인
    c1088 = []
    for p in sorted(glob.glob(os.path.join(DATA, 'c', '*.json'))):
        for it in jl(p):
            if str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD:
                raise SystemExit('data/c 에 삭제 대상 잔존: ' + p)
            if str(it.get('i')) == KEEP_I:
                c1088.append(os.path.basename(p))
    if c1088 != [keep_c_info[0]]:
        raise SystemExit('data/c 유지 대상 1088_88 이 바뀌었습니다: %r' % (c1088,))
    n1088 = 0
    for p in glob.glob(os.path.join(DATA, 'n', '*.json')):
        for it in jl(p):
            if str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD:
                raise SystemExit('data/n 에 삭제 대상 잔존: ' + p)
            if str(it.get('i')) == KEEP_I:
                n1088 += 1
    if n1088 != 2:
        raise SystemExit('data/n 유지 대상 1088_88 행이 2가 아닙니다: %d' % n1088)
    for p in glob.glob(os.path.join(DATA, 't', '*.json')):
        if TI in jl(p):
            raise SystemExit('data/t 에 삭제 대상 잔존: ' + p)
    for p in glob.glob(os.path.join(DATA, 'pi', '*.json')):
        m = jl(p)
        if TI in m or TD in m or ('c' + TD) in m:
            raise SystemExit('data/pi 에 삭제 대상 잔존: ' + p)
    if os.path.isdir(os.path.join(ROOT, 'p', TI)):
        raise SystemExit('p 스텁 잔존')
    man2 = jl(man_p)
    if TI in man2:
        raise SystemExit('p/_manifest 에 삭제 대상 잔존')
    if man2.get(KEEP_I) != keep_man:
        raise SystemExit('p/_manifest 유지 대상 1088_88 이 바뀜')
    if not os.path.isfile(os.path.join(ROOT, 'p', KEEP_I, 'index.html')):
        raise SystemExit('p/1088_88/index.html 이 없습니다')

    meta2 = jl(meta_p)
    if meta2.get('total') != total_before - 1:
        raise SystemExit('meta.total 불일치')
    if [int(g.get('count') or 0) for g in meta2['groups'] if g.get('key') == 'bag'] != [bag_before[0] - 1]:
        raise SystemExit('meta bag count 불일치')
    if [int(c.get('count') or 0) for c in meta2['categories'] if c.get('slug') == TX] != [chanel_before[0] - 1]:
        raise SystemExit('meta chanel count 불일치')
    lb2 = meta2.get('light', {}).get('sub', {}).get('bag', {})
    shoulder_after = int((lb2.get('shoulder') or {}).get('count') or 0)
    if shoulder_after != shoulder_before - 1:
        raise SystemExit('meta.light.bag.shoulder 불일치: %d -> %d' % (shoulder_before, shoulder_after))
    if sum(int(v.get('count') or 0) for v in lb2.values()) != bag_before[0] - 1:
        raise SystemExit('meta.light.bag 합계 불일치')

    # 경량 목록에 삭제 대상 없음 · 1088_88 있음
    ls_hits = 0
    for p in glob.glob(os.path.join(DATA, 'l', 's', '*.json')):
        for it in jl(p):
            if str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD:
                raise SystemExit('data/l/s 에 삭제 대상 잔존: ' + p)
            if str(it.get('i')) == KEEP_I:
                ls_hits += 1
    if ls_hits != 1:
        raise SystemExit('data/l/s 유지 대상 1088_88 건수가 1이 아닙니다: %d' % ls_hits)
    for p in glob.glob(os.path.join(DATA, 'l', 'n', '*.json')):
        for it in jl(p):
            if str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD:
                raise SystemExit('data/l/n 에 삭제 대상 잔존: ' + p)

    print('AFTER: total=%d bag=%d chanel=%d deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-bag=%d shoulder=%d' % (
        meta2.get('total'), [g['count'] for g in meta2['groups'] if g.get('key') == 'bag'][0],
        [c['count'] for c in meta2['categories'] if c['slug'] == TX][0],
        len(del2['items']), len(jl(ed_p).get('items') or {}),
        len(jl(mv_p).get('items') or []), len(amb2.get('items') or []), ids2['count'],
        len(rows_bag2), shoulder_after))
    print('1088_88 KEEP OK: s-bag=%r c=%r light/s=%d p/1088_88=ok' % (keep_row, keep_c_info, ls_hits))
    print('DONE')


if __name__ == '__main__':
    main()
