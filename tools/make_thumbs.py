#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data/c/*.json → data/t/*.json (검색 결과 썸네일 목록)

검색 색인(data/s-*.json)에는 이름·번호·브랜드만 있어 검색 결과에 사진이 없다.
검색 화면은 화면에 보이는 줄만 data/t/{slug}-{chunk}.json 을 받아 겉표지(m[0])를 채운다.
그래서 data/c 청크를 다시 만들면 이 스크립트도 함께 돌린다(없어도 index.html 이
data/c 원본에서 찾아가므로 화면은 정상이지만, 검색 한 번에 큰 청크를 받게 된다).

    python3 tools/make_thumbs.py            # 저장소 루트에서 실행
"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'data', 'c')
DST = os.path.join(ROOT, 'data', 't')


def main():
    os.makedirs(DST, exist_ok=True)
    total = files = 0
    for path in sorted(glob.glob(os.path.join(SRC, '*.json'))):
        name = os.path.basename(path)[:-5]          # {slug}-{chunk}
        try:
            with open(path, encoding='utf-8') as f:
                cards = json.load(f)
        except Exception as exc:                    # noqa: BLE001
            print('skip', name, exc)
            continue
        if not isinstance(cards, list):
            continue
        shard = {}
        for card in cards:
            if isinstance(card, dict) and card.get('i') and card.get('m'):
                shard[str(card['i'])] = card['m'][0]
        with open(os.path.join(DST, name + '.json'), 'w', encoding='utf-8') as f:
            json.dump(shard, f, ensure_ascii=False, separators=(',', ':'))
        total += len(shard)
        files += 1
    print('thumbnails: %d shards, %d items' % (files, total))


if __name__ == '__main__':
    main()
