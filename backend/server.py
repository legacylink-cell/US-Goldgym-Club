from dotenv import load_dotenv
from pathlib import Path
import os

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends, BackgroundTasks
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, EmailStr, BeforeValidator
from typing import List, Optional, Annotated
from datetime import datetime, timezone, timedelta
from bson import ObjectId
import logging
import jwt
import bcrypt
from urllib.parse import urlparse
import secrets
import re
import csv
import io
import html as html_lib
import bleach
import httpx
import icalendar
import mailer
import spam
import recurring_ical_events
from zoneinfo import ZoneInfo

# ---------------- DB ----------------
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

JWT_ALGORITHM = "HS256"

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ---------------- Helpers ----------------
PyObjectId = Annotated[str, BeforeValidator(str)]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def get_jwt_secret() -> str:
    return os.environ["JWT_SECRET"]


def create_access_token(user_id: str, email: str) -> str:
    payload = {"sub": user_id, "email": email,
               "exp": datetime.now(timezone.utc) + timedelta(minutes=60), "type": "access"}
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    payload = {"sub": user_id, "exp": datetime.now(timezone.utc) + timedelta(days=7), "type": "refresh"}
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def set_auth_cookies(response: Response, access: str, refresh: str):
    response.set_cookie("access_token", access, httponly=True, secure=True, samesite="none", max_age=3600, path="/")
    response.set_cookie("refresh_token", refresh, httponly=True, secure=True, samesite="none", max_age=604800, path="/")


def serialize_user(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "email": doc["email"],
        "name": doc.get("name", ""),
        "phone": doc.get("phone", ""),
        "role": doc.get("role", "parent"),
        "created_at": doc.get("created_at"),
    }


async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    if not token:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def require_admin(request: Request) -> dict:
    user = await get_current_user(request)
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


# ---------------- Analytics helpers ----------------
BOT_RE = re.compile(
    r"(bot|spider|crawl|slurp|headless|playwright|puppeteer|lighthouse|"
    r"curl|wget|python-requests|node-fetch|monitor|pingdom|uptime|scan|preview)",
    re.I,
)

LOCAL_STATE = "Texas"

ANALYTICS_PROGRAM_PATHS = ["/preschool", "/recreational", "/competitive", "/cheer", "/college-recruits"]

ANALYTICS_PROGRAM_NAMES = {
    "/preschool": "Preschool",
    "/recreational": "Recreational",
    "/competitive": "Competitive Team",
    "/cheer": "Cheer & Tumbling",
    "/college-recruits": "College Recruits",
}


def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        return xff.split(",")[0].strip()
    real = request.headers.get("x-real-ip", "")
    if real:
        return real.strip()
    return request.client.host if request.client else ""


def _is_private_ip(ip: str) -> bool:
    if not ip:
        return True
    if ip in ("127.0.0.1", "::1", "localhost"):
        return True
    return ip.startswith(("10.", "192.168.", "172.16.", "172.17.", "172.18.",
                          "172.19.", "172.2", "172.30.", "172.31.", "fe80", "fc", "fd"))


async def geo_lookup(ip: str) -> dict:
    if _is_private_ip(ip):
        return {}
    cached = await db.geo_cache.find_one({"_id": ip})
    if cached:
        return {"city": cached.get("city", ""), "state": cached.get("state", ""),
                "country": cached.get("country", "")}
    try:
        async with httpx.AsyncClient(timeout=2.5) as c:
            r = await c.get(f"http://ip-api.com/json/{ip}",
                            params={"fields": "status,city,regionName,country"})
            d = r.json()
            if d.get("status") == "success":
                geo = {"city": d.get("city", ""), "state": d.get("regionName", ""),
                       "country": d.get("country", "")}
                await db.geo_cache.insert_one(
                    {"_id": ip, **geo, "created_at": datetime.now(timezone.utc).isoformat()})
                return geo
    except Exception:
        pass
    return {}


