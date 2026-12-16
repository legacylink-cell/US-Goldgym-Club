# US Gold Gymnastics & Cheer Academy — PRD

## Original Problem Statement
Full-site build for a modern youth Gymnastics & Cheer Academy (reference: usgoldgymclub.com).
Dark near-black (#0E0E10) base, off-white (#F5F4F0) light sections, electric-lime (#D4FF3F) primary
accent, coral-red (#FF4E4E) secondary. Condensed grotesque display headings (Anton), Inter body.
Asymmetric/bento grids, diagonal breaks, parallax hero, magnetic buttons, grain overlay, sticky nav
with persistent "Book Free Trial" CTA. 12 content pages + booking engine, digital waivers, parent
login/membership dashboard, admin dashboard, mobile-first, LocalBusiness structured data. Remove
Emergent badge.

## User Choices
- Booking: custom-built system (own MongoDB, admin views)
- Contact & quote requests: saved to DB + admin dashboard
- Auth: custom email+password JWT
- Design: follow dark+lime system with creative elevation
- Media: high-quality stock imagery

## Architecture
- Backend: FastAPI + MongoDB (motor). JWT httpOnly cookies (SameSite=None, Secure), bcrypt.
  Collections: users, leads, contacts, bookings, events. Admin seeded on startup; 8 events seeded.
- Frontend: React 19 + react-router 7, Tailwind, framer-motion, shadcn/ui, sonner, dayjs.
  AuthContext (cookie session), Layout (Navbar/Footer/grain), reusable MagneticButton/StatCounter/
  Reveal/PageHero, QuoteRequestDialog, BookingDialog (embedded digital waiver).

## Performance optimizations (2026-08-06)
- Fonts: removed render-blocking `@import` from index.css; moved to async `<link rel=preload as=style onload=swap>` in index.html; dropped unused **Archivo** family and trimmed Inter weights (400/600/700/800). Anton + Inter only.
- LCP: hero `<img>` in PageHero.jsx + Home.jsx now `fetchPriority="high" decoding="async"` (camelCase for React 19).
- Lazy-loading: all non-hero `<img>` across pages got `loading="lazy" decoding="async"` (Home spotlight/tiles/coach/IG + all subpages).
- JSON-LD `url` updated to https://www.usgoldgymclub.com.
- Verified: testing_agent iteration_12 = 100% frontend pass, 0 broken images (62 total, 14 lazy on home), Anton/Inter apply, contact submits, nav works, no regressions. Note: 401s from platform PostHog are pre-existing/not app-functional.
- NOTE: run PageSpeed again AFTER Re-publish (PSI tests the live domain).

## Image remap fix + Roanoke wording (2026-08-06)
- Copy had shuffled two assets: `bars.jpg` actually holds the coach+kids photo, `floor-teen.jpg` holds teen-bars. Remapped IMG keys: `handstand`→floor-teen.jpg (teen bars), `coach`→bars.jpg (real coach photo). College Recruits alumni + Careers/About now show correct older-athlete/coach imagery.
- Replaced all "DFW" copy with "Roanoke & surrounding towns" (Home paragraph, About paragraph, Footer location line).

## Real photos + mobile call CTA (2026-08-06)
- Replaced 7 stock placeholder images in `IMG` (site.js) with the owner's real optimized gym photos (public/assets, EXIF-rotated, resized to 1600px / 130-390KB): heroVault→floor-teen, beamHandstand→beam, floorJump→floor-kid, preschoolBeam→vault-kid, handstand→bars, preschoolGroup→team-huddle, coach→coach. No duplicates. Chose only the pro-quality, correctly-oriented shots; skipped sideways/casual phone snaps.
- Still placeholders (no fitting real photo yet): cheer*, birthday, facility*, baseball, preschoolMat, preschoolPlay.
- Mobile-first: added `MobileCallBar` (always-on sticky "Call Us — phone" bar, `md:hidden` fixed bottom) in Layout; added `pb-16 md:pb-0` to main so content clears it.

## Admin Reset Data (2026-08-06)
- `POST /api/admin/reset-data` (admin-only) wipes analytics_events, geo_cache, leads, contacts, newsletter_subscribers, bookings, client_errors, and all non-admin users. Preserves admin accounts + calendar events. Returns deleted counts.
- Admin dashboard: "Reset All Data" danger button (rose) with an AlertDialog confirm ("Yes, delete everything"). Refetches stats after reset.
- Verified: preview reset → all stats 0, events preserved (8), admin login still 200.
- NOTE: production has its own DB; user must Re-publish then click Reset on the live admin to clear prod.

## Analytics admin-page exclusion + CSV export (2026-08-06)
- **Reports exclude admin/auth pages**: added `not_admin_path` regex filter (`^/(admin|login|register|dashboard)`) to `pv_match` (drives pageviews, unique visitors, top pages, exit pages, location, peak, load, device) and the scroll-depth match. Also recomputed unique visitors from public pageviews only. Removes lingering historical `/login`, `/admin`, `/dashboard` rows from the dashboard.
- **CSV export**: `GET /api/admin/export/{leads|contacts|subscribers}` (admin-only) streams a `text/csv` attachment. Admin dashboard has an "Export CSV" toolbar (Leads / Messages / Subscribers) that downloads via blob.
- Verified: analytics paths now only public ('/', '/preschool', '/cheer'); CSV 200 + headers/rows via curl; buttons render.

## Admin light theme, exclusion, parent-tile removal, homepage spotlight (2026-08-06)
- **Admin exclusion**: `setAnalyticsEnabled` gate in analytics.js; `AnalyticsTracker` disables ALL tracking (pageviews/scroll/clicks) when logged-in user is admin, and never tracks /admin|/login|/register|/dashboard. Waits for `checked` before first event.
- **Admin light theme**: dashboard body now `bg-cream` (light lavender) with white cards + dark text; header kept dark (#1E0838). Rewrote AdminDashboard + AnalyticsPanel for light (charts axes/tooltips/grid, tables, funnel, heatmap all light-readable).
- **Removed** the "Parent Accounts" stat tile (parent logins are off) → 4 tiles.
- **Best-Program Spotlight**: public `GET /api/top-program` (best-converting w/ min 3 views, else most-popular, else default). Homepage `ProgramSpotlight` band above the program grid auto-highlights it with Explore + Book Free Trial CTAs.
- Verified: /top-program curl, admin light + spotlight screenshots.

## Admin standalone shell + Funnel-by-Program + Drop alerts (2026-08-06)
- **Standalone admin view**: moved `/admin` (and `/dashboard`) OUT of the public Layout — no announcement bar, navbar, or footer. Added a slim admin header (logo + "Admin Panel") with a **Logout** button (`admin-logout`) that clears the session and redirects to `/login`. Verified logout + auth guard end-to-end.
- **Funnel by Program**: backend `funnel_by_program` (session attribution: viewed → clicked trial/pricing → submitted, with conv %). New "Trial Funnel by Program" table in Insights.
- **Alert on Drop**: backend `alerts` compares this week vs last week; warns when trial/pricing submissions drop ≥30% (min 2 prior) or leads drop ≥40% (min 3 prior). Amber banner at top of Insights.
- Verified via curl (funnel_by_program, alerts) + screenshots (standalone admin, logout redirect).

## Analytics — Trial Funnel, Period Comparison + Admin-only login (2026-08-06)
- **Login rebranded to Admin**: `/login` now reads "Admin Login" / "Sign in to your website dashboard"; removed parent wording + "Create an account" link. No parent login is visible anywhere public (nav entry stays hidden via SHOW_PARENT_LOGIN=false; `/register` route unlinked). Admin reaches dashboard via `/login` → `/admin`.
- **Trial Funnel**: new client `conversion` events on Contact + Quote form submit. Backend returns `funnel` = distinct sessions at: Viewed a Program → Clicked Book Trial/Request Pricing → Submitted a Request. Dashboard shows gradient funnel bars with continued/drop %.
- **Compare Periods**: backend returns `totals_prev` (same window immediately before). KPI cards show ▲/▼ % vs previous period (emerald up / rose down).
- Verified: funnel 4→2→1 + totals_prev via curl; login + dashboard via screenshots.

## Analytics — Peak Times, Scroll Depth, Exit Pages (2026-08-06)
- Extended tracking: pageviews now send visitor local `hour`/`dow`; new `scroll` events send max scroll depth % per page (flushed on route change / tab hide / pagehide).
- Backend `/api/admin/analytics` now also returns: `peak_times` (day-of-week × hour matrix), `scroll_depth` (avg depth, % reached end, samples per page), and `exit_pages` (last page per session).
- Admin Insights tab: added a 7×24 **Peak Times heatmap** (pink intensity), **Scroll Depth** bars per program page, and an **Exit Pages** table. Verified via curl + dashboard screenshots.
- Admin credentials live in `/app/memory/test_credentials.md`: admin@usgoldgym.com / GymAdmin2026!

## Analytics / Business Insights (2026-08-06)
- **Custom first-party analytics** (no third-party account). Frontend `lib/analytics.js` + `AnalyticsTracker` logs pageviews (with load time via Navigation Timing, device type, referrer) and meaningful clicks (program links + key CTAs) via a delegated listener keyed off existing data-testids. Anonymous session id in localStorage.
- **Backend**: `POST /api/analytics/track` (bot/headless/test traffic filtered out; IP→city/state via free ip-api.com with `geo_cache`), `GET /api/admin/analytics?days=7|30|90` (admin-only) aggregates: pageviews, unique visitors, device split, avg load time (web vs mobile), top programs, CTA clicks, visitors by city/state, top pages, top referrers, and a leads/signups/pageviews time series. Added `httpx` to requirements.
- **Admin UI**: new default **"Insights"** tab in `/admin` (`components/admin/AnalyticsPanel.jsx`, recharts) with KPI cards, load-time cards, device donut, traffic/conversion area chart, program & CTA bar charts, and location/pages/referrers tables. Purple+pink themed. No Emergent/testing data shown.
- Verified: track endpoint (bot-filter + real geo), admin aggregation via curl, 401 when unauthenticated, and full dashboard render with live data.

## Rebrand (2026-08-06) — Purple + Pink theme + new logo
- Reworked palette via 4 core tokens in `tailwind.config.js` + `index.css` (cascades site-wide): `ink` #0E0E10→#2C0A4E (deep royal purple, dominant surface), `cream` #F5F4F0→#F4EEFB (light lavender), `lime` #D4FF3F→#FF1D8E (hot pink primary accent — announcement bar, buttons, overlines), `coral` #FF4E4E→#C01C6E (berry pink secondary). Updated shadcn HSL tokens, scrollbar, selection, ErrorBoundary inline colors, Camps alt section, Calendar category colors (no more yellow/red), and index.html theme-color + favicon.
- New logo: `BUSINESS.logo` (US Gym Logo.jpeg badge) shown as a white circular coin in Navbar + Footer, and set as favicon/apple-touch-icon.
- Verified readability on dark + light sections (hero, programs grid, footer, preschool light cards, calendar). Purely presentational change — no functional logic touched.

## Implemented (2026-08-02) — New feature batch
- **Newsletter / Email List**: `POST /api/newsletter` (dedupe), `GET /api/admin/newsletter`, `subscribers` count in admin stats. Footer signup band + reusable `NewsletterSignup` component. Admin dashboard now has 5 stat boxes + "Email List" tab. Saves to `newsletter_subscribers` collection — NO emails sent.
- **Careers page** (`/careers`): Employment Opportunities, 4 real open positions, "Request Application" mailto CTA (staff@usgoldgymclub.com). Linked in footer.
- **Baseball program** (`/baseball`): added to Programs nav dropdown. 3 tracks (Skills, Athletic Development, Private Lessons), Request Pricing + Book Free Trial CTAs.
- **Moving announcement bar**: fixed lime marquee at very top of every page — "Call or Email us to Schedule your FREE Trial Class! 817.491.9996 staff@usgoldgymclub.com".
- **Pro Shop**: informational blurb in footer (in-store only, no online sales).
- **PDF forms**: Enrollment Packet + Waiver linked in footer; Camp Registration, Camp Policies, Little Dog Days sign-up linked on Camps page (uploaded artifact URLs).
- **Camps page rebuilt**: 9 real Summer Fun themed weeks + Little Dog Days camp ($120 members / $130 non-members per session) with real dates from uploaded PDFs.
- Verified: iteration_11 — 27/27 backend, all frontend flows pass.

## Blocked / Waiting on user
- iClassPro portal URL (user does not have it yet) — CTAs route to Contact/Request Pricing for now.
- Real photos/videos + custom domain (deferred to end per user).
- Real Baseball program content (currently sensible placeholder), Home stats, staff details, college alumni.

## Implemented (2026-07-09)
- All 12 pages: Home, About, Preschool, Recreational, Competitive, Cheer, Camps, Special Events,
  Calendar (month/week/list, color-coded, filterable, click-to-register), Birthday Parties (2 tiers +
  add-ons + What's Included + waiver step), College Recruits, Contact (topic dropdown, map, click-to-call).
- Auth: register/login/logout/me/refresh. Parent membership dashboard + Admin dashboard (leads/
  messages/bookings tabs + stats).
- Booking engine with digital waiver required; quote-request ("Request Pricing") flows; contact form.
- LocalBusiness (SportsActivityLocation) JSON-LD, gym-branded title/meta. Emergent badge hidden.
- Verified: 21/21 backend tests, 12/12 frontend flows pass.

## Core Requirements (static)
Marketing site + custom booking + waivers + parent/admin auth dashboards, mobile-first, local SEO.

## Backlog / Remaining
- P2: Instagram feed live embed (currently curated image grid linking to IG).
- P2: Brute-force login lockout, booking date validation, admin pagination.
- P2: Payment/deposit collection (Stripe) for party $100 deposits & event fees.
- P2: Migrate FastAPI startup events to lifespan; remove unused CORS_ORIGINS env.

## Next Tasks
Gather feedback on content accuracy, then consider Stripe deposits + email notifications (Resend).

## Changelog — 2026-06 (Lighthouse / SEO optimization pass)
- SEO 92 -> 100: added public/robots.txt (with sitemap ref, admin/auth disallowed), public/sitemap.xml
  (14 routes), public/llms.txt (agentic browsing), and a dynamic self-referential canonical link set
  per route in App.js ScrollToTop.
- Accessibility 88 -> 100 (desktop + mobile): fixed all colour-contrast failures by adding tailwind
  colour `pinklt: #FF7AB5` for small pink text on dark backgrounds (Footer + Home), raising
  text-white/40 -> /60, text-ink/70 -> text-ink on pink stat band; added aria-labels to footer social
  icon links; testimonial carousel dots now sit inside 32-36px tap-target buttons.
- Performance (desktop 61 -> ~94 local Lighthouse): re-encoded all gym photos to WebP at sane sizes
  (bars 308KB->84KB, floor-teen 156KB->36KB, coach 391KB->121KB, team-huddle 270KB->59KB etc.),
  logo now local /assets/logo-240.webp (was 919x919 JPEG from CDN), Unsplash URLs now fm=webp&q=70&w=900,
  hero image preloaded (fetchpriority high), preconnect to images.unsplash.com,
  all routes except Home converted to React.lazy + Suspense (main bundle 350KB -> 217KB gzip, recharts
  admin code split into its own chunk).
- Best Practices 96 -> 100: AuthContext no longer calls /api/auth/me for anonymous visitors
  (localStorage `usg_session` flag set on login/register, cleared on logout) -> no more 401 console error.
- Verified by testing agent: /app/test_reports/iteration_13.json — 100% frontend pass (13 lazy routes,
  carousels, admin login/reload/logout, contact form, static SEO files).
- Note: remaining Lighthouse deductions are platform-side (PostHog/emergent scripts ~450ms TBT,
  5-minute asset cache TTL) and not controllable from app code.

## Changelog — 2026-06 (Analytics: Texas-only local market)
- User decision: this is a Roanoke, TX gym, so out-of-market traffic is noise. Every admin analytics KPI
  now counts Texas visitors only.
- backend/server.py: new `LOCAL_STATE = "Texas"` + `local_market_filter(since)` helper. It collects
  session_ids whose pageview IP resolved to a state other than Texas and excludes those sessions from
  pageviews, unique visitors, device split, load times, program/CTA clicks, top pages, referrers, peak
  times, scroll depth, exit pages, timeseries, previous-period trends, funnels, per-program funnels,
  weekly drop alerts, and the public /api/top-program personalization. Sessions with unknown geo
  (private IP / failed lookup) are kept so real local traffic is never dropped.
- City table is Texas-only and now titled "Visitors by City (Texas)" (state column removed); panel
  subtitle states the Texas-only scope.
- Verified: seeded TX / CA / unknown-geo sessions — CA pageviews and its CTA click were excluded from
  totals and the city list; test docs removed afterwards. Admin UI screenshot confirmed.

## Changelog — 2026-06 (Google Calendar embed + admin seed hardening)
- /calendar page: added an "Our Google Calendar" section below the custom calendar that embeds the gym's
  public Google Calendar (usgoldgym@gmail.com, America/Chicago, brand-purple event colour). Desktop shows
  the month grid, mobile shows the AGENDA view, plus an "Add to my calendar" subscribe button.
  Config lives in src/data/site.js -> GOOGLE_CALENDAR {embedUrl, embedUrlAgenda, publicUrl}.
  Verified live: real events (Tumble Clinic, Open Gym, Daytime Playtime, National Gymnastics Day) render.
  OPEN QUESTION for the user: the Google Calendar now duplicates the hand-managed admin calendar above it —
  decide whether Google Calendar becomes the single source of truth.
- backend seed_admin() hardened: ADMIN_EMAIL is trimmed, unwrapped from stray quotes and lowercased (login
  lowercases the submitted email, so a mixed-case secret previously created an unusable account); any legacy
  mixed-case admin doc is folded down to lowercase, role is forced to admin, and the bcrypt hash is reset to
  match ADMIN_PASSWORD on every boot. Startup now logs "Admin account ready for <email> (updated: ...)".
- RESOLVED (root cause found): prod admin login failed with "Something went wrong. Please try again."
  only when the browser was on https://www.usgoldgymclub.com. The API runs on the apex
  (https://usgoldgymclub.com) and CORS allow_origins came from FRONTEND_URL = apex only, so the
  login POST from the www origin got no Access-Control-Allow-Origin header and axios saw a network
  error (detail null -> generic message). Credentials/secrets were correct all along — verified by
  logging into https://usgoldgymclub.com/login (curl + headless browser, both succeeded).
  Fixes: (1) backend _allowed_origins() now derives apex + www twins from FRONTEND_URL;
  (2) frontend src/lib/api.js resolves the API base to window.location.origin whenever the page host
  matches REACT_APP_BACKEND_URL host ignoring "www.", so calls are same-origin and cookies stay
  first-party (ErrorBoundary now reuses the same API base). Needs a re-publish to reach production.

## Changelog — 2026-06 (Friendly "site updating" notice)
- New src/components/common/SiteNotice.jsx, rendered from Layout under the fixed navbar: glassy
  purple strip, sparkle icon, copy "Fresh look in progress — we're adding new photos and details all
  week. Thanks for your patience!", a tap-to-call 817.491.9996 link, and an X to dismiss.
- Calm by design: fades out once the visitor scrolls past 90px, never covers the Book Free Trial CTA,
  and dismissal is remembered in localStorage (key usg_notice_dismissed = SITE_NOTICE.version).
- Controlled from src/data/site.js -> SITE_NOTICE { enabled, version, text }. Set enabled:false to turn
  it off (user asked for it to stay up until turned off manually); bump `version` to re-show it to
  people who already dismissed it.
- Verified in preview: shows on load, hides on scroll, dismiss persists across reload.

## Changelog — 2026-06 (Content batch: About, Recruits, Camps, Parties, Contact, Careers)
- SiteNotice: sparkle icon swapped for a hammer (user: no AI-looking icons anywhere on the site).
- Home: pink stats band (22+ years / 8000+ athletes / 140+ wins / 30+ coaches) REMOVED at user request
  (numbers were placeholders). STATS still exists in site.js if it's ever wanted back.
- About: hero subtitle now "Over three decades of turning nervous first-timers into confident athletes…".
  Team section rebuilt with the 6 real staff (Tina Martin & Bobby Dombrowski — Owner/Team Coach;
  Michelle Bryant & Nancy Martin — Office Manager; Jessica Parker — Owner's Assistant; Mollie Blessing —
  Recreational Director/Team Coach), every card shows a "Photo coming soon" placeholder, and ALL
  certification badges were removed (USAG gym, may return later). Heading is "The people in the gym every
  day" — user still owes final "Meet the team" and "Rooted in the community" wording + photos.
- College Recruits: photos removed; 22 alumni now grouped into 15 school cards (RECRUIT_SCHOOLS in site.js,
  each with a `logo: null` slot ready for the school logos the user is sourcing). Aleah Turon carries the
  note "Now Head Coach — McMurray Gymnastics". Spelling corrected 2026-06 per user:
  Linwood -> "Lindenwood University". "McMurray" left as the user wrote it.
- Camps: added "Summer 2027 camp info coming early 2027!" callout (data-testid=camps-2027-note).
- Special Events: "Sign Up" no longer opens the booking dialog — it deep-links to
  /contact?topic=Event Sign Up&event=<event>.
- Birthday Parties: "Book This Party" deep-links to /contact?topic=Birthday Party&package=<tier>;
  What's Included wording trimmed (no "in-ground", no "dive, flip, and land soft", "so you can relax");
  waiver block now reads "Digital waiver — coming soon!". Header photo still to be supplied by user.
- Contact: subtitle "…one of our team members will get back to you."; topic list is now General Inquiry,
  Free Trial, Class Enrollment, Event Sign Up, Birthday Party, Team Tryout, Employment; the form prefills
  topic + message from the query string.
- Careers: intro now "Looking for a career working with children and teaching cartwheels? U.S. Gold might
  be the perfect place for you!" and added "Preschool Gymnastics Coaches (weekday mornings required)".
- Verified by testing agent: /app/test_reports/iteration_14.json — 100% frontend pass, all 14 routes 200.

## Changelog — 2026-06 (Baseball removed, recruit class years)
- Baseball program does not exist: /baseball page deleted along with its nav entry, home program tile,
  BASEBALL data + IMG.baseball, sitemap and llms.txt entries, and the program path lists used by
  analytics (frontend src/lib/analytics.js, AnalyticsPanel label map, backend ANALYTICS_PROGRAM_PATHS
  and page-label map). /baseball now falls through the catch-all route and redirects to the homepage.
  Home program grid rebalanced to 5 tiles (3 across, then 2 half-width).
- College Recruits: class years added — Audrey Collins (OU) 2027, Norah Collins (ETBU) 2027 with sport
  corrected to "Acro & Tumble", Jordan Smith (Central Michigan) 2027. Years render as "Name · 2027".
- "Boys & Competitive Director" no longer appears anywhere (it was part of the old placeholder staff list
  replaced in the previous batch). NOTE for user: the Recreational page still advertises a "Boys
  Gymnastics" track and a "Boys Sport" preschool class — confirm whether those are accurate.
- Self-verified in preview: 0 baseball links on the homepage, program grid renders, recruit rows show the
  new years, /baseball redirects home.

- 2026-06: About hero subtitle reverted at user request to their exact wording: "Two decades of turning
  nervous first-timers into confidant athletes - and building a community families are proud to be part
  of" (user's spelling "confidant" and hyphen kept verbatim; flagged to them as a possible typo for
  "confident"). Verified live on /about.

- 2026-06: About collage — the Unsplash pompom cheerleader stock photo was replaced with a REAL US Gold
  photo (cheer squad huddle, from the user's "US GOLD Pics.zip" asset). Saved as
  /assets/cheer-squad.webp (758x1000, 123KB) and wired to IMG.cheerPose, so it also now appears on the
  Cheer page "Cheer Tumble Classes" card. Verified on /about.
  The zip (15 real photos: beam, split leap, vault handstand, bars release, floor poses, podium shots,
  coach with athletes, gym wide shots) is available at
  https://customer-assets-cm19k8pv.emergentagent.net/job_cheer-gym-pro/artifacts/vl6am4tm_US%20GOLD%20Pics.zip
  — remaining stock images that could be swapped for these: cheerJump, cheerSquad, cheerStage, birthday,
  facilityEquip, facilityFloor, preschoolMat, preschoolPlay. NOTE: 6 of the zip photos need EXIF rotation
  handling (use ImageOps.exif_transpose) and the 4000x3000 "inbound" shots are sideways wide gym views.

## Changelog — 2026-06 (Google Calendar is now THE calendar)
- /calendar rewritten: the hand-built month/week/list calendar (and its event detail dialog, /api/events
  fetch, category filters) was REMOVED and replaced by the gym's Google Calendar embed as the primary
  schedule. Hero kept ("Live schedule / Calendar"), plus a "dates subject to change — call us" line with
  a tap-to-call link.
- The "Add to my calendar" button was removed, and Google's own "Add to Google Calendar" link inside the
  embed footer is masked with a matching #f1f3f4 strip (data-testid=gcal-link-mask). Google Calendar
  attribution/logo is intentionally left visible.
- Desktop = month grid (680px), mobile = agenda view (560px). Verified in preview.
- IMPLICATION: the admin dashboard's calendar/event editor no longer drives anything public — events must
  now be managed in Google Calendar. /api/events still exists and is used by nothing on the public site.

- 2026-06 (calendar polish): the Google Calendar embed is now dark-themed to match the site — the iframe
  wrapper uses CSS `filter: invert(0.92) hue-rotate(180deg)` inside an ink card, so the grid reads as dark
  purple/near-black with light text like the old custom calendar. The "Add to Google Calendar" link is
  covered by a 24px #edf2f6 strip placed INSIDE the filtered wrapper (so it inverts to exactly the footer
  colour and is invisible); the timezone line and Google attribution remain visible. Verified at 1527px.

## Changelog — 2026-06 (Custom purple calendar, powered by Google Calendar)
- The Google iframe embed was dropped. New backend endpoint GET /api/gcal/events reads the gym's PUBLIC
  Google Calendar ICS feed (usgoldgym@gmail.com), expands recurring events with recurring-ical-events,
  converts to America/Chicago, caches the feed in memory for 10 minutes, and returns
  {id,title,date,time,all_day,category,location,description}. Categories are derived from the title:
  "open gym"->open_gym, "clinic"->clinic, "camp"->camp, everything else->special_event.
  New deps: icalendar, recurring-ical-events (requirements.txt updated via pip freeze).
- /calendar restored to the original branded purple UI, now fed by the Google feed: dynamic
  month/week-range/"Upcoming events" header that follows the view, prev/next arrows, MONTH/WEEK/LIST
  toggle, and the category key (All / Open Gym / Clinics / Camps / Special Events) used as filters.
  Event chips use the category colours; clicking one opens a dialog with day/time/location/description and
  two CTAs — "Sign up / ask a question" (deep links to /contact?topic=Event Sign Up&event=<title>) and
  "Call the gym". Graceful fallback message if the feed is unreachable.
- Mobile respected: LIST view is the default under 768px, the month grid scrolls horizontally
  (min-w-[680px] inside an overflow-x wrapper), and controls/legend wrap.
- Verified in preview at 1527px and 390px: header switches Sep->Oct on next, list shows real events
  (Tumble Clinic, Bar/Beam Clinic, National Gymnastics Day all-day, Daytime Playtime, Lunch & Learn,
  Open Gym), dialog renders correctly.
- Special Events "Sign Up" -> contact form was already done in the earlier batch and re-confirmed in code
  (SpecialEvents.jsx line ~44) and by testing agent in iteration_14.

- 2026-06 (calendar crash report): user hit "Something went wrong — Cannot access '__WEBPACK_DEFAULT_EXPORT__'
  before initialization" on /calendar. Diagnosis: transient stale-module state from the dev server's hot
  reload while CalendarPage.jsx was being rewritten; /calendar renders correctly (14 events, SEPTEMBER 2026
  header, zero page errors) and production chunk hashes were all verified present and self-consistent
  (prod index.html is served no-store, so chunk names can't drift). NOT a code bug.
  Hardening added anyway: ErrorBoundary now detects stale-bundle signatures (Loading chunk / ChunkLoadError /
  "before initialization" / "Unexpected token '<'" / failed dynamic import) and performs ONE silent
  hard reload (sessionStorage flag usg_bundle_reloaded) instead of showing the crash screen to a parent.

## Changelog — 2026-06 (Email notifications + all CTAs to the form + mobile bar polish)
- EMAIL (Microsoft 365 SMTP, user choice): new /app/backend/mailer.py sends a staff notification to
  STAFF_TO with the parent's address as Reply-To, plus a branded "we got your message" confirmation to
  the parent. Wired via FastAPI BackgroundTasks into /api/contact, /api/leads, /api/newsletter,
  /api/bookings. Gated by mailer.email_enabled() — with SMTP_PASSWORD empty it logs
  "Email not configured — skipped" and forms keep saving, so nothing breaks pre-credentials.
  Helpers: POST /api/admin/email/test, GET /api/admin/email/status. Env keys added to backend/.env
  (SMTP_HOST/PORT/USERNAME/PASSWORD, MAIL_FROM, STAFF_TO) — SMTP_PASSWORD intentionally blank and MUST
  also be added to deployment secrets for production. Dep: aiosmtplib.
  PENDING FROM USER: Microsoft 365 app password for staff@usgoldgymclub.com. Full instructions written to
  /app/memory/SMTP_SETUP.md (enable Authenticated SMTP on the mailbox, create app password, send it over).
  Note Microsoft disables basic SMTP AUTH by default after Dec 2026 — migrate to Graph Mail.Send or
  Resend before then.
- ALL CTAs now point at the contact form (user request): the last pop-up dialogs were replaced with
  deep links — Preschool "Request Class Pricing" + extras "Request Info", Recreational "Request Pricing",
  Cheer "Request Pricing", Special Events "Inquire". Every CTA carries topic + program/event/package so
  Contact.jsx prefills the dropdown and message (it now also reads the `program` param).
  QuoteRequestDialog.jsx / BookingDialog.jsx are now dead code (kept, unreferenced by public pages).
- Contact form: added an "or talk to us now" divider plus a full-width tel: "Call 817.491.9996" button
  (data-testid=contact-form-call) under Send Message.
- Mobile action bar: now slides out of view on scroll-down and returns instantly on scroll-up or at the
  page bottom (rAF-throttled, 300ms transform), with iOS safe-area padding, and the layout reserves
  bottom space so the footer credit is never covered. Verified at 390x844.
- Removed the hero <link rel=preload> that was logging "preloaded but not used" warnings on every page.
- Verified by testing agent: /app/test_reports/iteration_15.json — backend 32/32 pytest, frontend 100%.

- 2026-06: Recreational page — the confusing "Tuition set by weekly frequency / Request Pricing" block was
  replaced with a "Family friendly pricing — More classes, more savings" section featuring two cards
  (Multi-class discount, Sibling discount) and an "Ask about discounts" CTA to
  /contact?topic=Class Enrollment&program=Recreational Classes. Deliberately NO percentages or dollar
  figures — CONFIRM with the user whether they want exact discount amounts published.
  Verified on /recreational (old tuition copy gone, CTA routes correctly).

- 2026-06: tuition messaging unified. New shared component
  /app/frontend/src/components/common/PricingDiscounts.jsx (props: program, note) renders the
  "Family friendly pricing / More classes, more savings" panel with Multi-class + Sibling discount cards
  and an "Ask about discounts" CTA to /contact?topic=Class Enrollment&program=<program>.
  Used on Recreational (replaces the earlier inline copy), Preschool (replaces "Tuition varies by weekly
  frequency"), and Cheer (new, after the tracks grid). Competitive keeps its "Inquire About Team" CTA since
  team fees are quoted individually. Verified on all three pages.

- 2026-06: College Recruits — added Karter Neal (ETBU, Acro & Tumble, first year, no class year listed)
  alongside Norah Collins, and corrected "Linwood University" to "Lindenwood University". Header count now
  reads 23 alumni - 15 programs (auto-derived). Verified on /college-recruits.

- 2026-06 (mobile polish): CTA sizing is now responsive — MagneticButton base is px-5 py-3 text-base on
  mobile and px-8 py-4 text-lg from md up, and every hardcoded "text-lg px-8 py-4" CTA across pages/dialogs
  (Contact, Login, Register, BirthdayParties, PricingDiscounts, Quote/Booking dialogs) was swapped to the
  same responsive pair. Desktop appearance unchanged.
  Mobile reviews rebuilt as a CROSS-FADE carousel: all 8 cards stacked absolutely in a min-h-[340px]
  container, opacity-animated (0.45s ease-in-out), auto-advance every 5s, pause while the user is touching,
  dots remain tappable (32px targets). The old horizontal snap-scroll (which showed half-cut neighbouring
  cards on phones) is gone, and there is no horizontal page overflow.
  Verified at 390x844 (fade always shows a card, no blank frame) and 1440px (desktop 4-up carousel intact).

- 2026-06: user asked to remove all em dashes from the site. Every "—" in frontend copy (20 files: pages,
  components, data/site.js, index.html meta, llms.txt) and in backend/mailer.py email templates was
  replaced with a plain hyphen "-". Verified 0 em dashes rendering on /, /about, /recreational, /contact,
  /calendar. NOTE: en dashes (–) are still used in numeric ranges only ("9:00 AM – 8:30 PM", "4 – 5 yrs")
  and in Google Calendar event time labels; ask before changing those.

- 2026-06: mobile CTA pairs looked mismatched (wide pink primary next to a narrower outlined secondary).
  Fix: hero and program-spotlight CTA rows now use `grid grid-cols-1 sm:flex` with `w-full sm:w-auto`
  buttons, so on phones they stack full-width and equal; from sm up they sit inline as before. Also added
  `border-2 border-transparent` to the MagneticButton base so filled variants match the outline variant's
  height exactly (previously 4px shorter). Verified at 390x844 on hero + spotlight.

## Changelog — 2026-06 (Filterable class schedule on the Calendar page)
- User request: reuse the calendar's filter-chip pattern for classes. New component
  /app/frontend/src/components/common/ClassSchedule.jsx rendered at the bottom of /calendar (below the
  events calendar, separated by a divider).
- Filters: All classes / Preschool / Recreational / Cheer Tumble / Boys (colour-dotted chips matching the
  calendar legend styling). 14 class cards built from existing site.js data — PRESCHOOL_TIERS (Boys Sport
  routed to the Boys filter), REC_LEVELS, TUMBLE_CLASSES, plus the Boys Gymnastics 55-min class.
  Each card shows class name, age/level, length, description and a "Program details" link to the matching
  program page. Counts verified: preschool 5, recreational 4, cheer tumble 3, boys 2, all 14.
- Per user: NO day/time data (they don't have it finalized) — instead a note "Days and times are set each
  session and can change seasonally - call the front desk ... A full day-by-day schedule is coming soon."
  plus an "Ask about day & time options" tap-to-call button. USER TO CONFIRM LATER whether the schedule is
  seasonal (then we can label it e.g. "Fall 2026") and whether to add real day/time rows.
- Verified desktop 1440px and mobile 390px (single column, no horizontal overflow).

## Reminder system (added 2026-06)
- /app/frontend/src/components/admin/AdminReminders.jsx renders dated notices at the top of /admin.
  Entries have {id, showFrom, title, body}; they appear automatically once today >= showFrom and can be
  dismissed per-browser (localStorage key usg_admin_reminders).
- ACTIVE ENTRY: id "smtp-retirement-2026", showFrom 2026-11-01 - warns the gym that Microsoft is retiring
  the SMTP method used for form notifications and that the site must move to Microsoft Graph Mail.Send or
  Resend. The user explicitly asked to be reminded "when the time comes".
- FUTURE AGENT ACTION: when picking up this project on/after 2026-11-01, migrate mailer.py off
  smtp.office365.com basic auth. Verified the banner stays hidden before its date (dashboard checked
  2026-09-22, 0 banners, no console errors).

- 2026-06: ClassSchedule "Program details" links audited. One was wrong - "Boys Sport" (ages 4-5, lives in
  PRESCHOOL_TIERS but filtered under Boys) pointed at /recreational; now overridden to /preschool via an
  optional per-row `link` field. All 14 verified: 6 preschool classes -> /preschool, 4 rec levels + Boys
  Gymnastics -> /recreational, Tumble 1-3 -> /cheer, and click-through navigation confirmed.

## Changelog — 2026-06 (Admin follow-up tracking)
- Every admin list (Pricing Requests, Messages, Bookings, Email List) now shows a **Received** column
  (date + time, from created_at) and a **Follow-up** toggle that flips between NEW (pink) and CONTACTED
  (green check). One click, optimistic UI, rolls back + toasts on failure.
- Backend: PATCH /api/admin/{kind}/{id}/status with {"status": "new"|"contacted"} where kind is
  leads|contacts|bookings|newsletter. Writes `contact_status` + `contact_status_at` - deliberately a
  SEPARATE field from a booking's own `status` ("confirmed") so nothing collides. Items without the field
  read as "new". New contact submissions also store status "new".
- Filter chips above each table: All / Needs contact / Contacted, each with a live count.
- CSV exports now include contact_status as the second column.
- Verified: toggle flips + persists across reload, counts update, filters work, no console errors.
  Also purged leftover QA test records from the preview DB (5 contacts, 1 lead, 2 subscribers).

## 2026-09-23 PRODUCTION VERIFICATION (usgoldgymclub.com)
All verified live after the user published:
- Homepage: notice bar present, stats band gone, "67+ Google reviews", 0 em dashes, no console errors.
- /calendar: SEPTEMBER 2026 header, 14 Google Calendar events, MONTH/WEEK/LIST + legend, 14 class cards.
- /college-recruits: Karter Neal present, Lindenwood spelling fixed, 0 baseball links anywhere.
- /recreational: shared PricingDiscounts panel rendering.
- Backend prod: GET /api/gcal/events 200, robots.txt served, admin login 200,
  /api/admin/email/status -> configured:true staff_to staff@usgoldgymclub.com,
  POST /api/admin/email/test -> sent, /api/contact + /api/leads accepted,
  PATCH follow-up status works and persists.
- EMAIL IS LIVE IN PROD. Two test rows remain in the prod dashboard ("Website Delivery Test" contact and
  lead) - the user can remove them with the new per-row delete once they publish again.

## 2026-09-23 New: per-row delete in admin
- Backend DELETE /api/admin/{kind}/{id} (leads|contacts|bookings|newsletter), admin-only, 404 on missing.
- Frontend: trash icon on every row (data-testid=delete-row-<id>) with a confirm dialog, optimistic
  removal + rollback and toast on failure. Verified in preview: row deleted, gone after reload,
  repeat delete returns 404.

## Changelog - 2026-09-24 (Per-route titles + meta descriptions, host canonicalization)
- NEW /app/frontend/src/lib/pageMeta.js: PAGE_META map (13 public routes) + applyPageHead(pathname).
  Sets document.title, meta[name=description], og:title/og:description/og:url, twitter:title/description
  and the canonical link. App.js ScrollToTop now calls applyPageHead(pathname) on every route change
  (replaces the old canonical-only effect). Falls back to the "/" entry for unlisted paths
  (/login, /register, /admin, /dashboard).
- All 13 titles <=60 chars ending in "| U.S. Gold"; all 13 descriptions 140-160 chars, page-specific,
  Roanoke/DFW mentioned, each ending in a CTA. Verified in a real browser: 13/13 unique titles,
  13/13 unique descriptions, og/twitter synced on every route, SPA nav updates the title without reload.
- HOST CANONICALIZATION - the task brief was based on stale data. www.usgoldgymclub.com does NOT return
  200; it already returns **308 permanent -> apex**, preserving path AND query (verified on /, /preschool,
  /contact?topic=...). The duplicate host is therefore already collapsed, in the APEX direction.
  Adding the requested apex -> www 301 would fight the existing rule and loop, so it was NOT done.
  Instead the real defect was fixed: canonicals + og:url pointed at the www host that redirects, so
  canonical never equalled location.href. SITE constant in pageMeta.js and the static canonical/og:url in
  public/index.html now use https://usgoldgymclub.com (apex).
- LEFT ALONE per instruction, but still wrong: public/sitemap.xml lists all 14 URLs on the www host (each
  308s to apex) and the JSON-LD "url" in index.html is www. Flagged to the user; one-line host swap when
  they approve.
- No visual/copy changes. Screenshot of /preschool confirms identical layout.

## Changelog - 2026-09-24 (Apex host everywhere + per-program structured data)
- HOST FLIP to apex (www 308s to apex, so www URLs were all redirect hops):
  public/sitemap.xml (14 locs), public/robots.txt (Sitemap: line), public/llms.txt (12 links),
  public/index.html (canonical, og:url, og:image, twitter:image, JSON-LD "url").
  Verified 0 remaining "www.usgoldgymclub.com" strings in /app/frontend/public.
- NEW /app/frontend/src/lib/pageSchema.js -> buildPageSchema(pathname), injected by applyPageHead into a
  single <script type="application/ld+json" id="page-schema"> that is rewritten on every route change.
  * BreadcrumbList on all 13 routes (Home > Page).
  * /preschool: ItemList of 6 Course nodes, PeopleAudience suggestedMin/MaxAge from an AGES map
    (site copy stores ages as prose like "3.5 - 4.5 yrs"), courseWorkload from the class length.
  * /recreational: 4 Courses (USAG levels in the name), ages 5-18. /competitive: 4 Courses.
    /cheer: 2 Courses. /camps: 2 Courses (Little Dog Days carries AggregateOffer 120-130).
  * /birthday-parties: 2 Service nodes with real Offers ($245 / $225) + areaServed Roanoke.
  * /special-events: 5 Service nodes; Offer/AggregateOffer only where a real price exists
    (Open Gym 5-7, Clinics 25-30); "See Calendar" / "Request Pricing" items correctly carry NO offer.
- DELIBERATELY NO PRICES on class Courses: recreational/preschool/cheer/competitive tuition is not
  published anywhere on the site (PricingDiscounts panel is intentionally figure-free), so inventing
  price data would be structured-data spam. Add prices to site.js first and schema will follow.
- /careers has NO JobPosting schema on purpose: Google requires datePosted + validThrough and the
  listings have neither. Needs real posting dates from the user before it can be added safely.
- Verified in a real browser across all 13 routes: schema present and JSON-parseable everywhere,
  every item has name + description, ages/prices resolve as expected, canonical host has no www,
  static files 200 with 0 www refs, no visual change (birthday-parties screenshot).

## Changelog - 2026-09-24 (Build-time prerender of per-route head)
- PROBLEM: the platform serves build/index.html for every path (verified: /zzz-not-real returns 200),
  so the per-route head from applyPageHead only existed after JS ran. Googlebot renders JS, but Bingbot
  and the AI crawlers (GPTBot, ClaudeBot, PerplexityBot) largely do not - they all saw the homepage title.
- NEW /app/frontend/scripts/prerender.js + package.json build script is now
  "craco build && node scripts/prerender.js". After the CRA build it writes a REAL html file per route:
  build/index.html for "/" and build/<route>/index.html for the other 12. Each file has that route's
  <title>, meta description, og:title/og:description/og:url, twitter:title/description, canonical and its
  JSON-LD <script id="page-schema"> baked into the markup.
- Single source of truth kept: the script esbuild-bundles src/lib/pageMeta.js + src/lib/pageSchema.js
  (they use the "@/" alias and ESM) to CJS in node_modules/.cache and requires them, so PAGE_META and
  buildPageSchema are never duplicated. New devDependency: esbuild (build-time only).
  The script exits non-zero if the emitted files do not have 13 unique titles.
- Runtime is unchanged and does not duplicate anything: applyPageHead looks the schema tag up by
  id="page-schema" and overwrites it (verified 1 description tag, 1 canonical, 1 page-schema,
  2 total ld+json blocks = LocalBusiness + page schema).
- BUG FOUND AND FIXED during verification: visiting a trailing-slash URL (/preschool/) missed the
  PAGE_META lookup and fell back to the HOMEPAGE title/canonical, overwriting correct prerendered HTML.
  applyPageHead now normalizes the pathname (strips trailing slashes) before the lookup and passes the
  normalized route to buildPageSchema, so /preschool/ and /preschool resolve identically and the
  canonical never carries a trailing slash.
- VERIFIED end-to-end by serving the real build output as static files on :3000 through the preview
  domain: /, /preschool/, /birthday-parties/, /contact/ all render (root not blank), keep their own
  title after JS boots, emit the right schema, and the canonical is slash-normalized. Dev server restored
  afterwards. NOTE: preview runs the CRA dev server, so preview HTML still shows the generic title -
  prerender only exists in build output. MUST be confirmed with curl after the next publish.
- REMAINING LIMITATION (told to user): only the HEAD is prerendered. <div id="root"> is still empty in
  the served HTML, so non-rendering crawlers get titles/descriptions/schema but no body copy. Full
  body prerender (puppeteer snapshot per route, or react-snap) is the next step if AI-crawler visibility
  of page text matters; it carries hydration/staleness risk (the calendar fetches live Google data), so
  it was not done unprompted.

## Changelog - 2026-09-24 (Body prerender via jsdom - full static HTML per route)
- scripts/prerender.js now has TWO phases. Phase 1 (head) as before. Phase 2 (body): starts an ephemeral
  local static http server over build/, then for each of the 13 routes boots the REAL built bundle inside
  jsdom (JSDOM.fromURL, runScripts:"dangerously", pretendToBeVisual), waits for #root markup to settle,
  and bakes root.innerHTML into that route's file. Only #root innerHTML is transplanted - the head stays
  exactly as phase 1 wrote it, so jsdom can never corrupt meta/schema.
- jsdom shims injected via beforeParse: IntersectionObserver (reports every observed element as fully
  intersecting, otherwise framer-motion's whileInView reveals never fire and the snapshot is empty),
  ResizeObserver, Element.prototype.animate, window.scrollTo. A custom ResourceLoader blocks every
  non-localhost URL, so Google Fonts / PostHog / emergent CDN / Unsplash are never fetched during build.
  /api/* is answered 503 immediately so a render never blocks on the backend.
- ANIMATION OVERRIDES (explicitly required): src/index.css gained a prerender-only block -
  html.react-snap [style*="opacity:0"], html.react-snap [style*="opacity: 0"] { opacity:1 !important;
  transform:none !important } plus html.react-snap .marquee-track { animation:none }.
  prerender.js stamps class="react-snap" on <html> in every emitted file, and src/index.js calls
  document.documentElement.classList.remove("react-snap") immediately before createRoot, so the overrides
  apply ONLY to the pre-JS paint and real visitors keep every animation.
  This is load-bearing, not decorative: 12 elements in /preschool still carry inline opacity:0 in the
  snapshot; with the bundle blocked all 12 compute to opacity 1 because of this rule.
- ROUTE_TIMEOUT_MS tuned 12000 -> 7000 after diffing both builds: output is byte-identical on 10/13 routes
  and differs by <= 153 bytes on the other 3 (carousel index / animation tick noise). Build 174s -> 108s.
- VERIFIED by serving the real build output through the preview domain:
  * All 13 routes: exactly 1 <h1>, 0 empty roots, class="react-snap" present, real copy in raw HTML
    (spot-checked "Karter Neal", "Dedicated Party Host", "67+", "Preschool Gymnastics Coaches").
  * JS blocked (crawler simulation): h1 renders, 3008 chars of visible body text, 12 inline-faded
    elements all computed visible -> override confirmed.
  * JS enabled: react-snap class removed, title correct, 1 h1, no duplicate render, no error boundary.
  * Scroll reveal: below-fold element opacity 0 before scroll -> 1 after scroll, so animations still play.
  * /, /college-recruits/, /calendar/ all clean (calendar renders SEPTEMBER 2026 with live events).
- KNOWN TRADE-OFF: /calendar's baked markup contains whatever Google Calendar returned at BUILD time, so
  the static copy of the event grid goes stale between publishes. JS replaces it on load, so visitors
  always see live data; only a non-rendering crawler could read a stale month. Acceptable; flagged.
- Build-time-only devDependencies added: esbuild, jsdom@25 (jsdom latest needs Node >=22, pod runs 20).

## Changelog - 2026-09-29 (Correct address in email + all parent auto-replies OFF)
- ADDRESS: the only wrong instance was backend/mailer.py _shell() footer, which read
  "1301 Bluebonnet Dr, Roanoke, TX". Now "4000 Haslet-Roanoke Rd Ste 100, Roanoke, TX 76262".
  Audited the whole repo for "Bluebonnet" - 0 remaining. The website was already correct everywhere
  (site.js BUSINESS.address + mapEmbed, lib/pageSchema.js PROVIDER, public/index.html JSON-LD,
  public/llms.txt). _shell() is shared, so the staff notification footer is fixed by the same change.
- AUTO-REPLIES REMOVED (user: the on-screen confirmation is enough). Deleted the four
  background.add_task(mailer.confirm_to_parent, ...) calls in server.py (/api/leads, /api/contact,
  /api/newsletter, /api/bookings) AND deleted the confirm_to_parent() function from mailer.py entirely,
  so it cannot be re-wired by accident. mailer's public surface is now just email_enabled + notify_staff.
  Parents receive NO email from the site at all; staff still get every submission with the parent's
  address as Reply-To.
- Verified: ruff F/E9 clean for the change (only 2 pre-existing unused imports in server.py remain);
  backend restarted clean; mailer._shell() footer string asserted in a python shell; real contact form
  POSTed to the preview API -> log shows ONLY "Staff notification sent for contact" with no
  "Parent confirmation" line after it (the older Parent confirmation lines in the log are from 2026-09-23,
  before this change). Test row deleted afterwards via the admin delete endpoint (contacts back to 0).

## Changelog - 2026-10-08 (Fall 2026 class schedule - days, times AND tuition)
- User supplied "USG - 2026 FALL SCHEDULE (1).pdf" (first time; no day/time data existed before).
  PDF is the RECREATIONAL schedule: a 6-column grid (Mon-Sat) of START TIMES + class names only.
  No ages and no end times are printed. Duration/price come from footnotes under the grid.
- site.js: new FALL_SCHEDULE export (term "Fall 2026", registration $35 individual / $50 family,
  rates, and days[] with 69 classes transcribed cell by cell). PDFS.fallSchedule added for download.
- NEW components/common/WeeklySchedule.jsx: desktop 6-column week grid, mobile day tabs with per-day
  counts, category filter chips (All/Preschool/Recreational/Cheer Tumble/Boys), per-class duration +
  monthly price, note support ("Must have RO BHS"), tuition/registration panel, Printable PDF link,
  and a Book a free trial call CTA. Category derived from class name (Cheer*/Boys*/Gym* else rec).
- ClassSchedule.jsx now renders <WeeklySchedule/> first, then the old level cards retitled
  "What each class covers"; the "A full day-by-day schedule is coming soon" line is GONE, replaced by
  a Fall 2026 session note. PLACEHOLDER #6 FROM THE AUDIT IS CLOSED, and class tuition (#7) is now
  published for rec/cheer/boys.
- Verified in browser: 69 pills on desktop grid, 5 filters work (Cheer Tumble -> 10), mobile day tabs
  switch days (Sat -> 7), desktop grid hidden on mobile, 1 h1, "coming soon" string gone, PDF link ok,
  category border colours distinct (preschool pink / rec purple / boys sky / cheer coral).
- MISTAKE TO AVOID: while editing site.js I twice used search_replace with an old_str that was only the
  FIRST line of a block and a new_str that dropped the following line, silently deleting
  "Tumble 1" and "Developmental / Pre-Team". Both caught by re-reading and restored, then verified with
  an export-integrity check. Use insert_text for additions; never truncate a block like that.
- AWAITING USER PROOFREAD (flagged, do not treat as confirmed): Wed 6:30 Intermediate listed twice;
  Mon 7:30 Cheer Tumble listed twice (second has the RO BHS note); Mon 2:00 PM Beginner I/II is an
  unusually early slot; "Gym I & II" and "Gym III" are shown at $90/55min but the footnote only covers
  "Gym III - Intermediate", so Gym I & II pricing is INFERRED. Two independent PDF extraction passes
  disagreed on a few cells, so the user must confirm before publishing.
- USER DIRECTION FOR THE FUTURE: wants the class schedule driven by Google Calendar like the events
  calendar, so the front desk can edit without a republish. Plan proposed (not built): a SECOND
  "Class Schedule" Google Calendar with weekly recurring events; backend already has ICS parsing with
  recurring_ical_events so it can be reused; keep price/duration/category rules in code and take only
  day/time/class name from the feed; offer to generate an importable .ics from FALL_SCHEDULE so setup
  is one import instead of 69 manual entries.

## 2026-10-08 Filter verification (user asked to confirm filters work)
Ground truth computed from site.js FALL_SCHEDULE: all=69, preschool=8, recreational=51,
cheer_tumble=8, boys=2. Per day: Mon 14 / Tue 13 / Wed 14 / Thu 15 / Fri 6 / Sat 7.
Browser-verified on desktop (1600px) and mobile (390px):
- Every filter shows the exact expected count, and the per-column "N classes" header counts match
  per-day-per-category truth for all 5 filters x 6 days.
- Zero category leakage - checked by reading each pill's data-testid slug, not its text:
  preschool -> only gym-iii / gym-i-ii; recreational -> beginner, beginner-ii, beginner-i-ii,
  intermediate, advanced; cheer_tumble -> only cheer-tumble; boys -> only boys-sport.
- Active chip highlight correct for all 5 filters.
- Mobile day tabs: pill count == tab badge == expected for every day x filter combo, and the
  "No classes in this category on <Day>" empty state appears exactly when the count is 0 (Fri/Sat boys,
  Fri/Sat cheer, Fri preschool).
- "Must have RO BHS" note renders on exactly 1 pill under the Cheer Tumble filter.
- Rapid filter switching (boys->all->preschool->all->cheer->all) returns to 69, no accumulation/loss.
NOTE: a first test run reported "leakage" of the string "55 MIN - $90/MO"; that was a BAD TEST SELECTOR
(querySelectorAll('div')[2] grabbed the duration line, not the class name), not an app bug.

## Changelog - 2026-10-09 (Announcement bar: Daytime Playtime closure)
- SITE_NOTICE.text -> "No Daytime Playtime Monday, October 12. Classes will run as scheduled."
  This REPLACED the "Fresh look in progress" construction message (user said "include", I replaced
  rather than stacking two messages in one bar - offered to restore/stack).
  Softened the user's all-caps to sentence case for readability; offered to restore full caps.
- SITE_NOTICE.version bumped "2026-06" -> "2026-10-12-playtime". CRITICAL: SiteNotice.jsx persists
  dismissal as localStorage usg_notice_dismissed == SITE_NOTICE.version, so WITHOUT the version bump
  every visitor who had closed the old banner would never have seen this one. Always bump version when
  the notice text changes.
- Icon Hammer -> CalendarOff (hammer read as "under construction", wrong for a closure notice).
- Verified in browser: desktop + mobile show the new text; a visitor with the OLD dismissal
  ("2026-06") still sees it; dismissing stores "2026-10-12-playtime" and persists across reload;
  mobile notice does not overlap the nav (top 116, nav bottom below it), full width 390.
- NOTE: this notice is date-specific and has no auto-expiry - it must be changed/disabled manually
  after Oct 12. Offered to add a hideAfter date field.

## Changelog - 2026-10-09 (Auto-expiring announcement notices)
- site.js SITE_NOTICE restructured: { enabled, evergreen: {version, icon, text},
  dated: [{version, icon, text, expiresAt}] } plus a new exported helper activeNotice(now = new Date())
  which returns the soonest-expiring UNEXPIRED dated notice, else the evergreen one, else null.
- expiresAt is ISO **with a Central offset** ("2026-10-12T23:59:59-05:00") so "end of day" means end of
  day in Roanoke. Do not store these as bare UTC - 2026-10-13T00:00Z is still Monday evening in Texas.
- Current config: dated = the Oct 12 "No Daytime Playtime" closure; evergreen = the "Fresh look in
  progress" message it automatically reverts to after the cutoff.
- SiteNotice.jsx now resolves the notice at mount via activeNotice(), renders notice.text, and maps
  notice.icon through an ICONS map (calendar: CalendarOff, hammer: Hammer, announce: Megaphone).
  Dismissal is still keyed on the ACTIVE notice's version, so dismissing the closure does not hide the
  evergreen one that follows it (verified).
- prerender.js now REMOVES [data-testid="site-notice"] from the #root snapshot before baking the body.
  Without this, static HTML would keep serving an expired dated notice until the next publish and real
  visitors would see a flash of stale text before React corrected it. Verified: 0 occurrences of
  "site-notice" or "October 12" in the built index.html / preschool / contact, h1 still 1, 13/13 routes
  still have body copy.
- Verified with a node table at the boundary: Oct 9 -> closure; Oct 12 09:00 CT -> closure;
  Oct 12 23:59:58 CT -> closure; Oct 13 00:00:30 CT -> reverts; Oct 14 and Jan 2027 -> evergreen.
  Timezone probes: 2026-10-13T02:00Z (9pm CT Mon) -> closure; 2026-10-13T05:30Z (12:30am CT Tue) ->
  evergreen. Browser-verified today (closure shown) and with a +5 day clock override via
  add_init_script (reverted to "Fresh look in progress", icon back to the hammer).

## Changelog - 2026-10-10 (BUG FIX: Google Calendar HTML descriptions rendered as raw tags)
- SYMPTOM (user photo): the event modal printed literal markup - "<b><u>First Time
  Participants</u></b><br><ul><li>Please fill out the <a href=...>Waiver</a>..." - because Google
  Calendar stores formatted descriptions as HTML and CalendarPage rendered the string as plain text
  inside <p className="whitespace-pre-line">.
- BACKEND server.py: new _gcal_description(raw) -> (safe_html, plain_text), applied in gcal_events().
  * Sanitizes with bleach to an allowlist: b strong i em u br p ul ol li span div + a[href,title].
  * Detects plain-text descriptions (_HTML_HINT regex) and converts newlines to <br> instead.
  * bleach.linkify(callbacks=[], parse_email=True) auto-links bare URLs and email addresses;
    callbacks=[] is REQUIRED - the default nofollow callback produced a DUPLICATE rel attribute.
  * Then injects target="_blank" rel="noopener noreferrer" on every anchor uniformly (author-supplied
    target/rel are stripped by the allowlist first).
  * API now returns BOTH "description_html" (rendered) and "description" (clean plain text, so list
    views / snippets never leak tags). New dependency: bleach 6.4.0, requirements.txt refreshed via
    pip freeze.
- FRONTEND CalendarPage.jsx: renders description_html via dangerouslySetInnerHTML inside a styled
  container ([&_ul]:list-disc, [&_li], [&_a]:text-pinklt underline break-words, [&_b]/[&_strong]:white,
  [&_u]:underline), falling back to the plain-text <p> when no HTML exists.
  data-testid="event-description" added.
- XSS verified directly against _gcal_description: <script> stripped, <img onerror> removed entirely,
  href="javascript:" dropped, onclick stripped, <iframe> removed, entities unescaped correctly in the
  plain variant. 0 script/onerror/javascript: survive.
- Browser verified on /calendar (Oct 19 Daytime Playtime): 7 <li>, 2 <ul>, 2 <u>, 4 <a>, 0 <script>;
  zero raw tags visible; bullets list-style disc; links pink/underlined; all 4 links target=_blank with
  rel="noopener noreferrer"; Drive links + 2 auto-linked mailto: addresses; no overflow of the modal
  on desktop or the 390px viewport.
- This is feed-wide: ANY event the gym formats in Google Calendar now renders correctly, and the fix
  applies to future edits automatically (subject to the existing ~10 minute ICS cache).
- NOTE: the "No Daytime Playtime" Oct 12 event legitimately has no description, so its modal shows
  title/time/CTAs only - that is not a bug (cost one wasted test iteration to work out).

## Changelog - 2026-10-10 (Mobile tap targets + minimum text size)
Audit at 390px across 7 routes found no horizontal scroll, no bottom-bar overlap (footer bottom 788 vs
bar top 796), scrollable day-tab strip, and 46px main CTAs. Three real issues were fixed:
- Footer nav links were 350x20px. Footer.jsx: added `block ... py-2.5` to both the mapped links and
  the Careers link -> 40px tall.
- Calendar legend chips were 50x30px. CalendarPage.jsx: px-3 py-1.5 -> px-3.5 py-3 on cal-filter-all and
  the mapped category buttons -> 42px.
- WeeklySchedule chips/tabs were 34px and some labels were 10-11px. Filter chips py-2 -> py-3 and day
  tabs px-3 py-2 -> px-3.5 py-3 (both 42px); class duration/price line text-[11px] -> text-xs and the
  "Must have RO BHS" note text-[11px] -> text-xs. CollegeRecruits sport label text-[10px] -> text-xs.
- NOT changed: the navbar tagline flagged at 10px is `hidden sm:block`, i.e. desktop only - it was a
  false positive from the DOM scan, so touching it would have risked the desktop lockup for nothing.
  The 3440px-wide element flagged by the scan is the announcement marquee inside a clipped container,
  also a false positive (no page had horizontal scroll).
- Verified after the fix: all six measured targets 40-42px, ZERO visible text under 12px, no horizontal
  scroll on /, /calendar, /college-recruits, /contact, /recreational, 1 h1 each, nothing blank, and the
  schedule filters still behave (Boys on Monday = 1).

## Changelog - 2026-10-10 (CRITICAL BUG: event modal trapped mobile users)
- SYMPTOM (user photo): on a real phone the event modal's content ran off the top and bottom of the
  screen, the close X was above the viewport, the page would not scroll, and the only escape was closing
  the browser tab. The announcement bar was also painting ON TOP of the modal.
- ROOT CAUSES (two, both in shared code):
  1. components/ui/dialog.jsx DialogContent is `fixed left-[50%] top-[50%] translate-y-[-50%]` with NO
     max-height and NO overflow. Content taller than the viewport therefore extends past both edges
     while Radix locks body scroll -> nothing scrolls, close button unreachable. This affected EVERY
     dialog in the app, not just the calendar.
  2. z-index stacking: AnnouncementBar is z-[60] and MobileCallBar z-[70], but the dialog overlay and
     content were both z-50, so the fixed bars rendered above the modal.
- FIXES in components/ui/dialog.jsx:
  * DialogContent: added `max-h-[85vh] overflow-y-auto overscroll-contain`, z-50 -> z-[90].
  * DialogOverlay: z-50 -> z-[80] (above the 60/70 bars, below the content).
  * Close X: `right-4 top-4` -> `right-2 top-2 p-2.5` so the hit area is 36x36 instead of 16x16
    (consistent with the tap-target pass done earlier the same day).
- CalendarPage.jsx: added a full-width "Close" button (data-testid=cal-event-close-bottom) under the
  CTAs, so a long modal always has an exit without scrolling back up to the X.
- Verified at 390x844: dialog top 63 / bottom 781 inside an 844 viewport (fits), internal scroll
  965 -> 715 clientHeight, X on screen on open at 36x36 and closes, bottom Close reachable after
  scrolling and dismisses without navigating, Escape dismisses, tapping the dim overlay dismisses,
  window.scrollY reaches 1500 after close (scroll lock released), z-index 90. Desktop 1500x950 unchanged
  and still fits. Home sanity: no horizontal scroll, 1 h1.
- TESTING LESSON (cost 4 wasted iterations): (a) cal-event-* testids embed a list INDEX that shifts as
  dates pass, so never hardcode them - resolve by text at runtime; (b) `dialog.querySelector('button')`
  returns the bottom Close, NOT the Radix X - select the X via /close/i text + an svg child;
  (c) force=True clicks can fall through to links behind an open dialog and navigate the page away.

## Changelog - 2026-10-10 (Event modal: full-screen sheet on mobile, "black line" explained)
- USER REPORT: "what's that black line? seems still broken" with a real iPhone screenshot.
- DIAGNOSIS: the black bands above/below the modal were NOT an artifact - they were the dimmed page
  (bg-black/80 overlay) showing through the gaps where the floating card did not reach the screen
  edges, landing on dark gaps between the event cards behind it. Combined with body text clipped
  mid-sentence ("Members - FREE / Non Members - $5...") it read as broken.
- FIX: the event dialog is now a FULL-SCREEN SHEET on phones and stays a centred card on desktop:
  CalendarPage DialogContent -> `w-screen h-[100dvh] max-w-none max-h-[100dvh]
  sm:w-full sm:max-w-lg sm:h-auto sm:max-h-[85vh]`. Verified it covers 390x844 exactly (0,0 -> 390,844)
  so there are no dimmed slivers at all, and desktop is still a 512x805 card.
- Sticky header with its own close button: DialogHeader -> `sticky -top-6 z-10 bg-ink -mt-6 -mx-6
  px-6 pt-6 pb-3`, plus a mobile-only 40x40 X (data-testid=cal-event-close-top) so a close control is
  ALWAYS on screen while scrolling a long event.
- STICKY GOTCHA (two failed attempts): position:sticky anchors to the scroll container's PADDING BOX,
  so with DialogContent's p-6 a `top-0` header stuck 24px down and page text slid visibly through that
  band. Negative margins do NOT move the sticky constraint rect - only a negative offset does.
  `-top-6` fixed it: gap above header is now 1px on both mobile and desktop.
- The default Radix X scrolls out of reach inside the scrolling sheet, so index.css hides it on phones
  only via a deterministic media query:
  `@media (max-width: 639px) { [data-testid="cal-event-dialog"] > button:last-of-type { display:none } }`.
  Desktop keeps the Radix X (verified visible) and the mobile X is display:none there.
  NOTE: an earlier attempt used Tailwind arbitrary variants ([&>button:last-of-type]:fixed) which
  silently did NOT apply - do not rely on those for overriding shadcn internals.
- Verified mid-scroll on both sizes: mobile 390x844 full-screen, header flush and full width, X visible
  and closes, bottom Close reachable, scroll lock released after close (scrollY 1200);
  desktop 512x805 card, fits, Radix X visible, mobile X hidden.
- HARNESS LESSON: the screenshot tool rejected several scripts with "invalid syntax" whenever a Python
  ternary / conditional expression was used. Write flat statements in automation scripts.

## Changelog - 2026-11-08 (Event modal: bottom sheet on mobile; CTA stretch fixed)
- USER REPORT: "CTAs are all over and the card is all over the page" with an iPhone screenshot showing
  a giant pink Sign Up button and huge empty bands between title, date and CTAs.
- ROOT CAUSE: shadcn DialogContent is `grid`, and the previous mobile fix forced `h-[100dvh]`. A grid
  with a fixed height STRETCHES its implicit rows, so the 4 children (header, body, CTA row, Close)
  were each inflated - the Sign Up link rendered 106px tall instead of 44px.
- FIX (CalendarPage.jsx DialogContent):
  * `flex flex-col gap-0` (tailwind-merge resolves display conflict: flex wins over the base `grid`),
    so children keep their natural height and never stretch.
  * Mobile is now a BOTTOM SHEET that hugs its content instead of a full-screen panel:
    `left-0 top-auto bottom-0 translate-x-0 translate-y-0 w-full max-w-none h-auto max-h-[88dvh]
     rounded-t-2xl` + `sm:left-[50%] sm:top-[50%] sm:bottom-auto sm:translate-x-[-50%]
     sm:translate-y-[-50%] sm:max-w-lg sm:max-h-[85vh] sm:rounded-lg`.
  * Header is `shrink-0 relative` (sticky no longer needed - the scroll now lives in the body), body is
    `flex-1 overflow-y-auto overscroll-contain`, CTA row is `shrink-0` with a top border.
  * Removed the duplicate bottom "Close" button (cal-event-close-bottom) - header X is always visible.
  * Title `text-2xl sm:text-3xl md:text-4xl pr-12 break-words` so it never runs under the X.
- Verified on preview at 390x844: short event sheet 390x283 at y=561, long event (Daytime Playtime)
  390x735 with the whole description visible, Sign Up 340x44 (was 340x106), X visible and closes.
  Desktop 1440x900 unchanged: 512x725 centred card, Radix X visible.

## Changelog - 2026-11-08 (Email: Microsoft 365 SMTP -> Emergent Managed Resend)
- WHY: Microsoft is deprecating SMTP AUTH Basic Authentication for Client Submission
  (smtp.office365.com:587 with username+password). Disabled by default for existing tenants at the end
  of December 2026; final removal announced H2 2027. Error after cutoff:
  `550 5.7.30 Basic authentication is not supported for Client Submission.`
- USER CHOSE: Emergent Managed Resend (no Microsoft app registration, no API key from the user).
- mailer.py rewritten: aiosmtplib/EmailMessage replaced by POST {EMAIL_BASE_URL}/api/v1/email/send
  with the X-Email-Key header. EMAIL_BASE_URL is a hardcoded constant (NOT an env var) so it survives
  deployment. Includes the mandatory _assert_safe_email guardrail gate, called on the single send path.
- New backend/.env keys: EMERGENT_EMAIL_KEY, EMAIL_FROM_NAME ("U.S. Gold Gymnastics & Cheer Academy"),
  EMAIL_REPLY_TO (staff@usgoldgymclub.com). STAFF_TO / STAFF_CC still drive recipients. Old SMTP_* keys
  are left in place but are now UNUSED.
- FROM-ADDRESS LIMIT (user asked for leads@usgoldgymclub.com): the From *address* is platform-managed
  and CANNOT be changed. Only the display name (from_name) and Reply-To (contact_email) are settable.
  So notifications show as "U.S. Gold Gymnastics & Cheer Academy" with Reply-To staff@usgoldgymclub.com.
  A true leads@usgoldgymclub.com From address would require Microsoft Graph instead.
- Reply-To is now the owner-controlled EMAIL_REPLY_TO, not the parent's address (playbook G4: never take
  reply-to from request input). The parent's email is still in the body as a mailto link.
- Verified on preview: /api/admin/email/status -> configured true; /api/admin/email/test -> ok true;
  a real POST /api/contact -> 201 and "Staff notification sent for contact" in the backend log.
- PENDING USER ACTION: the old staff@ SMTP mailbox password that was pasted in chat should still be
  rotated. DKIM (selector1/selector2._domainkey) and _dmarc remain unset for usgoldgymclub.com.

## Changelog - 2026-11-17 (Resend switch REVERTED to backlog; Instagram handle updated)
- USER: "hold off on Emergent Managed Resend, have not confirmed this yet - move to backlog.
  I only need the IG handle updated for now."
- REVERTED: backend/mailer.py restored byte-identical to the pre-Resend SMTP version (verified with
  `git show 5ffe371:backend/mailer.py | diff`), server.py /admin/email/test wording restored, and the
  three keys I had added to backend/.env (EMERGENT_EMAIL_KEY, EMAIL_FROM_NAME, EMAIL_REPLY_TO) removed.
  Backend restarted; /api/admin/email/status still {"configured":true,...} on the Microsoft 365 SMTP path.
  Confirmed `git diff HEAD -- backend/` contains ONLY the revert, so a deploy ships no email change.
- SHIPPED: BUSINESS.instagram in frontend/src/data/site.js
  "https://www.instagram.com/usgoldgym/" -> "https://www.instagram.com/u.s.goldgym/".
  This one constant feeds every Instagram link: the homepage strip Follow link + all 6 photo tiles
  (Home.jsx ig-follow) and the footer icon (Footer.jsx footer-instagram). Verified both hrefs on preview.

### BACKLOG (P1) - Microsoft SMTP AUTH deprecation
- Microsoft disables SMTP AUTH Basic Auth for Client Submission by DEFAULT at the END OF DECEMBER 2026
  (admins can re-enable manually until the final removal, to be announced H2 2027). After cutoff:
  `550 5.7.30 Basic authentication is not supported for Client Submission.` Forms keep saving to the
  admin dashboard either way - only the staff email alert would stop.
- Two options when the user is ready:
  1. Emergent Managed Resend - no Microsoft admin work, no key from the user. LIMIT: the From *address*
     is platform-managed and cannot be leads@usgoldgymclub.com; only display name + Reply-To are settable.
  2. Microsoft Graph - keeps a real usgoldgymclub.com From address (e.g. leads@), but needs an Entra app
     registration + client secret from the user.
- The working Resend implementation is in git history at commit b4c1fa1 if it is picked up again.

## Changelog - 2026-11-21 (Font flash on load fixed - self-hosted fonts)
- USER REPORT: "when the page is loaded, there is a fraction of a second where the page loads up with
  messy fonts, thinner a bit, then quickly loads up."
- ROOT CAUSE: classic FOUT. index.html loaded Google Fonts with the JS swap trick
  `<link rel="preload" as="style" ... onload="this.rel='stylesheet'">`. That makes the font CSS apply
  AFTER first paint by design, so the prerendered body copy painted in the fallback stack
  (-apple-system / sans-serif - lighter and narrower than Inter, nothing like Anton for headings) and
  then reflowed when the real faces arrived. Three round trips were in the way:
  fonts.googleapis.com CSS -> fonts.gstatic.com woff2 -> repaint.
- FIX - self-hosted, preloaded, render-blocking:
  * Downloaded the LATIN SUBSET woff2 only: public/fonts/anton-latin.woff2 (18KB) +
    public/fonts/inter-latin.woff2 (48KB, variable - one file serves 400/600/700/800).
  * public/fonts/fonts.css holds the @font-face blocks (copied from Google's own CSS, same
    unicode-range and font-display:swap) pointing at /fonts/*.woff2.
  * index.html: removed both fonts.googleapis/gstatic preconnects, the preload-as-style trick and the
    noscript fallback; added two `rel=preload as=font crossorigin` links + a plain render-blocking
    `<link rel="stylesheet" href="/fonts/fonts.css">`. Fonts now arrive WITH the first paint.
- GOTCHA (cost one broken compile): the @font-face blocks CANNOT live in src/index.css - CRA's
  css-loader tries to resolve `url('/fonts/..')` as a module and fails with
  "Module not found: Can't resolve '/fonts/anton-latin.woff2' in '/app/frontend/src'". Putting them in
  a plain CSS file under public/ (webpack never processes it) keeps the stable /fonts/... URLs that the
  preload hints have to match - a hashed webpack asset name could not be preloaded from index.html.
- The preview dev server kept serving the OLD index.html until `sudo supervisorctl restart frontend`
  (public/index.html is not hot-reloaded).
- VERIFIED: variable-weight check - Inter renders four DISTINCT widths at 400/600/700/800
  (459/470/474/481px for the same string), so weights are real, not synthetic bold.
  Zero fonts.gstatic.com requests remain (the leftover fonts.googleapis hits come from the Google Maps
  embed, unrelated). Production-like test: built, served build/ and throttled to 500kbps/300ms -
  at first paint on /preschool document.fonts.check already true for Anton AND Inter, h1 in Anton, and
  h1 width 896px early == 896px settled, i.e. NO reflow. Regression: /calendar, /recreational, /contact
  all h1 Anton + body Inter, 1 h1 each, zero console errors. Build still prerenders 13/13 routes and
  every route HTML carries the font preloads + fonts.css.

## 2026-12-09 - Class Schedule page + Google Sheet source
- New public route /class-schedule (ClassSchedulePage.jsx): weekly schedule + class levels. Added as first item in Programs dropdown, footer, sitemap, llms.txt, pageMeta/pageSchema (14 prerendered routes).
- Calendar page no longer embeds the schedule; shows a "Looking for class times?" link card. Home "View Class Schedule" button -> /class-schedule.
- Backend GET /api/class-schedule reads a Google Sheet (CSV export, cols Day|Time|Class|Note, shared "Anyone with link - Viewer"), 60s cache, falls back to built-in FALL_SCHEDULE (site.js) when CLASS_SCHEDULE_SHEET_URL constant in server.py is empty or fetch fails.
- PENDING: user must create the sheet (template at /class-schedule-template.csv) and send the share link; then set CLASS_SCHEDULE_SHEET_URL in server.py.
- staff@ mailbox password changed by user -> SMTP_PASSWORD (live slot) must be updated via secure card, then republish.

## 2026-12-09 - Homepage program discovery
- Hero: added "Class Schedule" button beside Explore Programs (mobile: Book Free Trial full width + 2-col below).
- New QuickLinksBar.jsx (Class Schedule + 5 programs) and ProgramFinder.jsx (age picker: Walking-3 / 3-5 / 6 & up -> matching programs + schedule link). On xl they sit in a right column of the hero; stacked below buttons on smaller screens. H1 lg size reduced 8.5rem -> 7.5rem.
- Tested iteration_16: all passed. Known cosmetic: announcement banner overlaps hero badge ~7px on mobile.
- SMTP_PASSWORD saved (test+live) but Microsoft rejected login (535 5.7.139) - user to re-check password / MFA app password.

## 2026-12-15 - Schedule refresh + Cheer Tumble
- Footer credit "Powered by Mo Studio". Calendar: titles with closed/closure/cancel -> category "closed" (light gray #DCD8E4, filter "Closed / Canceled").
- FALL_SCHEDULE.days replaced from user PDF "Class Schedule for Website.pdf" (79 classes incl. preschool AM classes, per-class ampm, Sat Intermediate 45 min). term blanked. Rates: Tots/Young 3's 30min $75; Gym I/II 45min $90; 55min $90; Advanced 85min $120. Printable PDF -> new public PDF. Heading "Class schedule".
- Sheet parser accepts optional Length/Price columns; template CSV regenerated.
- All-Star Cheer removed (CHEER_TRACKS now 1 item); nav/quick link/tile "Cheer Tumble"; Cheer page rebuilt (Cheer Tumble card + Class Times card -> /class-schedule); meta/schema/llms/index.html no longer mention all-star.
- 2026-12-15: User confirmed staff form emails are arriving with new SMTP password - resolved.

## 2026-12-16 - Hover menus, admin delete, spam filter
- Navbar desktop dropdowns = custom HoverMenu (hover/click/Escape). Mobile toggle fixed.
- Admin: row checkboxes, select-all, bulk bar (delete/mark spam), visible Delete + Spam per row, confirm dialog (AdminRowTools.jsx). New Spam tab with Not spam / delete.
- Spam: backend/spam.py. Honeypot "website" + elapsed_ms<2500 -> silently dropped. Marketing words / 2+ links / link in name / foreign script -> saved spam=true, no staff email, excluded from lists/stats/analytics/exports. Endpoints: GET /admin/spam, PATCH /admin/{kind}/{id}/spam, POST /admin/{kind}/bulk-delete. Frontend hook lib/spamGuard.jsx on contact, quote, newsletter forms.
- Open findings (iteration_17): missing elapsed_ms not treated as suspicious; spam-flagged newsletter row blocks later real signup with same email; QuoteRequestDialog unused (Request Pricing goes to /contact).
