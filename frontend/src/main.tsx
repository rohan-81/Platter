import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  useNavigate,
  useLocation,
} from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import {
  PanelLeft,
  LayoutDashboard,
  CalendarDays,
  MessagesSquare,
  ClipboardList,
  UsersRound,
  ChefHat,
  Package,
  BookOpen,
  Truck,
  BarChart3,
  Settings,
  ChevronDown,
  Search,
  Moon,
  Sun,
  Languages,
  LogOut,
  SlidersHorizontal,
  UserCog,
  FileText,
  ReceiptText,
  ChevronsUpDown,
  Building2,
  UserRound,
  Bell,
} from "lucide-react";
import {
  client,
  api,
  AppContext,
  Toast,
  State,
  useData,
  useRows,
  useApp,
  Modal,
  type Meta,
  type Row,
} from "./lib";
import { page, pages, dictionaries } from "./pages";
import { lazy, Suspense } from "react";
const Dashboard = lazy(() =>
  import("./Dashboard").then((m) => ({ default: m.Dashboard })),
);
const Upcoming = lazy(() =>
  import("./Dashboard").then((m) => ({ default: m.Upcoming })),
);
import { Order, Cost } from "./Order";
import { Table, Reports, Analytics } from "./Records";
import { Brand, Login, Shared, Wizard, Editor } from "./Forms";
import { PlatformConsole } from "./Platform";
import { ShieldCheck } from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
import "@fontsource/noto-sans-gujarati";
import "@fontsource/noto-sans-devanagari";
import "./style.css";
const groups: [string, [string, typeof Search, number[]][]][] = [
  [
    "Workspace",
    [
      ["Dashboard", LayoutDashboard, [1]],
      ["Event calendar", CalendarDays, [73]],
      ["Inquiries", MessagesSquare, [17, 16, 64]],
      ["Bookings", ClipboardList, [18]],
      ["Contacts", UsersRound, [3, 2]],
    ],
  ],
  [
    "Operations",
    [
      ["Menu & recipes", BookOpen, [9, 6, 7, 8, 60, 61, 15, 62]],
      ["Order execution", ChefHat, [65, 19, 20, 21, 22, 23, 74, 75]],
      ["Inventory", Package, [5, 4, 37, 14, 63, 67]],
      ["Procurement", Truck, [25, 66]],
      ["Billing", ReceiptText, [68, 69, 76, 38, 41]],
      ["Reports", BarChart3, [24, 26, 27, 58, 59]],
    ],
  ],
  [
    "Management",
    [
      ["Order setup", Settings, [10, 11, 12, 13, 42, 43, 44]],
      [
        "Configuration",
        SlidersHorizontal,
        [45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57],
      ],
      ["Templates & links", FileText, [28, 29, 30, 31, 32, 33, 34, 39, 40]],
      ["Users & access", UserCog, [35, 36, 70]],
    ],
  ],
];
function Finder({ close }: { close: () => void }) {
  const [query, set] = useState("");
  const { order, can } = useApp();
  const orders = useRows("order", { search: query }),
    contacts = useRows("contact", { search: query }),
    dishes = useRows("dish", { search: query });
  return (
    <Modal close={close} title="Search workspace">
      <div className="body finder">
        <input
          autoFocus
          value={query}
          placeholder="Find a page, booking, dish or contact…"
          onChange={(e) => set(e.target.value)}
        />
        {pages
          .filter(
            (x) =>
              can(x.key) && x.title.toLowerCase().includes(query.toLowerCase()),
          )
          .slice(0, 6)
          .map((x) => (
            <Link onClick={close} key={x.id} to={x.path}>
              {x.title}
            </Link>
          ))}
        {query &&
          [orders, contacts, dishes].map((list, i) =>
            list.slice(0, 5).map((x) =>
              i === 0 ? (
                <button
                  key={x.id}
                  onClick={() => {
                    close();
                    order(x.id);
                  }}
                >
                  {x.name} · {x.start}
                </button>
              ) : (
                <Link
                  key={x.id}
                  onClick={close}
                  to={page(i === 1 ? 3 : 9).path + "?id=" + x.id}
                >
                  {x.name}
                </Link>
              ),
            ),
          )}
      </div>
    </Modal>
  );
}
function Workspace({ meta }: { meta: Meta }) {
  const loc = useLocation(),
    nav = useNavigate();
  const [collapsed, collapse] = useState(false),
    [mobile, menu] = useState(false),
    [expanded, expand] = useState(""),
    [popup, pop] = useState("");
  const [editor, edit] = useState<{ k: string; r?: Row; initial?: Row }>(),
    [booking, book] = useState<Row>();
  const [lang, language] = useState(localStorage.lang || "en"),
    [dark, theme] = useState(localStorage.theme === "dark");
  const t = (s: string) => dictionaries[lang]?.[s] || s;
  function can(k: string, v = "view"): boolean {
    return (
      meta.admin ||
      k === "profile" ||
      (k === "reports"
        ? Object.values(meta.reports).some((x) => x.includes("view"))
        : !!meta.rights[k]?.includes(v))
    );
  }
  const first = pages.find((p) => can(p.key))!;
  const orderId = Number(loc.pathname.split("/")[2]);
  const current = loc.pathname.startsWith("/booking/")
    ? page(18)
    : pages.find((p) => p.path === loc.pathname) || first;
  const id = current.id;
  const q = useData("dashboard/", can("dashboard"));
  const inquiries = q.data?.inquiries.filter(
    (x: Row) => x.status === "New",
  ).length;
  const open = (k: string, r?: Row, initial?: Row) => edit({ k, r, initial });
  const order = (id: number) =>
    nav("/booking/" + id + "?tab=" + (can("selection") ? 19 : 65));
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === "k" && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        pop("search");
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  useEffect(() => {
    menu(false);
    pop("");
    window.scrollTo(0, 0);
  }, [loc.pathname]);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.theme = dark ? "dark" : "light";
    localStorage.lang = lang;
    document.documentElement.lang = lang;
  }, [dark, lang]);
  const full = meta.profile.first_name + " " + meta.profile.last_name;
  const profile = (company = false) =>
    open(
      company ? "company" : "profile",
      company ? meta.company : meta.profile,
    );
  const logout = async () => {
    await api("session/", { action: "logout" });
    client.clear();
    location.assign("/");
  };
  return (
    <AppContext.Provider
      value={{ meta, lang, t, can, order, open, book: (d = {}) => book(d) }}
    >
      <div
        className={
          "shell " + (collapsed ? "collapsed " : "") + (mobile ? "mobile" : "")
        }
      >
        {mobile && (
          <button
            className="mobile-bg"
            aria-label="Close navigation"
            onClick={() => menu(false)}
          />
        )}
        <aside>
          <Brand />
          <nav>
            {groups.map(([group, items]) => (
              <div key={group}>
                <h4>{t(group)}</h4>
                {items.map(([name, Icon, ids]) => {
                  const visible = ids.filter((n) => can(page(n).key));
                  if (!visible.length) return null;
                  const active = ids.includes(id),
                    isOpen = expanded === name;
                  const icon = (
                    <>
                      <Icon size={19} />
                      <span>{t(name)}</span>
                      {name === "Inquiries" && !!inquiries && (
                        <em>{inquiries}</em>
                      )}
                    </>
                  );
                  return (
                    <div key={name}>
                      {visible.length > 1 ? (
                        <>
                          <button
                            title={name}
                            onClick={() => {
                              collapse(false);
                              expand(isOpen ? "" : name);
                            }}
                            className={active ? "active" : ""}
                          >
                            {icon}
                            <ChevronDown
                              className={isOpen ? "flip" : ""}
                              size={15}
                            />
                          </button>
                          {isOpen && (
                            <div className="sub">
                              {visible.map((n) => (
                                <Link
                                  className={id === n ? "current" : ""}
                                  key={n}
                                  to={page(n).path}
                                >
                                  {t(page(n).title)}
                                </Link>
                              ))}
                            </div>
                          )}
                        </>
                      ) : (
                        <Link
                          title={name}
                          className={active ? "active" : ""}
                          to={page(visible[0]).path}
                        >
                          {icon}
                        </Link>
                      )}
                    </div>
                  );
                })}
              </div>
            ))}
            {meta.platform_admin && (
              <div>
                <h4>{t("Platform admin")}</h4>
                <Link
                  title="Platform admin"
                  className={loc.pathname === "/platform" ? "active" : ""}
                  to="/platform"
                >
                  <ShieldCheck size={19} />
                  <span>{t("Platform admin")}</span>
                </Link>
              </div>
            )}
          </nav>
          <button className="user" onClick={() => pop("profile")}>
            <b>
              {(
                meta.profile.first_name?.[0] || meta.profile.handle[0]
              ).toUpperCase()}
              {meta.profile.last_name?.[0]}
            </b>
            <span>
              {full.trim() || meta.profile.handle}
              <small>{meta.role}</small>
            </span>
            <ChevronsUpDown size={16} />
          </button>
        </aside>
        <div className="content">
          <header>
            <button
              className="icon"
              aria-label="Toggle navigation"
              onClick={() =>
                window.innerWidth <= 960 ? menu(!mobile) : collapse(!collapsed)
              }
            >
              <PanelLeft />
            </button>
            <span className="divider" />
            <button className="company" onClick={() => pop("profile")}>
              {meta.company.logo ? (
                <img src={meta.company.logo} width={26} />
              ) : (
                <Building2 size={18} />
              )}
              {meta.company.name}
              <ChevronDown size={15} />
            </button>
            <button className="search" onClick={() => pop("search")}>
              <Search size={17} />
              <span>{t("Search")} workspace</span>
              <kbd>⌘ K</kbd>
            </button>
            <label className="language">
              <Languages />
              <select
                aria-label="Language"
                value={lang}
                onChange={(e) => language(e.target.value)}
              >
                <option value="en">EN</option>
                <option value="hi">हि</option>
                <option value="gu">ગુ</option>
              </select>
            </label>
            <button className="icon" title="Theme" onClick={() => theme(!dark)}>
              {dark ? <Sun /> : <Moon />}
            </button>
            {q.data && (
              <button
                className="icon relative"
                title="Upcoming events"
                onClick={() => pop("events")}
              >
                <Bell />
                {q.data.events.some((e: Row) => e.start === q.data.today) && (
                  <i className="dot" />
                )}
              </button>
            )}
          </header>
          <motion.main
            key={loc.pathname}
            initial={{ opacity: 0, y: 3 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
          >
            {loc.pathname === "/platform" ? (
              meta.platform_admin ? (
                <PlatformConsole />
              ) : (
                <div className="empty">Access restricted</div>
              )
            ) : !can(current.key) ? (
              <div className="empty">Access restricted</div>
            ) : orderId && id === 18 ? (
              <Order id={orderId} />
            ) : id === 1 || id === 73 ? (
              <Dashboard calendar={id === 73} />
            ) : id === 16 ? (
              <Analytics />
            ) : id === 23 ? (
              <Cost />
            ) : [24, 26, 27].includes(id) ? (
              <Reports id={id} />
            ) : id === 71 || id === 72 ? (
              <button
                className="btn primary"
                onClick={() => profile(id === 72)}
              >
                Manage {current.title}
              </button>
            ) : (
              <Table key={loc.pathname} id={id} />
            )}
          </motion.main>
        </div>
      </div>
      {editor && (
        <Editor
          k={editor.k}
          record={editor.r}
          seed={editor.initial}
          close={() => edit(undefined)}
        />
      )}
      {booking && <Wizard seed={booking} close={() => book(undefined)} />}
      {popup === "search" && <Finder close={() => pop("")} />}
      {popup === "events" && (
        <Modal title="Schedule" close={() => pop("")}>
          <Upcoming all events={q.data.events} today={q.data.today} />
        </Modal>
      )}
      {popup === "profile" && (
        <Modal title={meta.company.name} close={() => pop("")}>
          <div className="body finder">
            <button
              onClick={() => {
                pop("");
                profile();
              }}
            >
              <UserRound />
              Profile & password
            </button>
            {meta.admin && (
              <button
                onClick={() => {
                  pop("");
                  profile(true);
                }}
              >
                <Building2 />
                Company profile
              </button>
            )}
            <button onClick={logout}>
              <LogOut />
              Sign out
            </button>
          </div>
        </Modal>
      )}
    </AppContext.Provider>
  );
}
function App() {
  const shared = location.pathname.startsWith("/share/");
  const reset = location.pathname.startsWith("/reset/");
  const q = useData("meta/", !shared && !reset);
  if (shared)
    return (
      <AppContext.Provider
        value={{ meta: { models: {} } as Meta, t: (s: string) => s } as any}
      >
        <Shared token={location.pathname.split("/")[2]} />
      </AppContext.Provider>
    );
  if (reset || q.isError)
    return (
      <Login
        done={() => {
          if (reset) location.assign("/");
          else q.refetch();
        }}
      />
    );
  if (!q.data) return <State query={q} />;
  return <Workspace meta={q.data} />;
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <Suspense fallback={<div className="skeleton" />}>
        <App />
      </Suspense>
      <Toast />
    </BrowserRouter>
  </QueryClientProvider>,
);
