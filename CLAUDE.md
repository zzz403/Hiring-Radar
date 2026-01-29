# Claude Development Notes

## Project Overview

**Hiring Radar** - 北美 Intern/New Grad 技术岗位实时监控系统

目标：监控北美科技公司的 Intern/New Grad 岗位（SWE/MLE/DATA），实时推送新岗位到 Discord。

---

## Current Status (MVP Complete)

### Implemented Features

1. **Greenhouse ATS Adapter**
   - 通过公开 API 抓取岗位：`https://boards-api.greenhouse.io/v1/boards/{company}/jobs`
   - 支持 10 家公司：Airbnb, Coinbase, Discord, Figma, Notion, Stripe, Ramp, Plaid, Databricks, Scale AI

2. **Job Classification System**
   - **Level Detection**: intern, new_grad, other
   - **Role Detection**: swe, mle, data, other
   - **Location Filter**: North America (US/Canada)
   - **Blacklist**: 排除 recruiter, legal, HR, marketing, sales, finance 等非技术岗

3. **Change Detection (Diff Engine)**
   - 检测新增岗位 (new)
   - 检测关闭岗位 (closed)
   - 检测重开岗位 (reopened)

4. **Discord Notifications**
   - Webhook 推送新岗位
   - 批量发送（10 embeds/message）
   - Rate limit 处理

5. **CLI Commands**
   - `scan` - 扫描所有公司
   - `target` - 显示目标岗位（Intern/NewGrad + Tech + NA）
   - `browse` - 浏览数据库，支持多种过滤
   - `review` - 检查可能遗漏的岗位
   - `stats` - 数据库统计
   - `list-companies` - 列出配置的公司

### Current Data

- Total jobs tracked: ~2255
- Target jobs (Intern/NewGrad + Tech + NA): **18**
- Companies: 10 (all Greenhouse)

---

## Architecture

```
src/
├── main.py              # CLI (typer)
├── config.py            # Settings (pydantic-settings)
├── adapters/
│   ├── base.py          # ATSAdapter ABC
│   └── greenhouse.py    # Greenhouse implementation
├── core/
│   ├── classifier.py    # Job classification (level/role/location)
│   ├── differ.py        # Change detection
│   └── fingerprint.py   # Job fingerprinting
├── models/
│   ├── database.py      # SQLite + SQLAlchemy
│   └── job.py           # Job ORM model
├── notifiers/
│   └── discord.py       # Discord webhook
└── utils/
    └── http_client.py   # httpx wrapper
```

---

## Known Issues & Improvements

### Classification Accuracy

1. **Potential False Negatives**
   - "Advanced Analytics Intern" → 未被识别为 DATA
   - 一些变体岗位名称可能被遗漏

2. **Location Detection Edge Cases**
   - "Remote" 默认认为是 NA，但可能是全球 remote
   - 部分岗位位置格式不标准

### Missing Features

1. **More ATS Adapters**
   - Lever (~20% of tech companies)
   - Ashby (growing)
   - Workday (FAANG use this)

2. **Scheduled Scanning**
   - APScheduler 已在依赖中，但未实现自动定时扫描

3. **More Companies**
   - 目前只有 10 家，可扩展到 50-150 家

---

## Future Roadmap

### Phase 1: Expand Coverage
- [ ] Add Lever adapter
- [ ] Add Ashby adapter
- [ ] Add more Greenhouse companies (target: 50+)

### Phase 2: Workday Support
- [ ] Implement Workday adapter (HTML parsing, more complex)
- [ ] Add FAANG companies: Meta, Google, Amazon, Apple

### Phase 3: Automation
- [ ] Implement scheduled scanning (APScheduler)
- [ ] Add monitoring/alerting for scan failures

### Phase 4: Advanced Features
- [ ] User subscription system (filter by company/role/location)
- [ ] Web dashboard
- [ ] Historical analytics

---

## Commands Reference

```bash
# Scan and notify
python -m src.main scan

# Scan without notifications
python -m src.main scan --no-notify

# View target jobs
python -m src.main target

# Browse with filters
python -m src.main browse --level intern --na --tech

# Review potentially missed jobs
python -m src.main review missed-role
python -m src.main review missed-level

# Stats
python -m src.main stats
```

---

## Tech Stack

- Python 3.11+
- SQLite + SQLAlchemy 2.0
- httpx (HTTP client)
- pydantic-settings (config)
- typer + rich (CLI)
- Discord Webhook (notifications)
