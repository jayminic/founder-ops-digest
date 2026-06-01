"""
Founder Ops Intelligence Digest
Scrapes articles from boutique business and creative sector sources, scores them by
keyword relevance, and emails a curated digest every Monday and Thursday.
Goal: spot client pain points and trends in founder-led premium businesses.
"""

import os
import re
import smtplib
import logging
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dataclasses import dataclass, field

import feedparser
import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Configuration — override via environment variables or edit directly
# ---------------------------------------------------------------------------

KEYWORDS: list[str] = [
    kw.strip()
    for kw in os.getenv(
        "KEYWORDS",
        # Pain and overwhelm signals
        "founder burnout,scaling,delegation,overwhelmed,capacity,hiring,first hire,"
        "team growing,fully booked,waitlist,expanding,six figures,revenue growth,"
        # Sector signals
        "interior design,aesthetic clinic,boutique agency,creative studio,"
        "jewellery brand,lifestyle brand,independent consultant,stylist,personal brand,"
        "premium service,luxury brand,small business owner,solopreneur, founder-led, female-founded, women-founded, women-led,"
        # Problem signals
        "client experience,inconsistent,onboarding,behind the scenes,disorganised,"
        "disorganized,manual process,chaotic,overwhelm,backend,admin,burnout,"
        "difficult to delegate,hard to scale,growing pains,"
        # Opportunity signals
        "AI tools,automation,systems,operations,workflow,process,productivity,"
        "business infrastructure,streamline,efficiency",
    ).split(",")
    if kw.strip()
]

# Each source: (display_name, rss_url | None, scrape_url | None)
SOURCES: list[tuple[str, str | None, str | None]] = [
    (
        "Courier Media",
        "https://couriermedia.co/feed/",
        None,
    ),
    (
        "Design Week",
        "https://www.designweek.co.uk/feed/",
        None,
    ),
    (
        "Drapers",
        "https://www.drapersonline.com/rss",
        None,
    ),
    (
        "Professional Jeweller",
        "https://www.professionaljeweller.com/feed/",
        None,
    ),
    (
        "Aesthetics Journal",
        "https://aestheticsjournal.com/feed/",
        None,
    ),
    (
        "Sifted",
        "https://sifted.eu/feed/",
        None,
    ),
]

# Email settings (all pulled from GitHub Actions secrets / env vars)
EMAIL_SENDER: str = os.environ.get("EMAIL_SENDER", "")
EMAIL_PASSWORD: str = os.environ.get("EMAIL_PASSWORD", "")
EMAIL_RECIPIENT: str = os.environ.get("EMAIL_RECIPIENT", "")
SMTP_HOST: str = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT: int = int(os.environ.get("SMTP_PORT", "587"))

# Only include articles published within the last N days
# Set to 4 to avoid overlap between Monday and Thursday runs
LOOKBACK_DAYS: int = int(os.environ.get("LOOKBACK_DAYS", "4"))

# Minimum keyword relevance score (0–100) to include an article
MIN_SCORE: int = int(os.environ.get("MIN_SCORE", "1"))

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Article:
    title: str
    url: str
    source: str
    summary: str = ""
    published: str = ""
    score: int = 0
    matched_keywords: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def score_article(article: Article, keywords: list[str]) -> Article:
    """Score an article by counting keyword hits in title + summary."""
    text = f"{article.title} {article.summary}".lower()
    hits: list[str] = []
    for kw in keywords:
        if re.search(r"\b" + re.escape(kw.lower()) + r"\b", text):
            hits.append(kw)
    article.matched_keywords = hits
    article.score = len(hits) * 10  # 10 points per unique keyword hit
    return article


# ---------------------------------------------------------------------------
# Fetching helpers
# ---------------------------------------------------------------------------

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; FounderOpsDigestBot/1.0; "
        "+https://github.com/your-org/founder-ops-digest)"
    )
}

def _cutoff_date() -> datetime:
    return datetime.utcnow() - timedelta(days=LOOKBACK_DAYS)


