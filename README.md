# Hiring Radar

Real-time North America Intern/New Grad job signal radar for tech companies.

## Features

- **Multi-ATS Support**: Greenhouse (more coming)
- **Smart Classification**: Auto-detect Intern/New Grad level and SWE/MLE/DATA roles
- **Location Filtering**: North America (US/Canada) focus
- **Change Detection**: Track new, closed, and reopened positions
- **Discord Notifications**: Real-time alerts for new openings
- **CLI Interface**: Easy-to-use commands for browsing and filtering

## Installation

```bash
# Clone and install
cd job-market
pip install -e .

# Copy and configure environment
cp .env.example .env
# Edit .env with your Discord webhook URL
```

## Usage

### Scan for Jobs

```bash
# Scan all companies (with Discord notifications)
python -m src.main scan

# Scan without notifications
python -m src.main scan --no-notify

# Scan specific company
python -m src.main scan --company stripe
```

### Browse Jobs

```bash
# Show target jobs (Intern/NewGrad + Tech + North America)
python -m src.main target

# Browse with filters
python -m src.main browse --level intern --role swe --na
python -m src.main browse --company coinbase --tech

# Filter options:
#   --company, -c    Filter by company name
#   --level, -l      Filter by level (intern/new_grad/other)
#   --role, -r       Filter by role (swe/mle/data/other)
#   --status, -s     Filter by status (active/closed)
#   --na             Only North America jobs
#   --tech           Only tech roles (SWE/MLE/DATA)
#   --limit, -n      Limit results (default: 50)
```

### Review Potentially Missed Jobs

```bash
# Tech roles with unknown level (might be intern/new_grad)
python -m src.main review missed-level

# Intern/NewGrad with unknown role (might be tech)
python -m src.main review missed-role
```

### Other Commands

```bash
# Show database statistics
python -m src.main stats

# List configured companies
python -m src.main list-companies
```

## Configuration

### Environment Variables (.env)

| Variable | Description | Default |
|----------|-------------|---------|
| `DISCORD_WEBHOOK_URL` | Discord webhook for notifications | - |
| `DATABASE_URL` | SQLite database path | `sqlite:///data/jobs.db` |
| `SCAN_INTERVAL_MINUTES` | Scan interval for scheduler | `15` |
| `LOG_LEVEL` | Logging level | `INFO` |

### Companies (config/companies.yaml)

```yaml
companies:
  - name: Stripe
    slug: stripe
    ats: greenhouse
  - name: Coinbase
    slug: coinbase
    ats: greenhouse
```

## Classification Logic

### Level Detection
- **Intern**: `intern`, `internship`, `co-op`
- **New Grad**: `new grad`, `entry level`, `2025 start`, `class of 2025`

### Role Detection
- **SWE**: `software engineer`, `backend`, `frontend`, `full stack`, `sre`, `devops`
- **MLE**: `machine learning`, `ml engineer`, `ai engineer`, `research scientist`, `genai`, `llm`
- **DATA**: `data scientist`, `data analyst`, `data engineer`, `analytics`

### Blacklist (Auto-excluded)
- Non-tech: `recruiter`, `legal`, `hr`, `marketing`, `sales`, `finance`, `accounting`
- Senior levels: `director`, `vp`, `head of`, `chief`

## Project Structure

```
job-market/
├── src/
│   ├── main.py              # CLI entry point
│   ├── config.py            # Settings and company loader
│   ├── adapters/            # ATS adapters (Greenhouse, etc.)
│   ├── core/
│   │   ├── classifier.py    # Job classification logic
│   │   ├── differ.py        # Change detection engine
│   │   └── fingerprint.py   # Job fingerprinting
│   ├── models/
│   │   ├── database.py      # SQLite connection
│   │   └── job.py           # Job ORM model
│   ├── notifiers/
│   │   └── discord.py       # Discord webhook
│   └── utils/
│       └── http_client.py   # HTTP client
├── config/
│   └── companies.yaml       # Company configuration
├── data/
│   └── jobs.db              # SQLite database
└── tests/
```

## License

MIT
