#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# biohack.it — open-source biohacking platform
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""biohack.it autodev v2 — continuous multi-agent graph (OpenSpec change m00c-autodev-v2).

Graph per task: planner -> implementer -> gates (deterministic) -> parallel adversarial
reviewers -> verifier -> fix loop -> rebase + gates -> push to main.
Stdlib only. Runs as systemd service under gl-auditor. State persists in state/.
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "tools/autodev2"
STATE = D / "state"
WT_BASE = ROOT.parent / "biohackit-wt"
TZ = ZoneInfo("Europe/Rome")
USAGE_FILE = Path("/var/lib/biohackit-usage/usage.json")

CFG = {
    "weekly_share_pct": 10.0,  # Fabio 2026-12-28 (was 40 from 2026-11-24); scale.json may raise it until share_until
    "account_stop_pct": 90.0,
    "pace_headroom_pct": 6.0,
    "usd_per_pct_default": 4.0,
    # Fabio 2026-12-20: Fable burn until 22:50 Rome, all available tokens. Earlier: 2026-11-28 "consume the whole weekly budget by tomorrow 20:00, many agents in parallel, Fable".
    # Burn mode until burn_until: parallel lanes, all roles on Fable, pace toward burn_target_pct of the account.
    "burn_until": "2026-12-20T21:50:00+00:00",
    "burn_target_pct": 100.0,
    "burn_stop_pct": 100.0,
    "lanes_max": 10,
    "lanes_min": 3,
    "models": dict.fromkeys(("planner", "implementer", "reviewer", "verifier"), "claude-opus-5-6"),  # Fabio 2026-12-28
    "effort": "low",  # Fabio 2026-12-28: always low effort
    "burn_models": {"planner": "claude-fable-5-2", "implementer": "claude-fable-5-2", "reviewer": "claude-fable-5-2", "verifier": "claude-fable-5-2"},
    "max_gate_rounds": 3,
    "max_review_rounds": 2,
    "digest_hour": (8, 15),
}

WRITE_TOOLS = (
    "Read,Edit,Write,Glob,Grep,Bash(git add:*),Bash(git commit:*),Bash(git status:*),Bash(git diff:*),Bash(git log:*),Bash(git show:*),Bash(git mv:*),Bash(git rm:*),Bash(git fetch:*),Bash(git rebase:*),Bash(python3:*),Bash(node:*),Bash(pnpm:*),Bash(npx:*),"
    "Bash(ls:*),Bash(mkdir:*),Bash(cat:*),Bash(sed:*),Bash(grep:*),Bash(find:*),Bash(mv:*),Bash(cp:*),"
    "Bash(rm:*),Bash(touch:*),Bash(head:*),Bash(tail:*),Bash(wc:*),Bash(diff:*),Bash(pg_isready:*),"
    "Bash(bash tools/autodev2/gates.sh:*),Bash(backend/.venv/bin/python:*),Bash(backend/.venv/bin/pytest:*),"
    "Bash(backend/.venv/bin/ruff:*),Bash(backend/.venv/bin/pip:*),Bash(curl -s:*),WebFetch,WebSearch"
)
READ_TOOLS = "Read,Glob,Grep,Bash(git diff:*),Bash(git log:*),Bash(git show:*),Bash(ls:*),Bash(cat:*),Bash(grep:*)"
VERIFY_TOOLS = READ_TOOLS + ",WebFetch"


# ----------------------------------------------------------------------------- utils
LOGS = ("docs/tickets/", "docs/digest/", "docs/log/", "tools/autodev2/orchestrator.py", "tools/autodev2/prompts/", "tools/autodev2/second-server/")  # written by programs or by the operator, read by no test
CI_RUNS = "https://api.github.com/repos/hackingbiology/biohackit/actions/workflows/ci.yml/runs"
GATED: dict[str, str] = {}  # worktree -> tree of files that passed every gate
GIT_LOCK = threading.RLock()   # serialises git operations in ROOT and pushes to main
HIST_LOCK = threading.Lock()
_tls = threading.local()


def runtime_cfg() -> dict:
    """state/scale.json overrides lanes_max / lanes_min / gate_slots / planner_batch without a restart."""
    return jload(STATE / "scale.json", {})


def weekly_cap(rc: dict) -> float:
    """Weekly share cap; scale.json may lower it temporarily (weekly_share_pct + share_until ISO date)."""
    until = rc.get("share_until")
    if "weekly_share_pct" in rc and until and time.time() < dt.datetime.fromisoformat(until).timestamp():
        return float(rc["weekly_share_pct"])
    return CFG["weekly_share_pct"]


def boost(rc: dict, key: str, default):
    """A setting of scale.json that holds only until share_until, like the raised share (Fabio 2026-12-31)."""
    until = rc.get("share_until")
    if key in rc and until and time.time() < dt.datetime.fromisoformat(until).timestamp():
        return rc[key]
    return default


