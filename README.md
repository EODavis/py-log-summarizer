
![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)
![CLI](https://img.shields.io/badge/Interface-CLI-lightgrey)
![Tier](https://img.shields.io/badge/Portfolio-Tier%201%20%F0%9F%9F%A2-brightgreen)
![Status](https://img.shields.io/badge/Status-Complete-success)

> **Project 09 of 120** — Python × Shell × GitHub Portfolio
> Reads raw `.log` files, extracts events by regex, groups by severity, deduplicates repeated messages, and produces a daily digest — with console, markdown, and JSON output.

---

## 🎯 What It Produces

```
================================================================
  📋 Log Digest — app_server
  Period : 2025-03-01 08:00:01  →  2025-03-02 09:30:00
  Lines  : 40  |  Health Score: 🟡 52/100
================================================================

  Severity Breakdown:
  ⚫  CRITICAL    █░░░░░░░░░░░░░░░░░░░     2  (5.0%)
  🔴  ERROR       ████░░░░░░░░░░░░░░░░     8  (20.0%)
  🟡  WARNING     ████░░░░░░░░░░░░░░░░     7  (17.5%)
  🟢  INFO        ████████████░░░░░░░░    23  (57.5%)

  Top Repeated Issues:
  ×3    Failed login attempt for user <EMAIL>
  ×2    Connection timeout after 30s — retrying (<N>/<N>)
```

---

## 🚀 Quick Start

```bash
git clone https://github.com/EODavis/py-log-summarizer.git
cd py-log-summarizer && python test_data/generate_test_data.py

python src/log_summarizer.py --input test_data/workspace/app_server.log
python src/log_summarizer.py --input test_data/workspace/pipeline.log --format markdown --output output/digest.md
python src/log_summarizer.py --input test_data/workspace/app_server.log --format json --output output/digest.json
python src/log_summarizer.py --input test_data/workspace/app_server.log --level ERROR
```

---

## 🧪 Tests

```bash
python tests/test_log_summarizer.py  # 47 tests
```

---

## 🧠 Skills Demonstrated

Regex log parsing · multi-pattern line matching · `Counter` for frequency analysis · message normalisation (IP/number/path redaction) · health scoring · hourly event timeline · per-service breakdown · three output renderers · `argparse`

---

## 🗺️ Part of the 120-Project Python Portfolio by [EODavis](https://github.com/EODavis)
