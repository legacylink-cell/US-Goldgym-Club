import { useState, useEffect } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Menu, X, ChevronDown, User, LogOut } from "lucide-react";
import { NAV_LINKS, BUSINESS } from "@/data/site";
import { useAuth } from "@/context/AuthContext";
import { MagneticButton } from "@/components/common/MagneticButton";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

const HoverMenu = ({ link, active }) => {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  useEffect(() => setOpen(false), [location.pathname]);
  const slug = link.label.toLowerCase();
  return (
    <div
      className="relative"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOpen(false)}
    >
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-expanded={open}
        aria-haspopup="true"
        className={`px-4 py-2 text-sm font-semibold uppercase tracking-wide hover:text-lime flex items-center gap-1 outline-none transition-colors ${active || open ? "text-lime" : "text-white/80"}`}
        data-testid={`nav-${slug}-trigger`}
      >
        {link.label}
        <ChevronDown className={`w-4 h-4 transition-transform duration-200 ${open ? "rotate-180" : ""}`} />
      </button>
      <div
        className={`absolute left-0 top-full pt-2 transition-[opacity,transform] duration-150 ${open ? "opacity-100 translate-y-0" : "opacity-0 -translate-y-1 pointer-events-none"}`}
        data-testid={`nav-${slug}-menu`}
      >
        <div className="min-w-[13rem] bg-ink border border-white/15 py-1.5 shadow-2xl">
          {link.children.map((c) => (
            <Link
              key={c.to}
              to={c.to}
              tabIndex={open ? 0 : -1}
              className={`block px-4 py-2.5 uppercase text-xs tracking-wide font-semibold transition-colors hover:bg-lime hover:text-ink focus:bg-lime focus:text-ink outline-none ${location.pathname === c.to ? "text-lime" : "text-white"}`}
              data-testid={`nav-link-${c.to}`}
            >
              {c.label}
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
};

// Set to true to bring back the Parent Login / dashboard entry points in the nav.
const SHOW_PARENT_LOGIN = false;

export const Navbar = () => {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  useEffect(() => { setOpen(false); }, [location.pathname]);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`fixed top-9 inset-x-0 z-50 transition-colors duration-300 ${
        scrolled ? "bg-ink/80 backdrop-blur-xl border-b border-white/10" : "bg-gradient-to-b from-black/70 to-transparent"
      }`}
      data-testid="main-navbar"
    >
      <nav className="max-w-[1400px] mx-auto px-5 md:px-8 h-20 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-3 group" data-testid="nav-logo">
          <img
            src={BUSINESS.logo}
            alt="U.S. Gold Gymnastics & Cheer Academy"
            className="h-14 w-14 md:h-16 md:w-16 rounded-full object-contain bg-white p-0.5 ring-2 ring-white/70 shadow-lg"
          />
          <span className="hidden sm:block text-[10px] md:text-[11px] uppercase tracking-[0.18em] text-white/75 font-semibold leading-tight max-w-[130px]">
            Gymnastics &amp; Cheer Academy
          </span>
        </Link>

        <div className="hidden lg:flex items-center gap-1">
          {NAV_LINKS.map((link) =>
            link.children ? (
              <HoverMenu key={link.label} link={link} active={link.children.some((c) => c.to === location.pathname)} />
            ) : (
              <Link
                key={link.to}
                to={link.to}
                className={`px-4 py-2 text-sm font-semibold uppercase tracking-wide hover:text-lime ${
                  location.pathname === link.to ? "text-lime" : "text-white/80"
                }`}
                data-testid={`nav-link-${link.to}`}
              >
                {link.label}
              </Link>
            )
          )}
        </div>

        <div className="hidden lg:flex items-center gap-3">
          {SHOW_PARENT_LOGIN && (user ? (
            <DropdownMenu>
              <DropdownMenuTrigger
                className="w-10 h-10 rounded-full bg-white/10 border border-white/20 flex items-center justify-center text-white hover:border-lime"
                data-testid="nav-user-menu"
              >
                <User className="w-5 h-5" />
              </DropdownMenuTrigger>
              <DropdownMenuContent className="bg-ink border border-white/15 text-white rounded-none">
                <DropdownMenuItem asChild className="focus:bg-lime focus:text-ink cursor-pointer">
                  <Link to="/dashboard" data-testid="nav-dashboard-link">Dashboard</Link>
                </DropdownMenuItem>
                {user.role === "admin" && (
                  <DropdownMenuItem asChild className="focus:bg-lime focus:text-ink cursor-pointer">
                    <Link to="/admin" data-testid="nav-admin-link">Admin</Link>
                  </DropdownMenuItem>
                )}
                <DropdownMenuItem
                  onClick={async () => { await logout(); navigate("/"); }}
                  className="focus:bg-coral focus:text-white cursor-pointer"
                  data-testid="nav-logout"
                >
                  <LogOut className="w-4 h-4 mr-2" /> Log out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          ) : (
            <Link
              to="/login"
              className="text-sm font-semibold uppercase tracking-wide text-white/80 hover:text-lime px-3"
              data-testid="nav-login-link"
            >
              Parent Login
            </Link>
          ))}
          <MagneticButton as="link" to="/contact" variant="lime" className="px-6 py-3 text-base" data-testid="nav-book-trial">
            Book Free Trial
          </MagneticButton>
        </div>

        <button
          className="lg:hidden text-white p-2"
          onClick={() => setOpen((o) => !o)}
          data-testid="nav-mobile-toggle"
          aria-label="Toggle menu"
        >
          {open ? <X className="w-7 h-7" /> : <Menu className="w-7 h-7" />}
        </button>
      </nav>

      {open && (
        <div className="lg:hidden bg-ink border-t border-white/10 px-5 py-6 max-h-[80vh] overflow-y-auto" data-testid="mobile-menu">
          {NAV_LINKS.map((link) =>
            link.children ? (
              <div key={link.label} className="py-2">
                <div className="text-xs uppercase tracking-[0.2em] text-lime font-bold mb-1">{link.label}</div>
                {link.children.map((c) => (
                  <Link key={c.to} to={c.to} className="block py-2 text-white/85 font-semibold uppercase text-sm" data-testid={`m-nav-${c.to}`}>
                    {c.label}
                  </Link>
                ))}
              </div>
            ) : (
              <Link key={link.to} to={link.to} className="block py-3 text-white font-semibold uppercase" data-testid={`m-nav-${link.to}`}>
                {link.label}
              </Link>
            )
          )}
          <div className="mt-4 flex flex-col gap-3">
            {SHOW_PARENT_LOGIN && (user ? (
              <>
                <Link to="/dashboard" className="text-white font-semibold uppercase py-2" data-testid="m-nav-dashboard">Dashboard</Link>
                {user.role === "admin" && <Link to="/admin" className="text-white font-semibold uppercase py-2" data-testid="m-nav-admin">Admin</Link>}
                <button onClick={async () => { await logout(); navigate("/"); }} className="text-coral font-semibold uppercase text-left py-2" data-testid="m-nav-logout">Log out</button>
              </>
            ) : (
              <Link to="/login" className="text-white font-semibold uppercase py-2" data-testid="m-nav-login">Parent Login</Link>
            ))}
            <Link to="/contact" className="bg-lime text-ink font-display uppercase text-center py-4" data-testid="m-nav-book">Book Free Trial</Link>
            <a href={`tel:${BUSINESS.phoneRaw}`} className="text-white/70 text-center py-2 text-sm">{BUSINESS.phone}</a>
          </div>
        </div>
      )}
    </header>
  );
};

export default Navbar;
