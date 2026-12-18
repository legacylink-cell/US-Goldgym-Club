import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { BUSINESS } from "@/data/site";
import { AdminReminders } from "@/components/admin/AdminReminders";
import { Ticket, MessageSquare, Inbox, Mail, LogOut, Download, Trash2, Check, Clock, ShieldAlert } from "lucide-react";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { toast } from "sonner";
import AnalyticsPanel from "@/components/admin/AnalyticsPanel";
import { RowActions, BulkBar, ConfirmDialog, SelectableTable } from "@/components/admin/AdminRowTools";

const AdminDashboard = () => {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const [stats, setStats] = useState({ leads: 0, contacts: 0, bookings: 0, subscribers: 0 });
  const [leads, setLeads] = useState([]);
  const [contacts, setContacts] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [subscribers, setSubscribers] = useState([]);
  const [spamItems, setSpamItems] = useState([]);
  const [flt, setFlt] = useState("all");
  const [tabValue, setTabValue] = useState("analytics");
  const [selected, setSelected] = useState(new Set());
  const [confirm, setConfirm] = useState(null);

  const loadAll = () => {
    api.get("/admin/stats").then(({ data }) => setStats(data));
    api.get("/admin/leads").then(({ data }) => setLeads(data));
    api.get("/admin/contacts").then(({ data }) => setContacts(data));
    api.get("/admin/bookings").then(({ data }) => setBookings(data));
    api.get("/admin/newsletter").then(({ data }) => setSubscribers(data));
    api.get("/admin/spam").then(({ data }) => setSpamItems(data));
  };

  const changeTab = (v) => {
    setTabValue(v);
    setFlt("all");
    setSelected(new Set());
  };
  const toggleOne = (id) => setSelected((prev) => {
    const next = new Set(prev);
    next.has(id) ? next.delete(id) : next.add(id);
    return next;
  });
  const toggleAll = (ids, on) => setSelected(on ? new Set(ids) : new Set());

  const plural = (n) => (n === 1 ? "this entry" : `these ${n} entries`);

  // items: [{ kind, id }]
  const askDelete = (items) => setConfirm({
    title: `Delete ${plural(items.length)}?`,
    description: "Deleted entries are removed for good and cannot be recovered.",
    cta: "Delete",
    onConfirm: async () => {
      setConfirm(null);
      const byKind = items.reduce((acc, i) => ({ ...acc, [i.kind]: [...(acc[i.kind] || []), i.id] }), {});
      try {
        await Promise.all(Object.entries(byKind).map(([kind, ids]) =>
          ids.length === 1 ? api.delete(`/admin/${kind}/${ids[0]}`) : api.post(`/admin/${kind}/bulk-delete`, { ids })
        ));
        toast.success(items.length === 1 ? "Entry deleted" : `${items.length} entries deleted`);
      } catch {
        toast.error("Could not delete everything. Please try again.");
      }
      setSelected(new Set());
      loadAll();
    },
  });

  const setSpam = async (items, spam) => {
    try {
      await Promise.all(items.map((i) => api.patch(`/admin/${i.kind}/${i.id}/spam`, { spam })));
      toast.success(spam ? "Moved to Spam" : "Moved back to the inbox");
    } catch {
      toast.error("Could not update. Please try again.");
    }
    setSelected(new Set());
    loadAll();
  };

  const picked = (kind) => [...selected].map((id) => ({ kind: kind || spamItems.find((x) => x.id === id)?.kind, id }));
  const bulk = (kind, spamLabel) => (
    <BulkBar
      count={selected.size}
      onDelete={() => askDelete(picked(kind))}
      onSpam={kind !== "bookings" ? () => setSpam(picked(kind), !!kind) : null}
      spamLabel={spamLabel}
      onClear={() => setSelected(new Set())}
    />
  );
  const sel = { selected, onToggle: toggleOne, onToggleAll: toggleAll };
  const actions = (kind, item) => (
    <RowActions
      id={item.id}
      onDelete={() => askDelete([{ kind, id: item.id }])}
      onSpam={kind !== "bookings" ? () => setSpam([{ kind, id: item.id }], true) : null}
    />
  );

  useEffect(() => {
    loadAll();
  }, []);

  const setters = { leads: setLeads, contacts: setContacts, bookings: setBookings, newsletter: setSubscribers };

  const toggleStatus = async (kind, item) => {
    const next = statusOf(item) === "new" ? "contacted" : "new";
    setters[kind]((prev) => prev.map((r) => (r.id === item.id ? { ...r, contact_status: next } : r)));
    try {
      await api.patch(`/admin/${kind}/${item.id}/status`, { status: next });
    } catch {
      setters[kind]((prev) => prev.map((r) => (r.id === item.id ? { ...r, contact_status: statusOf(item) } : r)));
      toast.error("Could not update status. Please try again.");
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const resetData = async () => {
    try {
      await api.post("/admin/reset-data");
      toast.success("All submissions and analytics have been reset.");
      loadAll();
    } catch {
      toast.error("Could not reset data. Please try again.");
    }
  };

  const tab = "rounded-none text-ink/60 data-[state=active]:bg-lime data-[state=active]:text-ink uppercase font-bold text-xs";

  const download = async (kind, filename) => {
    try {
      const res = await api.get(`/admin/export/${kind}`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      /* noop */
    }
  };

  return (
    <div className="bg-cream min-h-screen" data-testid="admin-dashboard">
      <header className="sticky top-0 z-40 bg-[#1E0838] border-b border-white/10">
        <div className="max-w-[1300px] mx-auto px-5 md:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img loading="lazy" decoding="async" src={BUSINESS.logo} alt="US Gold" className="h-10 w-10 rounded-full bg-white object-contain p-0.5 ring-2 ring-white/60" />
            <span className="font-display uppercase text-white text-lg tracking-wide">Admin Panel<span className="text-lime">.</span></span>
          </div>
          <button onClick={handleLogout} data-testid="admin-logout" className="flex items-center gap-2 text-white/70 hover:text-lime text-sm uppercase font-bold tracking-wide transition-colors">
            <LogOut className="w-4 h-4" /> Logout
          </button>
        </div>
      </header>

      <div className="max-w-[1300px] mx-auto px-5 md:px-8 py-10">
        <AdminReminders />

        <div className="text-coral text-xs uppercase tracking-[0.2em] font-bold mb-2">Admin Control</div>
        <h1 className="font-display text-5xl uppercase text-ink leading-none mb-10">Dashboard<span className="text-lime">.</span></h1>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-12">
          <StatBox icon={Inbox} label="Pricing Requests" value={stats.leads} />
          <StatBox icon={MessageSquare} label="Contact Messages" value={stats.contacts} />
          <StatBox icon={Ticket} label="Bookings" value={stats.bookings} />
          <StatBox icon={Mail} label="Email Subscribers" value={stats.subscribers} />
        </div>

        <div className="flex flex-wrap items-center gap-3 mb-8">
          <span className="text-ink/50 text-xs uppercase tracking-wide font-bold mr-1">Export CSV:</span>
          <ExportBtn onClick={() => download("leads", "usgold-leads.csv")} testid="export-leads">Leads</ExportBtn>
          <ExportBtn onClick={() => download("contacts", "usgold-messages.csv")} testid="export-contacts">Messages</ExportBtn>
          <ExportBtn onClick={() => download("subscribers", "usgold-subscribers.csv")} testid="export-subscribers">Subscribers</ExportBtn>

          <AlertDialog>
            <AlertDialogTrigger asChild>
              <button
                data-testid="reset-data-btn"
                className="ml-auto flex items-center gap-2 border border-rose-300 bg-white text-rose-600 hover:bg-rose-600 hover:text-white hover:border-rose-600 px-4 py-2 text-xs uppercase font-bold tracking-wide transition-colors"
              >
                <Trash2 className="w-3.5 h-3.5" /> Reset All Data
              </button>
            </AlertDialogTrigger>
            <AlertDialogContent className="bg-white border-ink/10">
              <AlertDialogHeader>
                <AlertDialogTitle className="text-ink">Reset all data?</AlertDialogTitle>
                <AlertDialogDescription className="text-ink/60">
                  This permanently deletes ALL pricing requests, contact messages, email subscribers,
                  bookings, and website analytics. Your calendar events and admin login are kept.
                  This cannot be undone.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel className="rounded-none text-ink border-ink/20" data-testid="reset-cancel">Cancel</AlertDialogCancel>
                <AlertDialogAction onClick={resetData} className="rounded-none bg-rose-600 hover:bg-rose-700 text-white" data-testid="reset-confirm">
                  Yes, delete everything
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </div>

        <Tabs value={tabValue} onValueChange={changeTab}>
          <TabsList className="bg-ink/5 border border-ink/10 rounded-none p-1 flex-wrap h-auto">
            <TabsTrigger value="analytics" className={tab} data-testid="admin-tab-analytics">Insights</TabsTrigger>
            <TabsTrigger value="leads" className={tab} data-testid="admin-tab-leads">Pricing Requests</TabsTrigger>
            <TabsTrigger value="contacts" className={tab} data-testid="admin-tab-contacts">Messages</TabsTrigger>
            <TabsTrigger value="bookings" className={tab} data-testid="admin-tab-bookings">Bookings</TabsTrigger>
            <TabsTrigger value="subscribers" className={tab} data-testid="admin-tab-subscribers">Email List</TabsTrigger>
            <TabsTrigger value="spam" className={tab} data-testid="admin-tab-spam">
              <ShieldAlert className="w-3.5 h-3.5 mr-1" /> Spam ({spamItems.length})
            </TabsTrigger>
          </TabsList>

          <TabsContent value="analytics" className="mt-6">
            <AnalyticsPanel />
          </TabsContent>

          <TabsContent value="leads" className="mt-6">
            <FollowUpFilter list={leads} value={flt} onChange={(v) => { setFlt(v); setSelected(new Set()); }} testid="filter-leads" />
            {bulk("leads", "Mark as spam")}
            <SelectableTable {...sel} headers={["Received", "Follow-up", "Name", "Contact", "Program", "Child / Freq", "Message", ""]} rows={applyFilter(leads, flt).map((l) => ({ id: l.id, cells: [
              <When iso={l.created_at} />,
              <StatusToggle item={l} onToggle={() => toggleStatus("leads", l)} />,
              l.name,
              <span className="block max-w-[14rem] [overflow-wrap:anywhere]">{l.email}<br /><span className="text-ink/50">{l.phone}</span></span>,
              l.program,
              <span>{l.child_name} {l.child_age && `(${l.child_age})`}<br /><span className="text-ink/50">{l.frequency}</span></span>,
              l.message,
              actions("leads", l),
            ] }))} testid="admin-leads-table" empty="No pricing requests yet." />
          </TabsContent>

          <TabsContent value="contacts" className="mt-6">
            <FollowUpFilter list={contacts} value={flt} onChange={(v) => { setFlt(v); setSelected(new Set()); }} testid="filter-contacts" />
            {bulk("contacts", "Mark as spam")}
            <SelectableTable {...sel} headers={["Received", "Follow-up", "Name", "Contact", "Topic", "Message", ""]} rows={applyFilter(contacts, flt).map((c) => ({ id: c.id, cells: [
              <When iso={c.created_at} />,
              <StatusToggle item={c} onToggle={() => toggleStatus("contacts", c)} />,
              c.name,
              <span className="block max-w-[14rem] [overflow-wrap:anywhere]">{c.email}<br /><span className="text-ink/50">{c.phone}</span></span>,
              c.topic,
              c.message,
              actions("contacts", c),
            ] }))} testid="admin-contacts-table" empty="No messages yet." />
          </TabsContent>

          <TabsContent value="bookings" className="mt-6">
            <FollowUpFilter list={bookings} value={flt} onChange={(v) => { setFlt(v); setSelected(new Set()); }} testid="filter-bookings" />
            {bulk("bookings")}
            <SelectableTable {...sel} headers={["Received", "Follow-up", "Parent", "Type", "Item", "Date", "Kids", "Waiver", ""]} rows={applyFilter(bookings, flt).map((b) => ({ id: b.id, cells: [
              <When iso={b.created_at} />,
              <StatusToggle item={b} onToggle={() => toggleStatus("bookings", b)} />,
              <span>{b.user_name}<br /><span className="text-ink/50">{b.user_email}</span></span>,
              b.booking_type,
              b.item_name,
              <span>{b.date}<br /><span className="text-ink/50">{b.time_slot}</span></span>,
              b.num_kids,
              <span className="text-emerald-600 font-semibold">{b.waiver_signed_name}</span>,
              actions("bookings", b),
            ] }))} testid="admin-bookings-table" empty="No bookings yet." />
          </TabsContent>

          <TabsContent value="subscribers" className="mt-6">
            <FollowUpFilter list={subscribers} value={flt} onChange={(v) => { setFlt(v); setSelected(new Set()); }} testid="filter-subscribers" />
            {bulk("newsletter", "Mark as spam")}
            <SelectableTable {...sel} headers={["Joined", "Follow-up", "Email", "Name", ""]} rows={applyFilter(subscribers, flt).map((s) => ({ id: s.id, cells: [
              <When iso={s.created_at} />,
              <StatusToggle item={s} onToggle={() => toggleStatus("newsletter", s)} />,
              s.email,
              s.name || "-",
              actions("newsletter", s),
            ] }))} testid="admin-subscribers-table" empty="No email subscribers yet." />
          </TabsContent>

          <TabsContent value="spam" className="mt-6">
            <p className="text-ink/60 text-sm mb-4 max-w-3xl" data-testid="spam-help">
              Forms that look like marketing or spam land here instead of your inbox, and no staff email is sent.
              If something real was caught, click the green <span className="font-bold">Not spam</span> shield to move it back.
            </p>
            {bulk(null, "Not spam")}
            <SelectableTable {...sel} headers={["Received", "Form", "From", "Details", "Why flagged", ""]} rows={spamItems.map((x) => ({ id: x.id, cells: [
              <When iso={x.created_at} />,
              <span className="uppercase text-xs font-bold text-ink/60 whitespace-nowrap">{SPAM_KIND_LABEL[x.kind]}</span>,
              <span className="block max-w-[14rem] [overflow-wrap:anywhere]">{x.name || "-"}<br /><span className="text-ink/50">{x.email}</span></span>,
              <span className="block max-w-sm [overflow-wrap:anywhere]">{x.message || x.topic || x.program || "-"}</span>,
              <span className="text-amber-700 text-xs font-bold">{x.spam_reason}</span>,
              <RowActions id={x.id} spamLabel="Not spam" onSpam={() => setSpam([{ kind: x.kind, id: x.id }], false)} onDelete={() => askDelete([{ kind: x.kind, id: x.id }])} />,
            ] }))} testid="admin-spam-table" empty="No spam caught. Nice and clean." />
          </TabsContent>
        </Tabs>
      </div>
      <ConfirmDialog confirm={confirm} onClose={() => setConfirm(null)} />
    </div>
  );
};

const SPAM_KIND_LABEL = { leads: "Pricing request", contacts: "Message", newsletter: "Email list" };

const statusOf = (item) => (item.contact_status === "contacted" ? "contacted" : "new");

const applyFilter = (list, flt) => (flt === "all" ? list : list.filter((i) => statusOf(i) === flt));

const When = ({ iso }) => {
  if (!iso) return <span className="text-ink/40">-</span>;
  const d = new Date(iso);
  return (
    <span className="whitespace-nowrap">
      {d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}
      <br />
      <span className="text-ink/50">{d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}</span>
    </span>
  );
};

const StatusToggle = ({ item, onToggle }) => {
  const contacted = statusOf(item) === "contacted";
  return (
    <button
      onClick={onToggle}
      title={contacted ? "Mark as new" : "Mark as contacted"}
      data-testid={`status-toggle-${item.id}`}
      className={`inline-flex items-center gap-1.5 px-3 py-1.5 text-[11px] uppercase font-bold tracking-wide whitespace-nowrap border transition-colors ${
        contacted
          ? "bg-emerald-50 border-emerald-500 text-emerald-700 hover:bg-emerald-100"
          : "bg-lime border-lime text-ink hover:bg-coral hover:border-coral hover:text-white"
      }`}
    >
      {contacted ? <Check className="w-3.5 h-3.5" /> : <Clock className="w-3.5 h-3.5" />}
      {contacted ? "Contacted" : "New"}
    </button>
  );
};

const FollowUpFilter = ({ list, value, onChange, testid }) => {
  const counts = {
    all: list.length,
    new: list.filter((i) => statusOf(i) === "new").length,
    contacted: list.filter((i) => statusOf(i) === "contacted").length,
  };
  const opts = [
    { key: "all", label: "All" },
    { key: "new", label: "Needs contact" },
    { key: "contacted", label: "Contacted" },
  ];
  return (
    <div className="flex flex-wrap gap-2 mb-4" data-testid={testid}>
      {opts.map((o) => (
        <button
          key={o.key}
          onClick={() => onChange(o.key)}
          data-testid={`${testid}-${o.key}`}
          className={`px-4 py-2 text-xs uppercase font-bold tracking-wide border transition-colors ${
            value === o.key ? "bg-ink text-white border-ink" : "bg-white text-ink/60 border-ink/15 hover:border-ink/40"
          }`}
        >
          {o.label} <span className="opacity-60">({counts[o.key]})</span>
        </button>
      ))}
    </div>
  );
};

const ExportBtn = ({ onClick, children, testid }) => (
  <button
    onClick={onClick}
    data-testid={testid}
    className="flex items-center gap-2 border border-ink/15 bg-white hover:border-lime hover:text-lime text-ink/70 px-4 py-2 text-xs uppercase font-bold tracking-wide transition-colors"
  >
    <Download className="w-3.5 h-3.5" /> {children}
  </button>
);

const StatBox = ({ icon: Icon, label, value }) => (
  <div className="border border-ink/10 bg-white shadow-sm p-6">
    <Icon className="w-6 h-6 text-lime mb-3" />
    <div className="font-display text-4xl text-ink leading-none">{value}</div>
    <div className="text-ink/50 text-xs uppercase tracking-wide mt-1">{label}</div>
  </div>
);

export default AdminDashboard;
