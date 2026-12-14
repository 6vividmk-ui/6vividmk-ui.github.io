# -*- coding: utf-8 -*-
"""data/ 안에 남은 '모델컷/중복 게시글' 카드를 상세 상품 카드로 합친다 (data 레벨 패스).

배경: 2-dedupe.py 의 병합 규칙이 놓친 글들이 사이트 data/ 에 별도 카드로 남아 있다.
      이 스크립트는 배포되어 있는 data/*.json 을 직접 고친다.
      (원본 raw_all/raw_full 이 없어도 동작하도록, 카드 단위 정보만 사용)

규칙(보수적):
  S = 사진 3장 이하 카드, B = 사진 6장 이상 카드, 같은 카테고리, 게시번호 차이 0<d<=10
  1) 이름이 완전히 같으면 병합 (예: '에르메스 베스트 · 블랙' 9장 + 1장)
  2) 이름의 ' · ' 앞부분(브랜드+품목)이 같고 S 사진에 사람 얼굴이 잡히면 병합 (모델컷)
  3) 위 후보가 여러 개면 게시번호가 가장 가까운 것 → 사진이 많은 것
  병합 시 S 의 사진을 B 갤러리 맨 앞으로(모델컷 우선), 중복 URL 은 제거.

사용:
  python3 merge_residual_cuts.py            # 미리보기만 (파일 안 바꿈)
  python3 merge_residual_cuts.py --apply    # 실제 반영
  python3 merge_residual_cuts.py --apply --faces faces_cache.json
"""
import json, glob, os, sys, re, argparse, datetime
from collections import defaultdict, OrderedDict

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CHUNK = 300
FEED_ALL = 1800
FEED_GROUP = 1200
GROUP_LABEL = {"bag": "가방", "clothes": "의류", "shoes": "신발", "watch": "시계·주얼리",
               "jewelry": "시계·주얼리", "etc": "스카프·잡화"}


def code_of(p):
    s = "".join(ch for ch in (p.get("d") or "") if ch.isdigit())
    return int(s) if s else 0


def base_name(n):
    return (n or "").split(" · ")[0].strip()


def load_cards():
    cards = {}          # _k -> card
    order = []          # slug 별 파일 순서 유지
    slugs = OrderedDict()
    for f in sorted(glob.glob(os.path.join(DATA, "c", "*.json"))):
        slug = re.sub(r"-\d+\.json$", "", os.path.basename(f))
        arr = json.load(open(f))
        slugs.setdefault(slug, [])
        for p in arr:
            cards[p["_k"]] = p
            slugs[slug].append(p["_k"])
    return cards, slugs


def load_faces(path):
    if not path or not os.path.exists(path):
        return {}
    raw = json.load(open(path))
    return {u: v.get("faces", 0) for u, v in raw.items()}


def has_person(card, faces):
    return any(faces.get(u, 0) > 0 for u in card["m"])


def find_merges(cards, slugs, faces, window=10):
    merges = []      # (slug, small_key, big_key, reason, gap)
    for slug, keys in slugs.items():
        arr = [cards[k] for k in keys if code_of(cards[k])]
        arr.sort(key=code_of)
        by_code = [(code_of(p), p) for p in arr]
        for c, s in by_code:
            if len(s["m"]) > 3:
                continue
            cands = []
            for c2, b in by_code:
                if b is s or len(b["m"]) < 6:
                    continue
                d = c2 - c
                if d == 0 or abs(d) > window:
                    continue
                same = s["n"] == b["n"]
                same_base = base_name(s["n"]) == base_name(b["n"]) and base_name(s["n"])
                person = has_person(s, faces)
                if same:
                    reason = "same-name"
                elif person and same_base:
                    reason = "model-cut"
                else:
                    continue
                cands.append((0 if same else 1, abs(d), -len(b["m"]), b, reason, d))
            if not cands:
                continue
            cands.sort(key=lambda x: (x[0], x[1], x[2]))
            _, _, _, b, reason, d = cands[0]
            merges.append((slug, s["_k"], b["_k"], reason, d))
    return merges


def apply_merges(cards, slugs, merges):
    removed = []
    for slug, sk, bk, reason, d in merges:
        s, b = cards.get(sk), cards.get(bk)
        if s is None or b is None or sk in removed:
            continue
        seen = {u.split("?")[0] for u in b["m"]}
        front = []
        for u in s["m"]:
            k = u.split("?")[0]
            if k not in seen:
                seen.add(k)
                front.append(u)
        b["m"] = front + b["m"]
        removed.append(sk)
    rs = set(removed)
    for slug in slugs:
        slugs[slug] = [k for k in slugs[slug] if k not in rs]
    return rs


