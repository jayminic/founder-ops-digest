# ✦ Founder Ops Intelligence Digest

A Python script that scrapes publications covering boutique businesses and creative sectors,
scores articles by keyword relevance, and emails you a curated HTML digest every Monday
and Thursday morning.

Goal: spot client pain points and emerging trends in founder-led premium businesses.

---

## Sources covered

| Publication | Focus |
|---|---|
| Courier Media | Independent and founder-led businesses |
| Design Week | Creative studios and design industry |
| It's Nice That | Independent creative studios and makers |
| Monocle | Independent businesses and creative entrepreneurs |
| Professional Jeweller | Jewellery brands and independent retailers |
| Aesthetics Journal | Aesthetic clinics and premium wellness |
| Sifted | European founders and startups |

---

## Quick start

### 1. Fork / clone this repo

```bash
git clone https://github.com/YOUR_ORG/founder-ops-digest.git
cd founder-ops-digest
```

### 2. Add GitHub Actions secrets

Go to **Settings → Secrets and variables → Actions → New repository secret**
and add:

| Secret name | Value |
|---|---|
| `EMAIL_SENDER` | The Gmail address sending the digest |
| `EMAIL_PASSWORD` | A Gmail **App Password** (not your account password) |
| `EMAIL_RECIPIENT` | Where to deliver the digest |

> **Gmail App Password** — enable 2FA on the sender account, then visit
> [https://myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
> and create a password for "Mail / Other". Use that 16-character string as
> `EMAIL_PASSWORD`. **Copy it immediately — Google will not show it again.**
>
> **Using Outlook / O365?** Set `SMTP_HOST` to `smtp.office365.com` and
> `SMTP_PORT` to `587` as additional secrets or directly in the workflow file.

### 3. Customise keywords (optional)

Edit the `KEYWORDS` list at the top of `digest.py`, **or** uncomment and edit
the `KEYWORDS` env var in `.github/workflows/biweekly_digest.yml` - no Python
needed.

### 4. Test it immediately

Trigger a manual run from **Actions → Founder Ops Intelligence Digest → Run workflow**.

---

## How scoring works

Each article's title and summary are checked against every keyword using
whole-word regex matching. Each unique keyword hit adds **10 points**.
Only articles scoring `≥ MIN_SCORE` (default 1, i.e. at least one hit) are
included. Articles are sorted highest-score-first within each source.

---

## Keyword strategy

Keywords are grouped into four signal types:

- **Pain and overwhelm** — founder burnout, delegation, overwhelmed, fully booked, first hire
- **Sector** — interior design, aesthetic clinic, boutique agency, jewellery brand, lifestyle brand
- **Problem** — client experience, inconsistent, onboarding, manual process, hard to scale
- **Opportunity** — AI tools, automation, systems, operations, workflow, streamline

---

## Configuration reference

All settings can be overridden with environment variables:

| Variable | Default | Description |
|---|---|---|
| `KEYWORDS` | see `digest.py` | Comma-separated keyword list |
| `LOOKBACK_DAYS` | `4` | Only include articles from the last N days |
| `MIN_SCORE` | `1` | Minimum relevance score to include |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server |
| `SMTP_PORT` | `587` | SMTP port |

> `LOOKBACK_DAYS` is set to `4` (rather than `7`) to avoid duplicate articles
> between the Monday and Thursday runs.

---

## Running locally

```bash
pip install -r requirements.txt

export EMAIL_SENDER="you@gmail.com"
export EMAIL_PASSWORD="xxxx xxxx xxxx xxxx"   # App Password
export EMAIL_RECIPIENT="you@example.com"

python digest.py
```

---

## Repo structure

```
.
├── digest.py                          # Main script
├── requirements.txt                   # Python deps
├── .github/
│   └── workflows/
│       └── biweekly_digest.yml        # GitHub Actions schedule
└── README.md
```

Edit the `KEYWORDS` list at the top of `digest.py`, **or** uncomment and edit
the `KEYWORDS` env var in `.github/workflows/biweekly_digest.yml` - no Python
needed.

### 4. Test it immediately

Trigger a manual run from **Actions → Founder Ops Intelligence Digest → Run workflow**.

---

## How scoring works

Each article's title and summary are checked against every keyword using
whole-word regex matching. Each unique keyword hit adds **10 points**.
Only articles scoring `≥ MIN_SCORE` (default 1, i.e. at least one hit) are
included. Articles are sorted highest-score-first within each source.

---

## Keyword strategy

Keywords are grouped into four signal types:

- **Pain and overwhelm** — founder burnout, delegation, overwhelmed, fully booked, first hire
- **Sector** — interior design, aesthetic clinic, boutique agency, jewellery brand, lifestyle brand
- **Problem** — client experience, inconsistent, onboarding, manual process, hard to scale
- **Opportunity** — AI tools, automation, systems, operations, workflow, streamline

---

## Configuration reference

All settings can be overridden with environment variables:

| Variable | Default | Description |
|---|---|---|
| `KEYWORDS` | see `digest.py` | Comma-separated keyword list |
| `LOOKBACK_DAYS` | `4` | Only include articles from the last N days |
| `MIN_SCORE` | `1` | Minimum relevance score to include |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server |
| `SMTP_PORT` | `587` | SMTP port |

> `LOOKBACK_DAYS` is set to `4` (rather than `7`) to avoid duplicate articles
> between the Monday and Thursday runs.

---

## Running locally

```bash
pip install -r requirements.txt

export EMAIL_SENDER="you@gmail.com"
export EMAIL_PASSWORD="xxxx xxxx xxxx xxxx"   # App Password
export EMAIL_RECIPIENT="you@example.com"

python digest.py
```

---

## Repo structure

```
.
├── digest.py                          # Main script
├── requirements.txt                   # Python deps
├── .github/
│   └── workflows/
│       └── biweekly_digest.yml        # GitHub Actions schedule
└── README.md
```
