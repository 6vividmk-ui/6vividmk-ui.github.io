#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""피드 청크(data/n/*.json) 검증 — 2026-12-06 개선 #1 (재발 방지).

2026-12-06 오전, 악세사리 4개 대분류 4,095건이 사진 배열(m) 없이 배포되어
목록이 빈 카드 벽이 되고 상세가 '사진 0컷'으로 열렸다(커밋 dd42038로 복구).
같은 누락이 다시 나면 배포 전에 멈추기 위해, 발행한 피드 청크를 그룹별로 확인한다.

검사 항목
  1) 모든 그룹 data/n/<key>-<n>.json 의 상품이 사진 배열(m)을 가지고 있는가 (100%)
  2) 청크에 실제로 든 상품 수 == meta.json groups[].count, 파일 수 == groups[].chunks
  3) data/n/all-*.json 상품 수 == meta.total
  4) data/c 상품(삭제분 제외) == 검색 색인 data/s-*.json 행/번호 (2026-12-07 추가)
  5) meta.updated 가 있고, data/ 내용을 마지막으로 고친 커밋보다 뒤(=캐시 무효화)인가 (git 저장소일 때)

사용
  python3 tools/verify_feed.py                 # 이 저장소의 data/ 확인
  python3 tools/verify_feed.py --data path/data
  python3 tools/verify_feed.py --url https://6vividmk-ui.github.io

데이터를 쓰지 않는다(읽기 전용). 문제가 있으면 종료 코드 1.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (vivid verify_feed)"}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def sort_chunks(paths):
    def key(p):
        m = re.search(r"-(\d+)\.json$", p)
        return int(m.group(1)) if m else -1
    return sorted(paths, key=key)


def check_meta_groups(meta, chunk_dir, get_list, label):
    """meta.groups 의 그룹마다 data/n/<key>-*.json 을 읽어 m 보유율·개수를 확인한다."""
    problems, stats = [], []
    if not meta.get("updated"):
        problems.append("meta.updated 가 비어 있다 (손님 브라우저 캐시가 갱신되지 않는다)")
    for g in meta.get("groups") or []:
        key, glabel = g.get("key"), g.get("label", g.get("key"))
        paths = sort_chunks(glob.glob(os.path.join(chunk_dir, "%s-*.json" % key))) if chunk_dir else []
        if chunk_dir and not paths:
            problems.append("%s(%s): 피드 청크 파일이 없다" % (glabel, key))
            continue
        items = []
        for p in paths:
            items.extend(get_list(p))
        total = len(items)
        missing = sum(1 for it in items if not (it.get("m") or []))
        pct = (100.0 * (total - missing) / total) if total else 0.0
        stats.append((glabel, key, total, g.get("count"), len(paths), g.get("chunks"), pct))
        if missing:
            problems.append("%s(%s): 사진(m) 없는 상품 %d/%d (%.2f%% 보유)"
                            % (glabel, key, missing, total, pct))
        if g.get("count") is not None and total != g.get("count"):
            problems.append("%s(%s): 청크 상품 %d != meta.count %d" % (glabel, key, total, g.get("count")))
        if g.get("chunks") is not None and len(paths) and len(paths) != g.get("chunks"):
            problems.append("%s(%s): 청크 파일 %d != meta.chunks %d" % (glabel, key, len(paths), g.get("chunks")))
    return problems, stats


def check_all_feed(meta, chunk_dir, get_list):
    problems = []
    n = (meta.get("feed") or {}).get("all")
    paths = sort_chunks(glob.glob(os.path.join(chunk_dir, "all-*.json")))
    if n and paths:
        total = sum(len(get_list(p)) for p in paths)
        if len(paths) != n:
            problems.append("전체 피드 청크 %d개 != meta.feed.all %d" % (len(paths), n))
        if meta.get("total") and total != meta.get("total"):
            problems.append("전체 피드 상품 %d != meta.total %d" % (total, meta.get("total")))
    return problems


