#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 임시 스크립트: 1번 비비드 index.html 에 src_ig_hayun933 집계 표시를 딱 2군데만 추가한다.
#  1) STAT_IG_PINNED 배열
#  2) STAT_SRC_LABELS 이름표
# 그 외에는 아무것도 바꾸지 않는다. 이미 있으면 아무것도 하지 않는다.
import sys

P = 'index.html'

OLD1 = "var STAT_IG_PINNED = ['src_ig_6vivid', 'src_ig_cocolala01', 'src_ig_jina141692', 'src_ig_v0914', 'src_ig_jina1416'];"
NEW1 = "var STAT_IG_PINNED = ['src_ig_6vivid', 'src_ig_cocolala01', 'src_ig_jina141692', 'src_ig_v0914', 'src_ig_jina1416', 'src_ig_hayun933'];"

OLD2 = "'src_ig_jina1416':'인스타 (jina.1416)' };"
NEW2 = "'src_ig_jina1416':'인스타 (jina.1416)', 'src_ig_hayun933':'인스타 (hayun.933)' };"


def main():
    with open(P, 'rb') as f:
        raw = f.read()
    s = raw.decode('utf-8')

    if 'src_ig_hayun933' in s:
        print('ALREADY_PRESENT: src_ig_hayun933 이 이미 index.html 에 있습니다 - 변경 없음')
        return 0

    c1 = s.count(OLD1)
    c2 = s.count(OLD2)
    print('before counts: OLD1=%d OLD2=%d' % (c1, c2))
    assert c1 == 1, 'OLD1 occurrence %d (expected 1)' % c1
    assert c2 == 1, 'OLD2 occurrence %d (expected 1)' % c2
    assert s.count(NEW1) == 0 and s.count(NEW2) == 0

    out = s.replace(OLD1, NEW1).replace(OLD2, NEW2)

    # 길이 증가분이 딱 두 치환분과 같은지 확인
    expect_delta = (len(NEW1) - len(OLD1)) + (len(NEW2) - len(OLD2))
    assert len(out) - len(s) == expect_delta, 'unexpected length delta'
    # 새 키는 딱 2번 들어가야 한다
    assert out.count('src_ig_hayun933') == 2, out.count('src_ig_hayun933')
    # 되돌리면 원문과 완전히 같은지 확인
    back = out.replace(NEW1, OLD1).replace(NEW2, OLD2)
    assert back == s, 'round-trip mismatch'

    with open(P, 'wb') as f:
        f.write(out.encode('utf-8'))
    print('OK: index.html updated (2 places only) len %d -> %d (+%d)' % (len(s), len(out), len(out) - len(s)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