def _parse_date(entry) -> str:
    """Return a human-readable date string from a feedparser entry."""
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        try:
            return datetime(*entry.published_parsed[:6]).strftime("%d %b %Y")
        except Exception:
            pass
    return ""


def _entry_datetime(entry) -> datetime | None:
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        try:
            return datetime(*entry.published_parsed[:6])
        except Exception:
            pass
    return None


def fetch_rss(source_name: str, rss_url: str) -> list[Article]:
    """Fetch and parse an RSS feed, returning Article objects."""
    log.info("RSS  %-25s %s", source_name, rss_url)
    cutoff = _cutoff_date()
    articles: list[Article] = []

    try:
        feed = feedparser.parse(rss_url)
        for entry in feed.entries:
            dt = _entry_datetime(entry)
            if dt and dt < cutoff:
                continue  # too old

            summary = BeautifulSoup(
                getattr(entry, "summary", "") or "", "html.parser"
            ).get_text(separator=" ", strip=True)[:500]

            articles.append(
                Article(
                    title=entry.get("title", "No title").strip(),
                    url=entry.get("link", ""),
                    source=source_name,
                    summary=summary,
                    published=_parse_date(entry),
                )
            )
    except Exception as exc:
        log.warning("Failed to fetch RSS for %s: %s", source_name, exc)

    log.info("  -> %d articles (last %d days)", len(articles), LOOKBACK_DAYS)
    return articles


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def collect_articles() -> list[Article]:
    all_articles: list[Article] = []

    for source_name, rss_url, scrape_url in SOURCES:
        if rss_url:
            all_articles.extend(fetch_rss(source_name, rss_url))

    # Score and filter
    scored = [score_article(a, KEYWORDS) for a in all_articles]
    relevant = [a for a in scored if a.score >= MIN_SCORE]

    # Sort by score descending, then by source
    relevant.sort(key=lambda a: (-a.score, a.source))

    log.info(
        "Total collected: %d  |  Relevant (score>=%d): %d",
        len(all_articles),
        MIN_SCORE,
        len(relevant),
    )
    return relevant


# ---------------------------------------------------------------------------
# Email rendering
# ---------------------------------------------------------------------------

def _keyword_badges(keywords: list[str]) -> str:
    return "".join(
        f'<span style="display:inline-block;background:#e0f2fe;color:#0369a1;'
        f'font-size:11px;padding:2px 8px;border-radius:999px;margin:2px;">{kw}</span>'
        for kw in keywords
    )


