# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Headless Claude agents for the studio's own pipeline (page / Autopilot renders): a few `claude -p` at the same time.

In a Claude Code tab the console starts its planner / footage-check agents with its own Agent tool. The studio's automatic
pipeline has no console: when this PC's `claude` command is installed and logged in (the same login the Script Reaper's auto
mode and the Autopilot thumbnail check use - never a paid API key) it runs the SAME prompt files here, `parallel` at once.
No claude, or not logged in: available() is False and the callers keep the old way (Gemini).

  python -m studio.headless check      is headless Claude usable on this PC? (a FRESH tiny call, up to 90 s - the page's 6-h
                                       answer is renewed with it; "off" when RONA_HEADLESS=0)

An agent gets its prompt on stdin and answers on stdout - tools only when the caller names them (tools="Read" lets it LOOK at
images in its `cwd`; headless Claude cannot answer a permission question, so it reads files under cwd only). Its cwd is OUTSIDE
the repo (the temp folder by default): claude -p loads every CLAUDE.md from its cwd upwards, and the console's ~37 KB one starts
with a licence gate an agent without tools cannot pass. A Read agent's files go into a temp folder too (tempfile.mkdtemp()),
never a cwd under projects/.

TOKENS (2026-11-28, the token audit's S15): every run answers in claude's JSON (--output-format json) - the reply text is its
"result", exactly what the text output printed - and its token counts are kept. A run made for a video (counting(): the page /
Autopilot pipeline's planners and footage check, the assembly line's agents) adds them to that step of projects/<slug>/effort.json
(studio/effort.py's ledger), so the next savers can be measured; a run whose claude reports no count is counted as "not reported".
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, json, os, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TIMEOUT = 900                      # s per agent (a planner part / a footage batch takes 1-5 min)
PARALLEL = 3                       # agents at once: the member's Claude plan limits, not the PC, set this
_LOCK = threading.Lock()
_CTX = threading.local()           # .to: where this thread's runs count their tokens (counting()); .last: the last run's counts


def exe():
    """this PC's claude command (Windows: claude.exe or npm's claude.cmd, found on PATH) or None"""
    return shutil.which("claude")


def available(ask=True):
    """can the studio run Claude agents by itself? = `claude` is installed AND logged in. The answer is the Autopilot's
    "script_auto" (asked at most every 6 h, one tiny claude -p call); ask=False = that last answer only, never a call.
    RONA_HEADLESS=0 (.env / environment): never (the old Gemini way)."""
    from studio import netproxy
    if netproxy._get("RONA_HEADLESS") == "0" or not exe():
        return False
    try:
        from studio import autopilot as AP
        with _LOCK:
            return bool(AP._scripts_auto(AP.state(), ask=ask))
    except (Exception, SystemExit):
        return False


class AgentTimeout(RuntimeError):
    """a headless agent that did not answer in time (its whole process tree was stopped first)"""


def _kill_tree(p):
    """stop an agent AND its children: npm's claude.cmd is cmd.exe -> node, and killing cmd.exe alone leaves node running with the
    pipes open - communicate() then waits for node forever, and a cancelled job leaves it behind"""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, timeout=30, creationflags=0x08000000)
        else:
            import signal
            os.killpg(p.pid, signal.SIGKILL)             # start_new_session: the agent leads its own process group
    except Exception:                                    # already gone / no taskkill: the plain kill below still runs
        pass
    try:
        p.kill()
    except Exception:
        pass


def _n(v):
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else None


def _usage(d):
    """the token counts of ONE claude -p result object -> {"tok_in", "tok_read", "tok_write", "tok_out", "tokens"} - its modelUsage
    summed over the models when it has one (every model the run called), else its usage - or None when it reports no count"""
    rows = [m for m in (d.get("modelUsage") or {}).values() if isinstance(m, dict)] if isinstance(d.get("modelUsage"), dict) else []
    keys = (("tok_in", "inputTokens", "input_tokens"), ("tok_read", "cacheReadInputTokens", "cache_read_input_tokens"),
            ("tok_write", "cacheCreationInputTokens", "cache_creation_input_tokens"), ("tok_out", "outputTokens", "output_tokens"))
    for src in ([rows] if rows else []) + ([[d["usage"]]] if isinstance(d.get("usage"), dict) else []):
        u = {k: sum(_n(r.get(a, r.get(b))) or 0 for r in src) for k, a, b in keys}
        if any(_n(r.get(a, r.get(b))) is not None for r in src for _k, a, b in keys):
            u["tokens"] = sum(u.values())
            return u
    return None


def reply(out):
    """claude -p --output-format json's stdout -> (the reply text, the run's token counts or None). The text is the result object's
    "result" - what the text output printed. Anything that is not that object (a stand-in claude, a crash message, a reply that is
    itself a JSON list) is the reply as it is, with no counts"""
    s = (out or "").strip()
    tries = [s] if s.startswith(("{", "[")) else []
    last = next((x.strip() for x in reversed(s.splitlines()) if x.strip()), "")
    if last != s and last.startswith("{") and '"type"' in last and '"result"' in last:
        tries.append(last)                               # (a line printed before claude's one-line JSON: that line is the answer)
    for t in tries:
        try:
            d = json.loads(t)
        except ValueError:
            continue
        if isinstance(d, list):                          # (--verbose prints every message: the result object is the last one)
            d = next((x for x in reversed(d) if isinstance(x, dict) and x.get("type") == "result"), None)
        if isinstance(d, dict) and d.get("type") == "result":
            text = d.get("result") if isinstance(d.get("result"), str) else ""
            if not text and d.get("subtype") not in (None, "success"):
                text = f"claude stopped ({d.get('subtype')})"   # (the text output's own words for it: an error, never a reply)
            return text, _usage(d)
    return out or "", None


@contextlib.contextmanager
def counting(slug, step, root=None, part=None):
    """the headless runs THIS thread starts (run(), and run_many()'s agents for it) add their tokens to step `step` of
    projects/<slug>/effort.json (studio/effort.py ledger; root: the project's folder as the caller reaches it)"""
    old = getattr(_CTX, "to", None)
    _CTX.to = {"slug": slug, "step": step, "root": root, "part": part}
    try:
        yield
    finally:
        _CTX.to = old


def _count(to, use, model, secs):
    """one run's tokens -> its step in the video's effort.json - never raises, never stops a run"""
    if not isinstance(to, dict) or not to.get("slug") or not to.get("step"):
        return
    try:
        from studio import effort as EF
        EF.ledger(to["slug"], to["step"], to.get("root"), do="tokens", part=to.get("part"), model=model, secs=round(secs),
                  tok_runs=1, **(use or {"tok_unread": 1}))
    except Exception:                                    # noqa: BLE001
        pass


def run(prompt, cwd=None, tools="", model="sonnet", timeout=TIMEOUT, system=None, count=None):
    """ONE headless agent: its reply text. Raises RuntimeError with claude's own words when it fails or says nothing, AgentTimeout
    after `timeout` s (its process tree stopped). cwd: the temp folder unless given - never the repo (see the module docstring).
    Its tokens count to `count` ({"slug", "step", "root"?, "part"?}), else to this thread's counting() - a failed run's too"""
    _CTX.last = None
    x = exe()
    if not x:
        raise RuntimeError("Claude Code is not installed on this PC")
    to = count or getattr(_CTX, "to", None)
    args = [x, "-p", "--model", model, "--no-session-persistence", "--output-format", "json", "--tools", tools]
    if tools:
        args += ["--allowedTools", tools]
    if system:
        args += ["--system-prompt", system]
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}  # the member's login
    t0 = time.time()
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                         errors="replace", cwd=cwd or tempfile.gettempdir(), env=env,
                         creationflags=0x08000000 if os.name == "nt" else 0, start_new_session=os.name != "nt")
    try:
        out, err = p.communicate(prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(p)
        try:
            p.communicate(timeout=15)
        except Exception:                                # a grandchild still holds a pipe: close our ends, never hang here
            for f in (p.stdout, p.stderr):
                try:
                    f.close()
                except Exception:
                    pass
        _count(to, None, model, time.time() - t0)        # (it ran: its tokens are not reported)
        raise AgentTimeout(f"claude did not answer within {timeout} s - stopped")
    text, use = reply(out)
    _CTX.last = use
    _count(to, use, model, time.time() - t0)
    if p.returncode != 0 or not (text or "").strip():
        raise RuntimeError(((err or text) or f"claude stopped (exit {p.returncode})").strip()[:300])
    return text


def run_many(jobs, parallel=PARALLEL, log=print):
    """jobs = [{"name", "prompt", "cwd"?, "tools"?, "model"?, "timeout"?, "count"?}] -> {name: reply text | the Exception},
    `parallel` at once. One agent failing never stops the others (the caller decides what a missing part means). Each agent's
    tokens count to its job's "count", else to the caller's counting() (its worker threads carry it)."""
    to = getattr(_CTX, "to", None)

    def one(j):
        t0 = time.time()
        _CTX.to, _CTX.last = j.get("count") or to, None
        try:
            out = run(j["prompt"], j.get("cwd"), j.get("tools", ""), j.get("model", "sonnet"), j.get("timeout", TIMEOUT))
            u = getattr(_CTX, "last", None)
            log(f"[agents] {j['name']}: done in {time.time() - t0:.0f} s" + (f", {u['tokens']:,} tokens" if u else ""))
            return out
        except Exception as e:                       # subprocess.TimeoutExpired too
            log(f"[agents] {j['name']}: FAILED after {time.time() - t0:.0f} s - {str(e)[:200]}")
            return e
        finally:
            _CTX.to = None                           # (a pool thread runs the next job: never this one's step)
    with ThreadPoolExecutor(max_workers=max(1, min(parallel, len(jobs) or 1))) as ex:
        return dict(zip([j["name"] for j in jobs], ex.map(one, jobs)))


def check():
    """the plain-word answer of `python -m studio.headless check` - a FRESH call (the page's 6-h answer is renewed by it)"""
    from studio import netproxy
    if netproxy._get("RONA_HEADLESS") == "0":
        return "off (RONA_HEADLESS=0 in .env - the studio plans and checks footage with Gemini)"
    if not exe():
        return "Claude Code is not installed on this PC"
    from studio import autopilot as AP
    with _LOCK:
        ok = bool(AP._scripts_auto({}, ask=True))        # {} = no cached answer: one tiny claude call now, saved for the page
    return "ready" if ok else "not logged in (run `claude` once and log in)"


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if a[:1] == ["check"]:
        print("headless Claude:", check())
    else:
        print(__doc__)