def tval(v):
    try:
        return int(float(v))
    except Exception:
        return 0


def write_all(cards, slugs, meta_path):
    # 카테고리 파일 다시 쓰기
    for f in glob.glob(os.path.join(DATA, "c", "*.json")):
        os.remove(f)
    chunk_info, chunk_of = {}, {}
    for slug, keys in slugs.items():
        plist = [cards[k] for k in keys]
        n = 0
        for start in range(0, len(plist), CHUNK):
            part = plist[start:start + CHUNK]
            json.dump(part, open(os.path.join(DATA, "c", "%s-%d.json" % (slug, n)), "w"),
                      ensure_ascii=False, separators=(",", ":"))
            for q in part:
                chunk_of[q["i"]] = n
            n += 1
        chunk_info[slug] = n

    # 전체 순서(업로드 최신순)로 피드 재생성
    products = []
    for slug, keys in slugs.items():
        products += [cards[k] for k in keys]
    products.sort(key=lambda r: (-tval(r.get("t")), -code_of(r)))

    meta = json.load(open(meta_path))
    groups = {g["key"]: g for g in meta["groups"]}
    cats = {c["slug"]: c for c in meta["categories"]}
    for slug, keys in slugs.items():
        if slug in cats:
            cats[slug]["count"] = len(keys)
            cats[slug]["chunks"] = chunk_info[slug]

    # 낡은 피드 파일 제거 후 다시 쓰기
    for f in glob.glob(os.path.join(DATA, "n", "*.json")):
        os.remove(f)
    feed = {"all": products[:FEED_ALL]}
    for gk, g in groups.items():
        slugs_in = set(g["cats"])
        feed[gk] = [p for p in products if p["x"] in slugs_in][:FEED_GROUP]
        g["count"] = sum(len(slugs[s]) for s in slugs_in if s in slugs)
    feed_chunks = {}
    for key, plist in feed.items():
        n = 0
        for start in range(0, len(plist), CHUNK):
            json.dump(plist[start:start + CHUNK],
                      open(os.path.join(DATA, "n", "%s-%d.json" % (key, n)), "w"),
                      ensure_ascii=False, separators=(",", ":"))
            n += 1
        feed_chunks[key] = n
        if key in groups:
            groups[key]["chunks"] = n
            if plist:
                groups[key]["latest"] = plist[0]["t"]   # 최신순이므로 첫 카드
    meta["feed"] = {"all": feed_chunks.get("all", 0)}
    meta["total"] = len(products)
    meta["latest"] = max((p["t"] for p in products), default=0)
    meta["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 검색 인덱스
    search = defaultdict(list)
    for p in products:
        search[p["s"]].append([p["n"], p["b"], p["c"], p["d"], p["x"], p["i"], chunk_of.get(p["i"], 0)])
    for gk, arr in search.items():
        json.dump(arr, open(os.path.join(DATA, "s-%s.json" % gk), "w"),
                  ensure_ascii=False, separators=(",", ":"))
    json.dump(meta, open(meta_path, "w"), ensure_ascii=False, indent=0)
    return len(products)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--faces", default="")
    ap.add_argument("--window", type=int, default=10, help="게시번호 허용 차이")
    ap.add_argument("--out", default="residual_merge_preview.json")
    args = ap.parse_args()

    cards, slugs = load_cards()
    faces = load_faces(args.faces)
    before = len(cards)
    merges = find_merges(cards, slugs, faces, args.window)
    print("cards:", before, "merge candidates:", len(merges))
    from collections import Counter
    print(Counter(m[3] for m in merges), Counter(m[0] for m in merges).most_common(10))
    removed = apply_merges(cards, slugs, merges) if args.apply else {m[1] for m in merges}
    print("cards after:", before - len(removed))

    out = []
    for slug, sk, bk, reason, d in merges:
        s = cards.get(sk) or {}
        b = cards.get(bk) or {}
        out.append({"slug": slug, "reason": reason, "gap": d,
                    "small": {"id": sk, "code": (s.get("d") or ""), "name": s.get("n"), "nimg_before": len(s.get("m") or [])},
                    "big": {"id": bk, "code": (b.get("d") or ""), "name": b.get("n"), "nimg_before": len(b.get("m") or [])}})
    json.dump(out, open(args.out, "w"), ensure_ascii=False, indent=1)
    print("preview ->", args.out)

    if args.apply:
        total = write_all(cards, slugs, os.path.join(DATA, "meta.json"))
        print("rebuilt data/ total:", total)


if __name__ == "__main__":
    main()
