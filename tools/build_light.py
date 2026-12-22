# -*- coding: utf-8 -*-
"""2026-12-22 성능 개선 ①②: 카드 목록 경량 파일(data/l) · 상세 사진 조각(data/m) · meta.season 건수 생성.

대상 저장소의 루트에서 실행:
    python3 tools/build_light.py            (또는 이 파일을 복사해 실행)

- data/l/n/<key>-<n>.json : data/n/<key>-<n>.json 카드용 경량 목록
- data/l/c/<slug>-<n>.json: data/c/<slug>-<n>.json 카드용 경량 목록
- data/m/<slug>-<cchunk>-<bucket>.json : c 청크를 64개씩 나눈 상세 원본(사진 배열 m 포함)
- data/meta.json : updated(새 시각) · light{tag,bucket} · season{week,winter,holiday} 갱신
기존 data/n · data/c · data/s · data/t 파일은 건드리지 않는다(100% 호환).
"""
import glob
import gzip
import json
import os
import re
import sys
import time

BUCKET = 64

# JS sNorm: 소문자, [0-9a-z가-힣ㄱ-ㅎ] 외 제거
_SN = re.compile(r'[^0-9a-z가-힣ㄱ-ㅎ]')


def s_norm(s):
    return _SN.sub('', str(s if s is not None else '').lower())


WINTER_TAG = set('패딩 패딩점퍼 숏패딩 롱패딩 다운 코트 트렌치코트 케이프코트 퍼코트 무스탕 퍼자켓 퍼 '
                 '니트 가디건 머플러 스카프 부츠 앵클부츠 비니 귀마개 장갑 목도리 니트팬츠'.split())


def winter_hit(r):
    c = s_norm(r[2] if len(r) > 2 else '')
    kk = s_norm(r[9] if len(r) > 9 else '')
    if c in WINTER_TAG or kk in WINTER_TAG:
        return True
    for tok in re.split(r'\s+', str(r[0] if len(r) > 0 and r[0] is not None else '')):
        t = s_norm(tok)
        if t and t in WINTER_TAG:
            return True
    return False


