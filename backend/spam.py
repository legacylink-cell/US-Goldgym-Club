"""Lightweight form spam checks: bots are dropped, suspected marketing/spam is flagged for review."""
import re

MIN_FILL_MS = 2500
URL_RE = re.compile(r"(https?://|www\.|\b[a-z0-9-]+\.(com|net|org|io|co|biz|info|xyz|ru|top|site|online|shop)\b)", re.I)
EMAIL_RE = re.compile(r"\S+@\S+")
FOREIGN_RE = re.compile(r"[\u0400-\u04FF\u4E00-\u9FFF\u0600-\u06FF\u0E00-\u0E7F]")
KEYWORDS = [
    "seo", "backlink", "search engine", "first page of google", "google ranking", "rank your website",
    "website traffic", "increase traffic", "web design services", "website redesign", "marketing services",
    "digital marketing", "lead generation", "social media marketing", "guest post", "sponsored post",
    "virtual assistant", "outsourc", "app development", "development team",
    "crypto", "bitcoin", "forex", "investment opportunity", "casino", "sports betting", "payday loan", "viagra",
    "cbd", "promote your business", "boost your sales", "free quote for your website",
    "ai chatbot", "explainer video", "business funding", "merchant cash", "our agency", "white label",
]


def is_bot(honeypot: str, elapsed_ms) -> bool:
    if (honeypot or "").strip():
        return True
    return elapsed_ms is not None and elapsed_ms < MIN_FILL_MS


def spam_reason(name: str = "", message: str = "") -> str:
    """Returns a short reason when the submission looks like spam/marketing, else ''."""
    name, message = name or "", message or ""
    text = f"{name} {message}".lower()
    urls = len(URL_RE.findall(EMAIL_RE.sub(" ", message)))
    hits = [k for k in KEYWORDS if re.search(rf"\b{re.escape(k)}", text)]
    if URL_RE.search(EMAIL_RE.sub(" ", name)):
        return "Link in name"
    if urls >= 2:
        return "Multiple links"
    if len(hits) >= 2 or (hits and urls):
        return f"Marketing words: {', '.join(hits[:3])}"
    if len(FOREIGN_RE.findall(text)) > 10:
        return "Foreign-script message"
    return ""
