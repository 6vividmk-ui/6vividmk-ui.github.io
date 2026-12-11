# -*- coding: utf-8 -*-
"""상세 이전/다음 색인(data/nx.json) 만들기 — 2026-12-11 개선 #1

상세 화면에서 '1 / 15,233' 처럼 그 카테고리 전체 기준 순번을 바로 계산하려면
청크별 상품 수만 있으면 된다. 청크 파일(수십 MB)을 받지 않도록 작은 색인 하나를 만든다.

  data/nx.json = {"updated":..., "n": {"all":[1013,...], "bag":[418,...], ...},
                  "c": {"hermes":[315,...], ...}}

- n : data/n/<그룹키>-<k>.json (대분류 피드)
- c : data/c/<카테고리 슬러그>-<k>.json (브랜드·카테고리)
청크 파일은 300건 단위이지만 삭제·이동으로 길이가 조금씩 다르므로 실제 길이를 센다.
상품 데이터가 바뀐 업데이트 뒤에는 이 스크립트를 다시 돌려 data/nx.json 을 갱신한다.
사용: python3 tools/build_nav_index.py  (저장소 루트에서)
"""
import json, os, re, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(DATA, 'nx.json')


def lengths(folder):
    out = {}
    pat = os.path.join(DATA, folder, '*.json')
    for f in glob.glob(pat):
        m = re.match(r'(.+)-(\d+)\.json$', os.path.basename(f))
        if not m:
            continue
        key, k = m.group(1), int(m.group(2))
        with open(f, encoding='utf-8') as fp:
            n = len(json.load(fp))
        out.setdefault(key, []).append((k, n))
    return {key: [n for _, n in sorted(v)] for key, v in out.items()}


def main():
    nx = {
        'updated': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'n': lengths('n'),
        'c': lengths('c'),
    }
    with open(ROOT + '/data/nx.json', 'w', encoding='utf-8') as fp:
        json.dump(nx, fp, ensure_ascii=False, separators=(',', ':'))
    n_total = sum(sum(v) for v in nx['n'].values())
    print('n scopes', len(nx['n']), 'rows', n_total)
    print('c scopes', len(nx['c']), 'rows', sum(sum(v) for v in nx['c'].values()))
    print('wrote', OUT, os.path.getsize(OUT), 'bytes')


if __name__ == '__main__':
    main()