def jdump(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def main(root):
    t0 = time.time()
    data = os.path.join(root, 'data')
    meta_p = os.path.join(data, 'meta.json')
    meta = json.load(open(meta_p, encoding='utf-8'))
    total = meta.get('total')

    # deleted ids
    delp = os.path.join(data, 'deleted-ids.json')
    DEL = set()
    if os.path.isfile(delp):
        dj = json.load(open(delp, encoding='utf-8'))
        for x in (dj.get('ids') or dj.get('items') or dj):
            DEL.add(str(x).strip())

    # ---- c chunks: product -> (slug, chunk, bucket) + buckets ----
    c_paths = sorted(glob.glob(os.path.join(data, 'c', '*.json')))
    cmap = {}
    buckets = {}     # (slug, chunk, bucket) -> {id: full item}
    for f in c_paths:
        base = os.path.basename(f)[:-5]
        slug, ck = base.rsplit('-', 1)
        ck = int(ck)
        arr = json.load(open(f, encoding='utf-8'))
        for idx, it in enumerate(arr):
            bk = idx // BUCKET
            cmap[str(it['i'])] = (slug, ck, bk)
            key = (slug, ck, bk)
            buckets.setdefault(key, {})[str(it['i'])] = it

    os.makedirs(os.path.join(data, 'l', 'n'), exist_ok=True)
    os.makedirs(os.path.join(data, 'l', 'c'), exist_ok=True)
    os.makedirs(os.path.join(data, 'm'), exist_ok=True)
    # stale files from earlier runs?
    for old in glob.glob(os.path.join(data, 'l', 'n', '*.json')) + glob.glob(os.path.join(data, 'l', 'c', '*.json')) + glob.glob(os.path.join(data, 'm', '*.json')):
        os.remove(old)

    def light(it):
        m = it.get('m') or []
        cov = it.get('cv') or (m[0] if m else '')
        vn = (1 if cov else 0) + sum(1 for u in m if u != cov)
        slug, ck, bk = cmap[str(it['i'])]
        return {
            'i': it['i'], 'n': it.get('n', ''), 'b': it.get('b', ''), 'c': it.get('c', ''),
            'd': it.get('d', ''), 'z': it.get('z', ''), 'x': it.get('x', ''), 't': it.get('t', 0),
            'cv': cov, '_n': len(m), '_v': vn, '_c': ck, '_b': bk
        }

    # ---- light n chunks ----
    n_paths = sorted(glob.glob(os.path.join(data, 'n', '*.json')))
    n_gz_o = n_gz_l = 0
    n_items = 0
    for f in n_paths:
        arr = json.load(open(f, encoding='utf-8'))
        li = [light(it) for it in arr]
        n_items += len(li)
        out = jdump(li).encode('utf-8')
        open(os.path.join(data, 'l', 'n', os.path.basename(f)), 'wb').write(out)
        n_gz_o += len(gzip.compress(open(f, 'rb').read(), 9))
        n_gz_l += len(gzip.compress(out, 9))

    # ---- light c chunks ----
    c_gz_o = c_gz_l = 0
    c_items = 0
    for f in c_paths:
        arr = json.load(open(f, encoding='utf-8'))
        li = [light(it) for it in arr]
        c_items += len(li)
        out = jdump(li).encode('utf-8')
        open(os.path.join(data, 'l', 'c', os.path.basename(f)), 'wb').write(out)
        c_gz_o += len(gzip.compress(open(f, 'rb').read(), 9))
        c_gz_l += len(gzip.compress(out, 9))

    # ---- m buckets (full items incl. m) ----
    m_gz = 0
    mx = (0, '')
    for (slug, ck, bk), obj in buckets.items():
        raw = jdump(obj).encode('utf-8')
        g = len(gzip.compress(raw, 9))
        m_gz += g
        if g > mx[0]:
            mx = (g, '%s-%d-%d' % (slug, ck, bk))
        open(os.path.join(data, 'm', '%s-%d-%d.json' % (slug, ck, bk)), 'wb').write(raw)

    # ---- season counts (meta) ----
    now = int(time.time())
    cut = now - 7 * 86400
    latest = int(meta.get('latest') or 0)
    if latest and latest < cut:
        cut = latest - 7 * 86400
    # feed all-*.json (index order)
    all_files = glob.glob(os.path.join(data, 'n', 'all-*.json'))
    all_files.sort(key=lambda p: int(re.search(r'all-(\d+)\.json$', p).group(1)))
    week_ids = {}
    week_n = 0
    for f in all_files:
        arr = json.load(open(f, encoding='utf-8'))
        for it in arr:
            t = int(it.get('t') or 0)
            if t < cut:
                continue
            dcode = str(it.get('d') or '').strip()
            if dcode and dcode in DEL:
                continue
            iid = str(it.get('i') or '')
            if iid and iid not in week_ids:
                week_ids[iid] = 1
                week_n += 1

    groups = meta.get('groups') or []
    cats = {c['slug']: c for c in (meta.get('categories') or [])}
    winter_ids = {}
    winter_n = 0
    holiday_ids = {}
    holiday_n = 0
    for g in groups:
        k = g['key']
        sf = os.path.join(data, 's-%s.json' % k)
        if not os.path.isfile(sf):
            continue
        rows = json.load(open(sf, encoding='utf-8'))
        for r in rows:
            code = str(r[3] if len(r) > 3 and r[3] is not None else '').strip()
            if code and code in DEL:
                continue
            iid = str(r[5] if len(r) > 5 and r[5] is not None else '')
            if not iid:
                continue
            cat = cats.get(r[4] if len(r) > 4 else '')
            if cat and cat.get('group') in ('bag', 'shoes'):
                if iid not in holiday_ids:
                    holiday_ids[iid] = 1
                    holiday_n += 1
            if winter_hit(r):
                if iid not in winter_ids:
                    winter_ids[iid] = 1
                    winter_n += 1

    # ---- meta.json ----
    upd = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(now)) + '.%03dZ' % int((time.time() % 1) * 1000)
    meta['updated'] = upd
    meta['light'] = {'tag': upd, 'bucket': BUCKET}
    meta['season'] = {
        'week': {'count': week_n, 'cut': cut},
        'winter': {'count': winter_n},
        'holiday': {'count': holiday_n},
    }
    open(meta_p, 'wb').write(jdump(meta).encode('utf-8'))

    print('items: n=%d c=%d buckets=%d' % (n_items, c_items, len(buckets)))
    print('light n: orig gz %d KB -> %d KB' % (n_gz_o // 1024, n_gz_l // 1024))
    print('light c: orig gz %d KB -> %d KB' % (c_gz_o // 1024, c_gz_l // 1024))
    print('m buckets: %d KB total, max %d KB (%s)' % (m_gz // 1024, mx[0] // 1024, mx[1]))
    print('meta.updated=%s light.bucket=%d season: week=%d cut=%d winter=%d holiday=%d' % (upd, BUCKET, week_n, cut, winter_n, holiday_n))
    print('total meta.total=%s' % total)
    print('done in %.1fs' % (time.time() - t0))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
