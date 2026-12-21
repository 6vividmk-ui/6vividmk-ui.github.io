"""meta.json 의 총계·그룹 개수·카테고리 개수·updated 를 실제 데이터에 맞춘다 — 2026-12-07, 2026-12-08 확장.

관리자 이동·삭제가 청크만 고치고 meta 개수를 두어서, 사이트 머리말 숫자와 검증이 어긋나 있었다.
상품 내용은 건드리지 않고 meta 의 숫자와 캐시 키(updated)만 맞춘다.

2026-12-08 (개선 #1): 카테고리(브랜드별 게시판) count 도 data/c 실물에서 다시 센다.
  - 예전에는 삭제된 상품 수가 칩에 남아 "PRADA 16" 처럼 떴지만 실제 목록은 0건이었다.
  - 그룹이 참조하는데 categories 에 없는 슬러그(0건 게시판)도 count 0 으로 넣어
    카테고리 합 = 그룹 합 = 총계 가 맞게 한다.

사용: python3 tools/sync_meta.py [--data data] [--no-touch-updated] [--dry]
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys


def sort_chunks(paths):
    def key(p):
        m = re.search(r"-(\d+)\.json$", p)
        return int(m.group(1)) if m else -1
    return sorted(paths, key=key)


def load(p):
    return json.load(open(p, encoding='utf-8'))


def label_from_slug(slug):
    """슬러그 → 브랜드 표기 (기존 categories 에 없는 0건 게시판용)."""
    s = slug
    for pre in ('wt-', 'w-', 'c-', 's-', 'j-', 'h-', 'b-'):
        if s.startswith(pre):
            s = s[len(pre):]
            break
    special = {'hermes': 'HERMÈS', 'bv': 'BOTTEGA VENETA', 'lv': 'LOUIS VUITTON',
               'ysl': 'SAINT LAURENT', 'vca': 'VAN CLEEF & ARPELS', 'bvlgari': 'BVLGARI',
               'alaia': 'ALAÏA', 'glashutte': 'GLASHÜTTE'}
    if s in special:
        return special[s]
    return ' '.join(w.upper() for w in s.split('-') if w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data')
    ap.add_argument('--no-touch-updated', action='store_true')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()
    d = args.data
    mp = os.path.join(d, 'meta.json')
    meta = load(mp)

    all_items = []
    for p in sort_chunks(glob.glob(os.path.join(d, 'n', 'all-*.json'))):
        all_items.extend(load(p))
    changed = []
    if meta.get('total') != len(all_items):
        changed.append('total %s -> %d' % (meta.get('total'), len(all_items)))
        meta['total'] = len(all_items)

    for g in meta.get('groups') or []:
        key = g.get('key')
        items = []
        for p in sort_chunks(glob.glob(os.path.join(d, 'n', '%s-*.json' % key))):
            items.extend(load(p))
        n = len(items)
        if g.get('count') != n:
            changed.append('%s count %s -> %d' % (key, g.get('count'), n))
            g['count'] = n
        chunks = len(sort_chunks(glob.glob(os.path.join(d, 'n', '%s-*.json' % key))))
        if g.get('chunks') != chunks:
            changed.append('%s chunks %s -> %d' % (key, g.get('chunks'), chunks))
            g['chunks'] = chunks
        ts = [it.get('t') or 0 for it in items]
        if ts and g.get('latest') != max(ts):
            changed.append('%s latest %s -> %s' % (key, g.get('latest'), max(ts)))
            g['latest'] = max(ts)

    # ---- 카테고리(브랜드별 게시판) 개수: data/c 실물에서 다시 센다 ----
    # ct = 청크별 최신 업로드시각. 브랜드 화면·검색이 카테고리 파일 순서에 묶여
    # 오늘 신상이 뒤로 묻히지 않도록 화면이 청크를 최신순으로 읽는 데 쓴다(2026-12-11).
    cat_count, cat_group, cat_label, cat_ct = {}, {}, {}, {}
    # 2026-12-21 개선 ①③: 관리자 «데이터 점검»이 쓰는 미리 계산 값.
    #   fewphoto = 가방 사진 8장 미만(규칙 25 · 7장 이하) → {count, ids, items, seven, six}
    #   sizediff = z(사이즈)와 title(치수만 적힌 원문 설명)의 cm 숫자가 다른 상품 → {count, ids, items}
    #   items = [[상품id, 슬러그, data/c 청크번호], ...] — 검색 색인(data/s-*)의 청크 칸은 오래된 값이
    #   섞여 있어(773행) 관리자 목록이 상품을 찾을 때 이 정확한 위치를 쓴다.
    few_ids, sz_ids, few_items, sz_items = [], [], [], []
    few_seven = few_six = 0
    PURE_SIZE = re.compile(r'^\d+(?:\.\d+)?(?:(?:~|-)\d+(?:\.\d+)?)?'
                           r'(?:[×x*]\d+(?:\.\d+)?(?:(?:~|-)\d+(?:\.\d+)?)?){1,2}cm\.?$')

    def _compact(v):
        return re.sub(r'\s+', '', str(v or '').replace(',', '.')).lower()

    def _numstr(v):
        vals = sorted(round(float(x), 2) for x in re.findall(r'\d+(?:\.\d+)?', _compact(v)))
        return ','.join(str(x) for x in vals)

    def _is_sizediff(z, title):
        cz, ct = _compact(z), _compact(title)
        if 'cm' not in cz or not PURE_SIZE.match(ct):
            return False
        return _numstr(cz) != _numstr(ct)

    for p in glob.glob(os.path.join(d, 'c', '*.json')):
        m = re.search(r'-(\d+)\.json$', p)
        chunk = int(m.group(1)) if m else 0
        for it in load(p):
            x = str(it.get('x') or '').strip()
            pid = str(it.get('i'))
            nph = len(it.get('m') or [])
            if it.get('s') == 'bag' and nph < 8:
                few_ids.append(pid); few_items.append([pid, x, chunk])
                if nph == 7:
                    few_seven += 1
                elif nph == 6:
                    few_six += 1
            if _is_sizediff(it.get('z'), it.get('title')):
                sz_ids.append(pid); sz_items.append([pid, x, chunk])
            if not x:
                continue
            cat_count[x] = cat_count.get(x, 0) + 1
            cat_group.setdefault(x, it.get('s'))
            ct = cat_ct.setdefault(x, [])
            while len(ct) <= chunk:
                ct.append(0)
            t = it.get('t') or 0
            if t > ct[chunk]:
                ct[chunk] = t
            b = str(it.get('b') or '').strip()
            if b and x not in cat_label:
                cat_label[x] = b

    cats = meta.get('categories') or []
    seen = set()
    ct_changed = 0
    for c in cats:
        slug = c.get('slug')
        seen.add(slug)
        cnt = cat_count.get(slug, 0)
        if c.get('count') != cnt:
            changed.append('cat %s %s -> %d' % (slug, c.get('count'), cnt))
            c['count'] = cnt
        c['chunks'] = len(glob.glob(os.path.join(d, 'c', '%s-*.json' % slug)))
        ct = cat_ct.get(slug) or []
        if c.get('ct') != ct:
            c['ct'] = ct
            ct_changed += 1
        if cat_group.get(slug) and c.get('group') != cat_group[slug]:
            c['group'] = cat_group[slug]

    # 그룹이 참조하는데 categories 에 없는 슬러그 · 실물에는 있는데 없는 슬러그
    for g in meta.get('groups') or []:
        gl = g.get('label')
        keys = list(g.get('cats') or [])
        for x in list(cat_count):
            if cat_count[x] and cat_group.get(x) == g.get('key') and x not in keys:
                keys.append(x)
                changed.append('%s cats += %s' % (g.get('key'), x))
        for slug in keys:
            if slug in seen:
                continue
            seen.add(slug)
            cats.append({'slug': slug, 'label': cat_label.get(slug) or label_from_slug(slug),
                         'group': g.get('key'), 'gl': gl,
                         'count': cat_count.get(slug, 0),
                         'chunks': len(glob.glob(os.path.join(d, 'c', '%s-*.json' % slug))),
                         'ct': cat_ct.get(slug) or []})
            changed.append('cat + %s (%d)' % (slug, cat_count.get(slug, 0)))
        g['cats'] = keys
    meta['categories'] = cats
    if ct_changed:
        changed.append('cat ct(청크 최신시각) %d개 갱신' % ct_changed)

    # 2026-12-21: 관리자 «데이터 점검» 미리 계산 값 (빠진 항목이 있으면 채우고, 달라지면 고친다)
    few_items.sort(key=lambda t: t[0]); sz_items.sort(key=lambda t: t[0])
    few_ids = [t[0] for t in few_items]; sz_ids = [t[0] for t in sz_items]
    new_few = {'count': len(few_ids), 'ids': few_ids, 'items': few_items, 'seven': few_seven, 'six': few_six}
    new_sz = {'count': len(sz_ids), 'ids': sz_ids, 'items': sz_items}
    if meta.get('fewphoto') != new_few:
        changed.append('fewphoto %s -> %d' % ((meta.get('fewphoto') or {}).get('count'), len(few_ids)))
        meta['fewphoto'] = new_few
    if meta.get('sizediff') != new_sz:
        changed.append('sizediff %s -> %d' % ((meta.get('sizediff') or {}).get('count'), len(sz_ids)))
        meta['sizediff'] = new_sz

    csum = sum(c.get('count') or 0 for c in cats)
    gsum = sum(g.get('count') or 0 for g in (meta.get('groups') or []))
    if csum != meta.get('total'):
        changed.append('! 카테고리 합 %d != 총계 %s' % (csum, meta.get('total')))
    if gsum != meta.get('total'):
        changed.append('! 그룹 합 %d != 총계 %s' % (gsum, meta.get('total')))

    if not args.no_touch_updated:
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        changed.append('updated %s -> %s' % (meta.get('updated'), now))
        meta['updated'] = now
        ts = [it.get('t') or 0 for it in all_items]
        if ts:
            meta['latest'] = max(ts)

    print('\n'.join(changed) or '변경 없음')
    print('총계 %s · 그룹 합 %d · 카테고리 합 %d' % (meta.get('total'), gsum, csum))
    if args.dry:
        print('(dry-run — 파일 쓰지 않음)')
        return 0
    with open(mp, 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