def burn_active() -> bool:
    return time.time() < dt.datetime.fromisoformat(CFG["burn_until"]).timestamp()


def lane_env() -> dict:
    """Per-lane database so parallel pytest runs never share a test database."""
    lane = getattr(_tls, "lane", None)
    url = os.environ.get("DATABASE_URL", "")
    if lane is None or not url:
        return {}
    return {"DATABASE_URL": url.rsplit("/", 1)[0] + f"/biohackit_lane{lane}"}


def now() -> dt.datetime:
    return dt.datetime.now(TZ)


def log(msg: str) -> None:
    line = f"{now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    with open(STATE / "orchestrator.log", "a") as f:
        f.write(line + "\n")


def sync() -> None:
    """Bring the main checkout up to date and publish any local commits (tickets, digest)."""
    with GIT_LOCK:
        rc, out = sh("git pull -q --rebase origin main")
        if rc:
            sh("git rebase --abort")
            log("sync: pull --rebase failed: " + out[-300:])
            return
        sh("git push -q origin HEAD:main")


def sh(cmd: str, cwd: Path = ROOT, timeout: int = 1800, env: dict | None = None) -> tuple[int, str]:
    env = {**lane_env(), **(env or {})}
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                       env={**os.environ, **(env or {})})
    return p.returncode, (p.stdout + p.stderr)


def jload(p: Path, default):
    try:
        return json.loads(p.read_text())
    except Exception:
        return default


def jsave(p: Path, obj) -> None:
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    tmp.replace(p)


def _fix_escapes(t: str) -> str:
    """Double any backslash that does not start a valid JSON escape (e.g. grep '\\*' in a string)."""
    return re.sub(r'\\(["\\/bfnrtu])|\\', lambda m: m.group(0) if m.group(1) else "\\\\", t)


def extract_json(text: str):
    """Last fenced ```json block, else the last outermost decodable {...} task object (lenient)."""
    text = text or ""
    dec = json.JSONDecoder(strict=False)

    def decode_at(src: str):
        for cand in (src, _fix_escapes(src)):
            try:
                return dec.raw_decode(cand)
            except Exception:
                pass
        return None, 0

    for cand in reversed(re.findall(r"```json\s*(.*?)\n```", text, re.S)):
        obj, _ = decode_at(cand.strip())
        if obj is not None:
            return obj
    best, i = None, 0
    while True:
        i = text.find("{", i)
        if i < 0:
            return best
        obj, end = decode_at(text[i:])
        if isinstance(obj, dict) and ("tasks" in obj or "slug" in obj):
            best = obj
            i += max(end, 1)  # skip nested objects of this one
        else:
            i += 1


# ----------------------------------------------------------------------------- budget
def usage_pct() -> tuple[float | None, str | None]:
    u = jload(USAGE_FILE, {})
    if not u or time.time() - u.get("sampled_at", 0) > 3 * 3600:
        return None, None
    sd = u.get("seven_day") or {}
    return sd.get("utilization"), sd.get("resets_at")


