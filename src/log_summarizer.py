"""
log_summarizer.py
=================
Project 09: Log File Summarizer
---------------------------------
Reads raw .log files, extracts events by regex, groups by severity,
counts occurrences, identifies patterns, and produces a daily digest
in three formats: console, markdown, and JSON.

Log line format supported (auto-detected):
  [YYYY-MM-DD HH:MM:SS] [LEVEL  ] [service] message
  YYYY-MM-DD HH:MM:SS LEVEL service: message
  LEVEL: message (bare format)

Digest sections:
  1. Severity breakdown with bar chart
  2. Top N most frequent messages (deduped + counted)
  3. Error timeline (errors/warnings by hour)
  4. Per-service breakdown
  5. Notable events (CRITICAL always surfaced)
  6. Health score  (0–100, penalises ERROR + CRITICAL)

Usage:
  python src/log_summarizer.py --input logs/app.log
  python src/log_summarizer.py --input logs/app.log --format markdown --output output/digest.md
  python src/log_summarizer.py --input logs/app.log --format json --output output/digest.json
  python src/log_summarizer.py --input logs/app.log --top 10 --level ERROR
"""

import re
import json
import csv
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict, Counter


# ═══════════════════════════════════════════════════════════════════════════════
#  CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════════

LEVELS = ["DEBUG", "INFO", "WARNING", "WARN", "ERROR", "CRITICAL", "FATAL"]

LEVEL_ICONS = {
    "DEBUG":    "🔵",
    "INFO":     "🟢",
    "WARNING":  "🟡",
    "WARN":     "🟡",
    "ERROR":    "🔴",
    "CRITICAL": "⚫",
    "FATAL":    "⚫",
    "UNKNOWN":  "⬜",
}

# Health score penalties per event
LEVEL_PENALTY = {
    "DEBUG": 0, "INFO": 0, "WARNING": 0.5, "WARN": 0.5,
    "ERROR": 3, "CRITICAL": 10, "FATAL": 10, "UNKNOWN": 0,
}

# Patterns that match one log line
LOG_PATTERNS = [
    # [2025-03-01 08:00:01] [INFO   ] [api-gateway] message
    re.compile(
        r"\[(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]\s+"
        r"\[(?P<level>[A-Z]+)\s*\]\s+"
        r"\[(?P<service>[^\]]+)\]\s+"
        r"(?P<message>.+)"
    ),
    # 2025-03-01 08:00:01 INFO api-gateway: message
    re.compile(
        r"(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+"
        r"(?P<level>[A-Z]+)\s+"
        r"(?P<service>\S+):\s+"
        r"(?P<message>.+)"
    ),
    # INFO: message  (no timestamp, no service)
    re.compile(
        r"(?P<level>DEBUG|INFO|WARNING|WARN|ERROR|CRITICAL|FATAL):\s+"
        r"(?P<message>.+)"
    ),
]


# ═══════════════════════════════════════════════════════════════════════════════
#  PARSING
# ═══════════════════════════════════════════════════════════════════════════════

def parse_line(line: str) -> dict | None:
    """Try each pattern; return structured event dict or None."""
    line = line.strip()
    if not line:
        return None

    for pattern in LOG_PATTERNS:
        m = pattern.match(line)
        if m:
            gd = m.groupdict()
            level = gd.get("level", "UNKNOWN").strip().upper()
            if level == "WARN":
                level = "WARNING"
            if level == "FATAL":
                level = "CRITICAL"
            ts_str  = gd.get("ts", "")
            ts      = None
            if ts_str:
                try:
                    ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    pass
            return {
                "timestamp": ts,
                "ts_str":    ts_str,
                "level":     level,
                "service":   gd.get("service", "unknown").strip(),
                "message":   gd.get("message", "").strip(),
                "raw":       line,
            }

    # Unrecognised line — still store as UNKNOWN
    return {
        "timestamp": None,
        "ts_str":    "",
        "level":     "UNKNOWN",
        "service":   "unknown",
        "message":   line,
        "raw":       line,
    }


def parse_file(path: Path) -> list:
    """Parse all lines in a log file, return list of event dicts."""
    events = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            ev = parse_line(line)
            if ev:
                events.append(ev)
    return events


# ═══════════════════════════════════════════════════════════════════════════════
#  ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════

def normalise_message(msg: str) -> str:
    """Strip numbers/IPs/paths to allow deduplication of similar messages."""
    msg = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<IP>",          msg)
    msg = re.sub(r"\b\d+\b",                       "<N>",           msg)
    msg = re.sub(r"/[\w./\-]+",                    "<PATH>",        msg)
    msg = re.sub(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]+",
                 "<EMAIL>", msg)
    return msg.strip()