# ---------------- Models ----------------
class RegisterInput(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = ""
    password: str = Field(min_length=6)


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class LeadInput(BaseModel):
    name: str
    email: EmailStr
    phone: str
    child_name: Optional[str] = ""
    child_age: Optional[str] = ""
    program: str
    frequency: Optional[str] = ""
    message: Optional[str] = ""
    website: Optional[str] = ""          # honeypot - real visitors never see or fill it
    elapsed_ms: Optional[int] = None


class ContactInput(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = ""
    topic: str
    message: str
    website: Optional[str] = ""          # honeypot - real visitors never see or fill it
    elapsed_ms: Optional[int] = None


class ClientErrorInput(BaseModel):
    message: Optional[str] = ""
    stack: Optional[str] = ""
    componentStack: Optional[str] = ""
    url: Optional[str] = ""
    userAgent: Optional[str] = ""


class NewsletterInput(BaseModel):
    email: EmailStr
    name: Optional[str] = ""
    website: Optional[str] = ""          # honeypot - real visitors never see or fill it
    elapsed_ms: Optional[int] = None


class AnalyticsEventInput(BaseModel):
    type: str                       # pageview | click | scroll
    path: Optional[str] = ""
    category: Optional[str] = ""    # program | cta
    label: Optional[str] = ""       # program path or cta name
    device: Optional[str] = "desktop"
    load_time_ms: Optional[int] = None
    session_id: Optional[str] = ""
    referrer: Optional[str] = ""
    hour: Optional[int] = None       # visitor local hour 0-23 (pageview)
    dow: Optional[int] = None        # visitor local day-of-week 0=Sun..6=Sat
    depth: Optional[int] = None      # max scroll depth % (scroll events)


class BookingInput(BaseModel):
    booking_type: str            # birthday_party, camp, event, trial
    item_name: str               # package / camp / event name
    date: str
    time_slot: Optional[str] = ""
    child_name: Optional[str] = ""
    num_kids: Optional[int] = 1
    notes: Optional[str] = ""
    price: Optional[str] = ""
    waiver_signed_name: str
    waiver_agreed: bool


# ---------------- Auth Endpoints ----------------
@api_router.post("/auth/register")
async def register(data: RegisterInput, response: Response):
    email = data.email.lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    doc = {
        "email": email, "name": data.name, "phone": data.phone or "",
        "password_hash": hash_password(data.password), "role": "parent",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    res = await db.users.insert_one(doc)
    doc["_id"] = res.inserted_id
    uid = str(res.inserted_id)
    set_auth_cookies(response, create_access_token(uid, email), create_refresh_token(uid))
    return serialize_user(doc)


@api_router.post("/auth/login")
async def login(data: LoginInput, response: Response):
    email = data.email.lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    uid = str(user["_id"])
    set_auth_cookies(response, create_access_token(uid, email), create_refresh_token(uid))
    return serialize_user(user)


@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")
    return {"message": "Logged out"}


@api_router.get("/auth/me")
async def me(user: dict = Depends(get_current_user)):
    return serialize_user(user)


@api_router.post("/auth/refresh")
async def refresh(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="No refresh token")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        uid = str(user["_id"])
        set_auth_cookies(response, create_access_token(uid, user["email"]), create_refresh_token(uid))
        return serialize_user(user)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")


GUARD_FIELDS = {"website", "elapsed_ms"}
NOT_SPAM = {"spam": {"$ne": True}}
SPAM_COLLECTIONS = {"leads": "leads", "contacts": "contacts", "newsletter": "newsletter_subscribers"}


# ---------------- Leads (Request Pricing) ----------------
@api_router.post("/leads")
async def create_lead(data: LeadInput, background: BackgroundTasks):
    if spam.is_bot(data.website, data.elapsed_ms):
        return {"id": "", "message": "Request received"}
    doc = data.model_dump(exclude=GUARD_FIELDS)
    doc["created_at"] = datetime.now(timezone.utc).isoformat()
    doc["status"] = "new"
    reason = spam.spam_reason(data.name, f"{data.message} {data.child_name}")
    if reason:
        doc.update(spam=True, spam_reason=reason)
    res = await db.leads.insert_one(doc)
    if not reason:
        background.add_task(mailer.notify_staff, "lead", {
            "Name": data.name, "Email": data.email, "Phone": data.phone,
            "Child": data.child_name, "Child age": data.child_age,
            "Program": data.program, "Frequency": data.frequency, "Message": data.message,
        }, data.email)
    return {"id": str(res.inserted_id), "message": "Request received"}


@api_router.get("/admin/leads")
async def list_leads(admin: dict = Depends(require_admin)):
    docs = await db.leads.find(NOT_SPAM).sort("created_at", -1).to_list(1000)
    for d in docs:
        d["id"] = str(d.pop("_id"))
    return docs


# ---------------- Contact ----------------
@api_router.post("/contact")
async def create_contact(data: ContactInput, background: BackgroundTasks):
    if spam.is_bot(data.website, data.elapsed_ms):
        return {"id": "", "message": "Message sent"}
    doc = data.model_dump(exclude=GUARD_FIELDS)
    doc["created_at"] = datetime.now(timezone.utc).isoformat()
    doc["status"] = "new"
    reason = spam.spam_reason(data.name, data.message)
    if reason:
        doc.update(spam=True, spam_reason=reason)
    res = await db.contacts.insert_one(doc)
    if not reason:
        background.add_task(mailer.notify_staff, "contact", {
            "Topic": data.topic, "Name": data.name, "Email": data.email,
            "Phone": data.phone, "Message": data.message,
        }, data.email)
    return {"id": str(res.inserted_id), "message": "Message sent"}


@api_router.post("/client-error")
async def report_client_error(data: ClientErrorInput):
    doc = data.model_dump()
    doc["created_at"] = datetime.now(timezone.utc).isoformat()
    await db.client_errors.insert_one(doc)
    logger.error("CLIENT ERROR REPORT | url=%s | ua=%s | message=%s | stack=%s | componentStack=%s",
                 data.url, data.userAgent, data.message, (data.stack or "")[:1500], (data.componentStack or "")[:1500])
    return {"ok": True}



# ---------------- Newsletter / Email List ----------------
@api_router.post("/newsletter")
async def subscribe_newsletter(data: NewsletterInput, background: BackgroundTasks):
    if spam.is_bot(data.website, data.elapsed_ms):
        return {"message": "You're on the list!", "already": False}
    email = data.email.lower()
    existing = await db.newsletter_subscribers.find_one({"email": email})
    if existing:
        return {"message": "You're already on the list!", "already": True}
    reason = spam.spam_reason(data.name)
    doc = {"email": email, "name": data.name or "", "created_at": datetime.now(timezone.utc).isoformat()}
    if reason:
        doc.update(spam=True, spam_reason=reason)
    await db.newsletter_subscribers.insert_one(doc)
    if not reason:
        background.add_task(mailer.notify_staff, "newsletter", {"Email": email, "Name": data.name or ""}, email)
    return {"message": "You're on the list!", "already": False}


@api_router.get("/admin/newsletter")
async def list_newsletter(admin: dict = Depends(require_admin)):
    docs = await db.newsletter_subscribers.find(NOT_SPAM).sort("created_at", -1).to_list(2000)
    for d in docs:
        d["id"] = str(d.pop("_id"))
    return docs


@api_router.get("/admin/contacts")
async def list_contacts(admin: dict = Depends(require_admin)):
    docs = await db.contacts.find(NOT_SPAM).sort("created_at", -1).to_list(1000)
    for d in docs:
        d["id"] = str(d.pop("_id"))
    return docs


# ---------------- Bookings ----------------
@api_router.post("/bookings")
async def create_booking(data: BookingInput, background: BackgroundTasks, user: dict = Depends(get_current_user)):
    if not data.waiver_agreed:
        raise HTTPException(status_code=400, detail="Waiver must be signed to complete booking")
    doc = data.model_dump()
    doc["user_id"] = str(user["_id"])
    doc["user_email"] = user["email"]
    doc["user_name"] = user.get("name", "")
    doc["status"] = "confirmed"
    doc["created_at"] = datetime.now(timezone.utc).isoformat()
    res = await db.bookings.insert_one(doc)
    background.add_task(mailer.notify_staff, "booking", {
        "Type": data.booking_type, "Item": data.item_name, "Date": data.date,
        "Time": data.time_slot, "Child": data.child_name, "Kids": data.num_kids,
        "Price": data.price, "Notes": data.notes,
        "Name": doc["user_name"], "Email": doc["user_email"],
    }, doc["user_email"])
    return {"id": str(res.inserted_id), "message": "Booking confirmed"}


@api_router.get("/bookings/me")
async def my_bookings(user: dict = Depends(get_current_user)):
    docs = await db.bookings.find({"user_id": str(user["_id"])}).sort("created_at", -1).to_list(1000)
    for d in docs:
        d["id"] = str(d.pop("_id"))
    return docs


@api_router.get("/admin/bookings")
async def list_bookings(admin: dict = Depends(require_admin)):
    docs = await db.bookings.find().sort("created_at", -1).to_list(1000)
    for d in docs:
        d["id"] = str(d.pop("_id"))
    return docs


STATUS_COLLECTIONS = {
    "leads": "leads",
    "contacts": "contacts",
    "bookings": "bookings",
    "newsletter": "newsletter_subscribers",
}


class StatusInput(BaseModel):
    status: str  # "new" | "contacted" - follow-up state, separate from a booking's own status


@api_router.patch("/admin/{kind}/{item_id}/status")
async def set_status(kind: str, item_id: str, data: StatusInput, admin: dict = Depends(require_admin)):
    if kind not in STATUS_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Unknown list")
    if data.status not in ("new", "contacted"):
        raise HTTPException(status_code=400, detail="Status must be 'new' or 'contacted'")
    try:
        oid = ObjectId(item_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")
    now = datetime.now(timezone.utc).isoformat()
    res = await db[STATUS_COLLECTIONS[kind]].update_one(
        {"_id": oid},
        {"$set": {"contact_status": data.status, "contact_status_at": now}},
    )
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"ok": True, "contact_status": data.status, "contact_status_at": now}


@api_router.delete("/admin/{kind}/{item_id}")
async def delete_item(kind: str, item_id: str, admin: dict = Depends(require_admin)):
    """Remove a single request/message (spam or test entries)."""
    if kind not in STATUS_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Unknown list")
    try:
        oid = ObjectId(item_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")
    res = await db[STATUS_COLLECTIONS[kind]].delete_one({"_id": oid})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"ok": True, "deleted": item_id}


class BulkDeleteInput(BaseModel):
    ids: List[str]


@api_router.post("/admin/{kind}/bulk-delete")
async def bulk_delete(kind: str, data: BulkDeleteInput, admin: dict = Depends(require_admin)):
    if kind not in STATUS_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Unknown list")
    try:
        oids = [ObjectId(i) for i in data.ids]
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")
    res = await db[STATUS_COLLECTIONS[kind]].delete_many({"_id": {"$in": oids}})
    return {"ok": True, "deleted": res.deleted_count}


@api_router.get("/admin/spam")
async def list_spam(admin: dict = Depends(require_admin)):
    out = []
    for kind, coll in SPAM_COLLECTIONS.items():
        for d in await db[coll].find({"spam": True}).sort("created_at", -1).to_list(1000):
            d["id"] = str(d.pop("_id"))
            d["kind"] = kind
            out.append(d)
    out.sort(key=lambda d: d.get("created_at", ""), reverse=True)
    return out


class SpamInput(BaseModel):
    spam: bool


@api_router.patch("/admin/{kind}/{item_id}/spam")
async def set_spam(kind: str, item_id: str, data: SpamInput, admin: dict = Depends(require_admin)):
    if kind not in SPAM_COLLECTIONS:
        raise HTTPException(status_code=404, detail="Unknown list")
    try:
        oid = ObjectId(item_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")
    update = {"$set": {"spam": True, "spam_reason": "Marked by admin"}} if data.spam else {"$unset": {"spam": "", "spam_reason": ""}}
    res = await db[SPAM_COLLECTIONS[kind]].update_one({"_id": oid}, update)
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"ok": True, "spam": data.spam}


@api_router.get("/admin/stats")
async def admin_stats(admin: dict = Depends(require_admin)):
    return {
        "leads": await db.leads.count_documents(NOT_SPAM),
        "contacts": await db.contacts.count_documents(NOT_SPAM),
        "bookings": await db.bookings.count_documents({}),
        "parents": await db.users.count_documents({"role": "parent"}),
        "subscribers": await db.newsletter_subscribers.count_documents(NOT_SPAM),
        "spam": sum([await db[c].count_documents({"spam": True}) for c in SPAM_COLLECTIONS.values()]),
    }


# ---------------- Events / Calendar ----------------
@api_router.get("/events")
async def list_events(category: Optional[str] = None):
    query = {}
    if category and category != "all":
        query["category"] = category
    docs = await db.events.find(query).sort("date", 1).to_list(1000)
    for d in docs:
        d["id"] = str(d.pop("_id"))
    return docs


GCAL_ICS_URL = "https://calendar.google.com/calendar/ical/usgoldgym%40gmail.com/public/basic.ics"
GYM_TZ = ZoneInfo("America/Chicago")
_ics_cache: dict = {"fetched_at": None, "text": ""}


# Google Calendar descriptions arrive as HTML (bold, lists, links) when staff format an
# event in the Google UI, and as plain text with newlines when they do not. Sanitize to a
# small allowlist so the site can render the formatting instead of printing raw tags.
_GCAL_ALLOWED_TAGS = ["b", "strong", "i", "em", "u", "br", "p", "ul", "ol", "li", "span", "div"]
_GCAL_ALLOWED_ATTRS = {"a": ["href", "title"]}
_HTML_HINT = re.compile(r"<(br|b|u|i|p|ul|ol|li|a|strong|em|div|span)\b", re.I)


def _gcal_description(raw: str) -> tuple[str, str]:
    """Return (safe_html, plain_text) for an event description."""
    raw = (raw or "").strip()
    if not raw:
        return "", ""

    plain = html_lib.unescape(bleach.clean(raw, tags=[], strip=True))
    plain = re.sub(r"[ \t]*\n[ \t]*", "\n", plain).strip()

    if _HTML_HINT.search(raw):
        safe = bleach.clean(
            raw,
            tags=_GCAL_ALLOWED_TAGS + ["a"],
            attributes=_GCAL_ALLOWED_ATTRS,
            strip=True,
        )
    else:
        safe = bleach.clean(raw, tags=[], strip=True).replace("\n", "<br>")

    safe = bleach.linkify(safe, callbacks=[], parse_email=True)
    # Uniform link behaviour; bleach stripped any author-supplied target/rel above.
    safe = re.sub(r"<a\s+", '<a target="_blank" rel="noopener noreferrer" ', safe)
    return safe.strip(), plain



def _gcal_category(title: str) -> str:
    t = (title or "").lower()
    if any(w in t for w in ("closed", "closure", "cancel")):
        return "closed"
    if "open gym" in t:
        return "open_gym"
    if "clinic" in t:
        return "clinic"
    if "camp" in t:
        return "camp"
    return "special_event"


async def _gcal_ics() -> str:
    now = datetime.now(timezone.utc)
    fetched = _ics_cache["fetched_at"]
    if fetched and (now - fetched).total_seconds() < 600 and _ics_cache["text"]:
        return _ics_cache["text"]
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
        r = await c.get(GCAL_ICS_URL)
    r.raise_for_status()
    _ics_cache.update({"fetched_at": now, "text": r.text})
    return r.text


@api_router.get("/gcal/events")
async def gcal_events(months_back: int = 2, months_ahead: int = 10):
    """Public Google Calendar feed, recurrences expanded, shaped for the site calendar."""
    try:
        text = await _gcal_ics()
    except Exception as exc:
        logger.warning("Google Calendar fetch failed: %s", exc)
        raise HTTPException(status_code=502, detail="Calendar is temporarily unavailable")

    cal = icalendar.Calendar.from_ical(text)
    today = datetime.now(GYM_TZ).date()
    start = today.replace(day=1) - timedelta(days=31 * months_back)
    end = today.replace(day=1) + timedelta(days=31 * months_ahead)

    out = []
    for ev in recurring_ical_events.of(cal).between(start, end):
        dt = ev["DTSTART"].dt
        title = str(ev.get("SUMMARY") or "Event").strip()
        all_day = not isinstance(dt, datetime)
        if all_day:
            day, time_label = dt, "All day"
        else:
            local = dt.astimezone(GYM_TZ)
            day = local.date()
            time_label = local.strftime("%-I:%M %p").lower().replace(":00", "")
            dtend = ev.get("DTEND")
            if dtend is not None and isinstance(dtend.dt, datetime):
                time_label += f" – {dtend.dt.astimezone(GYM_TZ).strftime('%-I:%M %p').lower().replace(':00', '')}"
        desc_html, desc_plain = _gcal_description(str(ev.get("DESCRIPTION") or ""))
        out.append({
            "id": f"{day.isoformat()}-{re.sub(r'[^a-z0-9]+', '-', title.lower())}-{len(out)}",
            "title": title,
            "date": day.isoformat(),
            "time": time_label,
            "all_day": all_day,
            "category": _gcal_category(title),
            "location": str(ev.get("LOCATION") or ""),
            "description": desc_plain,
            "description_html": desc_html,
        })
    out.sort(key=lambda e: (e["date"], e["time"]))
    return out


# Weekly class schedule, edited by staff in a Google Sheet shared as "Anyone with the link - Viewer".
# Columns: Day | Time | Class | Note, plus optional Length | Price (otherwise set by class name). Leave the link empty to use the schedule built into the site.
CLASS_SCHEDULE_SHEET_URL = ""
_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_sheet_cache: dict = {"fetched_at": None, "days": None}


def _sheet_csv_url(link: str) -> str:
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", link)
    gid = re.search(r"[#?&]gid=(\d+)", link)
    return f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv&gid={gid.group(1) if gid else 0}"


def _parse_schedule(text: str) -> list:
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return []
    head = [h.strip().lower() for h in rows[0]]
    col = lambda name: head.index(name) if name in head else None
    i_day, i_time, i_cls, i_note = col("day"), col("time"), col("class"), col("note")
    i_len, i_price = col("length"), col("price")
    if None in (i_day, i_time, i_cls):
        raise ValueError("Sheet needs Day, Time and Class columns")
    by_day: dict = {}
    for r in rows[1:]:
        cell = lambda i: (r[i].strip() if i is not None and i < len(r) else "")
        day = next((d for d in _WEEK if cell(i_day).lower()[:3] == d.lower()[:3]), None)
        name, raw_time = cell(i_cls), cell(i_time)
        if not day or not name or not raw_time:
            continue
        tm = re.match(r"^\s*(\d{1,2}(?::\d{2})?)\s*([ap])?\.?\s*m?\.?\s*$", raw_time, re.I)
        if not tm:
            continue
        t = tm.group(1) if ":" in tm.group(1) else f"{tm.group(1)}:00"
        ampm = (tm.group(2) or ("a" if day == "Saturday" else "p")).lower() + "m"
        hour = int(t.split(":")[0]) % 12 + (12 if ampm == "pm" else 0)
        cls = {"time": t, "ampm": ampm, "name": name, "_sort": hour * 60 + int(t.split(":")[1])}
        for key, idx in (("note", i_note), ("length", i_len), ("price", i_price)):
            if cell(idx):
                cls[key] = cell(idx)
        by_day.setdefault(day, []).append(cls)
    days = []
    for d in _WEEK:
        if d in by_day:
            classes = sorted(by_day[d], key=lambda c: c["_sort"])
            for c in classes:
                c.pop("_sort")
            days.append({"day": d, "short": d[:3], "classes": classes})
    return days


@api_router.get("/class-schedule")
async def class_schedule():
    """Weekly schedule from the staff Google Sheet; source 'builtin' tells the site to use its own copy."""
    if not CLASS_SCHEDULE_SHEET_URL:
        return {"source": "builtin", "days": []}
    now = datetime.now(timezone.utc)
    fetched = _sheet_cache["fetched_at"]
    if fetched and (now - fetched).total_seconds() < 60 and _sheet_cache["days"]:
        return {"source": "sheet", "days": _sheet_cache["days"]}
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as c:
            r = await c.get(_sheet_csv_url(CLASS_SCHEDULE_SHEET_URL))
        r.raise_for_status()
        if "text/csv" not in r.headers.get("content-type", ""):
            raise ValueError("Sheet is not shared as 'Anyone with the link'")
        days = _parse_schedule(r.content.decode("utf-8-sig"))
        if not days:
            raise ValueError("Sheet has no class rows")
    except Exception as exc:
        logger.warning("Class schedule sheet fetch failed: %s", exc)
        if _sheet_cache["days"]:
            return {"source": "sheet", "days": _sheet_cache["days"]}
        return {"source": "builtin", "days": []}
    _sheet_cache.update({"fetched_at": now, "days": days})
    return {"source": "sheet", "days": days}



# ---------------- Analytics ----------------
async def local_market_filter(since: str) -> dict:
    """Drop sessions whose IP resolved outside Texas (unknown geo is kept)."""
    out = await db.analytics_events.distinct(
        "session_id",
        {"type": "pageview", "created_at": {"$gte": since},
         "state": {"$nin": ["", None, LOCAL_STATE]}},
    )
    out = [s for s in out if s]
    return {"session_id": {"$nin": out}} if out else {}


@api_router.post("/analytics/track")
async def track_event(data: AnalyticsEventInput, request: Request):
    ua = request.headers.get("user-agent", "")
    if BOT_RE.search(ua):
        return {"ok": True, "skipped": "bot"}
    geo = {}
    if data.type == "pageview":
        geo = await geo_lookup(get_client_ip(request))
    now = datetime.now(timezone.utc)
    doc = data.model_dump()
    doc.update({
        "ua": ua[:300],
        "city": geo.get("city", ""),
        "state": geo.get("state", ""),
        "country": geo.get("country", ""),
        "created_at": now.isoformat(),
    })
    await db.analytics_events.insert_one(doc)
    return {"ok": True}


@api_router.get("/admin/analytics")
async def get_analytics(days: int = 30, admin: dict = Depends(require_admin)):
    days = max(1, min(days, 365))
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=days)).isoformat()
    not_admin_path = {"$not": re.compile(r"^/(admin|login|register|dashboard)")}

    # Local market only: this is a Roanoke, TX gym, so any session whose IP resolved
    # to a state outside Texas is dropped from every KPI. Sessions with unknown geo
    # (private IPs, failed lookups) are kept.
    prev_start = (now - timedelta(days=days * 2)).isoformat()
    local_only = await local_market_filter(prev_start)

    pv_match = {"type": "pageview", "created_at": {"$gte": cutoff}, "path": not_admin_path, **local_only}
    click_match = {"type": "click", "created_at": {"$gte": cutoff}, **local_only}

    async def agg(coll, pipeline):
        return await coll.aggregate(pipeline).to_list(2000)

    pageviews = await db.analytics_events.count_documents(pv_match)
    sessions = await db.analytics_events.distinct("session_id", pv_match)
    unique_visitors = len([s for s in sessions if s])

    device_rows = await agg(db.analytics_events, [
        {"$match": pv_match},
        {"$group": {"_id": {"$ifNull": ["$device", "desktop"]}, "count": {"$sum": 1}}},
    ])
    device_split = {(r["_id"] or "desktop"): r["count"] for r in device_rows}

    load_rows = await agg(db.analytics_events, [
        {"$match": {**pv_match, "load_time_ms": {"$ne": None, "$gt": 0}}},
        {"$group": {"_id": {"$cond": [{"$eq": ["$device", "mobile"]}, "mobile", "web"]},
                    "avg": {"$avg": "$load_time_ms"}, "count": {"$sum": 1}}},
    ])
    load_time = {r["_id"]: {"avg_ms": round(r["avg"]), "samples": r["count"]} for r in load_rows}

    program_rows = await agg(db.analytics_events, [
        {"$match": {**click_match, "category": "program"}},
        {"$group": {"_id": "$label", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 20},
    ])
    top_programs = [{"program": r["_id"], "clicks": r["count"]} for r in program_rows if r["_id"]]

    cta_rows = await agg(db.analytics_events, [
        {"$match": {**click_match, "category": "cta"}},
        {"$group": {"_id": "$label", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ])
    cta_clicks = [{"cta": r["_id"], "clicks": r["count"]} for r in cta_rows if r["_id"]]

    loc_rows = await agg(db.analytics_events, [
        {"$match": {**pv_match, "city": {"$nin": ["", None]}, "state": LOCAL_STATE}},
        {"$group": {"_id": {"city": "$city", "state": "$state"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 25},
    ])
    by_location = [{"city": r["_id"]["city"], "state": r["_id"].get("state", ""), "views": r["count"]}
                   for r in loc_rows]

    page_rows = await agg(db.analytics_events, [
        {"$match": pv_match},
        {"$group": {"_id": "$path", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 15},
    ])
    top_pages = [{"path": (r["_id"] or "/"), "views": r["count"]} for r in page_rows]

    ref_rows = await agg(db.analytics_events, [
        {"$match": {**pv_match, "referrer": {"$nin": ["", None]}}},
        {"$group": {"_id": "$referrer", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 15},
    ])
    top_referrers = [{"referrer": r["_id"], "count": r["count"]} for r in ref_rows]

    # peak times heatmap (day-of-week x hour, visitor local time)
    peak_rows = await agg(db.analytics_events, [
        {"$match": {**pv_match, "hour": {"$ne": None}, "dow": {"$ne": None}}},
        {"$group": {"_id": {"dow": "$dow", "hour": "$hour"}, "count": {"$sum": 1}}},
    ])
    peak_times = [{"dow": r["_id"]["dow"], "hour": r["_id"]["hour"], "count": r["count"]} for r in peak_rows]

    # scroll depth per page (how far visitors read)
    scroll_rows = await agg(db.analytics_events, [
        {"$match": {"type": "scroll", "created_at": {"$gte": cutoff}, "depth": {"$ne": None}, "path": not_admin_path, **local_only}},
        {"$group": {"_id": "$path", "avg": {"$avg": "$depth"}, "samples": {"$sum": 1},
                    "bottom": {"$sum": {"$cond": [{"$gte": ["$depth", 90]}, 1, 0]}}}},
        {"$sort": {"samples": -1}}, {"$limit": 15},
    ])
    scroll_depth = [{"path": (r["_id"] or "/"), "avg_depth": round(r["avg"]), "samples": r["samples"],
                     "reached_bottom_pct": round(r["bottom"] / r["samples"] * 100) if r["samples"] else 0}
                    for r in scroll_rows]

    # exit pages (last page viewed per session)
    exit_rows = await agg(db.analytics_events, [
        {"$match": pv_match},
        {"$sort": {"created_at": 1}},
        {"$group": {"_id": "$session_id", "last": {"$last": "$path"}}},
        {"$group": {"_id": "$last", "exits": {"$sum": 1}}},
        {"$sort": {"exits": -1}}, {"$limit": 15},
    ])
    exit_pages = [{"path": (r["_id"] or "/"), "exits": r["exits"]} for r in exit_rows]

    pv_day = await agg(db.analytics_events, [
        {"$match": pv_match},
        {"$group": {"_id": {"$substrCP": ["$created_at", 0, 10]}, "count": {"$sum": 1}}},
    ])
    pv_by_day = {r["_id"]: r["count"] for r in pv_day}

    lead_day = await agg(db.leads, [
        {"$match": {"created_at": {"$gte": cutoff}, **NOT_SPAM}},
        {"$group": {"_id": {"$substrCP": ["$created_at", 0, 10]}, "count": {"$sum": 1}}},
    ])
    leads_by_day = {r["_id"]: r["count"] for r in lead_day}

    sub_day = await agg(db.newsletter_subscribers, [
        {"$match": {"created_at": {"$gte": cutoff}, **NOT_SPAM}},
        {"$group": {"_id": {"$substrCP": ["$created_at", 0, 10]}, "count": {"$sum": 1}}},
    ])
    subs_by_day = {r["_id"]: r["count"] for r in sub_day}

    series = []
    for i in range(days, -1, -1):
        d = (now - timedelta(days=i)).strftime("%Y-%m-%d")
        series.append({"date": d, "pageviews": pv_by_day.get(d, 0),
                       "leads": leads_by_day.get(d, 0), "signups": subs_by_day.get(d, 0)})

    total_leads = await db.leads.count_documents({"created_at": {"$gte": cutoff}, **NOT_SPAM})
    total_signups = await db.newsletter_subscribers.count_documents({"created_at": {"$gte": cutoff}, **NOT_SPAM})

    # previous period (for trend arrows)
    prev_win = {"$gte": prev_start, "$lt": cutoff}
    prev_pageviews = await db.analytics_events.count_documents({"type": "pageview", "created_at": prev_win, **local_only})
    prev_sessions = await db.analytics_events.distinct("session_id", {"created_at": prev_win, **local_only})
    prev_unique = len([s for s in prev_sessions if s])
    prev_leads = await db.leads.count_documents({"created_at": prev_win, **NOT_SPAM})
    prev_signups = await db.newsletter_subscribers.count_documents({"created_at": prev_win, **NOT_SPAM})
    totals_prev = {
        "pageviews": prev_pageviews,
        "unique_visitors": prev_unique,
        "leads": prev_leads,
        "signups": prev_signups,
        "conversion_rate": round(prev_leads / prev_unique * 100, 1) if prev_unique else 0,
    }

    # trial funnel (distinct sessions reaching each stage in this period)
    def _n(lst):
        return len([x for x in lst if x])
    prog_sessions = await db.analytics_events.distinct(
        "session_id", {"type": "pageview", "path": {"$in": ANALYTICS_PROGRAM_PATHS}, "created_at": {"$gte": cutoff}, **local_only})
    cta_sessions = await db.analytics_events.distinct(
        "session_id", {"type": "click", "category": "cta",
                       "label": {"$in": ["book_free_trial", "request_pricing"]}, "created_at": {"$gte": cutoff},
                       **local_only})
    sub_sessions = await db.analytics_events.distinct(
        "session_id", {"type": "conversion", "created_at": {"$gte": cutoff}, **local_only})
    funnel = [
        {"stage": "Viewed a Program", "sessions": _n(prog_sessions)},
        {"stage": "Clicked Trial / Pricing", "sessions": _n(cta_sessions)},
        {"stage": "Submitted a Request", "sessions": _n(sub_sessions)},
    ]

    # per-program funnel (session attribution)
    cta_set = {s for s in cta_sessions if s}
    sub_set = {s for s in sub_sessions if s}
    prog_view_rows = await agg(db.analytics_events, [
        {"$match": {"type": "pageview", "path": {"$in": ANALYTICS_PROGRAM_PATHS}, "created_at": {"$gte": cutoff}, **local_only}},
        {"$group": {"_id": "$path", "sessions": {"$addToSet": "$session_id"}}},
    ])
    funnel_by_program = []
    for r in prog_view_rows:
        vs = {s for s in r["sessions"] if s}
        viewed = len(vs)
        clicked = len(vs & cta_set)
        submitted = len(vs & sub_set)
        funnel_by_program.append({
            "program": r["_id"], "viewed": viewed, "clicked": clicked, "submitted": submitted,
            "conv_rate": round(submitted / viewed * 100, 1) if viewed else 0,
        })
    funnel_by_program.sort(key=lambda x: x["viewed"], reverse=True)

    # week-over-week drop alerts
    wk1 = (now - timedelta(days=7)).isoformat()
    wk2 = (now - timedelta(days=14)).isoformat()
    subs_this = await db.analytics_events.count_documents({"type": "conversion", "created_at": {"$gte": wk1}, **local_only})
    subs_prev = await db.analytics_events.count_documents({"type": "conversion", "created_at": {"$gte": wk2, "$lt": wk1}, **local_only})
    leads_this = await db.leads.count_documents({"created_at": {"$gte": wk1}, **NOT_SPAM})
    leads_prev = await db.leads.count_documents({"created_at": {"$gte": wk2, "$lt": wk1}, **NOT_SPAM})
    alerts = []
    if subs_prev >= 2 and subs_this <= subs_prev * 0.7:
        drop = round((subs_prev - subs_this) / subs_prev * 100)
        alerts.append({"level": "warning", "title": "Trial submissions dropping",
                       "message": f"Trial/pricing form submissions fell {drop}% this week ({subs_this}) vs last week ({subs_prev}). Consider a promo or a follow-up push."})
    if leads_prev >= 3 and leads_this <= leads_prev * 0.6:
        drop = round((leads_prev - leads_this) / leads_prev * 100)
        alerts.append({"level": "warning", "title": "Pricing requests dropping",
                       "message": f"Pricing requests fell {drop}% this week ({leads_this}) vs last week ({leads_prev})."})

    return {
        "range_days": days,
        "alerts": alerts,
        "funnel_by_program": funnel_by_program,
        "totals": {
            "pageviews": pageviews,
            "unique_visitors": unique_visitors,
            "leads": total_leads,
            "signups": total_signups,
            "conversion_rate": round(total_leads / unique_visitors * 100, 1) if unique_visitors else 0,
        },
        "totals_prev": totals_prev,
        "funnel": funnel,
        "device_split": device_split,
        "load_time": load_time,
        "top_programs": top_programs,
        "cta_clicks": cta_clicks,
        "by_location": by_location,
        "top_pages": top_pages,
        "top_referrers": top_referrers,
        "peak_times": peak_times,
        "scroll_depth": scroll_depth,
        "exit_pages": exit_pages,
        "timeseries": series,
    }


@api_router.get("/top-program")
async def top_program():
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=90)).isoformat()
    local_only = await local_market_filter(cutoff)
    rows = await db.analytics_events.aggregate([
        {"$match": {"type": "pageview", "path": {"$in": ANALYTICS_PROGRAM_PATHS}, "created_at": {"$gte": cutoff}, **local_only}},
        {"$group": {"_id": "$path", "sessions": {"$addToSet": "$session_id"}}},
    ]).to_list(50)
    sub_sessions = await db.analytics_events.distinct("session_id", {"type": "conversion", "created_at": {"$gte": cutoff}, **local_only})
    sub_set = {s for s in sub_sessions if s}
    stats = []
    for r in rows:
        vs = {s for s in r["sessions"] if s}
        viewed = len(vs)
        submitted = len(vs & sub_set)
        stats.append({"program": r["_id"], "viewed": viewed, "submitted": submitted,
                      "conv": (submitted / viewed if viewed else 0)})
    if stats:
        conv_candidates = [s for s in stats if s["viewed"] >= 3 and s["submitted"] > 0]
        if conv_candidates:
            best = max(conv_candidates, key=lambda s: (s["conv"], s["viewed"]))
            reason = "best_converting"
        else:
            best = max(stats, key=lambda s: s["viewed"])
            reason = "most_popular"
        return {"program": best["program"], "name": ANALYTICS_PROGRAM_NAMES.get(best["program"], ""),
                "reason": reason, "views": best["viewed"], "conv_rate": round(best["conv"] * 100, 1)}
    return {"program": "/competitive", "name": ANALYTICS_PROGRAM_NAMES["/competitive"],
            "reason": "default", "views": 0, "conv_rate": 0}


@api_router.get("/admin/export/{kind}")
async def export_csv(kind: str, admin: dict = Depends(require_admin)):
    import csv
    import io

    configs = {
        "leads": (db.leads, ["created_at", "contact_status", "name", "email", "phone", "program", "child_name", "child_age", "frequency", "message"]),
        "contacts": (db.contacts, ["created_at", "contact_status", "name", "email", "phone", "topic", "message"]),
        "subscribers": (db.newsletter_subscribers, ["created_at", "contact_status", "email", "name"]),
    }
    if kind not in configs:
        raise HTTPException(status_code=404, detail="Unknown export type")
    coll, fields = configs[kind]
    docs = await coll.find(NOT_SPAM).sort("created_at", -1).to_list(10000)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([f.replace("_", " ").title() for f in fields])
    for d in docs:
        writer.writerow([str(d.get(f, "") or "") for f in fields])

    filename = f"usgold-{kind}-{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv"
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@api_router.post("/admin/email/test")
async def test_email(admin: dict = Depends(require_admin)):
    """Sends a test notification so staff can confirm SMTP works."""
    if not mailer.email_enabled():
        raise HTTPException(status_code=400, detail="Email is not configured yet (SMTP settings missing).")
    await mailer.notify_staff("contact", {
        "Topic": "SMTP test",
        "Name": "Website test",
        "Email": os.environ.get("STAFF_TO", ""),
        "Message": "If you can read this, website form notifications are working.",
    }, os.environ.get("STAFF_TO", ""))
    return {"ok": True, "sent_to": os.environ.get("STAFF_TO", "")}


@api_router.get("/admin/email/status")
async def email_status(admin: dict = Depends(require_admin)):
    return {"configured": mailer.email_enabled(), "staff_to": os.environ.get("STAFF_TO", "")}


@api_router.post("/admin/reset-data")
async def reset_data(admin: dict = Depends(require_admin)):
    collections = ["analytics_events", "geo_cache", "leads", "contacts",
                   "newsletter_subscribers", "bookings", "client_errors"]
    deleted = {}
    for name in collections:
        res = await db[name].delete_many({})
        deleted[name] = res.deleted_count
    # remove non-admin (parent/test) accounts, keep admins
    res = await db.users.delete_many({"role": {"$ne": "admin"}})
    deleted["users"] = res.deleted_count
    return {"ok": True, "deleted": deleted}


# ---------------- Seed ----------------
def _env_secret(name: str, default: str = "") -> str:
    """Read an env secret, tolerating stray whitespace or wrapping quotes."""
    v = os.environ.get(name, default).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
        v = v[1:-1]
    return v


async def seed_admin():
    email = _env_secret("ADMIN_EMAIL", "admin@example.com").lower()
    password = _env_secret("ADMIN_PASSWORD", "admin123")
    # login lowercases the submitted email, so any legacy mixed-case admin doc is folded down first
    existing = await db.users.find_one({"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}})
    if existing is None:
        await db.users.insert_one({
            "email": email, "password_hash": hash_password(password), "name": "Gym Admin",
            "phone": "", "role": "admin", "created_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.info("Admin account created for %s", email)
        return
    updates = {}
    if existing.get("email") != email:
        updates["email"] = email
    if existing.get("role") != "admin":
        updates["role"] = "admin"
    if not verify_password(password, existing.get("password_hash", "")):
        updates["password_hash"] = hash_password(password)
    if updates:
        await db.users.update_one({"_id": existing["_id"]}, {"$set": updates})
    logger.info("Admin account ready for %s (updated: %s)", email, ", ".join(updates) or "nothing")


async def seed_events():
    if await db.events.count_documents({}) > 0:
        return
    events = [
        {"title": "Open Gym", "category": "open_gym", "date": "2026-07-11", "time": "6:00 PM - 8:00 PM",
         "price": "$5 members / $7 non-members", "age": "Ages 5+", "description": "Free play on all equipment with staff supervision. 24-hour signup required."},
        {"title": "Tumbling Clinic", "category": "clinic", "date": "2026-07-15", "time": "5:00 PM - 5:30 PM",
         "price": "$25 members / $30 non-members", "age": "All levels", "description": "30-minute focused tumbling skills clinic."},
        {"title": "Bar & Beam Clinic", "category": "clinic", "date": "2026-07-18", "time": "5:30 PM - 6:00 PM",
         "price": "$25 members / $30 non-members", "age": "All levels", "description": "30-minute bar and beam technique clinic."},
        {"title": "Friday Night Fun", "category": "special_event", "date": "2026-07-24", "time": "6:30 PM - 9:30 PM",
         "price": "See Calendar", "age": "Ages 5+", "description": "Parents' night out! Games, gym time and pizza. Sign-up required."},
        {"title": "Summer Skills Camp", "category": "camp", "date": "2026-07-27", "time": "9:00 AM - 12:00 PM",
         "price": "$45/day", "age": "Ages 5-12", "description": "Week-long summer camp focused on gymnastics fundamentals and games."},
        {"title": "Preschool Lunch & Learn", "category": "special_event", "date": "2026-08-05", "time": "11:30 AM - 1:00 PM",
         "price": "$30 members / $35 non-members", "age": "Ages 3-5", "description": "Structured gym time plus lunch. A preschool favorite."},
        {"title": "Open Gym", "category": "open_gym", "date": "2026-08-08", "time": "6:00 PM - 8:00 PM",
         "price": "$5 members / $7 non-members", "age": "Ages 5+", "description": "Free play on all equipment with staff supervision."},
        {"title": "Back to School Tumbling Clinic", "category": "clinic", "date": "2026-08-14", "time": "5:00 PM - 5:30 PM",
         "price": "$25 members / $30 non-members", "age": "All levels", "description": "Kick off the season with a tumbling refresher."},
    ]
    for e in events:
        e["created_at"] = datetime.now(timezone.utc).isoformat()
    await db.events.insert_many(events)
    logger.info("Seeded events")


@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await seed_admin()
    await seed_events()


@app.on_event("shutdown")
async def shutdown():
    client.close()


app.include_router(api_router)

def _allowed_origins() -> list:
    """Frontend origin from env, plus its www / non-www twin (a visitor on www.<domain>
    would otherwise be blocked by CORS when calling the apex API)."""
    origins = {"http://localhost:3000"}
    url = _env_secret("FRONTEND_URL", "http://localhost:3000").rstrip("/")
    origins.add(url)
    parsed = urlparse(url)
    if parsed.scheme and parsed.netloc:
        bare = parsed.netloc[4:] if parsed.netloc.startswith("www.") else parsed.netloc
        origins.add(f"{parsed.scheme}://{bare}")
        origins.add(f"{parsed.scheme}://www.{bare}")
    return sorted(origins)


app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=_allowed_origins(),
    allow_methods=["*"],
    allow_headers=["*"],
)