def check_search_index(data_dir, get_list):
    """상품 원본(data/c) ↔ 검색 색인(data/s-*.json) 총계 대조 (2026-12-07 개선 #1).

    2026-12-07, 관리자 '이동'이 data/c 는 옮겼는데 검색 색인은 그대로 두어 상품 10건이
    검색에서 사라져 있었다(상품번호로도, 이름으로도 안 나옴). 삭제분(data/deleted-ids.json)은
    색인에 없는 것이 정상이므로 양쪽에서 뺀다.
    """
    problems = []
    try:
        deleted = set(str(x) for x in json.load(open(os.path.join(data_dir, "deleted-ids.json"), encoding="utf-8"))["ids"])
    except Exception:
        deleted = set()
    prods = []
    for p in glob.glob(os.path.join(data_dir, "c", "*.json")):
        for it in get_list(p):
            d = str(it.get("d") or "").strip()
            if not d or d not in deleted:
                prods.append(it)
    rows = []
    for p in sorted(glob.glob(os.path.join(data_dir, "s-*.json"))):
        rows.extend(get_list(p))
    pids = set(str(it.get("d") or "").strip() for it in prods) - {""}
    ids = set()
    for r in rows:
        d = str(r[3]).strip() if isinstance(r, list) and len(r) > 3 else ""
        if d:
            ids.add(d)
    missing = pids - ids
    extra = ids - pids
    stats = "상품 %d건(삭제 %d건 제외) · 검색 색인 %d행" % (len(prods), len(deleted), len(rows))
    if missing:
        problems.append("검색 색인 누락 %d건 — 검색으로 안 나온다(예: %s). tools/fix_search_index.py 로 복구"
                        % (len(missing), ", ".join(sorted(missing)[:5])))
    if extra:
        problems.append("상품 원본에 없는 번호가 검색 색인에 %d건 남아 있다(예: %s)"
                        % (len(extra), ", ".join(sorted(extra)[:5])))
    if len(rows) != len(prods):
        problems.append("검색 색인 %d행 != 상품 %d건" % (len(rows), len(prods)))
    return problems, stats


def check_meta_categories(meta):
    """meta 안에서 총계 = 그룹 합 = 카테고리 합 이 맞는지 (2026-12-08 개선 #1).

    2026-12-08, 지갑 브랜드 줄에 `PRADA 16` 이 떠 있는데 눌러 보면 0건이었다.
    삭제된 상품 수가 카테고리 칩에 남아 있었고, 그룹이 참조하는 0건 게시판 5개는
    categories 에 아예 없어서 세 숫자가 서로 달랐다. 다시 어긋나면 배포 전에 잡는다.
    """
    problems = []
    groups = meta.get("groups") or []
    cats = meta.get("categories") or []
    total = meta.get("total") or 0
    gsum = sum(g.get("count") or 0 for g in groups)
    csum = sum(c.get("count") or 0 for c in cats)
    if total and gsum != total:
        problems.append("그룹 합 %d != 총계 %d" % (gsum, total))
    if total and csum != total:
        problems.append("카테고리 합 %d != 총계 %d" % (csum, total))
    by_slug = {c.get("slug"): c for c in cats}
    for g in groups:
        keys = g.get("cats") or []
        missing = [k for k in keys if k not in by_slug]
        if missing:
            problems.append("%s 그룹이 참조하는 카테고리 %d개가 categories 에 없다: %s"
                            % (g.get("label", g.get("key")), len(missing), ", ".join(missing[:5])))
        elif keys:
            s = sum((by_slug[k].get("count") or 0) for k in keys)
            if g.get("count") is not None and s != g.get("count"):
                problems.append("%s 그룹: 카테고리 합 %d != 그룹 %d"
                                % (g.get("label", g.get("key")), s, g.get("count")))
    return problems