def analyse(events: list, top_n: int = 10, filter_level: str = None) -> dict:
    """
    Derive all summary stats from parsed events.
    Returns a rich result dict.
    """
    if filter_level:
        events = [e for e in events if e["level"] == filter_level.upper()]

    # ── Severity counts ───────────────────────────────────────────────────
    severity = Counter(e["level"] for e in events)

    # ── Top messages (normalised) ─────────────────────────────────────────
    msg_counter = Counter()
    for e in events:
        if e["level"] not in ("INFO", "DEBUG", "UNKNOWN"):
            msg_counter[normalise_message(e["message"])] += 1
    top_messages = msg_counter.most_common(top_n)

    # ── Error timeline by hour ────────────────────────────────────────────
    hourly: dict = defaultdict(lambda: defaultdict(int))
    for e in events:
        if e["timestamp"] and e["level"] in ("WARNING", "ERROR", "CRITICAL"):
            hour = e["timestamp"].strftime("%Y-%m-%d %H:00")
            hourly[hour][e["level"]] += 1

    # ── Per-service breakdown ─────────────────────────────────────────────
    svc_counts: dict = defaultdict(Counter)
    for e in events:
        svc_counts[e["service"]][e["level"]] += 1

    # ── Notable events (all CRITICAL + first 5 ERRORs) ───────────────────
    criticals = [e for e in events if e["level"] == "CRITICAL"]
    errors    = [e for e in events if e["level"] == "ERROR"][:5]
    notable   = criticals + errors

    # ── Health score (100 - cumulative penalties, floored at 0) ──────────
    penalty = sum(LEVEL_PENALTY.get(e["level"], 0) for e in events)
    health  = max(0, round(100 - penalty))

    # ── Date range ────────────────────────────────────────────────────────
    timestamped = [e for e in events if e["timestamp"]]
    date_range  = (
        (min(e["timestamp"] for e in timestamped).strftime("%Y-%m-%d %H:%M:%S"),
         max(e["timestamp"] for e in timestamped).strftime("%Y-%m-%d %H:%M:%S"))
        if timestamped else ("N/A", "N/A")
    )

    return {
        "total_lines":  len(events),
        "severity":     dict(severity),
        "top_messages": top_messages,
        "hourly":       dict(hourly),
        "services":     {svc: dict(cnt) for svc, cnt in svc_counts.items()},
        "notable":      notable,
        "health_score": health,
        "date_range":   date_range,
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  RENDERERS
# ═══════════════════════════════════════════════════════════════════════════════

def _bar(count: int, total: int, width: int = 20) -> str:
    if total == 0:
        return ""
    filled = round((count / total) * width)
    return "█" * filled + "░" * (width - filled)


def render_console(result: dict, source_name: str) -> str:
    lines = []
    sev   = result["severity"]
    total = result["total_lines"]
    hs    = result["health_score"]
    hs_icon = "🟢" if hs >= 80 else "🟡" if hs >= 50 else "🔴"

    lines.append(f"\n{'='*64}")
    lines.append(f"  📋 Log Digest — {source_name}")
    lines.append(f"  Period : {result['date_range'][0]}  →  {result['date_range'][1]}")
    lines.append(f"  Lines  : {total}  |  Health Score: {hs_icon} {hs}/100")
    lines.append(f"{'='*64}\n")

    # Severity breakdown
    lines.append(f"  Severity Breakdown:")
    lines.append(f"  {'─'*46}")
    for level in ["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG", "UNKNOWN"]:
        count = sev.get(level, 0)
        if count == 0:
            continue
        icon = LEVEL_ICONS.get(level, "⬜")
        bar  = _bar(count, total)
        lines.append(f"  {icon}  {level:<10}  {bar}  {count:>4}  ({count/total*100:.1f}%)")

    # Top error/warning messages
    if result["top_messages"]:
        lines.append(f"\n  Top Repeated Issues:")
        lines.append(f"  {'─'*46}")
        for msg, count in result["top_messages"]:
            short = (msg[:52] + "…") if len(msg) > 53 else msg
            lines.append(f"  ×{count:<4}  {short}")

    # Error timeline
    if result["hourly"]:
        lines.append(f"\n  Error Timeline (WARNING+ by hour):")
        lines.append(f"  {'─'*46}")
        for hour in sorted(result["hourly"]):
            counts = result["hourly"][hour]
            parts  = "  ".join(f"{LEVEL_ICONS.get(lvl,'?')} {lvl}: {n}"
                               for lvl, n in sorted(counts.items()))
            lines.append(f"  {hour}  {parts}")

    # Per-service breakdown
    lines.append(f"\n  Per-Service Summary:")
    lines.append(f"  {'─'*46}")
    for svc in sorted(result["services"]):
        cnt   = result["services"][svc]
        errs  = cnt.get("ERROR", 0) + cnt.get("CRITICAL", 0)
        warns = cnt.get("WARNING", 0)
        info  = cnt.get("INFO", 0)
        flag  = "  ⚠️" if errs > 0 else ""
        lines.append(f"  {svc:<18}  INFO:{info:<4} WARN:{warns:<3} ERR:{errs}{flag}")

    # Notable events
    if result["notable"]:
        lines.append(f"\n  Notable Events:")
        lines.append(f"  {'─'*46}")
        for e in result["notable"][:8]:
            ts   = e["ts_str"] or "N/A"
            icon = LEVEL_ICONS.get(e["level"], "⬜")
            msg  = (e["message"][:48] + "…") if len(e["message"]) > 49 else e["message"]
            lines.append(f"  {icon}  {ts}  {msg}")

    lines.append(f"\n{'='*64}\n")
    return "\n".join(lines)


def render_markdown(result: dict, source_name: str) -> str:
    sev   = result["severity"]
    total = result["total_lines"]
    hs    = result["health_score"]
    hs_icon = "🟢" if hs >= 80 else "🟡" if hs >= 50 else "🔴"

    lines = []
    lines.append(f"# 📋 Log Digest — `{source_name}`\n")
    lines.append(f"**Period:** `{result['date_range'][0]}` → `{result['date_range'][1]}`  ")
    lines.append(f"**Lines:** {total}  |  **Health:** {hs_icon} `{hs}/100`\n")
    lines.append("---\n")

    lines.append("## Severity Breakdown\n")
    lines.append("| Level | Count | % |")
    lines.append("|---|---|---|")
    for level in ["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"]:
        count = sev.get(level, 0)
        if count == 0:
            continue
        icon = LEVEL_ICONS.get(level, "⬜")
        lines.append(f"| {icon} {level} | {count} | {count/total*100:.1f}% |")
    lines.append("")

    if result["top_messages"]:
        lines.append("## Top Repeated Issues\n")
        lines.append("| Count | Message |")
        lines.append("|---|---|")
        for msg, count in result["top_messages"]:
            short = (msg[:70] + "…") if len(msg) > 71 else msg
            lines.append(f"| ×{count} | `{short}` |")
        lines.append("")

    if result["notable"]:
        lines.append("## Notable Events\n")
        for e in result["notable"][:8]:
            icon = LEVEL_ICONS.get(e["level"], "⬜")
            lines.append(f"- {icon} `{e['ts_str']}` **[{e['level']}]** {e['message']}")
        lines.append("")

    lines.append("---")
    lines.append("*Generated by Log File Summarizer — Project 09 · EODavis Python Portfolio*")
    return "\n".join(lines)


def render_json_output(result: dict, source_name: str) -> str:
    out = {
        "source":       source_name,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        **result,
        "notable": [
            {"ts": e["ts_str"], "level": e["level"],
             "service": e["service"], "message": e["message"]}
            for e in result["notable"]
        ],
    }
    return json.dumps(out, indent=2, default=str)


def write_csv_log(events: list, log_dir: Path, source_name: str) -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = log_dir / f"log_summary_{source_name}_{ts}.csv"
    fields = ["ts_str", "level", "service", "message"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(events)
    return path


# ═══════════════════════════════════════════════════════════════════════════════
#  CLI
# ═══════════════════════════════════════════════════════════════════════════════

def parse_args():
    parser = argparse.ArgumentParser(
        description="Log File Summarizer — extract severity, patterns and digest from .log files."
    )
    parser.add_argument("--input",   required=True,          help="Path to .log file.")
    parser.add_argument("--format",  choices=["console", "markdown", "json"],
                        default="console",                    help="Output format.")
    parser.add_argument("--output",  default=None,            help="Save report to file.")
    parser.add_argument("--top",     type=int, default=10,    help="Top N repeated messages.")
    parser.add_argument("--level",   default=None,            help="Filter to one severity level.")
    parser.add_argument("--log-dir", default="logs",          help="CSV event export directory.")
    return parser.parse_args()


def main():
    args   = parse_args()
    path   = Path(args.input)

    if not path.exists():
        print(f"  ✗  File not found: {path}")
        return

    events  = parse_file(path)
    result  = analyse(events, top_n=args.top, filter_level=args.level)
    name    = path.stem

    renderers = {
        "console":  render_console,
        "markdown": render_markdown,
        "json":     render_json_output,
    }
    output = renderers[args.format](result, name)

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(output, encoding="utf-8")
        print(f"  ✅ Saved → {out}")
    else:
        print(output)

    csv_path = write_csv_log(events, Path(args.log_dir), name)
    print(f"  📄 CSV  → {csv_path}")


if __name__ == "__main__":
    main()
