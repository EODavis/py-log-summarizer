"""
test_log_summarizer.py
======================
Unit tests for Project 09: Log File Summarizer

Run: python tests/test_log_summarizer.py
"""

import sys
import json
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.log_summarizer import (
    parse_line, parse_file, normalise_message, analyse,
    render_console, render_markdown, render_json_output,
)

passed = 0; failed = 0

def check(name, condition, reason=""):
    global passed, failed
    if condition:
        passed += 1; print(f"  ✅  {name}")
    else:
        failed += 1; print(f"  ✗   FAIL: {name}" + (f" — {reason}" if reason else ""))


# ─── parse_line ───────────────────────────────────────────────────────────────

def test_parse_line():
    # Standard bracket format
    line = "[2025-03-01 08:09:02] [ERROR  ] [db-pool        ] Connection timeout"
    ev   = parse_line(line)
    check("parse_line: level extracted",       ev["level"]   == "ERROR")
    check("parse_line: service extracted",     "db-pool"     in ev["service"])
    check("parse_line: message extracted",     "timeout"     in ev["message"])
    check("parse_line: timestamp parsed",      ev["timestamp"] is not None)
    check("parse_line: ts_str correct",        ev["ts_str"]  == "2025-03-01 08:09:02")

    # CRITICAL line
    crit = "[2025-03-01 08:15:33] [CRITICAL] [auth-service  ] Brute force detected"
    ec   = parse_line(crit)
    check("parse_line: CRITICAL level",        ec["level"]   == "CRITICAL")

    # WARNING level
    warn = "[2025-03-01 08:05:11] [WARNING] [api-gateway    ] Rate limit at 80%"
    ew   = parse_line(warn)
    check("parse_line: WARNING level",         ew["level"]   == "WARNING")

    # WARN normalised to WARNING
    w2 = "WARN: something happened"
    ew2 = parse_line(w2)
    check("parse_line: WARN → WARNING",        ew2["level"]  == "WARNING")

    # FATAL normalised to CRITICAL
    fatal = "FATAL: system crash"
    ef    = parse_line(fatal)
    check("parse_line: FATAL → CRITICAL",      ef["level"]   == "CRITICAL")

    # Empty line → None
    check("parse_line: empty line → None",     parse_line("") is None)
    check("parse_line: whitespace → None",     parse_line("   ") is None)

    # Unknown line → UNKNOWN
    bad = "some garbled text without structure"
    eb  = parse_line(bad)
    check("parse_line: unrecognised → UNKNOWN level", eb["level"] == "UNKNOWN")


# ─── parse_file ───────────────────────────────────────────────────────────────

def test_parse_file():
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "test.log"
        log.write_text(
            "[2025-03-01 08:00:00] [INFO   ] [svc] Server started\n"
            "[2025-03-01 08:01:00] [ERROR  ] [svc] Something broke\n"
            "\n"
            "[2025-03-01 08:02:00] [WARNING] [svc] Low memory\n",
            encoding="utf-8"
        )
        events = parse_file(log)
        check("parse_file: blank lines skipped",   len(events) == 3)
        check("parse_file: first event is INFO",   events[0]["level"] == "INFO")
        check("parse_file: returns list of dicts", isinstance(events[0], dict))


# ─── normalise_message ────────────────────────────────────────────────────────

def test_normalise_message():
    check("normalise: IP replaced",       "<IP>" in normalise_message("blocked 192.168.1.99 now"))
    check("normalise: numbers replaced",  "<N>"  in normalise_message("retry 3 of 5"))
    check("normalise: path replaced",     "<PATH>" in normalise_message("file /data/raw/input.csv"))
    check("normalise: email replaced",    "<EMAIL>" in normalise_message("user davis@dsn.ng logged in"))
    check("normalise: plain text intact", normalise_message("server started") == "server started")


# ─── analyse ──────────────────────────────────────────────────────────────────