def build_html(articles: list[Article]) -> str:
    run_date = datetime.utcnow().strftime("%d %B %Y")

    # Group by source
    by_source: dict[str, list[Article]] = {}
    for a in articles:
        by_source.setdefault(a.source, []).append(a)

    source_blocks = ""
    for source, arts in by_source.items():
        rows = ""
        for a in arts:
            published_str = f'<span style="color:#9ca3af;font-size:12px;">{a.published}</span>' if a.published else ""
            rows += f"""
            <tr>
              <td style="padding:14px 0;border-bottom:1px solid #f3f4f6;vertical-align:top;">
                <a href="{a.url}" style="font-size:15px;font-weight:600;color:#1f2937;
                   text-decoration:none;line-height:1.4;">{a.title}</a><br>
                {published_str}
                <div style="margin-top:6px;">{_keyword_badges(a.matched_keywords)}</div>
                {f'<p style="margin:8px 0 0;font-size:13px;color:#6b7280;line-height:1.5;">{a.summary[:220]}...</p>' if a.summary else ""}
              </td>
            </tr>"""

        source_blocks += f"""
        <tr>
          <td style="padding:24px 0 4px;">
            <h2 style="margin:0;font-size:17px;font-weight:700;color:#0369a1;
               letter-spacing:0.03em;text-transform:uppercase;">{source}
               <span style="font-size:12px;font-weight:400;color:#9ca3af;">
                 -- {len(arts)} article{"s" if len(arts) != 1 else ""}</span>
            </h2>
          </td>
        </tr>
        <tr><td><table width="100%" cellpadding="0" cellspacing="0">{rows}</table></td></tr>
        """

    if not source_blocks:
        source_blocks = """
        <tr><td style="padding:40px;text-align:center;color:#9ca3af;">
          No relevant articles found this period.
        </td></tr>"""

    keywords_str = ", ".join(KEYWORDS)

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f9fafb;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f9fafb;padding:32px 16px;">
    <tr><td align="center">
      <table width="640" cellpadding="0" cellspacing="0"
             style="max-width:640px;background:#ffffff;border-radius:12px;
                    box-shadow:0 1px 3px rgba(0,0,0,.08);overflow:hidden;">

        <!-- Header -->
        <tr>
          <td style="background:linear-gradient(135deg,#0369a1 0%,#38bdf8 100%);
                     padding:32px 40px;text-align:center;">
            <h1 style="margin:0;color:#ffffff;font-size:24px;font-weight:700;
                       letter-spacing:0.02em;">Founder Ops Intelligence</h1>
            <p style="margin:8px 0 0;color:#e0f2fe;font-size:14px;">
              {run_date} &nbsp;·&nbsp; {len(articles)} relevant articles
            </p>
          </td>
        </tr>

        <!-- Keywords bar -->
        <tr>
          <td style="background:#f0f9ff;padding:12px 40px;border-bottom:1px solid #bae6fd;">
            <p style="margin:0;font-size:12px;color:#0369a1;">
              <strong>Tracking:</strong> {keywords_str}
            </p>
          </td>
        </tr>

        <!-- Articles -->
        <tr>
          <td style="padding:8px 40px 32px;">
            <table width="100%" cellpadding="0" cellspacing="0">
              {source_blocks}
            </table>
          </td>
        </tr>

        <!-- Footer -->
        <tr>
          <td style="background:#f9fafb;padding:20px 40px;text-align:center;
                     border-top:1px solid #f3f4f6;">
            <p style="margin:0;font-size:12px;color:#9ca3af;">
              Delivered every Monday and Thursday · Powered by Python and GitHub Actions
            </p>
          </td>
        </tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""


def build_plain(articles: list[Article]) -> str:
    run_date = datetime.utcnow().strftime("%d %B %Y")
    lines = [
        f"FOUNDER OPS INTELLIGENCE -- {run_date}",
        f"{len(articles)} relevant articles",
        "=" * 60,
        "",
    ]
    current_source = None
    for a in articles:
        if a.source != current_source:
            current_source = a.source
            lines += ["", f"-- {a.source.upper()} --", ""]
        lines += [
            f"  {a.title}",
            f"  {a.url}",
            f"  Keywords: {', '.join(a.matched_keywords)}",
            f"  {a.published}" if a.published else "",
            "",
        ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Email sending
# ---------------------------------------------------------------------------

def send_email(articles: list[Article]) -> None:
    if not all([EMAIL_SENDER, EMAIL_PASSWORD, EMAIL_RECIPIENT]):
        raise EnvironmentError(
            "EMAIL_SENDER, EMAIL_PASSWORD, and EMAIL_RECIPIENT must all be set."
        )

    run_date = datetime.utcnow().strftime("%d %b %Y")
    subject = f"Founder Ops Intelligence -- {run_date} ({len(articles)} articles)"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECIPIENT

    msg.attach(MIMEText(build_plain(articles), "plain"))
    msg.attach(MIMEText(build_html(articles), "html"))

    log.info("Connecting to %s:%s ...", SMTP_HOST, SMTP_PORT)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.sendmail(EMAIL_SENDER, EMAIL_RECIPIENT, msg.as_string())

    log.info("Email sent to %s", EMAIL_RECIPIENT)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    log.info("Starting Founder Ops Digest -- %s UTC", datetime.utcnow().strftime("%Y-%m-%d %H:%M"))
    articles = collect_articles()

    if not articles:
        log.warning("No relevant articles found -- sending empty digest anyway.")

    send_email(articles)
    log.info("Done.")


if __name__ == "__main__":
    main()
