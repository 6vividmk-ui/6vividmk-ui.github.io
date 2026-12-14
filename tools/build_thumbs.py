#!/usr/bin/env python3
"""data/t 목록 썸네일 파일 생성 (2026-12-10).

검색 결과 줄은 이름·번호만 있는 검색 색인(data/s-*.json)으로 그리고, 사진은 화면에 보이는
줄만 이 파일에서 채운다. 예전에는 data/t 가 없어서 줄마다 404 를 받고 무거운 게시글 청크
(data/c/*.json, 평균 150KB)를 통째로 내려받았다.

형식: { "상품내부id": "겉표지URL", …, "_s": { "상품내부id": "사이즈", … } }
- 겉표지 = cv(겉표지 전용 사진) 또는 m[0]
- _s 는 검색 줄의 사이즈 칸을 청크 다운로드 없이 채우기 위한 표다. 사이즈가 없는 상품은
  키가 없고, _s 자체는 항상 넣는다(없으면 화면이 옛 방식으로 청크를 받아 온다).
- 겉표지·사이즈는 원본 데이터를 그대로 옮기기만 한다(사진 순서·겉표지 변경 없음).

사용: python3 tools/build_thumbs.py   (저장소 루트에서 실행)
"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'c')
DST = os.path.join(ROOT, 'data', 't')


def main():
    os.makedirs(DST, exist_ok=True)
    files = sorted(glob.glob(os.path.join(SRC, '*.json')))
    total = 0
    for path in files:
        with open(path, encoding='utf-8') as f:
            rows = json.load(f) or []
        covers = {}
        sizes = {}
        for p in rows:
            pid = p.get('i')
            if not pid:
                continue
            cover = p.get('cv') or ((p.get('m') or [''])[0])
            if cover:
                covers[pid] = cover
            if p.get('z'):
                sizes[pid] = p['z']
        out = dict(covers)
        out['_s'] = sizes
        name = os.path.basename(path)
        with open(os.path.join(DST, name), 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        total += 1
    print('wrote %d thumbnail shards to data/t' % total)


if __name__ == '__main__':
    main()