def ledger() -> list[dict]:
    p = STATE / "ledger.jsonl"
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def budget_status() -> dict:
    util, resets = usage_pct()
    week_start = time.time() - 7 * 86400
    if resets:
        week_start = dt.datetime.fromisoformat(resets).timestamp() - 7 * 86400
    rows = [r for r in ledger() if r["ts"] >= week_start]
    usd = sum(r.get("usd", 0) for r in rows)
    dpct = sum(r.get("dpct", 0) for r in rows if r.get("dpct") is not None)
    cal = [r for r in ledger() if r.get("dpct") is not None]
    usd_per_pct = (sum(r["usd"] for r in cal) / sum(r["dpct"] for r in cal)) if sum(r["dpct"] for r in cal) >= 2 else CFG["usd_per_pct_default"]
    # measured share from real utilization deltas; USD fallback only when the usage sample is stale
    # with parallel lanes the deltas overlap and count the same use more than once: then USD at a fixed rate
    share = dpct if util is not None else usd / usd_per_pct
    elapsed = min(1.0, max(0.0, (time.time() - week_start) / (7 * 86400)))
    rc = runtime_cfg()
    fixed_rate = boost(rc, "boost_usd_per_pct", None)
    if fixed_rate:
        share = usd / float(fixed_rate)
    cap = weekly_cap(rc)
    allowed = min(cap, cap * elapsed + float(boost(rc, "boost_headroom_pct", CFG["pace_headroom_pct"])))
    ok = share < allowed and (util is None or util < CFG["account_stop_pct"])
    burn = burn_active()
    lanes = int(boost(rc, "boost_lanes", 1))
    if burn:
        # pace line: from the account level at burn start to burn_target_pct at burn_until
        st = jload(STATE / "burn_start.json", None)
        if st is None and util is not None:
            st = {"ts": time.time(), "util": util}
            jsave(STATE / "burn_start.json", st)
        end = dt.datetime.fromisoformat(CFG["burn_until"]).timestamp()
        target = None
        if st and util is not None:
            frac = min(1.0, max(0.0, (time.time() - st["ts"]) / max(1.0, end - st["ts"])))
            target = st["util"] + (CFG["burn_target_pct"] - st["util"]) * frac
        allowed = 100.0
        ok = util is not None and util < CFG["burn_stop_pct"]
        if target is None or util is None:
            lanes = rc.get("lanes_min", CFG["lanes_min"])
        elif util >= target + 6:
            lanes = rc.get("lanes_min", CFG["lanes_min"])
        elif util >= target + 2:
            lanes = max(rc.get("lanes_min", CFG["lanes_min"]), rc.get("lanes_max", CFG["lanes_max"]) // 2)
        else:
            lanes = rc.get("lanes_max", CFG["lanes_max"])
    return {"ok": ok, "burn": burn, "lanes": lanes, "share": round(share, 2), "allowed": round(allowed, 2), "account": util,
            "usd_week": round(usd, 2), "usd_per_pct": round(usd_per_pct, 2), "stale_usage": util is None}


# ----------------------------------------------------------------------------- agents
def agent(role: str, prompt: str, cwd: Path, tools: str, max_turns: int, task: str) -> str:
    model = (CFG["burn_models"] if burn_active() else CFG["models"])[role]
    u0, _ = usage_pct()
    t0 = time.time()
    # the prompt goes through stdin: a long one is refused as an argument (E2BIG, 2026-12-31)
    cmd = ["claude", "-p", "--model", model, "--effort", CFG["effort"], "--max-turns", str(max_turns),
           "--output-format", "json", "--allowedTools", *[t.strip() for t in tools.split(",") if t.strip()]]
    try:
        p = subprocess.run(cmd, cwd=cwd, input=prompt, capture_output=True, text=True, timeout=3 * 3600,
                           env={**os.environ, **lane_env()})
        out = p.stdout
        if not out.strip():
            log(f"  agent {role} produced no output, rc={p.returncode}: {p.stderr[:500]}")
            raise RuntimeError("agent call failed")
    except subprocess.TimeoutExpired:
        out = ""
    r = jload_str(out)
    u1, _ = usage_pct()
    dpct = (u1 - u0) if (u0 is not None and u1 is not None and u1 >= u0) else None
    rec = {"ts": time.time(), "role": role, "model": model, "task": task, "usd": r.get("total_cost_usd", 0) or 0,
           "turns": r.get("num_turns"), "err": r.get("is_error"), "secs": round(time.time() - t0), "dpct": dpct}
    with HIST_LOCK, open(STATE / "ledger.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    log(f"  agent {role}/{model} turns={rec['turns']} usd={rec['usd']:.2f} dpct={dpct} err={rec['err']}")
    return r.get("result", "") or ""


def jload_str(s: str) -> dict:
    try:
        return json.loads(s)
    except Exception:
        return {}


def prompt(name: str, **kw) -> str:
    text = (D / "prompts" / f"{name}.md").read_text()
    common = (D / "prompts" / "_rules.md").read_text()
    for k, v in kw.items():
        text = text.replace("{{" + k + "}}", v if isinstance(v, str) else json.dumps(v, indent=1, ensure_ascii=False))
    return common + "\n\n" + text


# ----------------------------------------------------------------------------- git / gates
def covered_on_main() -> int:
    rc, out = sh("python3 tools/trace/matrix.py --json")
    try:
        return json.loads(out)["covered"]
    except Exception:
        return 0


_gate_cv = threading.Condition()
_gate_busy = [0]
_gate_far = [False]


def gate_slots() -> int:
    return int(runtime_cfg().get("gate_slots", 6))


def gates(wt: Path) -> tuple[bool, str]:
    """One run at a time on the second server, and ``gate_slots`` runs here (CPU: 8 cores, shared with other projects)."""
    with _gate_cv:
        _gate_cv.wait_for(lambda: not _gate_far[0] or _gate_busy[0] < gate_slots(), timeout=7200)
        far = bool(runtime_cfg().get("gates_host")) and not _gate_far[0]
        if far:
            _gate_far[0] = True
        else:
            _gate_busy[0] += 1
    try:
        with GIT_LOCK:  # after the wait: a branch older than main fails for what others merged meanwhile (coverage)
            sh("git fetch -q origin", cwd=wt)
            if sh("git rebase -q origin/main", cwd=wt)[0]:
                sh("git rebase --abort", cwd=wt)
        return _gates(wt, far)
    finally:
        with _gate_cv:
            if far:
                _gate_far[0] = False
            else:
                _gate_busy[0] -= 1
            _gate_cv.notify_all()


def far_gates(wt: Path) -> tuple[int, str] | None:
    """The same gates.sh on the second server (#724). None when that server could not run them: then they run here."""
    host = runtime_cfg()["gates_host"]
    _, head = sh("git rev-parse HEAD", cwd=wt)
    _, base = sh("git rev-parse origin/main", cwd=wt)
    head, base = head.strip(), base.strip()
    rc, out = sh(f"git push -q -f {host}:biohackit {head}:refs/gates/{wt.name} {base}:refs/gates/base", cwd=wt, timeout=600)
    if rc:
        log(f"  gates of {wt.name}: second server not reachable, running here")
        return None
    for _ in range(2):  # a run that was cut off says nothing on the code: once more
        rc, out = sh(f"ssh {host} ./run-gates.sh {head} {base} {covered_on_main()}", cwd=wt, timeout=3 * 3600)
        whole = ("GATES PASSED" in out or "GATES FAILED" in out) and re.search(r"\d+ passed.* in [\d.]+s", out)
        if whole:
            break
    if not whole:
        log(f"  gates of {wt.name}: no outcome from the second server (exit {rc}), running here")
        return None
    return rc, out


def _gates(wt: Path, far: bool = False) -> tuple[bool, str]:
    started = time.time()
    try:
        done = far_gates(wt) if far else None
        rc, out = done or sh("bash tools/autodev2/gates.sh origin/main", cwd=wt, timeout=4 * 3600, env={"BASE_COVERED": str(covered_on_main())})
    except subprocess.TimeoutExpired:
        return False, "gates timed out (host busy); rerun them"
    log(f"  gates {'passed' if rc == 0 else 'FAILED'} for {wt.name} in {round((time.time() - started) / 60)} min{' on the second server' if done else ''}")
    tail = "\n".join(out.splitlines()[-120:])
    if rc == 0 and not sh("git status --porcelain --untracked-files=no", cwd=wt)[1].strip():
        GATED[str(wt)] = sh("git rev-parse HEAD^{tree}", cwd=wt)[1].strip()
    return rc == 0, tail


def already_gated(wt: Path) -> bool:
    """The files are those that passed the gates, apart from automatic logs."""
    tree = GATED.get(str(wt))
    if not tree:
        return False
    rc, names = sh(f"git diff --name-only {tree} HEAD", cwd=wt)
    return rc == 0 and all(n.startswith(LOGS) for n in names.split())


def make_worktree(slug: str) -> Path:
    wt = WT_BASE / slug
    with GIT_LOCK:
        sh("git fetch -q origin")
        if wt.exists():
            sh(f"git worktree remove --force {wt}")
        sh(f"git branch -D autodev/{slug}")
        rc, out = sh(f"git worktree add -q -b autodev/{slug} {wt} origin/main")
    if rc:
        raise RuntimeError(out)
    # Q34: each worktree gets its own frontend/node_modules from the lockfile (pnpm hardlinks from
    # its store, ~3 s), so lanes never share or break one install and new dev dependencies are present.
    rc_fe, _ = sh("pnpm --dir frontend install --frozen-lockfile --prefer-offline", cwd=wt)
    links = ("backend/.venv",) if rc_fe == 0 else ("backend/.venv", "frontend/node_modules")
    for rel in links:
        if (ROOT / rel).exists() and not (wt / rel).exists():
            (wt / rel).symlink_to(ROOT / rel)
    return wt


def drop_worktree(slug: str) -> None:
    GATED.pop(str(WT_BASE / slug), None)
    with GIT_LOCK:
        sh(f"git worktree remove --force {WT_BASE / slug}")
        sh(f"git branch -D autodev/{slug}")


def diff_of(wt: Path) -> str:
    _, d = sh("git diff --stat origin/main...HEAD && git diff origin/main...HEAD", cwd=wt)
    return d[:120_000]


def merge(wt: Path, task: dict) -> tuple[bool, str]:
    out = ""
    for attempt in range(6):
        with GIT_LOCK:
            sh("git checkout -q -- .", cwd=wt)  # drop edits that are not part of the squashed commit
            sh("git fetch -q origin", cwd=wt)
            rc, out = sh("git rebase -q origin/main", cwd=wt)
            if rc:
                sh("git rebase --abort", cwd=wt)
                return False, "rebase conflict: " + out[-2000:]
            _, gated = sh("git rev-parse origin/main", cwd=wt)
        ok, g = (True, "") if already_gated(wt) else gates(wt)  # long; runs in parallel with other lanes
        if not ok:
            return False, "gates failed after rebase:\n" + g
        with GIT_LOCK:
            sh("git fetch -q origin", cwd=wt)
            _, cur = sh("git rev-parse origin/main", cwd=wt)
            if cur.strip() != gated.strip():
                continue  # main moved while gating: rebase and gate again
            rc, out = sh("git push -q origin HEAD:main", cwd=wt)
        if rc == 0:
            sync()
            return True, "merged"
        time.sleep(20)
    return False, "push failed or main kept moving: " + out[-1000:]


# ----------------------------------------------------------------------------- graph
def plan(history: list[dict], in_flight: list[dict] | None = None, k: int = 1, kind: str = "code") -> list[dict]:
    sync()
    _, matrix = sh("python3 tools/trace/matrix.py")
    ok_main, gate_tail = gates_on_main()
    ctx = {
        "matrix": matrix.strip(),
        "main_gates": "PASS" if ok_main else "FAIL\n" + gate_tail[-4000:],
        "staging_deploy_log_tail": sh("grep -E 'deploy|ERR|error' /var/log/biohackit-staging.log | tail -12")[1][-2500:],
        "open_changes": sorted(p.name for p in (ROOT / "openspec/changes").iterdir() if p.is_dir() and p.name != "archive"),
        "recent_tasks": [{k: (str(v)[:400]) for k, v in h.items()} for h in history[-20:]],
        "in_flight_parallel_lanes": [{k: t.get(k) for k in ("slug", "title", "change", "module", "tasks", "files")}
                                     for t in (in_flight or [])],
        "how_many": k,
        "kind_wanted": kind,
    }
    out = agent("planner", prompt("planner", context=ctx), ROOT, READ_TOOLS, 60 + 6 * k, "plan")
    j = extract_json(out)
    # a batch is {"tasks": [{...}, ...]}; a single task also has a "tasks" field (tasks.md ids, strings)
    is_batch = isinstance(j, dict) and not j.get("slug") and isinstance(j.get("tasks"), list)
    items = j["tasks"] if is_batch else ([j] if isinstance(j, dict) else (j if isinstance(j, list) else []))
    items = [t for t in items if isinstance(t, dict) and t.get("slug")][:k]
    if not items:
        log(f"planner returned no task JSON (parsed={type(j).__name__} keys={list(j)[:6] if isinstance(j, dict) else '-'} k={k} len={len(out or '')}): " + (out or "<empty>")[-300:].replace("\n", " "))
        (STATE / "last-planner-fail.txt").write_text(out or "")
        return []
    busy = {x["slug"] for x in (in_flight or [])}
    for t in items:
        t["slug"] = re.sub(r"[^a-z0-9-]+", "-", t["slug"].lower())[:50].strip("-") or "task"
        base, n = t["slug"], 2
        while t["slug"] in busy or (WT_BASE / t["slug"]).exists():
            t["slug"] = f"{base[:46]}-{n}"
            n += 1
        busy.add(t["slug"])
        t["kind"] = kind
    return items


_main_gate_cache: dict = {}


def last_real_commit() -> str:
    """The newest commit of main that changed more than automatic logs (those carry [skip ci] or no code)."""
    _, out = sh("git log -30 --format=%H")
    for sha in out.split():
        _, names = sh(f"git show --name-only --format= {sha}")
        if any(n and not n.startswith(LOGS) for n in names.splitlines()):
            return sha
    return out.split()[0]


def ci_passed(sha: str) -> bool:
    """True only when the CI of GitHub passed on this commit or a later one; while it still runs, the last finished run counts."""
    try:
        with urllib.request.urlopen(f"{CI_RUNS}?branch=main&per_page=15", timeout=30) as answer:
            runs = json.load(answer).get("workflow_runs", [])
    except (OSError, ValueError):
        return False
    known = {r["head_sha"] for r in runs}
    _, newer = sh(f"git log --format=%H {sha}~1..HEAD")
    if not known & set(newer.split()):
        return False  # GitHub does not know this commit
    finished = [r for r in runs if r.get("status") == "completed" and r.get("conclusion") in ("success", "failure", "timed_out")]
    _main_gate_cache["final"] = bool(finished) and finished[0]["head_sha"] in newer.split()
    return bool(finished) and finished[0]["conclusion"] == "success"


def gates_on_main() -> tuple[bool, str]:
    head = last_real_commit()
    if _main_gate_cache.get("head") == head and _main_gate_cache.get("final", True):
        return _main_gate_cache["ok"], _main_gate_cache["tail"]
    if ci_passed(head):
        _main_gate_cache.update(head=head, ok=True, tail="")
        log(f"main {head[:7]}: CI of GitHub passed")
    elif time.time() - _main_gate_cache.get("ts", 0) > 1200:
        _main_gate_cache["ts"] = time.time()
        wt = make_worktree("main-check")
        ok, tail = gates(wt)
        drop_worktree("main-check")
        _main_gate_cache.update(head=head, ok=ok, tail=tail, final=True)
        log(f"main {head[:7]}: local gates {'passed' if ok else 'FAILED'}")
    return _main_gate_cache["ok"], _main_gate_cache["tail"]


def review(wt: Path, task: dict) -> list[dict]:
    diff = diff_of(wt)
    lenses = ["correctness-spec", "science-security"]
    if task.get("frontend"):
        lenses.append("a11y-frontend")
    with cf.ThreadPoolExecutor(len(lenses)) as ex:
        futs = {ex.submit(agent, "reviewer", prompt("reviewer", lens=lens, task=task, diff=diff), wt, READ_TOOLS, 25,
                          task["slug"]): lens for lens in lenses}
        findings = []
        for f in cf.as_completed(futs):
            j = extract_json(f.result()) or {}
            for x in j.get("findings", []):
                x["lens"] = futs[f]
                findings.append(x)
    findings = [f for f in findings if f.get("severity") in ("critical", "high", "medium")]
    if not findings:
        return []
    out = agent("verifier", prompt("verifier", task=task, findings=findings), wt, VERIFY_TOOLS, 30, task["slug"])
    j = extract_json(out) or {}
    return [f for f in j.get("verdicts", []) if f.get("confirmed")]


def run_task(task: dict) -> dict:
    slug = task["slug"]
    log(f"TASK {slug}: {task.get('title')}")
    adopted = bool(task.pop("adopt", False)) and (WT_BASE / slug).exists()  # started before a restart: its commits are there
    wt = WT_BASE / slug if adopted else make_worktree(slug)
    if adopted:
        sh("git add -A && git commit -qm 'autodev: wip' || true", cwd=wt)
        log(f"  {slug}: taken up again after the restart")
    _, base = sh("git merge-base HEAD origin/main" if adopted else "git rev-parse HEAD", cwd=wt)
    base = base.strip()
    result = {"slug": slug, "title": task.get("title"), "change": task.get("change"), "start": now().isoformat()}
    feedback, confirmed, ok, tail = "", [], False, ""
    try:
        for rnd in range(CFG["max_review_rounds"] + 1):
            for g in range(CFG["max_gate_rounds"]):
                if not (adopted and rnd == 0 and g == 0):
                    agent("implementer", prompt("implementer", task=task, feedback=feedback or "none"), wt, WRITE_TOOLS, 80, slug)
                sh("git add -A && git commit -qm 'autodev: wip' || true", cwd=wt)  # never lose work
                ok, tail = gates(wt)
                base = sh("git merge-base HEAD origin/main", cwd=wt)[1].strip()  # gates() brought the branch to the present main
                if ok:
                    break
                feedback = "Deterministic gates FAILED. Fix all of these, then rerun bash tools/autodev2/gates.sh origin/main:\n" + tail
                log(f"  gates failed (round {g + 1})")
            if not ok:
                result.update(status="failed-gates", detail=tail[-3000:])
                return result
            confirmed = review(wt, task)
            log(f"  review round {rnd + 1}: {len(confirmed)} confirmed findings")
            if not confirmed:
                break
            feedback = "Adversarial review CONFIRMED these defects. Fix each one, adding a test where applicable:\n" + json.dumps(confirmed, indent=1)
        blocking = [c for c in confirmed if c.get("severity") in ("critical", "high")]
        if blocking:
            result.update(status="failed-review", detail=json.dumps(blocking)[:3000])
            file_ticket(f"[review] Blocking findings left on {slug}", json.dumps(blocking, indent=1))
            return result
        sh(f"git reset -q --soft {base}", cwd=wt)  # squash wip commits into one, on the original base
        msg = (f"{task.get('title', slug)}\n\n{task.get('summary', '')}\n\nChange: {task.get('change', '-')}"
               f"\n{task.get('refs', '')}\n\nautodev2 graph: planner -> implementer -> gates -> adversarial review -> verify\n\n"
               "Co-Authored-By: Claude <noreply@anthropic.com>")
        mf = STATE / f"msg-{slug}.txt"  # per task: lanes run in parallel
        mf.write_text(msg)
        sh(f"git commit -q -F {mf}", cwd=wt)
        ok, why = merge(wt, task)
        for _ in range(2):  # a parallel lane merged first: let the implementer rebase and resolve
            if ok or not why.startswith("rebase conflict"):
                break
            log(f"  rebase conflict on {slug}; implementer resolves")
            fb = ("Your branch conflicts with origin/main (other lanes merged first). Run `git fetch -q origin` and "
                  "`git rebase origin/main`, resolve every conflict keeping the intent of both sides (renumber your "
                  "migrations after the ones now on main, keep both sides of append-only docs, regenerate generated "
                  "files), `git add` and `git rebase --continue`, then run bash tools/autodev2/gates.sh origin/main "
                  "until it passes. Conflict output:\n" + why[-2500:])
            agent("implementer", prompt("implementer", task=task, feedback=fb), wt, WRITE_TOOLS, 60, slug)
            sh("git rebase --abort", cwd=wt)  # no-op if the agent finished the rebase
            sh("git add -A && git commit -qm 'autodev: wip' || true", cwd=wt)
            _, mb = sh("git merge-base HEAD origin/main", cwd=wt)
            sh(f"git reset -q --soft {mb.strip()}", cwd=wt)
            sh(f"git commit -q -F {mf}", cwd=wt)
            ok, why = merge(wt, task)
        mf.unlink(missing_ok=True)
        status = "merged" if ok else "failed-merge"
        if ok:  # a merge that only records questions did not do the task: say so, so the planner does not retry blindly
            _, names = sh("git diff --name-only HEAD~1 HEAD", cwd=wt)
            changed = [n for n in names.split() if n]
            if changed and all(n in ("docs/QUESTIONS.md", "docs/AUTODEV-LOG.md") for n in changed):
                status = "merged-questions-only"
        result.update(status=status, detail=why[-3000:])
        if ok and confirmed:
            file_ticket(f"[review] Residual medium findings on {slug}", json.dumps(confirmed, indent=1))
        return result
    finally:
        drop_worktree(slug)
        result["end"] = now().isoformat()


def file_ticket(title: str, body: str, labels: str = "autodev") -> None:
    with GIT_LOCK:
        _file_ticket(title, body, labels)


def _file_ticket(title: str, body: str, labels: str = "autodev") -> None:
    p = ROOT / "docs/tickets/outbox" / f"{int(time.time())}-{re.sub(r'[^a-z0-9]+', '-', title.lower())[:40]}.md"
    p.write_text(f"# {title}\n\nLabels: {labels}\n\n{body}\n")
    sh(f"git add {p} && git commit -qm 'ticket: {title[:60]}'")
    sync()


# ----------------------------------------------------------------------------- digest
def digest_due() -> bool:
    n = now()
    h, m = CFG["digest_hour"]
    return (n.hour, n.minute) >= (h, m) and not (ROOT / f"docs/digest/{n:%Y-%m-%d}.md").exists()


def write_digest(history: list[dict]) -> None:
    sync()
    n = now()
    since = (n - dt.timedelta(days=1)).timestamp()
    _, mx = sh("python3 tools/trace/matrix.py")
    _, commits = sh(f"git log --since=@{int(since)} --no-merges --format='- %h %s' origin/main | grep -v -E 'ledger|tickets:|digest' | head -60")
    day = [h for h in history if h.get("end", "") >= (n - dt.timedelta(days=1)).isoformat()]
    failed = [h for h in day if not str(h.get("status", "")).startswith("merged")]
    b = budget_status()
    qpath = ROOT / "docs/QUESTIONS.md"
    q_new = ""
    if qpath.exists():
        _, q_new = sh(f"git log --since=@{int(since)} -p --format= -- docs/QUESTIONS.md | grep -E '^\\+[^+]' | sed 's/^+//' | head -40")
    body = [f"# Daily digest {n:%Y-%m-%d}", "",
            f"**Traceability:** {mx.strip()}  ",
            f"**Tasks (24h):** {len(day)} run, {len(day) - len(failed)} merged, {len(failed)} failed  ",
            f"**Budget:** autodev share {b['share']}% of weekly limit (allowed now {b['allowed']}%, cap {weekly_cap(runtime_cfg())}%), account {b['account']}%, {b['usd_week']} USD-equiv this week  ",
            f"**Staging:** http://51.158.36.151:18800", "", "## Merged", commits.strip() or "- none", "",
            "## Failed / abandoned"] + [f"- `{h['slug']}` {h.get('status')}: {(h.get('detail') or '')[:300].replace(chr(10), ' ')}" for h in failed] + \
           ["" if failed else "- none", "", "## New questions and defaults taken (docs/QUESTIONS.md)", q_new.strip() or "- none", ""]
    text = "\n".join(body) + "\n"
    (ROOT / "docs/digest").mkdir(exist_ok=True)
    (ROOT / f"docs/digest/{n:%Y-%m-%d}.md").write_text(text)
    (ROOT / f"docs/tickets/outbox/digest-{n:%Y-%m-%d}.md").write_text(f"# Daily digest {n:%Y-%m-%d}\n\nLabels: digest\n\n" + "\n".join(body[2:]) + "\n")
    sh(f"git add docs/digest docs/tickets/outbox && git commit -qm 'digest {n:%Y-%m-%d}'")
    sync()
    log("digest written")


# ----------------------------------------------------------------------------- main loop
_q_lock = threading.Lock()


def reserve_question_ids(n: int = 25) -> str:
    """Disjoint question-number block per task, so parallel lanes never reuse a Q number."""
    with _q_lock:
        _, txt = sh("git show origin/main:docs/QUESTIONS.md")
        top = max([int(x) for x in re.findall(r"\*\*Q(\d+)\*\*", txt)] or [0])
        st = jload(STATE / "qblocks.json", {"next": 0})
        a = max(top + 1, st["next"])
        jsave(STATE / "qblocks.json", {"next": a + n})
        return f"Q{a}-Q{a + n - 1}"


def lane_task(task: dict, lane: int) -> dict:
    task["question_ids"] = reserve_question_ids()
    _tls.lane = None
    ensure_lane_db(lane)
    _tls.lane = lane
    try:
        return run_task(task)
    except Exception as e:  # a lane failure never kills the graph
        log(f"ERROR lane {lane} {task.get('slug')}: {type(e).__name__}: {e}")
        try:
            drop_worktree(task["slug"])
        except Exception:
            pass
        return {"slug": task.get("slug"), "title": task.get("title"), "change": task.get("change"),
                "status": "error", "detail": f"{type(e).__name__}: {e}", "end": now().isoformat()}


def ensure_lane_dbs(n: int) -> None:
    for lane in range(n + 1):
        ensure_lane_db(lane)


def ensure_lane_db(lane: int) -> None:
    url = os.environ.get("DATABASE_URL", "")
    if True:
        name = f"biohackit_lane{lane}"
        sh(f"backend/.venv/bin/python -c \"import psycopg,sys; c=psycopg.connect(sys.argv[1], autocommit=True); "
           f"c.execute('CREATE DATABASE {name}') if not c.execute('select 1 from pg_database where datname=%s',('{name}',)).fetchone() else None\" '{url}'")


def main() -> None:
    STATE.mkdir(exist_ok=True)
    WT_BASE.mkdir(exist_ok=True)
    hist_p = STATE / "history.json"
    history = jload(hist_p, [])
    log("orchestrator start (parallel lanes)")
    ensure_lane_dbs(CFG["lanes_max"])
    running: dict = {}  # future -> (lane, task)
    fails_in_row = 0
    ex = cf.ThreadPoolExecutor(100)
    for lane, task in enumerate(jload(STATE / "running.json", [])):  # what a restart interrupted
        log(f"LANE {lane} <- {task['slug']} [{task.get('kind', 'code')}] (interrupted by a restart)")
        running[ex.submit(lane_task, {**task, "adopt": True}, lane)] = (lane, task)
    while True:
        try:
            # collect finished lanes
            done = [f for f in running if f.done()]
            for f in done:
                lane, task = running.pop(f)
                res = f.result()
                with HIST_LOCK:
                    history.append(res)
                    jsave(hist_p, history[-500:])
                log(f"RESULT {res['slug']}: {res['status']} (lane {lane})")
                fails_in_row = 0 if res["status"].startswith("merged") else fails_in_row + 1
            if (D / "STOP").exists():
                log("STOP file present; not starting new tasks")
                time.sleep(300)
                continue
            if digest_due():
                with GIT_LOCK:
                    write_digest(history)
            b = budget_status()
            jsave(STATE / "budget.json", {**b, "running": len(running)})
            jsave(STATE / "running.json", [t for _, t in running.values()])
            if not b["ok"]:
                log(f"budget pause: {b}")
                time.sleep(900)
                continue
            if fails_in_row >= 6:
                log("6 failures in a row; cooling down 20 min")
                fails_in_row = 3
                time.sleep(1200)
                continue
            want = b["lanes"]
            rcfg = runtime_cfg()
            # analysis lanes (specs, scans, research, docs): no test runs while working, scaled with the pace
            want_a = (int(rcfg.get("analysis_lanes", 0)) * want) // max(1, rcfg.get("lanes_max", CFG["lanes_max"])) if b.get("burn") else 0
            n_code = sum(1 for _, t in running.values() if t.get("kind") != "analysis")
            n_an = len(running) - n_code
            kind, free = ("code", want - n_code) if want - n_code > 0 else ("analysis", want_a - n_an)
            if free > 0:
                k = max(1, min(int(rcfg.get("planner_batch", 5)), free))
                tasks = plan(history, [t for _, t in running.values()], k, kind)
                if not tasks:
                    fails_in_row += 1
                    time.sleep(120)
                    continue
                for task in tasks:
                    lane = min(set(range(100)) - {l for l, _ in running.values()})
                    log(f"LANE {lane} <- {task['slug']} [{kind}] ({len(running) + 1} running; code {want}, analysis {want_a})")
                    running[ex.submit(lane_task, dict(task), lane)] = (lane, task)
                jsave(STATE / "running.json", [t for _, t in running.values()])
                continue  # plan the next lanes right away
            cf.wait(list(running), timeout=120, return_when=cf.FIRST_COMPLETED)
        except Exception as e:  # keep the loop alive, never die silently
            log(f"ERROR {type(e).__name__}: {e}")
            time.sleep(300)


if __name__ == "__main__":
    if "--budget" in sys.argv:
        STATE.mkdir(exist_ok=True)
        print(json.dumps(budget_status(), indent=1))
    elif "--digest" in sys.argv:
        STATE.mkdir(exist_ok=True)
        write_digest(jload(STATE / "history.json", []))
    else:
        main()