def check_updated_fresh(repo_root, updated):
    """data/ 내용을 마지막으로 고친 커밋 시각과 meta.updated 를 비교한다(캐시 안전장치).

    meta.json 자체만 바뀐 커밋은 빼고(그게 meta.updated 를 올리는 커밋이다) 본다.
    커밋 시각은 +09:00 으로 오고 meta.updated 는 UTC(Z)라, 문자열이 아니라 시각으로 비교한다.
    """
    if not repo_root or not os.path.isdir(os.path.join(repo_root, ".git")):
        return []
    try:
        out = subprocess.run(
            ["git", "-C", repo_root, "log", "-1", "--format=%cI", "--", "data/", ":(exclude)data/meta.json"],
            capture_output=True, text=True, timeout=30)
    except Exception:
        return []
    commit_time = (out.stdout or "").strip()
    if not commit_time or not updated:
        return []
    try:
        from datetime import datetime
        c = datetime.fromisoformat(commit_time)
        u = datetime.fromisoformat(updated.replace("Z", "+00:00"))
    except Exception:
        return []
    if c > u:
        return ["data/ 마지막 커밋(%s)이 meta.updated(%s)보다 뒤다 — 캐시 무효화를 확인하세요"
                % (commit_time, updated)]
    return []


def main():
    ap = argparse.ArgumentParser(description="피드 청크(data/n) 사진·개수·캐시 검증")
    ap.add_argument("--data", default="", help="data/ 디렉터리 (기본: 저장소 루트의 data/)")
    ap.add_argument("--url", default="", help="라이브 사이트 주소로 확인 (예: https://6vividmk-ui.github.io)")
    args = ap.parse_args()

    if args.url:
        base = args.url.rstrip("/")
        meta = fetch_json(base + "/data/meta.json?t=%s" % os.urandom(4).hex())
        # 라이브는 파일 목록을 알 수 없으므로 meta.chunks 개수만큼 직접 받는다.
        problems = []
        if not meta.get("updated"):
            problems.append("meta.updated 가 비어 있다")
        stats = []
        for g in meta.get("groups") or []:
            key, glabel = g.get("key"), g.get("label", g.get("key"))
            items = []
            nfiles = g.get("chunks") or 0
            for i in range(nfiles):
                items.extend(fetch_json("%s/data/n/%s-%d.json?v=%s" % (base, key, i, meta.get("updated"))))
            total = len(items)
            missing = sum(1 for it in items if not (it.get("m") or []))
            pct = (100.0 * (total - missing) / total) if total else 0.0
            stats.append((glabel, key, total, g.get("count"), nfiles, g.get("chunks"), pct))
            if missing:
                problems.append("%s(%s): 사진(m) 없는 상품 %d/%d (%.2f%% 보유)" % (glabel, key, missing, total, pct))
            if g.get("count") is not None and total != g.get("count"):
                problems.append("%s(%s): 받은 상품 %d != meta.count %d" % (glabel, key, total, g.get("count")))
        meta_path_label = base
    else:
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_dir = args.data or os.path.join(repo_root, "data")
        meta = load_json(os.path.join(data_dir, "meta.json"))
        problems, stats = check_meta_groups(meta, os.path.join(data_dir, "n"), load_json, data_dir)
        problems += check_all_feed(meta, os.path.join(data_dir, "n"), load_json)
        idx_problems, idx_stats = check_search_index(data_dir, load_json)
        problems += idx_problems
        problems += check_meta_categories(meta)
        print("검색 색인: %s" % idx_stats)
        problems += check_updated_fresh(repo_root, meta.get("updated"))
        meta_path_label = data_dir

    print("meta.updated %s · 전체 %s건 (%s)" % (meta.get("updated"), meta.get("total"), meta_path_label))
    print("%-28s %-10s %8s %8s %8s %6s" % ("그룹", "key", "상품", "meta.count", "청크", "m%"))
    for glabel, key, total, mcount, nchunks, mchunks, pct in stats:
        print("%-28s %-10s %8d %8s %8s %5.1f%%" % (glabel, key, total, mcount, nchunks, pct))

    if problems:
        print("\n❌ 문제 %d건:" % len(problems))
        for p in problems[:20]:
            print("  -", p)
        return 1
    print("\n✅ 통과 — 모든 그룹 사진 100% · 개수 일치" + (" · meta.updated 최신" if not args.url else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
