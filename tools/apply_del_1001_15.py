# -*- coding: utf-8 -*-
"""1번 비비드 중복 루이비통이어링 1001_15 (No.505621) 1건 삭제 — 2027-01-01.

S9님이 미니앱 «03:59 전수조사 수정 후보» (5ea3f9ab-de14-400a-986e-6c6ddfc4a49d)에서
직접 선택한 1건만 반영한다.

- 삭제 대상 1건: 1001_15 (d 505621, x j-lv, 루이비통이어링, 주얼리, 2026-08-16 등록)
- 반드시 유지: 1001_55 (d 505576, 루이비통이어링, 사진 10장) — 데이터·s-jewelry·p 스텁 온전히 확인
- data/edited.json · data/moved.json · data/ambiguous.json 은 절대 변경하지 않는다(바이트 동일 assert).
- data/deleted.json(root deleted.json 포함)·data/deleted-ids.json: 새 항목을 맨 앞에 덧붙이고
  기존 순서·내용 보존.
- data/s-jewelry.json·data/c·data/n·data/t·data/pi·p/1001_15·p/_manifest.json 정리.
- tools/build_light.py · tools/build_nav_index.py 재실행, meta.json total/주얼리/j-lv 수만 내림
  (sync_meta.py 금지; updated/light/season 은 build_light 갱신).
저장소 루트에서 실행: python3 tools/apply_del_1001_15.py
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

TI = '1001_15'
TD = '505621'
TX = 'j-lv'
GROUP_KEY = 'jewelry'

KEEP_I = '1001_55'
KEEP_D = '505576'
KD = KEEP_D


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


def is_target_item(it):
    return str(it.get('i')) == TI or str(it.get('d') or '').strip() == TD


def is_keep_item(it):
    return str(it.get('i')) == KEEP_I or str(it.get('d') or '').strip() == KEEP_D


def main():
    # ---- 대상 확인: s-jewelry.json ----
    s_p = os.path.join(DATA, 's-jewelry.json')
    rows = jl(s_p)
    hits = [r for r in rows if str(r[5]) == TI or str(r[3]).strip() == TD]
    if len(hits) != 1:
        raise SystemExit('s-jewelry 대상 건수가 1이 아닙니다: %d' % len(hits))
    trow = hits[0]
    if len(trow) < 10 or str(trow[5]) != TI or str(trow[3]).strip() != TD or str(trow[4]) != TX:
        raise SystemExit('s-jewelry 대상 불일치: %r' % (trow,))
    keep_rows = [r for r in rows if str(r[5]) == KEEP_I or str(r[3]).strip() == KD]
    if len(keep_rows) != 1:
        raise SystemExit('유지 대상 1001_55 가 s-jewelry 에 1건이 아닙니다: %d' % len(keep_rows))
    keep_row = list(keep_rows[0])
    if str(keep_row[5]) != KEEP_I or str(keep_row[3]).strip() != KD or str(keep_row[4]) != TX:
        raise SystemExit('s-jewelry 유지 대상 불일치: %r' % (keep_row,))
    if str(trow[2]) != '이어링' or str(trow[1]) != 'LOUIS VUITTON':
        raise SystemExit('s-jewelry 대상 품목/브랜드 불일치: %r' % (trow,))

    # ---- 대상 확인: data/c (전체 c 스캔, 정확히 1건) ----
    c_hits = []
    for p in sorted(glob.glob(os.path.join(DATA, 'c', '*.json'))):
        arr = jl(p)
        for idx, it in enumerate(arr):
            if is_target_item(it):
                c_hits.append((p, idx, it))
    if len(c_hits) != 1:
        raise SystemExit('data/c 대상 건수가 1이 아닙니다: %d' % len(c_hits))
    c_p, c_idx, citem = c_hits[0]
    cbase = os.path.basename(c_p)[:-5]
    if '-' not in cbase:
        raise SystemExit('data/c 파일명 이상: ' + cbase)
    c_slug, c_ck = cbase.rsplit('-', 1)
    chunk = int(c_ck)
    if c_slug != TX:
        raise SystemExit('data/c 대상 슬러그 불일치: %s' % cbase)
    if str(citem.get('i')) != TI or str(citem.get('d') or '').strip() != TD or str(citem.get('x')) != TX:
        raise SystemExit('data/c 대상 불일치: %r' % ({k: citem.get(k) for k in ('i', 'd', 'x', 'n')},))
    if str(citem.get('s')) != GROUP_KEY or str(citem.get('b')) != 'LOUIS VUITTON':
        raise SystemExit('data/c 대상 그룹/브랜드 불일치: %r' % ({k: citem.get(k) for k in ('s', 'b', 'n', 'c')},))
    c_arr = jl(c_p)

    # 유지 대상 1001_55: data/c 전체에서 정확히 1건, 원본 그대로
    keep_c_hits = []
    for p in sorted(glob.glob(os.path.join(DATA, 'c', '*.json'))):
        for it in jl(p):
            if is_keep_item(it):
                keep_c_hits.append((os.path.basename(p), it))
    if len(keep_c_hits) != 1:
        raise SystemExit('data/c 유지 대상 1001_55 가 1건이 아닙니다: %d' % len(keep_c_hits))
    keep_c_file, keep_c_item = keep_c_hits[0]
    if str(keep_c_item.get('i')) != KEEP_I or str(keep_c_item.get('d') or '').strip() != KD or str(keep_c_item.get('x')) != TX:
        raise SystemExit('data/c 유지 대상 불일치: %r' % ({k: keep_c_item.get(k) for k in ('i', 'd', 'x', 'n')},))
    keep_c_copy = json.loads(json.dumps(keep_c_item, ensure_ascii=False))

    # ---- 지금 상태 확인: deleted ----
    del_root_p = os.path.join(ROOT, 'deleted.json')
    del_data_p = os.path.join(DATA, 'deleted.json')
    del_obj = jl(del_root_p)
    if jl(del_data_p) != del_obj:
        raise SystemExit('deleted.json 과 data/deleted.json 이 서로 다릅니다')
    del_items = del_obj.get('items') or []
    old_del_is = set(str(x.get('i') or '') for x in del_items if isinstance(x, dict))
    old_del_ds = set(str(x.get('d') or '').strip() for x in del_items if isinstance(x, dict))
    ids_p = os.path.join(DATA, 'deleted-ids.json')
    ids_obj = jl(ids_p)
    old_ids = [str(v) for v in (ids_obj.get('ids') or [])]
    if TI in old_del_is or TD in old_del_ds or TD in old_ids or KEEP_D in old_ids:
        raise SystemExit('이미 deleted.json/deleted-ids.json 에 있는 상품입니다: %s / %s' % (TI, TD))

    # ---- 보존 파일 지문 (절대 쓰지 않음) ----
    ed_p = os.path.join(ROOT, 'edited.json')
    ed_p2 = os.path.join(DATA, 'edited.json')
    if jl(ed_p) != jl(ed_p2):
        raise SystemExit('edited.json 과 data/edited.json 이 서로 다릅니다')
    ed_before_md5 = (md5(ed_p), md5(ed_p2))
    ed_count_before = len(jl(ed_p).get('items') or {})
    mv_p = os.path.join(ROOT, 'moved.json')
    mv_p2 = os.path.join(DATA, 'moved.json')
    if jl(mv_p) != jl(mv_p2):
        raise SystemExit('moved.json 과 data/moved.json 이 서로 다릅니다')
    mv_before_md5 = (md5(mv_p), md5(mv_p2))
    moved_before = len(jl(mv_p).get('items') or [])
    amb_p = os.path.join(DATA, 'ambiguous.json')
    amb_before_md5 = md5(amb_p)
    amb_obj = jl(amb_p)
    amb_items = amb_obj.get('items') or []
    amb_hits = [x for x in amb_items if str(x.get('i')) == TI or str(x.get('d') or '').strip() == TD]

    # ---- data/n 대상 확인 (전체 n 스캔, 정확히 2행: all + jewelry) ----
    n_targets = []
    for p in sorted(glob.glob(os.path.join(DATA, 'n', '*.json'))):
        arr = jl(p)
        if not isinstance(arr, list):
            continue
        for it in arr:
            if is_target_item(it):
                n_targets.append(os.path.basename(p))
    if len(n_targets) != 2:
        raise SystemExit('data/n 대상 행이 2가 아닙니다: %d (%s)' % (len(n_targets), n_targets))
    n_keep_before = {}
    for p in sorted(glob.glob(os.path.join(DATA, 'n', '*.json'))):
        arr = jl(p)
        if not isinstance(arr, list):
            continue
        for it in arr:
            if is_keep_item(it):
                n_keep_before.setdefault(os.path.basename(p), []).append(it)

    # ---- data/t 대상 확인 (정확히 1키) ----
    t_targets = []
    t_keep_value = None
    for p in sorted(glob.glob(os.path.join(DATA, 't', '*.json'))):
        m = jl(p)
        if isinstance(m, dict) and TI in m:
            t_targets.append(os.path.basename(p))
        if isinstance(m, dict) and KEEP_I in m:
            t_keep_value = m[KEEP_I]
    if len(t_targets) != 1:
        raise SystemExit('data/t 대상 키가 1이 아닙니다: %d (%s)' % (len(t_targets), t_targets))
    if t_keep_value is None:
        raise SystemExit('data/t 에서 유지 대상 1001_55 키를 찾지 못했습니다')

    # ---- data/pi 대상 확인 (정확히 2키: 1001_15 + c505621) ----
    pi_target_keys = []
    pi_keep_before = {}
    pi_hits_obj = []
    for p in sorted(glob.glob(os.path.join(DATA, 'pi', '*.json'))):
        m = jl(p)
        changed_hit = False
        for k in list(m.keys()):
            ks = str(k)
            if ks == TI or ks == TD or (ks.startswith('c') and ks[1:] == TD):
                pi_target_keys.append('%s:%s' % (os.path.basename(p), ks))
                changed_hit = True
            if ks == KEEP_I or ks == KD or (ks.startswith('c') and ks[1:] == KD):
                pi_keep_before['%s:%s' % (os.path.basename(p), ks)] = m[k]
        if changed_hit:
            pi_hits_obj.append(p)
    if len(pi_target_keys) != 2:
        raise SystemExit('data/pi 대상 키가 2가 아닙니다: %d (%s)' % (len(pi_target_keys), pi_target_keys))
    if len(pi_keep_before) != 2:
        raise SystemExit('data/pi 유지 대상 1001_55 키가 2가 아닙니다: %r' % (list(pi_keep_before),))

    # ---- p 스텁 + manifest ----
    man_p = os.path.join(ROOT, 'p', '_manifest.json')
    man = jl(man_p)
    if TI not in man:
        raise SystemExit('p/_manifest.json 에 1001_15 가 없습니다')
    if KEEP_I not in man:
        raise SystemExit('p/_manifest.json 에 1001_55 가 없습니다')
    keep_man = man[KEEP_I]
    dpath = os.path.join(ROOT, 'p', TI)
    if not os.path.isdir(dpath):
        raise SystemExit('p/1001_15 폴더가 없습니다')
    keep_page_p = os.path.join(ROOT, 'p', KEEP_I, 'index.html')
    if not os.path.isfile(keep_page_p):
        raise SystemExit('p/1001_55/index.html 이 없습니다')
    keep_page_md5 = md5(keep_page_p)

    # ---- meta 현재 값 ----
    meta_p = os.path.join(DATA, 'meta.json')
    meta_before = jl(meta_p)
    total_before = int(meta_before.get('total') or 0)
    bag_before = [int(g.get('count') or 0) for g in meta_before.get('groups') or [] if g.get('key') == GROUP_KEY]
    cat_before = [int(c.get('count') or 0) for c in meta_before.get('categories') or [] if c.get('slug') == TX]
    if len(bag_before) != 1 or len(cat_before) != 1:
        raise SystemExit('meta 그룹/카테고리 구조 이상')
    groups_before = {g.get('key'): int(g.get('count') or 0) for g in meta_before.get('groups') or []}
    cats_before = {c.get('slug'): int(c.get('count') or 0) for c in meta_before.get('categories') or []}
    latest_before = meta_before.get('latest')
    light_sub_before = meta_before.get('light', {}).get('sub')
    season_before = meta_before.get('season')
    nx_before = jl(os.path.join(DATA, 'nx.json'))
    print('BEFORE: total=%d %s=%d %s=%d deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-jewelry=%d' % (
        total_before, GROUP_KEY, bag_before[0], TX, cat_before[0], len(del_items), ed_count_before,
        moved_before, len(amb_items), len(old_ids), len(rows)))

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
    for pth in [del_root_p, del_data_p]:
        jw(pth, new_del, indent=1)
    new_ids = [TD] + [x for x in old_ids if x != TD]
    jw(ids_p, {'updated': NOW, 'count': len(new_ids), 'ids': new_ids})

    # ---- data/s-jewelry.json: 대상 1행 제거 (1001_55 유지) ----
    new_rows = [r for r in rows if not (str(r[5]) == TI or str(r[3]).strip() == TD)]
    if len(rows) - len(new_rows) != 1:
        raise SystemExit('s-jewelry 제거 행이 1이 아닙니다: %d' % (len(rows) - len(new_rows)))
    jw(s_p, new_rows)

    # ---- data/c 청크에서 대상 1행 제거 ----
    new_c = [it for it in c_arr if not is_target_item(it)]
    if len(c_arr) - len(new_c) != 1:
        raise SystemExit('data/c 제거 건수가 1이 아닙니다: %d' % (len(c_arr) - len(new_c)))
    jw(c_p, new_c)
    print('c/%s: rows %d -> %d' % (cbase, len(c_arr), len(new_c)))

    # ---- data/n 청크에서 대상 행 제거 (정확히 2행) ----
    n_removed = 0
    n_touched = []
    for p in sorted(glob.glob(os.path.join(DATA, 'n', '*.json'))):
        arr = jl(p)
        if not isinstance(arr, list):
            continue
        keep = [it for it in arr if not is_target_item(it)]
        if len(keep) != len(arr):
            n_removed += len(arr) - len(keep)
            n_touched.append('%s(%d)' % (os.path.basename(p), len(arr) - len(keep)))
            jw(p, keep)
    if n_removed != 2:
        raise SystemExit('data/n 제거 건수가 2가 아닙니다: %d (%s)' % (n_removed, n_touched))
    print('data/n: removed %d rows from %s' % (n_removed, ', '.join(n_touched)))

    # ---- data/t: 대상 겉표지 칸 제거 (1키) ----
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

    # ---- data/pi: 상품번호 키(i) + c접두 키 제거 (2키) ----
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

    # ---- p/1001_15 스텁 + p/_manifest.json ----
    shutil.rmtree(dpath)
    del man[TI]
    jw(man_p, man)
    print('p: removed stub dir %s + manifest key' % TI)

    # ---- meta: total·주얼리·j-lv 수만 1 내리기 (updated/light/season 은 build_light 가 갱신) ----
    meta = jl(meta_p)
    meta['total'] = int(meta.get('total') or 0) - 1
    for c in meta.get('categories') or []:
        if c.get('slug') == TX:
            c['count'] = max(0, int(c.get('count') or 0) - 1)
    for g in meta.get('groups') or []:
        if g.get('key') == GROUP_KEY:
            g['count'] = max(0, int(g.get('count') or 0) - 1)
    jw(meta_p, meta)

    # ---- 경량 목록(data/l)·data/m·meta.light·season 재생성 → nx ----
    for tool in ['tools/build_light.py', 'tools/build_nav_index.py']:
        print('--- run', tool)
        r = subprocess.run([sys.executable, tool], cwd=ROOT)
        if r.returncode != 0:
            raise SystemExit('tool failed: ' + tool + ' rc=' + str(r.returncode))

    # ---- 결과 확인 ----
    del2 = jl(del_root_p)
    if del2 != jl(del_data_p):
        raise SystemExit('deleted.json 두 파일 불일치')
    if len(del2['items']) != len(del_items) + 1:
        raise SystemExit('deleted 건수 불일치')
    if del2['items'][0].get('i') != TI or del2['items'][0].get('d') != TD or del2['items'][0].get('x') != TX:
        raise SystemExit('deleted 첫 항목 불일치')
    if del2['items'][1:] != del_items:
        raise SystemExit('deleted 기존 항목 순서/내용이 바뀜')
    ids2 = jl(ids_p)
    if ids2['count'] != len(ids2['ids']) or ids2['ids'][0] != TD or ids2['ids'][1:] != [x for x in old_ids if x != TD]:
        raise SystemExit('deleted-ids 불일치')

    rows2 = jl(s_p)
    if len(rows2) != len(rows) - 1:
        raise SystemExit('s-jewelry 건수 불일치')
    if any(str(r[5]) == TI or str(r[3]).strip() == TD for r in rows2):
        raise SystemExit('s-jewelry 에 삭제 대상 잔존')
    keep_rows_after = [r for r in rows2 if str(r[5]) == KEEP_I or str(r[3]).strip() == KD]
    if len(keep_rows_after) != 1 or keep_rows_after[0] != keep_row:
        raise SystemExit('s-jewelry 유지 대상 1001_55 가 바뀌었습니다')

    if (md5(ed_p), md5(ed_p2)) != ed_before_md5:
        raise SystemExit('edited.json 이 바뀌었습니다')
    if len(jl(ed_p).get('items') or {}) != ed_count_before:
        raise SystemExit('edited.json 건수가 바뀜')
    if (md5(mv_p), md5(mv_p2)) != mv_before_md5:
        raise SystemExit('moved.json 이 바뀌었습니다')
    if len(jl(mv_p).get('items') or []) != moved_before:
        raise SystemExit('moved.json 건수가 바뀜')
    if md5(amb_p) != amb_before_md5:
        raise SystemExit('ambiguous.json 이 바뀌었습니다')
    if len(jl(amb_p).get('items') or []) != len(amb_items):
        raise SystemExit('ambiguous.json 건수가 바뀜')

    # c / n / t / pi 잔존 확인 + 1001_55 유지 확인
    keep_c_after = []
    for p in sorted(glob.glob(os.path.join(DATA, 'c', '*.json'))):
        arr = jl(p)
        for it in arr:
            if is_target_item(it):
                raise SystemExit('data/c 에 삭제 대상 잔존: ' + p)
            if is_keep_item(it):
                keep_c_after.append((os.path.basename(p), it))
    if len(keep_c_after) != 1 or keep_c_after[0][0] != keep_c_file or keep_c_after[0][1] != keep_c_copy:
        raise SystemExit('data/c 유지 대상 1001_55 가 바뀌었습니다')

    n_keep_after = {}
    for p in sorted(glob.glob(os.path.join(DATA, 'n', '*.json'))):
        arr = jl(p)
        if not isinstance(arr, list):
            continue
        for it in arr:
            if is_target_item(it):
                raise SystemExit('data/n 에 삭제 대상 잔존: ' + p)
            if is_keep_item(it):
                n_keep_after.setdefault(os.path.basename(p), []).append(it)
    if n_keep_after != n_keep_before:
        raise SystemExit('data/n 유지 대상 1001_55 가 바뀌었습니다')

    for p in glob.glob(os.path.join(DATA, 't', '*.json')):
        m = jl(p)
        if TI in m:
            raise SystemExit('data/t 에 삭제 대상 잔존: ' + p)
        if KEEP_I in m and m[KEEP_I] != t_keep_value:
            raise SystemExit('data/t 유지 대상 1001_55 값이 바뀜: ' + p)

    for p in glob.glob(os.path.join(DATA, 'pi', '*.json')):
        m = jl(p)
        for k in m.keys():
            ks = str(k)
            if ks == TI or ks == TD or ks == ('c' + TD):
                raise SystemExit('data/pi 에 삭제 대상 잔존: ' + p)
    pi_keep_after = {}
    for p in glob.glob(os.path.join(DATA, 'pi', '*.json')):
        m = jl(p)
        for k in m.keys():
            ks = str(k)
            if ks == KEEP_I or ks == KD or (ks.startswith('c') and ks[1:] == KD):
                pi_keep_after['%s:%s' % (os.path.basename(p), ks)] = m[k]
    if pi_keep_after != pi_keep_before:
        raise SystemExit('data/pi 유지 대상 1001_55 값이 바뀌었습니다')

    if os.path.isdir(dpath):
        raise SystemExit('p 스텁 잔존')
    man2 = jl(man_p)
    if TI in man2:
        raise SystemExit('p/_manifest 에 삭제 대상 잔존')
    if man2.get(KEEP_I) != keep_man:
        raise SystemExit('p/_manifest 유지 대상 1001_55 가 바뀜')
    if md5(keep_page_p) != keep_page_md5:
        raise SystemExit('p/1001_55/index.html 이 바뀜')

    meta2 = jl(meta_p)
    if meta2.get('total') != total_before - 1:
        raise SystemExit('meta.total 불일치')
    if [int(g.get('count') or 0) for g in meta2['groups'] if g.get('key') == GROUP_KEY] != [bag_before[0] - 1]:
        raise SystemExit('meta jewelry count 불일치')
    if [int(c.get('count') or 0) for c in meta2['categories'] if c.get('slug') == TX] != [cat_before[0] - 1]:
        raise SystemExit('meta j-lv count 불일치')
    groups_after = {g.get('key'): int(g.get('count') or 0) for g in meta2.get('groups') or []}
    cats_after = {c.get('slug'): int(c.get('count') or 0) for c in meta2.get('categories') or []}
    for k, v in groups_before.items():
        exp = v - 1 if k == GROUP_KEY else v
        if groups_after.get(k) != exp:
            raise SystemExit('meta 그룹 %s 수가 예상과 다름: %s -> %s' % (k, v, groups_after.get(k)))
    for k, v in cats_before.items():
        exp = v - 1 if k == TX else v
        if cats_after.get(k) != exp:
            raise SystemExit('meta 카테고리 %s 수가 예상과 다름: %s -> %s' % (k, v, cats_after.get(k)))
    if meta2.get('latest') != latest_before:
        raise SystemExit('meta.latest 가 바뀜')
    if meta2.get('light', {}).get('sub') != light_sub_before:
        raise SystemExit('meta.light.sub 가 바뀜(주얼리 삭제라 불변이어야 함)')
    if meta2.get('season') != season_before:
        # season 재계산은 시각 창에 따라 달라질 수 있으나 holiday/winter 는 주얼리와 무관해야 한다
        if (meta2.get('season') or {}).get('holiday') != (season_before or {}).get('holiday'):
            raise SystemExit('meta.season.holiday 가 바뀜')
        if (meta2.get('season') or {}).get('winter') != (season_before or {}).get('winter'):
            raise SystemExit('meta.season.winter 가 바뀜')
    if not meta2.get('updated') or meta2.get('light', {}).get('tag') != meta2.get('updated'):
        raise SystemExit('meta.updated/light.tag 불일치')

    # 경량 목록에 삭제 대상 없음 · 1001_55 있음
    ls_keep = 0
    for folder in ['n', 'c']:
        for p in glob.glob(os.path.join(DATA, 'l', folder, '*.json')):
            for it in jl(p):
                if is_target_item(it):
                    raise SystemExit('data/l/%s 에 삭제 대상 잔존: %s' % (folder, p))
                if is_keep_item(it):
                    ls_keep += 1
    if ls_keep != 3:
        raise SystemExit('data/l 유지 대상 1001_55 건수가 3(n 2 + c 1)이 아닙니다: %d' % ls_keep)

    # data/m 에 삭제 대상 없음 · 1001_55 있음
    m_keep = 0
    for p in glob.glob(os.path.join(DATA, 'm', 'j-lv-*.json')):
        for it in jl(p).values():
            if is_target_item(it):
                raise SystemExit('data/m 에 삭제 대상 잔존: ' + p)
            if is_keep_item(it):
                m_keep += 1
    if m_keep != 1:
        raise SystemExit('data/m 유지 대상 1001_55 건수가 1이 아닙니다: %d' % m_keep)

    nx = jl(os.path.join(DATA, 'nx.json'))
    if not nx.get('updated'):
        raise SystemExit('nx.updated 없음')
    if sum(sum(v) for v in nx['n'].values()) != 2 * (total_before - 1):
        # n 에는 그룹별 청크와 all 청크가 함께 들어 있어 합이 2배다
        raise SystemExit('nx n 합계 불일치')
    if sum(sum(v) for v in nx['c'].values()) != total_before - 1:
        raise SystemExit('nx c 합계 불일치')
    # 대상이 있던 청크(n/all-13, n/jewelry-0, c/j-lv-0)만 1씩 줄고 나머지는 그대로인지 확인
    exp_n = json.loads(json.dumps(nx_before['n'], ensure_ascii=False))
    exp_c = json.loads(json.dumps(nx_before['c'], ensure_ascii=False))
    for fn in n_targets:
        base = fn[:-5]
        key, k = base.rsplit('-', 1)
        exp_n[key][int(k)] -= 1
    exp_c[c_slug][chunk] -= 1
    if nx['n'] != exp_n:
        raise SystemExit('nx.n 청크 길이가 예상과 다릅니다')
    if nx['c'] != exp_c:
        raise SystemExit('nx.c 청크 길이가 예상과 다릅니다')

    print('AFTER: total=%d %s=%d %s=%d deleted=%d edited=%d moved=%d ambiguous=%d ids=%d s-jewelry=%d' % (
        meta2.get('total'), GROUP_KEY,
        [g['count'] for g in meta2['groups'] if g.get('key') == GROUP_KEY][0],
        TX, [c['count'] for c in meta2['categories'] if c['slug'] == TX][0],
        len(del2['items']), len(jl(ed_p).get('items') or {}),
        len(jl(mv_p).get('items') or []), len(jl(amb_p).get('items') or []),
        ids2['count'], len(rows2)))
    print('1001_55 KEEP OK: s-jewelry=%r c=%r p/1001_55=ok' % (keep_row, keep_c_file))
    print('DONE')


if __name__ == '__main__':
    main()
