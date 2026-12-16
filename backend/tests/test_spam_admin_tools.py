"""Spam filter + admin delete/bulk-delete/spam toggle tests.
NOTE: only bot / spam-like payloads are used so NO real staff emails are sent."""
import os
import time
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = {"email": "admin@usgoldgym.com", "password": "GymAdmin2026!"}
SPAM_MSG = "We do SEO and backlink building to get you on the first page of Google."
CREATED = []  # (kind, id)


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json=ADMIN)
    if r.status_code != 200:
        pytest.skip("admin login failed")
    yield s
    for kind, i in CREATED:
        s.delete(f"{API}/admin/{kind}/{i}")


def uid():
    return uuid.uuid4().hex[:8]


def lead(**kw):
    p = {"name": f"TEST_SpamLead {uid()}", "email": f"test_{uid()}@example.com", "phone": "5550000000",
         "program": "Recreational", "message": SPAM_MSG, "elapsed_ms": 9000}
    p.update(kw)
    return p


def contact(**kw):
    p = {"name": f"TEST_Spam {uid()}", "email": f"test_{uid()}@example.com", "topic": "General",
         "message": SPAM_MSG, "elapsed_ms": 9000}
    p.update(kw)
    return p


def ids(session, kind):
    return {d["id"] for d in session.get(f"{API}/admin/{kind}").json()}


def spam_ids(session):
    return {d["id"]: d for d in session.get(f"{API}/admin/spam").json()}


# --- Auth protection
@pytest.mark.parametrize("method,path,body", [
    ("get", "/admin/spam", None), ("get", "/admin/stats", None),
    ("post", "/admin/contacts/bulk-delete", {"ids": []}),
    ("patch", "/admin/contacts/507f1f77bcf86cd799439011/spam", {"spam": False}),
    ("delete", "/admin/contacts/507f1f77bcf86cd799439011", None),
])
def test_admin_requires_auth(method, path, body):
    r = getattr(requests, method)(f"{API}{path}", json=body) if body is not None else getattr(requests, method)(f"{API}{path}")
    assert r.status_code in (401, 403), r.status_code


# --- Bot drop (honeypot / too fast): success-looking, not saved
@pytest.mark.parametrize("kind,ep,factory", [("contacts", "/contact", contact), ("leads", "/leads", lead)])
def test_bot_dropped(admin, kind, ep, factory):
    name = f"TEST_Bot {uid()}"
    for extra in ({"website": "http://x.com", "elapsed_ms": 9000}, {"elapsed_ms": 500}):
        p = factory(name=name, message="Hello I would like info about classes", **extra)
        r = requests.post(f"{API}{ep}", json=p)
        assert r.status_code == 200
        assert r.json().get("id") == ""
    allnames = [d.get("name") for d in admin.get(f"{API}/admin/{kind}").json()] + \
               [d.get("name") for d in admin.get(f"{API}/admin/spam").json()]
    assert name not in allnames


def test_newsletter_bot_dropped(admin):
    email = f"test_bot_{uid()}@example.com"
    r = requests.post(f"{API}/newsletter", json={"email": email, "website": "spam", "elapsed_ms": 9000})
    assert r.status_code == 200 and r.json()["already"] is False
    r = requests.post(f"{API}/newsletter", json={"email": email, "elapsed_ms": 100})
    assert r.status_code == 200
    emails = [d.get("email") for d in admin.get(f"{API}/admin/newsletter").json()] + \
             [d.get("email") for d in admin.get(f"{API}/admin/spam").json()]
    assert email not in emails


# --- Marketing spam flagged
@pytest.mark.parametrize("kind,ep,payload,reason_sub", [
    ("contacts", "/contact", None, "Marketing"),
    ("leads", "/leads", None, "Marketing"),
    ("contacts", "/contact", {"message": "see https://a.com and https://b.com"}, "Multiple links"),
    ("contacts", "/contact", {"name": "Visit www.cheap.com", "message": "hi"}, "Link in name"),
])
def test_spam_flagged(admin, kind, ep, payload, reason_sub):
    p = (contact if kind == "contacts" else lead)(**(payload or {}))
    before = admin.get(f"{API}/admin/stats").json()
    r = requests.post(f"{API}{ep}", json=p)
    assert r.status_code == 200
    i = r.json()["id"]
    assert i
    CREATED.append((kind, i))
    assert i not in ids(admin, kind)
    sp = spam_ids(admin)
    assert i in sp and sp[i]["kind"] == kind and reason_sub in sp[i]["spam_reason"]
    after = admin.get(f"{API}/admin/stats").json()
    assert after["spam"] == before["spam"] + 1
    assert after[kind] == before[kind]


def test_newsletter_spam_flagged(admin):
    email = f"test_nl_{uid()}@example.com"
    r = requests.post(f"{API}/newsletter", json={"email": email, "name": "www.seo-pro.com", "elapsed_ms": 9000})
    assert r.status_code == 200
    sp = [d for d in admin.get(f"{API}/admin/spam").json() if d.get("email") == email]
    assert len(sp) == 1 and sp[0]["kind"] == "newsletter"
    CREATED.append(("newsletter", sp[0]["id"]))
    assert email not in [d["email"] for d in admin.get(f"{API}/admin/newsletter").json()]


# --- Spam toggle
def test_spam_toggle_roundtrip(admin):
    i = requests.post(f"{API}/contact", json=contact()).json()["id"]
    CREATED.append(("contacts", i))
    r = admin.patch(f"{API}/admin/contacts/{i}/spam", json={"spam": False})
    assert r.status_code == 200 and r.json()["spam"] is False
    assert i in ids(admin, "contacts") and i not in spam_ids(admin)
    r = admin.patch(f"{API}/admin/contacts/{i}/spam", json={"spam": True})
    assert r.status_code == 200
    assert i not in ids(admin, "contacts")
    assert spam_ids(admin)[i]["spam_reason"] == "Marked by admin"


def test_spam_toggle_errors(admin):
    assert admin.patch(f"{API}/admin/bookings/507f1f77bcf86cd799439011/spam", json={"spam": True}).status_code == 404
    assert admin.patch(f"{API}/admin/contacts/bad/spam", json={"spam": True}).status_code == 400
    assert admin.patch(f"{API}/admin/contacts/507f1f77bcf86cd799439011/spam", json={"spam": True}).status_code == 404


# --- Delete + bulk delete
def test_bulk_delete_and_single_delete(admin):
    new = [requests.post(f"{API}/leads", json=lead()).json()["id"] for _ in range(3)]
    sp = spam_ids(admin)
    assert all(i in sp for i in new)
    r = admin.post(f"{API}/admin/leads/bulk-delete", json={"ids": new[:2]})
    assert r.status_code == 200 and r.json()["deleted"] == 2
    sp = spam_ids(admin)
    assert new[0] not in sp and new[1] not in sp and new[2] in sp
    r = admin.delete(f"{API}/admin/leads/{new[2]}")
    assert r.status_code == 200
    assert new[2] not in spam_ids(admin)
    assert admin.delete(f"{API}/admin/leads/{new[2]}").status_code == 404


def test_bulk_delete_errors(admin):
    assert admin.post(f"{API}/admin/foo/bulk-delete", json={"ids": []}).status_code == 404
    assert admin.post(f"{API}/admin/leads/bulk-delete", json={"ids": ["bad"]}).status_code == 400
    r = admin.post(f"{API}/admin/leads/bulk-delete", json={"ids": []})
    assert r.status_code == 200 and r.json()["deleted"] == 0
