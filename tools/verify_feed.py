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
  4) meta.updated 가 있고, data/ 를 마지막으로 고친 커밋보다 뒤(=캐시 무효화)인가 (git 저장소일 때)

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


def check_updated_fresh(repo_root, updated):
    """data/ 를 마지막으로 고친 커밋 시각과 meta.updated 를 비교한다(캐시 안전장치)."""
    if not repo_root or not os.path.isdir(os.path.join(repo_root, ".git")):
        return []
    try:
        out = subprocess.run(
            ["git", "-C", repo_root, "log", "-1", "--format=%cI", "--", "data/"],
            capture_output=True, text=True, timeout=30)
    except Exception:
        return []
    commit_time = (out.stdout or "").strip()
    if not commit_time or not updated:
        return []
    # meta.updated(UTC Z) → 같은 형식으로 맞춰 문자열 비교(둘 다 ISO-8601 UTC)
    norm = updated.replace("+00:00", "Z")
    if not norm.endswith("Z"):
        norm += "Z"
    if commit_time[:19] > norm[:19]:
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
