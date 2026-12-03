# -*- coding: utf-8 -*-
"""명시적 병합 목록(모델컷 카드 -> 상세 카드)을 data/ 에 적용한다."""
import json, glob, os, sys, re
from collections import defaultdict, OrderedDict

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CHUNK = 300
FEED_ALL = 1800
FEED_GROUP = 1200

def code_of(p):
    s = "".join(ch for ch in (p.get("d") or "") if ch.isdigit())
    return int(s) if s else 0

def load_cards():
    cards, slugs = {}, OrderedDict()
    for f in sorted(glob.glob(os.path.join(DATA, "c", "*.json"))):
        slug = re.sub(r"-\d+\.json$", "", os.path.basename(f))
        arr = json.load(open(f))
        slugs.setdefault(slug, [])
        for p in arr:
            cards[p["_k"]] = p
            slugs[slug].append(p["_k"])
    return cards, slugs

def tval(v):
    try: return int(float(v))
    except Exception: return 0

def write_all(cards, slugs, meta_path):
    for f in glob.glob(os.path.join(DATA, "c", "*.json")):
        os.remove(f)
    chunk_info, chunk_of = {}, {}
    for slug, keys in slugs.items():
        plist = [cards[k] for k in keys]
        n = 0
        for start in range(0, len(plist), CHUNK):
            part = plist[start:start+CHUNK]
            json.dump(part, open(os.path.join(DATA, "c", "%s-%d.json" % (slug, n)), "w"), ensure_ascii=False, separators=(",", ":"))
            for q in part: chunk_of[q["i"]] = n
            n += 1
        chunk_info[slug] = n
    products = []
    for slug, keys in slugs.items():
        products += [cards[k] for k in keys]
    products.sort(key=lambda r: (-tval(r.get("t")), -code_of(r)))
    meta = json.load(open(meta_path))
    groups = {g["key"]: g for g in meta["groups"]}
    cats = {c["slug"]: c for c in meta["categories"]}
    for slug, keys in slugs.items():
        if slug in cats:
            cats[slug]["count"] = len(keys); cats[slug]["chunks"] = chunk_info[slug]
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
            json.dump(plist[start:start+CHUNK], open(os.path.join(DATA, "n", "%s-%d.json" % (key, n)), "w"), ensure_ascii=False, separators=(",", ":"))
            n += 1
        feed_chunks[key] = n
        if key in groups:
            groups[key]["chunks"] = n
            if plist: groups[key]["latest"] = plist[0]["t"]
    meta["feed"] = {"all": feed_chunks.get("all", 0)}
    meta["total"] = len(products)
    meta["latest"] = max((p["t"] for p in products), default=0)
    import datetime
    meta["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    search = defaultdict(list)
    for p in products:
        search[p["s"]].append([p["n"], p["b"], p["c"], p["d"], p["x"], p["i"], chunk_of.get(p["i"], 0)])
    for gk, arr in search.items():
        json.dump(arr, open(os.path.join(DATA, "s-%s.json" % gk), "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(meta, open(meta_path, "w"), ensure_ascii=False, indent=0)
    return len(products)

def main():
    pairs = json.load(open(sys.argv[1]))
    apply = "--apply" in sys.argv
    cards, slugs = load_cards()
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x]); x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra
    models, details = set(), []
    for p in pairs:
        mk, dk = p["mk"], p["dk"]
        if mk not in cards or dk not in cards:
            print("skip missing", p); continue
        models.add(mk); details.append((mk, dk)); union(mk, dk)
    groups = defaultdict(list)
    for mk, dk in details:
        groups[find(mk)].append((mk, dk))
    result = []
    for root, prs in groups.items():
        members = set()
        for mk, dk in prs: members.add(mk); members.add(dk)
        bases = [m for m in members if m not in models]
        if len(bases) != 1:
            print("SKIP group (bases=%d)" % len(bases), [cards[m]["d"] for m in members]); continue
        base = bases[0]
        mods = sorted([m for m in members if m != base], key=lambda k: code_of(cards[k]))
        seen = {u.split("?")[0] for u in cards[base]["m"]}
        front = []
        for m in mods:
            for u in cards[m]["m"]:
                k = u.split("?")[0]
                if k not in seen:
                    seen.add(k); front.append(u)
        result.append((base, mods, front))
    print("merge groups:", len(result), "cards removed:", sum(len(m) for _, m, _ in result))
    print("cards before:", len(cards), "after:", len(cards) - sum(len(m) for _, m, _ in result))
    if not apply:
        json.dump([{"base": cards[b]["d"], "base_n": len(cards[b]["m"]), "models": [cards[m]["d"] for m in ms], "added": len(f),
                    "base_name": cards[b]["n"], "x": cards[b]["x"]} for b, ms, f in result],
                  open("/workspace/tmp/scan/merge_preview.json", "w"), ensure_ascii=False, indent=1)
        return
    removed = set()
    for base, mods, front in result:
        cards[base]["m"] = front + cards[base]["m"]
        removed.update(mods)
    for slug in slugs:
        slugs[slug] = [k for k in slugs[slug] if k not in removed]
    for k in removed: cards.pop(k, None)
    total = write_all(cards, slugs, os.path.join(DATA, "meta.json"))
    print("rebuilt data/ total:", total)

if __name__ == "__main__":
    main()
