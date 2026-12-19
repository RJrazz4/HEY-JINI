#!/usr/bin/env python3
"""timeline-studio native MCP server (stdio, stdlib only — no extra deps).

Implements the MCP JSON-RPC 2.0 protocol manually over newline-delimited
stdio (Content-Length framing also accepted and mirrored). Wires to the
existing pipeline:
  - timeline_create_episode -> writes episodes/<slug>/timeline.json
    (validated against the same rules as pipeline/schema.py)
  - timeline_render_episode -> subprocess [python -m pipeline.run_episode
    episodes/<slug>]  (audio master -> Remotion chunks -> grade/mux -> QA)
  - timeline_run_qa         -> subprocess [python -m pipeline.self_review
    <final.mp4> episodes/<slug>]  (6-gate review -> out/qa_report.json)
  - timeline_list_episodes  -> scans episodes/*/timeline.json

Safety:
  - slug allowlist regex; every path resolved and required to stay inside
    episodes/ (create/list/qa/render target) — no traversal, no symlink escape.
  - clip/vo names allowlisted (clips/<name>.mp4, bare audio filename).
  - destructive overwrite (existing timeline.json, existing rendered final)
    requires confirm=true.
  - subprocess always arg arrays, shell=False — no shell injection.
  - every tool call appended to logs/mcp_audit.jsonl (no script text logged).
  - stdout carries protocol messages only; diagnostics go to stderr.

Known legacy wiring (pipeline/run_episode.py, unchanged): final output is
hardcoded to out/demo_radcliffe.mp4 and render chunks are cached in the
shared out/part_*.mp4 files. Rendering a different slug while those cached
parts exist can reuse stale chunks — the render tool warns about this and
requires confirm=true in that case.
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EPISODES_DIR = ROOT / "episodes"
OUT_DIR = ROOT / "out"
AUDIT_LOG = ROOT / "logs" / "mcp_audit.jsonl"
SERVER_NAME = "timeline-studio"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL = "2024-11-05"

SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
CLIP_RE = re.compile(r"^clips/[A-Za-z0-9][A-Za-z0-9._-]*\.mp4$")
VO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.(mp3|wav|m4a)$")
SFX_KINDS = {"boom", "impact", "stamp", "match", "riser"}


class ToolError(Exception):
    """Tool-level failure: returned to the client as isError content."""


def log(*args):
    print(f"[{SERVER_NAME}]", *args, file=sys.stderr, flush=True)


def audit(tool, slug, ok, detail=""):
    try:
        AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "tool": tool,
            "slug": slug,
            "ok": ok,
            "detail": str(detail)[:500],
        }
        with AUDIT_LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError as exc:  # audit must never break the protocol
        log("audit log write failed:", exc)


def pipeline_python():
    """Prefer the project venv (pydantic/PIL/numpy live there)."""
    venv = ROOT / ".venv" / "bin" / "python"
    return str(venv) if venv.exists() else sys.executable


def episode_dir(slug):
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        raise ToolError(
            f"invalid slug {slug!r}: must match {SLUG_RE.pattern} "
            "(lowercase letters, digits, hyphens; e.g. 1947-radcliffe)"
        )
    ep = (EPISODES_DIR / slug).resolve()
    if ep.parent != EPISODES_DIR.resolve():
        raise ToolError(f"slug {slug!r} resolves outside episodes/ — refused")
    return ep


def require_episode(slug):
    ep = episode_dir(slug)
    if not (ep / "timeline.json").is_file():
        raise ToolError(
            f"episode {slug!r} not found (no episodes/{slug}/timeline.json); "
            "create it with timeline_create_episode first"
        )
    return ep


def final_candidates(slug, ep):
    """Where a rendered final may live, most specific first.

    pipeline/run_episode.py hardcodes out/demo_radcliffe.mp4, so that path
    is only attributed to the legacy 1947-radcliffe episode.
    """
    cands = [ep / "final.mp4", OUT_DIR / f"{slug}.mp4"]
    if slug == "1947-radcliffe":
        cands.append(OUT_DIR / "demo_radcliffe.mp4")
    return cands


def find_final(slug, ep):
    for cand in final_candidates(slug, ep):
        if cand.is_file() and cand.stat().st_size > 0:
            return cand
    return None


def rel(path):
    try:
        return str(Path(path).relative_to(ROOT))
    except ValueError:
        return str(path)


def run_pipeline(argv, timeout_s):
    """Arg-array subprocess, shell=False, cwd pinned to the studio root
    (pipeline modules use root-relative paths like out/ and config/)."""
    started = time.monotonic()
    try:
        proc = subprocess.run(
            argv, cwd=str(ROOT), shell=False, capture_output=True,
            text=True, timeout=timeout_s,
        )
    except subprocess.TimeoutExpired as exc:
        raise ToolError(
            f"pipeline timed out after {timeout_s}s: {' '.join(argv)}\n"
            f"stdout tail: {(exc.stdout or '')[-2000:]}\n"
            f"stderr tail: {(exc.stderr or '')[-2000:]}"
        )
    return {
        "argv": argv,
        "returncode": proc.returncode,
        "elapsed_s": round(time.monotonic() - started, 1),
        "stdout_tail": proc.stdout[-4000:],
        "stderr_tail": proc.stderr[-2000:],
    }


# --------------------------------------------------------------------------
# Tool implementations
# --------------------------------------------------------------------------

def _num(value, field, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ToolError(f"{field} must be a number, got {value!r}")
    if lo is not None and value < lo:
        raise ToolError(f"{field} must be >= {lo}, got {value}")
    if hi is not None and value > hi:
        raise ToolError(f"{field} must be <= {hi}, got {value}")
    return float(value)


def _validate_beats(script_beats, duration_s):
    """Mirror pipeline/schema.py Beat/Timeline rules (stdlib re-check so the
    server itself needs no pydantic; the pipeline re-validates on render)."""
    if not isinstance(script_beats, list) or not script_beats:
        raise ToolError("script_beats must be a non-empty list of beat objects")
    if len(script_beats) > 60:
        raise ToolError(f"script_beats has {len(script_beats)} beats; max 60")
    beats = []
    for i, raw in enumerate(script_beats):
        if not isinstance(raw, dict):
            raise ToolError(f"script_beats[{i}] must be an object")
        unknown = set(raw) - {"start", "end", "duration", "line1", "line2", "clip", "map"}
        if unknown:
            raise ToolError(f"script_beats[{i}] unknown keys: {sorted(unknown)}")
        line1, line2 = raw.get("line1", ""), raw.get("line2", "")
        if not isinstance(line1, str) or not isinstance(line2, str) or not (line1 + line2).strip():
            raise ToolError(f"script_beats[{i}] needs line1/line2 hook text")
        words = len((line1 + " " + line2).split())
        if words > 6:
            raise ToolError(f"script_beats[{i}] hook >6 words ({words}): {line1} {line2}")
        clip = raw.get("clip", f"clips/clip{i:02d}.mp4")
        if not isinstance(clip, str) or not CLIP_RE.match(clip):
            raise ToolError(
                f"script_beats[{i}].clip {clip!r} not allowlisted: "
                "must be clips/<name>.mp4 (real clips in public/clips/)"
            )
        beat = {"line1": line1, "line2": line2, "clip": clip,
                "map": bool(raw.get("map", False))}
        if "start" in raw or "end" in raw:
            if "start" not in raw or "end" not in raw:
                raise ToolError(f"script_beats[{i}]: give both start and end, or neither")
            beat["start"] = _num(raw["start"], f"script_beats[{i}].start", lo=0)
            beat["end"] = _num(raw["end"], f"script_beats[{i}].end", lo=0)
        elif "duration" in raw:
            beat["_duration"] = _num(raw["duration"], f"script_beats[{i}].duration", lo=0.1, hi=10)
        beats.append(beat)
    # Fill missing timings: sequential, explicit duration or even share of
    # the remaining timeline.
    timed = [b for b in beats if "start" in b]
    if timed and len(timed) != len(beats):
        raise ToolError("script_beats: either all beats carry start/end or none do")
    if not timed:
        fixed = sum(b.get("_duration", 0) for b in beats)
        flex = [b for b in beats if "_duration" not in b]
        share = (duration_s - fixed) / len(flex) if flex else 0
        if flex and share <= 0:
            raise ToolError("beat durations already exceed duration_s")
        t = 0.0
        for b in beats:
            d = b.pop("_duration", share)
            b["start"], b["end"] = round(t, 3), round(t + d, 3)
            t += d
    for i, b in enumerate(beats):
        if b["end"] <= b["start"]:
            raise ToolError(f"script_beats[{i}] end<=start ({b['start']}..{b['end']})")
    if abs(beats[-1]["end"] - duration_s) >= 0.6:
        raise ToolError(
            f"last beat ends at {beats[-1]['end']}s but duration_s={duration_s} "
            "(schema.py requires |diff| < 0.6)"
        )
    avg = sum(b["end"] - b["start"] for b in beats) / len(beats)
    if avg > 4.0:
        raise ToolError(f"avg beat {avg:.2f}s > 4.0s (schema.py cut-velocity rule)")
    ordered = [{"start": b["start"], "end": b["end"], "line1": b["line1"],
                "line2": b["line2"], "clip": b["clip"], "map": b["map"]} for b in beats]
    return ordered


def tool_create_episode(args):
    slug = args.get("slug")
    ep = episode_dir(slug)
    config = args.get("config") or {}
    if not isinstance(config, dict):
        raise ToolError("config must be an object")
    unknown = set(config) - {"duration_s", "fps", "width", "height", "vo",
                             "silence_drop_at", "sfx"}
    if unknown:
        raise ToolError(f"config unknown keys: {sorted(unknown)}")
    brand = {}
    brand_path = ROOT / "config" / "brand_dna.json"
    if brand_path.is_file():
        try:
            brand = json.loads(brand_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            brand = {}
    duration_s = _num(config.get("duration_s", brand.get("target_duration_s", 47.0)),
                      "config.duration_s", lo=5, hi=120)
    vo = config.get("vo", "vo.mp3")
    if not isinstance(vo, str) or not VO_RE.match(vo):
        raise ToolError(f"config.vo {vo!r} not allowlisted: bare audio filename like vo.mp3")
    sfx = config.get("sfx", [])
    if not isinstance(sfx, list):
        raise ToolError("config.sfx must be a list of {at, kind, gain_db}")
    clean_sfx = []
    for i, cue in enumerate(sfx):
        if not isinstance(cue, dict) or set(cue) - {"at", "kind", "gain_db"}:
            raise ToolError(f"config.sfx[{i}] must be {{at, kind, gain_db}}")
        if cue.get("kind") not in SFX_KINDS:
            raise ToolError(f"config.sfx[{i}].kind must be one of {sorted(SFX_KINDS)}")
        clean_sfx.append({
            "at": _num(cue.get("at"), f"config.sfx[{i}].at", lo=0, hi=duration_s),
            "kind": cue["kind"],
            "gain_db": _num(cue.get("gain_db", -18.0), f"config.sfx[{i}].gain_db", lo=-60, hi=0),
        })
    timeline = {
        "slug": slug,
        "duration_s": duration_s,
        "fps": int(_num(config.get("fps", brand.get("fps", 30)), "config.fps", lo=1, hi=60)),
        "width": int(_num(config.get("width", brand.get("width", 1080)), "config.width", lo=16, hi=4320)),
        "height": int(_num(config.get("height", brand.get("height", 1920)), "config.height", lo=16, hi=4320)),
        "vo": vo,
        "silence_drop_at": _num(config.get("silence_drop_at", round(duration_s * 0.57, 1)),
                                "config.silence_drop_at", lo=0, hi=duration_s),
        "beats": _validate_beats(args.get("script_beats"), duration_s),
        "sfx": clean_sfx,
    }
    target = ep / "timeline.json"
    if target.exists() and args.get("confirm") is not True:
        raise ToolError(
            f"episodes/{slug}/timeline.json already exists — refusing to "
            "overwrite. Re-call with confirm=true to replace it."
        )
    ep.mkdir(parents=True, exist_ok=True)
    tmp = ep / ".timeline.json.tmp"
    tmp.write_text(json.dumps(timeline, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, target)  # atomic within the episode dir
    missing_clips = sorted({b["clip"] for b in timeline["beats"]
                            if not (ROOT / "public" / b["clip"]).is_file()})
    return {
        "slug": slug,
        "timeline": rel(target),
        "duration_s": duration_s,
        "beats": len(timeline["beats"]),
        "vo": vo,
        "vo_present": (ep / vo).is_file(),
        "missing_clips_in_public": missing_clips,
        "next": "place VO at episodes/%s/%s and clips in public/clips/, "
                "then timeline_render_episode" % (slug, vo),
    }


def tool_render_episode(args):
    slug = args.get("slug")
    ep = require_episode(slug)
    confirm = args.get("confirm") is True
    warnings = []
    existing_final = find_final(slug, ep)
    if existing_final and not confirm:
        raise ToolError(
            f"rendered final already exists ({rel(existing_final)}) — render "
            "would overwrite it. Re-call with confirm=true to re-render."
        )
    cached_parts = sorted(OUT_DIR.glob("part_*.mp4")) if OUT_DIR.is_dir() else []
    if cached_parts and slug != "1947-radcliffe":
        warnings.append(
            "pipeline/run_episode.py caches render chunks in shared "
            f"out/part_*.mp4 ({len(cached_parts)} present) and hardcodes the "
            "final to out/demo_radcliffe.mp4 — chunks from another episode "
            "may be reused. Clear out/part_*.mp4 first for a clean render."
        )
        if not confirm:
            raise ToolError(warnings[-1] + " Re-call with confirm=true to proceed anyway.")
    timeline = json.loads((ep / "timeline.json").read_text(encoding="utf-8"))
    vo = timeline.get("vo", "vo.mp3")
    if not (ep / vo).is_file():
        raise ToolError(f"VO missing: episodes/{slug}/{vo} — render needs the voice file first")
    result = run_pipeline(
        [pipeline_python(), "-m", "pipeline.run_episode", f"episodes/{slug}"],
        timeout_s=3600,
    )
    if result["returncode"] != 0:
        raise ToolError(
            f"render failed (exit {result['returncode']}) after {result['elapsed_s']}s\n"
            f"stdout tail: {result['stdout_tail']}\nstderr tail: {result['stderr_tail']}"
        )
    qa = {}
    qa_path = OUT_DIR / "qa_report.json"
    if qa_path.is_file():
        try:
            qa = json.loads(qa_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            qa = {}
    final = find_final(slug, ep)
    return {
        "slug": slug,
        "final": rel(final) if final else None,
        "qa_passed": qa.get("passed"),
        "qa_report": rel(qa_path) if qa else None,
        "elapsed_s": result["elapsed_s"],
        "warnings": warnings,
        "stdout_tail": result["stdout_tail"],
    }


def tool_run_qa(args):
    slug = args.get("slug")
    ep = require_episode(slug)
    final = find_final(slug, ep)
    if not final:
        looked = ", ".join(rel(c) for c in final_candidates(slug, ep))
        raise ToolError(
            f"no rendered final for {slug!r} (looked in: {looked}) — "
            "run timeline_render_episode first"
        )
    result = run_pipeline(
        [pipeline_python(), "-m", "pipeline.self_review",
         rel(final), f"episodes/{slug}"],
        timeout_s=900,
    )
    if result["returncode"] != 0:
        raise ToolError(
            f"QA failed to run (exit {result['returncode']}) after {result['elapsed_s']}s\n"
            f"stdout tail: {result['stdout_tail']}\nstderr tail: {result['stderr_tail']}"
        )
    qa_path = OUT_DIR / "qa_report.json"
    report = json.loads(qa_path.read_text(encoding="utf-8"))
    return {
        "slug": slug,
        "video": rel(final),
        "qa_report": rel(qa_path),
        "passed": report.get("passed"),
        "gates": {k: v.get("pass") for k, v in report.items() if isinstance(v, dict)},
        "report": report,
        "elapsed_s": result["elapsed_s"],
    }


def tool_list_episodes(args):
    episodes = []
    if EPISODES_DIR.is_dir():
        for child in sorted(EPISODES_DIR.iterdir()):
            if not child.is_dir() or not SLUG_RE.match(child.name):
                continue
            entry = {"slug": child.name, "dir": rel(child)}
            tl_path = child / "timeline.json"
            if tl_path.is_file():
                try:
                    tl = json.loads(tl_path.read_text(encoding="utf-8"))
                    entry.update({
                        "duration_s": tl.get("duration_s"),
                        "beats": len(tl.get("beats", [])),
                        "vo": tl.get("vo"),
                        "vo_present": (child / tl.get("vo", "vo.mp3")).is_file(),
                    })
                except (OSError, json.JSONDecodeError) as exc:
                    entry["timeline_error"] = str(exc)
            else:
                entry["timeline_error"] = "timeline.json missing"
            final = find_final(child.name, child.resolve())
            entry["final"] = rel(final) if final else None
            episodes.append(entry)
    return {"episodes": episodes, "count": len(episodes)}


TOOLS = [
    {
        "name": "timeline_create_episode",
        "description": (
            "Create episodes/<slug>/timeline.json from script beats. Beats: "
            "{line1, line2, clip?, map?, start+end | duration} — hook <=6 words, "
            "avg beat <=4s, last beat ends at duration_s (pipeline/schema.py rules). "
            "config: {duration_s, fps, width, height, vo, silence_drop_at, sfx}. "
            "Overwriting an existing timeline.json requires confirm=true."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string", "pattern": SLUG_RE.pattern,
                         "description": "Episode slug, e.g. 1947-radcliffe"},
                "script_beats": {
                    "type": "array", "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "line1": {"type": "string"},
                            "line2": {"type": "string"},
                            "clip": {"type": "string", "pattern": CLIP_RE.pattern},
                            "map": {"type": "boolean"},
                            "start": {"type": "number"},
                            "end": {"type": "number"},
                            "duration": {"type": "number"},
                        },
                        "required": ["line1", "line2"],
                        "additionalProperties": False,
                    },
                },
                "config": {
                    "type": "object",
                    "properties": {
                        "duration_s": {"type": "number"},
                        "fps": {"type": "integer"},
                        "width": {"type": "integer"},
                        "height": {"type": "integer"},
                        "vo": {"type": "string"},
                        "silence_drop_at": {"type": "number"},
                        "sfx": {"type": "array", "items": {"type": "object"}},
                    },
                    "additionalProperties": False,
                },
                "confirm": {"type": "boolean",
                            "description": "Required true to overwrite an existing timeline.json"},
            },
            "required": ["slug", "script_beats"],
            "additionalProperties": False,
        },
        "handler": tool_create_episode,
    },
    {
        "name": "timeline_render_episode",
        "description": (
            "Render an episode end-to-end via pipeline.run_episode (audio master -> "
            "Remotion chunks -> grade/mux -> 6-gate QA). Long-running (minutes). "
            "Overwriting an existing final requires confirm=true."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string", "pattern": SLUG_RE.pattern},
                "confirm": {"type": "boolean",
                            "description": "Required true to overwrite an existing rendered final"},
            },
            "required": ["slug"],
            "additionalProperties": False,
        },
        "handler": tool_render_episode,
    },
    {
        "name": "timeline_run_qa",
        "description": (
            "Run the 6-gate self-review (pipeline.self_review) on the episode's "
            "rendered final; writes out/qa_report.json + contact sheet and "
            "returns per-gate pass/fail."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string", "pattern": SLUG_RE.pattern},
            },
            "required": ["slug"],
            "additionalProperties": False,
        },
        "handler": tool_run_qa,
    },
    {
        "name": "timeline_list_episodes",
        "description": "List episodes under episodes/ with duration, beat count, VO and final-video status.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "handler": tool_list_episodes,
    },
]
TOOL_BY_NAME = {t["name"]: t for t in TOOLS}


# --------------------------------------------------------------------------
# MCP JSON-RPC plumbing
# --------------------------------------------------------------------------

def tool_result(payload, is_error=False):
    text = payload if isinstance(payload, str) else json.dumps(payload, indent=1, ensure_ascii=False)
    result = {"content": [{"type": "text", "text": text}], "isError": is_error}
    if isinstance(payload, dict):
        result["structuredContent"] = payload
    return result


def handle(msg):
    """Return a JSON-RPC response dict, or None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None,
                "error": {"code": -32600, "message": "Invalid Request"}}
    method, msg_id = msg["method"], msg.get("id")
    params = msg.get("params") or {}
    if msg_id is None:  # notification (e.g. notifications/initialized)
        return None
    try:
        if method == "initialize":
            result = {
                "protocolVersion": params.get("protocolVersion") or DEFAULT_PROTOCOL,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": [{k: t[k] for k in ("name", "description", "inputSchema")}
                                for t in TOOLS]}
        elif method == "tools/call":
            name = params.get("name")
            tool = TOOL_BY_NAME.get(name)
            if tool is None:
                return {"jsonrpc": "2.0", "id": msg_id,
                        "error": {"code": -32602, "message": f"Unknown tool: {name!r}"}}
            args = params.get("arguments") or {}
            if not isinstance(args, dict):
                return {"jsonrpc": "2.0", "id": msg_id,
                        "error": {"code": -32602, "message": "arguments must be an object"}}
            try:
                payload = tool["handler"](args)
                audit(name, args.get("slug"), True)
                result = tool_result(payload)
            except ToolError as exc:
                audit(name, args.get("slug"), False, exc)
                result = tool_result(str(exc), is_error=True)
            except Exception as exc:  # never crash the server on a tool bug
                audit(name, args.get("slug"), False, f"{type(exc).__name__}: {exc}")
                log("tool error", name, repr(exc))
                result = tool_result(f"{type(exc).__name__}: {exc}", is_error=True)
        else:
            return {"jsonrpc": "2.0", "id": msg_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"}}
    except Exception as exc:
        log("handler error", method, repr(exc))
        return {"jsonrpc": "2.0", "id": msg_id,
                "error": {"code": -32603, "message": f"Internal error: {exc}"}}
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def main():
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    log(f"{SERVER_NAME} {SERVER_VERSION} ready (root={ROOT})")
    while True:
        line = stdin.readline()
        if not line:
            break
        framed = False
        if line.lower().startswith(b"content-length:"):
            framed = True
            length = int(line.split(b":", 1)[1].strip())
            while True:  # consume remaining headers
                header = stdin.readline()
                if header in (b"\r\n", b"\n", b""):
                    break
            body = stdin.read(length)
        else:
            body = line.strip()
            if not body:
                continue
        try:
            msg = json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            response = {"jsonrpc": "2.0", "id": None,
                        "error": {"code": -32700, "message": f"Parse error: {exc}"}}
        else:
            response = handle(msg)
        if response is None:
            continue
        data = json.dumps(response, ensure_ascii=False).encode("utf-8")
        if framed:
            stdout.write(b"Content-Length: %d\r\n\r\n" % len(data) + data)
        else:
            stdout.write(data + b"\n")
        stdout.flush()


if __name__ == "__main__":
    main()
