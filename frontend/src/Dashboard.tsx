import { useState, useRef, useMemo } from "react";
import { Link } from "react-router-dom";
import FullCalendar from "@fullcalendar/react";
import dayGrid from "@fullcalendar/daygrid";
import timeGrid from "@fullcalendar/timegrid";
import list from "@fullcalendar/list";
import interaction from "@fullcalendar/interaction";
import {
  AreaChart,
  Area,
  ResponsiveContainer,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import {
  ChevronLeft,
  ChevronRight,
  CalendarDays,
  UsersRound,
  IndianRupee,
  MessagesSquare,
  ArrowUpRight,
  ArrowDownRight,
  MapPin,
  Plus,
  Printer,
  SlidersHorizontal,
  Clock3,
  ChevronDown,
} from "lucide-react";
import { State, useApp, useData, type Row, inr, date } from "./lib";
import { Button } from "./components/ui/button";
import { page } from "./pages";
const photos: Record<string, string> = {
  Wedding: "1519225421980-715cb0215aed",
  Corporate: "1511578314322-379afb476865",
  Birthday: "1530103862676-de8c9debad1d",
  Engagement: "1511795409834-ef04bbd61622",
  Anniversary: "1414235077428-338989a2e8c0",
  Social: "1559339352-11d035aa65de",
};
const palette = [
  "#069674",
  "#5578db",
  "#e09332",
  "#9160cd",
  "#d65878",
  "#448895",
];
function thumbnail(e: Row) {
  if (e.event === "Corporate" && /gala|dinner/i.test(e.name))
    return "1517248135467-4c7edcad34c4";
  if (e.event === "Wedding" && Number(e.id) % 2)
    return "1511795409834-ef04bbd61622";
  return photos[e.event] || "1555244162-803834f70033";
}
const colors = (type: string) =>
  palette[Math.max(0, Object.keys(photos).indexOf(type))];
const iso = (d: Date) =>
  [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
const shift = (d: string, i: number) =>
  iso(new Date(new Date(d + "T12:00:00").getTime() + i * 86400000));
export function Upcoming({
  events,
  today,
  all = false,
}: {
  events: Row[];
  today: string;
  all?: boolean;
}) {
  const { order, t } = useApp();
  const list = events
    .filter(
      (x) => x.end >= today && !["Completed", "Cancelled"].includes(x.status),
    )
    .sort((a, b) => a.start.localeCompare(b.start))
    .slice(0, all ? 50 : 5);
  return (
    <div className="card upcoming">
      <div className="section-head">
        <h2>{t("Upcoming events")}</h2>
        {!all && (
          <Link className="text-link" to={page(73).path + "?view=listMonth"}>
            {t("View all")} <ArrowUpRight size={15} />
          </Link>
        )}
      </div>
      {list.map((e) => (
        <button key={e.id} className="event-row" onClick={() => order(e.id)}>
          <img src={"/" + thumbnail(e) + ".jpg"} alt="" />
          <div className="min-w-0 flex-1">
            <div className="event-title truncate">{e.name}</div>
            <div className="muted inline gap-1 truncate">
              <MapPin />
              {e.venue}
            </div>
            <div className="inline muted gap-3">
              <span>
                <Clock3 />
                {e.time
                  ? new Date("2020-01-01T" + e.time).toLocaleTimeString(
                      "en-US",
                      { hour: "numeric", minute: "2-digit" },
                    )
                  : "All day"}
              </span>
              <span>
                <UsersRound />
                {e.guests}
              </span>
            </div>
          </div>
          <div className="date-block">
            <b>
              {e.start === today
                ? t("Today")
                : date(e.start, { day: "numeric", month: "short" })}
            </b>
            <small>{date(e.start, { weekday: "short" })}</small>
          </div>
        </button>
      ))}
      {!list.length && (
        <div className="empty">No upcoming events match this filter.</div>
      )}
    </div>
  );
}
function Metrics({
  events,
  inquiries,
  month,
}: {
  events: Row[];
  inquiries: Row[];
  month: string;
}) {
  const { t, can } = useApp();
  const months = Array.from({ length: 8 }, (_, index) => {
    const d = new Date(month + "-01T12:00:00");
    d.setMonth(d.getMonth() + index - 7);
    return iso(d).slice(0, 7);
  });
  const data = months.map((m) => {
    const booked = events.filter(
      (x) =>
        x.start.startsWith(m) &&
        !["Cancelled", "Draft", "Inquiry"].includes(x.status),
    );
    return [
      booked.length,
      inquiries.filter((x) => x.date.startsWith(m)).length,
      booked.reduce((n, x) => n + x.guests, 0),
      booked.reduce((n, x) => n + Number(x.revenue), 0),
    ];
  });
  return (
    <div className="metrics">
      {[
        "Total bookings",
        "Total inquiries",
        "Total guests",
        "Total revenue",
      ].map((name, i) => {
        if (!can(["order", "inquiry", "order", "cost"][i])) return null;
        const Icon = [CalendarDays, MessagesSquare, UsersRound, IndianRupee][i];
        const color = [palette[0], palette[1], palette[3], palette[2]][i];
        const value = data[7][i],
          last = data[6][i],
          delta = last ? Math.round(((value - last) / last) * 100) : 0;
        return (
          <Link
            to={page([18, 17, 65, 23][i]).path}
            className="card metric"
            key={name}
          >
            <div className="inline gap-2.5">
              <span
                className="metric-icon"
                style={{ color, backgroundColor: color + "18" }}
              >
                <Icon size={18} />
              </span>
              {t(name)}
            </div>
            <div className="metric-value">
              {i === 3 ? inr(value) : value.toLocaleString("en-IN")}
            </div>
            <div className="comparison">
              {last !== 0 ? (
                <>
                  <span className={delta >= 0 ? "positive" : "negative"}>
                    {delta >= 0 ? <ArrowUpRight /> : <ArrowDownRight />}
                    {Math.abs(delta)}%
                  </span>{" "}
                  vs last month
                </>
              ) : (
                <>This month</>
              )}
            </div>
            <div className="spark">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={data.map((row) => ({ v: row[i] }))}
                  margin={{ left: 1, right: 2, top: 4, bottom: 0 }}
                >
                  <defs>
                    <linearGradient id={"g" + i} x1="0" x2="0" y1="0" y2="1">
                      <stop offset="0%" stopColor={color} stopOpacity={0.23} />
                      <stop offset="100%" stopColor={color} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <Area
                    type="monotone"
                    stroke={color}
                    dataKey="v"
                    strokeWidth={2}
                    fill={"url(#g" + i + ")"}
                    isAnimationActive={false}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Link>
        );
      })}
    </div>
  );
}
export function Dashboard({ calendar = false }: { calendar?: boolean }) {
  const { meta, t, book, order, can, lang } = useApp();
  const q = useData("dashboard/");
  const ref = useRef<FullCalendar>(null);
  const [status, setStatus] = useState("");
  const [filter, filters] = useState(false);
  const [current, setCurrent] = useState("");
  const [view, setView] = useState(
    new URLSearchParams(location.search).get("view") === "listMonth"
      ? "listMonth"
      : "dayGridMonth",
  );
  const today = q.data?.today || iso(new Date());
  const month = (current || today).slice(0, 7);
  const events: Row[] = useMemo(
    () =>
      (q.data?.events || []).filter((e: Row) => !status || e.status === status),
    [status, q.data],
  );
  const types = [...new Set(events.map((e) => e.event))];
  const calendarEvents = events.map((x) => ({
    id: String(x.id),
    start: x.start + (x.time ? "T" + x.time : ""),
    end: shift(x.end, 1),
    title: x.name,
    backgroundColor: colors(x.event) + "1c",
    textColor: colors(x.event),
    borderColor: "transparent",
    extendedProps: x,
  }));
  const trend = Array.from({ length: 6 }, (_, index) => {
    const d = new Date(month + "-01T12:00:00");
    d.setMonth(d.getMonth() + index - 5);
    const list = events.filter(
      (x) =>
        x.start.startsWith(iso(d).slice(0, 7)) &&
        !["Cancelled", "Draft", "Inquiry"].includes(x.status),
    );
    return {
      name: d.toLocaleString("en", { month: "short" }),
      Revenue: list.reduce((n, x) => n + Number(x.revenue), 0),
      Cost: list.reduce((n, x) => n + Number(x.cost || 0), 0),
    };
  });
  const pie = meta.states
    .map((name) => ({
      name,
      value: events.filter(
        (e) => e.status === name && e.start.startsWith(month),
      ).length,
    }))
    .filter((x) => x.value);
  if (!q.data) return <State query={q} />;
  const cal = () => ref.current!.getApi();
  return (
    <>
      <div className="heading">
        <div>
          <h1>{t(calendar ? "Event calendar" : "Dashboard")}</h1>
          <p>
            {date(today, {
              weekday: "long",
              day: "numeric",
              month: "long",
              year: "numeric",
            })}
            {can("order") && !!q.data.pending_menus && (
              <>
                {" · "}
                <Link className="text-link" to={page(19).path}>
                  {q.data.pending_menus} pending menus
                </Link>
              </>
            )}
          </p>
        </div>
        <div className="actions">
          <button
            aria-label="Filters"
            className={"btn outline-btn " + (status ? "selected" : "")}
            onClick={() => filters(!filter)}
          >
            <SlidersHorizontal size={16} />
            {t("Filters")}
          </button>
          {can("order", "create") && (
            <Button onClick={() => book()}>
              <Plus size={18} />
              {t("New booking")}
            </Button>
          )}
        </div>
      </div>
      {filter && (
        <div className="actions card padded mb-4">
          <select
            aria-label="Status"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            {meta.states.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
          <input
            aria-label="Month"
            type="month"
            value={month}
            onChange={(e) =>
              e.target.value && cal().gotoDate(e.target.value + "-01")
            }
          />
          <button
            onClick={() => {
              setStatus("");
              cal().gotoDate(today);
            }}
          >
            Reset
          </button>
        </div>
      )}
      {!calendar && (
        <Metrics events={events} inquiries={q.data.inquiries} month={month} />
      )}
      <div className={calendar ? "" : "dashboard-grid"}>
        <section className="card calendar">
          <div className="section-head">
            <h2>{t("Event calendar")}</h2>
            <div className="inline gap-2">
              <button
                title="Print calendar"
                className="icon"
                onClick={() => window.print()}
              >
                <Printer size={17} />
              </button>
              <label className="picker">
                <select
                  aria-label="Calendar view"
                  value={view}
                  onChange={(e) => {
                    setView(e.target.value);
                    cal().changeView(e.target.value);
                  }}
                >
                  <option value="dayGridMonth">Month</option>
                  <option value="timeGridWeek">Week</option>
                  <option value="timeGridDay">Day</option>
                  <option value="listMonth">List</option>
                </select>
                <ChevronDown size={15} />
              </label>
            </div>
          </div>
          <div className="cal-toolbar">
            <div className="inline gap-2">
              <button aria-label="Previous" onClick={() => cal().prev()}>
                <ChevronLeft />
              </button>
              <b>
                {date(current || today, {
                  month: "long",
                  year: "numeric",
                  ...(view === "timeGridDay" ? { day: "numeric" } : {}),
                })}
              </b>
              <button aria-label="Next" onClick={() => cal().next()}>
                <ChevronRight />
              </button>
            </div>
            <button
              className="btn outline-btn"
              onClick={() => cal().gotoDate(today)}
            >
              {t("Today")}
            </button>
          </div>
          <FullCalendar
            ref={ref}
            locale={lang}
            plugins={[dayGrid, timeGrid, list, interaction]}
            initialDate={today}
            initialView={view}
            headerToolbar={false}
            height={view.startsWith("time") ? 520 : "auto"}
            fixedWeekCount={false}
            dayMaxEvents={2}
            displayEventTime={false}
            events={calendarEvents}
            datesSet={() => {
              if (ref.current) setCurrent(iso(cal().getDate()));
            }}
            dateClick={(e) =>
              can("order", "create") && book({ start: e.dateStr.slice(0, 10) })
            }
            eventClick={(e) => order(Number(e.event.id))}
            eventContent={(e) => (
              <div
                title={e.event.title}
                className="event-pill"
                style={
                  {
                    "--hue": colors(e.event.extendedProps.event),
                    "--tint": colors(e.event.extendedProps.event) + "1c",
                  } as React.CSSProperties
                }
              >
                <i
                  style={{ background: colors(e.event.extendedProps.event) }}
                />
                {e.event.title}
              </div>
            )}
          />
          <div className="legend">
            {types.map((n) => (
              <span key={n}>
                <i style={{ background: colors(n) }} />
                {n}
              </span>
            ))}
          </div>
        </section>
        {!calendar && <Upcoming events={events} today={today} />}
      </div>
      {!calendar && (
        <div className="dashboard-grid lower">
          {can("cost") && (
            <section className="card">
              <div className="section-head">
                <h2>{t("Revenue overview")}</h2>
                <div className="legend">
                  <span>
                    <i style={{ background: palette[0] }} />
                    Revenue
                  </span>
                  <span>
                    <i style={{ background: palette[1] }} />
                    Final cost
                  </span>
                </div>
              </div>
              <ResponsiveContainer height={230} width="100%">
                <AreaChart
                  data={trend}
                  margin={{ top: 12, right: 25, bottom: 12, left: 24 }}
                >
                  <CartesianGrid
                    vertical={false}
                    strokeDasharray="4 4"
                    stroke="var(--line)"
                  />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} />
                  <YAxis
                    tickFormatter={(v) => "₹" + v / 1000 + "k"}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip formatter={(v) => inr(v)} />
                  {["Revenue", "Cost"].map((n, i) => (
                    <Area
                      key={n}
                      dataKey={n}
                      stroke={palette[i]}
                      fill={palette[i]}
                      fillOpacity={0.08}
                      strokeWidth={2}
                      type="monotone"
                    />
                  ))}
                </AreaChart>
              </ResponsiveContainer>
            </section>
          )}
          <section className="card">
            <div className="section-head">
              <h2>{t("Booking status")}</h2>
            </div>
            <div className="inline padded">
              <PieChart width={150} height={170}>
                <Pie
                  data={pie}
                  innerRadius={48}
                  outerRadius={70}
                  dataKey="value"
                >
                  {pie.map((p, i) => (
                    <Cell key={p.name} fill={palette[i % 6]} />
                  ))}
                </Pie>
              </PieChart>
              <div className="legend vertical">
                {pie.map((p, i) => (
                  <span key={p.name}>
                    <i style={{ background: palette[i % 6] }} />
                    {p.name} · {p.value}
                  </span>
                ))}
              </div>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
