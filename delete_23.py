#!/usr/bin/env python3
# 지은님이 선택한 게시글 23건 삭제 (표준 삭제 방식: deleted.json + 카탈로그/검색/피드/카운트)
import json, glob, sys, datetime, collections

TARGETS = "493265, 496617, 489308, 497708, 499097, 475821, 498936, 498530, 489857, 499124, 489489, 490674, 481644, 492826, 483714, 479917, 496893, 499417, 472431, 398676, 480372, 481484, 430771".replace(" ", "").split(",")
APPLY = "--apply" in sys.argv

def load(p): return json.load(open(p, encoding="utf-8"))
def dump_arr(p, obj): open(p, "w", encoding="utf-8").write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
def dump_meta(p, obj): open(p, "w", encoding="utf-8").write(json.dumps(obj, ensure_ascii=False, indent=0))

now = datetime.datetime.now(datetime.timezone.utc)
ts = now.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (now.microsecond // 1000)

tset = set(TARGETS)
assert len(TARGETS) == 23 == len(tset)

# 1) 카탈로그에서 찾기
cards = []
for f in sorted(glob.glob("data/c/*.json")):
    arr = load(f)
    for idx, p in enumerate(arr):
        d = str(p.get("d", "")).strip()
        if d in tset:
            cards.append({"file": f, "idx": idx, "d": d, "i": p.get("i"), "n": p.get("n"), "x": p.get("x"), "s": p.get("s")})
found_d = collections.Counter(c["d"] for c in cards)
missing = tset - set(found_d)
dup = {d: n for d, n in found_d.items() if n != 1}
print("found cards:", len(cards), "missing:", sorted(missing), "dup:", dup)
if missing or dup or len(cards) != 23:
    sys.exit("중단: 대상 카드 확인 실패")

# 2) 삭제 목록
root = load("deleted.json")
copyd = load("data/deleted.json")
assert [x["d"] for x in root["items"]] == [x["d"] for x in copyd["items"]], "루트/사본 삭제목록 불일치"
existing = {str(x["d"]) for x in root["items"]}
already = tset & existing
print("already deleted:", sorted(already))
by_d = {c["d"]: c for c in cards}
new_items = [{"d": d, "n": by_d[d]["n"], "x": by_d[d]["x"], "at": ts} for d in TARGETS if d not in already]
out_items = new_items + [x for x in root["items"] if str(x["d"]) not in tset]
print("deleted.json:", len(root["items"]), "->", len(out_items))

# 3) 카탈로그 정리
removed_cards = 0
for f in sorted(glob.glob("data/c/*.json")):
    arr = load(f)
    keep = [p for p in arr if str(p.get("d", "")).strip() not in tset]
    if len(keep) != len(arr):
        removed_cards += len(arr) - len(keep)
        print(" c:", f, len(arr), "->", len(keep))
        if APPLY: dump_arr(f, keep)
print("cards removed:", removed_cards)

# 4) 검색 인덱스 정리
removed_s = 0
for f in sorted(glob.glob("data/s-*.json")):
    rows = load(f)
    keep = [r for r in rows if str(r[3]).strip() not in tset]
    if len(keep) != len(rows):
        removed_s += len(rows) - len(keep)
        print(" s:", f, len(rows), "->", len(keep))
        if APPLY: dump_arr(f, keep)
print("search rows removed:", removed_s)

# 5) 피드(n/) 정리
removed_n = 0
for f in sorted(glob.glob("data/n/*.json")):
    arr = load(f)
    keep = [p for p in arr if str(p.get("d", "")).strip() not in tset]
    if len(keep) != len(arr):
        removed_n += len(arr) - len(keep)
        print(" n:", f, len(arr), "->", len(keep))
        if APPLY: dump_arr(f, keep)
print("feed rows removed:", removed_n)

# 6) meta 카운트
m = load("data/meta.json")
cat_delta = collections.Counter()
grp_delta = collections.Counter()
for c in cards:
    cat_delta[c["x"]] += 1
    grp_delta["watch" if c["s"] == "jewelry" else c["s"]] += 1
old_total = m["total"]
m["total"] = old_total - 23
for cat in m.get("categories", []):
    if cat["slug"] in cat_delta:
        print(" cat", cat["slug"], cat["count"], "->", cat["count"] - cat_delta[cat["slug"]])
        cat["count"] -= cat_delta[cat["slug"]]
for g in m.get("groups", []):
    if g["key"] in grp_delta:
        print(" grp", g["key"], g["count"], "->", g["count"] - grp_delta[g["key"]])
        g["count"] -= grp_delta[g["key"]]
m["updated"] = ts
print("meta total:", old_total, "->", m["total"])
print("meta sum groups:", sum(g["count"] for g in m["groups"]), "sum cats:", sum(c["count"] for c in m["categories"]))

if APPLY:
    out = {"updated": ts, "items": out_items}
    for p in ("deleted.json", "data/deleted.json"):
        open(p, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    dump_meta("data/meta.json", m)
    print("APPLIED")
else:
    print("DRY RUN")