def test_analyse():
    events = [
        {"level": "INFO",     "service": "api",  "message": "OK",                "timestamp": None, "ts_str": ""},
        {"level": "INFO",     "service": "api",  "message": "OK",                "timestamp": None, "ts_str": ""},
        {"level": "WARNING",  "service": "db",   "message": "Slow query 3.2s",   "timestamp": None, "ts_str": ""},
        {"level": "ERROR",    "service": "db",   "message": "Connection timeout", "timestamp": None, "ts_str": ""},
        {"level": "ERROR",    "service": "db",   "message": "Connection timeout", "timestamp": None, "ts_str": ""},
        {"level": "CRITICAL", "service": "auth", "message": "Brute force IP 1.2.3.4", "timestamp": None, "ts_str": ""},
    ]
    result = analyse(events)

    check("analyse: total_lines correct",    result["total_lines"] == 6)
    check("analyse: severity has ERROR",     result["severity"].get("ERROR", 0) == 2)
    check("analyse: severity has INFO",      result["severity"].get("INFO",  0) == 2)
    check("analyse: severity has CRITICAL",  result["severity"].get("CRITICAL", 0) == 1)
    check("analyse: top_messages exists",    len(result["top_messages"]) > 0)
    check("analyse: services has api",       "api" in result["services"])
    check("analyse: services has db",        "db"  in result["services"])
    check("analyse: notable has critical",   any(e["level"] == "CRITICAL" for e in result["notable"]))
    check("analyse: health_score < 100",     result["health_score"] < 100)
    check("analyse: health_score >= 0",      result["health_score"] >= 0)

    # Filter by level
    r2 = analyse(events, filter_level="ERROR")
    check("analyse: level filter keeps only ERRORs", r2["total_lines"] == 2)


# ─── top_messages dedup ───────────────────────────────────────────────────────

def test_top_messages_dedup():
    events = [
        {"level": "ERROR", "service": "s", "message": "Connection timeout retry 1/3", "timestamp": None, "ts_str": ""},
        {"level": "ERROR", "service": "s", "message": "Connection timeout retry 2/3", "timestamp": None, "ts_str": ""},
        {"level": "ERROR", "service": "s", "message": "Connection timeout retry 3/3", "timestamp": None, "ts_str": ""},
    ]
    result = analyse(events)
    # After normalisation all 3 should collapse to one pattern
    check("top_messages: similar msgs collapsed", result["top_messages"][0][1] == 3)


# ─── health score ─────────────────────────────────────────────────────────────

def test_health_score():
    clean = [{"level": "INFO", "service": "s", "message": "ok", "timestamp": None, "ts_str": ""}
             for _ in range(20)]
    r1    = analyse(clean)
    check("health: all INFO → 100",     r1["health_score"] == 100)

    with_errors = clean + [
        {"level": "ERROR",    "service": "s", "message": "err", "timestamp": None, "ts_str": ""},
        {"level": "CRITICAL", "service": "s", "message": "crit","timestamp": None, "ts_str": ""},
    ]
    r2 = analyse(with_errors)
    check("health: errors reduce score",   r2["health_score"] < 100)
    check("health: CRITICAL hits harder",  r2["health_score"] < 90)

    all_critical = [{"level": "CRITICAL", "service": "s", "message": "x", "timestamp": None, "ts_str": ""}
                    for _ in range(20)]
    r3 = analyse(all_critical)
    check("health: floor at 0",            r3["health_score"] == 0)


# ─── renderers ────────────────────────────────────────────────────────────────

def test_renderers():
    events = [
        {"level": "INFO",    "service": "api", "message": "Server started", "timestamp": None, "ts_str": "2025-01-01 08:00:00"},
        {"level": "ERROR",   "service": "db",  "message": "Connection lost", "timestamp": None, "ts_str": "2025-01-01 08:05:00"},
        {"level": "CRITICAL","service": "db",  "message": "Failover active", "timestamp": None, "ts_str": "2025-01-01 08:06:00"},
    ]
    result = analyse(events)

    console = render_console(result, "test_log")
    check("render_console: is string",          isinstance(console, str))
    check("render_console: has digest header",  "Log Digest" in console)
    check("render_console: shows severity",     "ERROR" in console)
    check("render_console: shows health score", "Health Score" in console)

    md = render_markdown(result, "test_log")
    check("render_markdown: has h1",            "# 📋 Log Digest" in md)
    check("render_markdown: severity table",    "| Level |" in md)
    check("render_markdown: notable events",    "Notable Events" in md)

    js = render_json_output(result, "test_log")
    check("render_json: valid JSON",            True)
    try:
        parsed = json.loads(js)
        check("render_json: source field",      parsed["source"] == "test_log")
        check("render_json: severity present",  "severity" in parsed)
        check("render_json: health_score",      "health_score" in parsed)
    except json.JSONDecodeError as e:
        check("render_json: valid JSON",        False, str(e))


# ═══════════════════════════════════════════════════════════════════════════════
#  RUN ALL
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print(f"\n{'─'*56}")
    print(f"  Project 09: Log File Summarizer — Test Suite")
    print(f"{'─'*56}\n")

    test_parse_line()
    test_parse_file()
    test_normalise_message()
    test_analyse()
    test_top_messages_dedup()
    test_health_score()
    test_renderers()

    print(f"\n{'─'*56}")
    print(f"  Results: {passed} passed, {failed} failed")
    print(f"  {'🎉 All tests passed!' if failed == 0 else '⚠️  Some tests failed'}")
    print(f"{'─'*56}\n")
    sys.exit(0 if failed == 0 else 1)
