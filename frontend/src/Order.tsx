import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, Copy, Pencil, RefreshCw } from "lucide-react";
import {
  useData,
  useRows,
  useApp,
  action,
  notify,
  run,
  Modal,
  State,
  display,
  inr,
  type Row,
} from "./lib";
import { label, page } from "./pages";
import { Table, Reports } from "./Records";
import { Lookup } from "./Forms";
import { Button } from "./components/ui/button";
import { useQuery } from "@tanstack/react-query";
export function Cost({ id }: { id?: number }) {
  const [selected, set] = useState(id);
  const q = useQuery({
    queryKey: ["cost", selected],
    queryFn: () => action("cost", { id: selected }),
    enabled: !!selected,
  });
  return (
    <>
      {!id && (
        <div className="heading">
          <h1>Dish costing</h1>
          <Lookup k="order" v={selected} set={set} />
        </div>
      )}
      {!selected ? (
        <div className="card empty">Choose a booking to calculate costs.</div>
      ) : !q.data ? (
        <State query={q} />
      ) : (
        <>
          <div className="metrics">
            {["taxable", "cost", "profit", "margin"].map((n) => (
              <div className="card padded" key={n}>
                <p className="muted">
                  {label(n)} · {q.data.final ? "Final" : "Estimate"}
                </p>
                <h2 className="mt-2">
                  {q.data[n] == null
                    ? "—"
                    : n === "margin"
                      ? q.data[n] + "%"
                      : inr(q.data[n])}
                </h2>
              </div>
            ))}
          </div>
          <div className="card padded">
            <h2>
              Meal breakdown{" "}
              {selected && (
                <Link
                  className="text-link"
                  to={page(75).path + "?order=" + selected}
                >
                  Cost history
                </Link>
              )}
            </h2>
            {q.data.lines.map((line: Row, i: number) => (
              <div key={i} className="meal">
                <h3>
                  {line.name} · {inr(line.total)}
                </h3>
                {Object.entries(line.breakdown || {}).map(([k, v]) => (
                  <p className="summary" key={k}>
                    {k}
                    <b>{inr(v)}</b>
                  </p>
                ))}
                {line.guests && (
                  <div className="summary">
                    {line.guests} guests<b>{inr(line.per_guest)} / guest</b>
                  </div>
                )}
              </div>
            ))}
            {["subtotal", "discount", "tax", "total"].map((n) => (
              <div className="summary" key={n}>
                {label(n)}
                <b>{inr(q.data[n])}</b>
              </div>
            ))}
          </div>
        </>
      )}
    </>
  );
}
function Menu({ id, meals }: { id: number; meals: Row[] }) {
  const { open, lang, can, meta } = useApp();
  const [picked, set] = useState<number>(),
    meal = meals.some((m) => m.id === picked) ? picked : meals[0]?.id,
    [filter, change] = useState<Row>({});
  const types = useRows("mealtype");
  const dishes = useRows("dish", filter),
    selected = useRows(meal ? "selection" : "", { meal });
  const [search, find] = useState("");
  return (
    <>
      <div className="card padded mb-4">
        <div className="actions mb-4">
          {meals.map((m) => (
            <Button
              variant={meal === m.id ? "default" : "outline"}
              key={m.id}
              onClick={() => set(m.id)}
            >
              {types.find((a) => a.id === m.meal_type)?.name} · {m.date} ·{" "}
              {m.guests} guests
            </Button>
          ))}
          {can("meal", "create") && (
            <button
              className="text-link"
              onClick={() => open("meal", undefined, { order: id })}
            >
              + Meal
            </button>
          )}
          {(meta.admin || meta.reports["Customer menu"]?.includes("view")) &&
            meal && (
              <Link
                className="text-link ml-auto"
                to={"?tab=24&report=Customer%20menu"}
              >
                Preview customer menu
              </Link>
            )}
        </div>
        {meal && can("selection", "create") && (
          <>
            <div className="actions">
              <input
                placeholder="Find a dish"
                value={search}
                onChange={(e) => find(e.target.value)}
              />
              {["category", "subcategory"].map((k) => (
                <Lookup
                  key={k}
                  k={k === "category" ? "menucategory" : k}
                  v={filter[k]}
                  set={(v) => change({ ...filter, [k]: v })}
                />
              ))}
              <select
                aria-label="Food"
                onChange={(e) => change({ ...filter, food: e.target.value })}
              >
                <option value="">All food types</option>
                {["Vegetarian", "Vegan", "Non-vegetarian", "Jain"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </div>
            <div className="actions mt-4">
              {dishes
                .filter((d) =>
                  display(d, lang).toLowerCase().includes(search.toLowerCase()),
                )
                .map((d) => (
                  <Button
                    key={d.id}
                    variant="outline"
                    disabled={selected.some((x) => x.dish === d.id)}
                    onClick={async () => {
                      try {
                        const quote = await action("price", {
                          id,
                          meal,
                          dish: d.id,
                        });
                        open("selection", undefined, {
                          meal,
                          dish: d.id,
                          rate: quote.rate,
                          kitchen: d.kitchen,
                          chef: d.chef,
                          godown: d.godown,
                          simple: true,
                        });
                      } catch (e) {
                        notify((e as Error).message, true);
                      }
                    }}
                  >
                    + {display(d, lang)}
                  </Button>
                ))}
            </div>
          </>
        )}
        {!meal && (
          <div className="muted">Choose a meal to prepare the menu.</div>
        )}
      </div>
      {meal && (
        <>
          <div className="actions mb-4">
            <h3 className="mb-0">{selected.length} selected dishes</h3>
            <span className="muted">
              {inr(meals.find((m) => m.id === meal)?.price || 0)} per guest
            </span>
            <Link
              className="text-link ml-auto"
              to={page(74).path + "?meal=" + meal}
            >
              Menu history
            </Link>
          </div>
          <Table id={19} key={meal} embedded={{ meal }} />
        </>
      )}
    </>
  );
}
export function Order({ id }: { id: number }) {
  const { meta, can, book, open } = useApp();
  const q = useData("records/order/" + id + "/");
  const meals = useRows("meal", { order: id });
  const [params, change] = useSearchParams();
  const [preview, view] = useState<Row[]>();
  const [reason, cancel] = useState<string>();
  const tab = Number(params.get("tab") || 65);
  const [kind, choose] = useState("Quotation");
  const [busy, wait] = useState(false);
  if (!q.data) return <State query={q} />;
  const o = q.data;
  const tabs = [65, 19, 20, 21, 22, 23, 68, 24, 70].filter((n) =>
    can(page(n).key),
  );
  async function call(op: string, d: Row = {}, msg = "Saved") {
    wait(true);
    const result = await run(() => action(op, { id, ...d }), msg);
    wait(false);
    if (result && op === "sync") view(d.apply ? undefined : result);
    if (result && op === "transition") cancel(undefined);
  }
  const next = meta.states[meta.states.indexOf(o.status) + 1];
  return (
    <>
      <Link to={page(18).path} className="text-link mb-4">
        <ArrowLeft size={16} />
        Bookings
      </Link>
      <div className="heading">
        <div>
          <h1>{o.name}</h1>
          <p>
            #{o.id} · {o.start} · {o.venue} ·{" "}
            <span className="badge">{o.status}</span>
          </p>
        </div>
        <div className="actions">
          {can("order", "create") && (
            <button
              className="icon bordered"
              title="Copy booking"
              onClick={() =>
                book({
                  ...o,
                  source: null,
                  name: o.name + " copy",
                  meals: meals.map((m) => ({ ...m, order: null })),
                })
              }
            >
              <Copy />
            </button>
          )}
          {!["Cancelled", "Completed"].includes(o.status) && (
            <>
              {can("order", "edit") && (
                <button
                  className="icon bordered"
                  title="Edit booking"
                  onClick={() => open("order", o)}
                >
                  <Pencil />
                </button>
              )}
              {can("order", "approve") && (
                <>
                  <Button variant="outline" onClick={() => cancel("")}>
                    Cancel booking
                  </Button>
                  <Button
                    disabled={busy}
                    onClick={() => call("transition", { status: next })}
                  >
                    {next}
                    <ArrowRight size={16} />
                  </Button>
                </>
              )}
            </>
          )}
        </div>
      </div>
      <div className="tabs">
        {tabs.map((n) => (
          <button
            key={n}
            className={tab === n ? "on" : ""}
            onClick={() => change({ tab: String(n) })}
          >
            {page(n).title}
          </button>
        ))}
      </div>
      {[20, 21].includes(tab) && (
        <div className="actions mb-4">
          <Button
            disabled={busy}
            onClick={() => call("sync", {}, "Preview calculated")}
          >
            <RefreshCw size={16} />
            Preview synchronization
          </Button>
          <span className="muted">
            {o.synced ? "Synchronized" : "Recalculation needed"}
          </span>
        </div>
      )}
      {tab === 21 && <OrderStock id={id} />}
      {tab === 22 && (
        <Button className="mb-4" onClick={() => call("rules")}>
          Apply staffing rules
        </Button>
      )}
      {tab === 68 && (
        <div className="actions mb-4">
          <select value={kind} onChange={(e) => choose(e.target.value)}>
            {["Quotation", "Proforma invoice", "Invoice"].map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
          <Button
            disabled={busy}
            onClick={() =>
              confirm(
                "Issue " +
                  kind +
                  "?" +
                  (kind === "Invoice" ? " This locks order costs." : ""),
              ) && call("issue", { kind })
            }
          >
            Issue document
          </Button>
        </div>
      )}
      {!tabs.includes(tab) ? (
        <div className="empty">Select an available booking tab.</div>
      ) : tab === 19 ? (
        <Menu id={id} meals={meals} />
      ) : tab === 23 ? (
        <Cost id={id} />
      ) : tab === 24 ? (
        <Reports order={id} />
      ) : (
        <Table
          key={tab}
          id={tab}
          embedded={
            tab === 70 ? { resource: "order", object_id: id } : { order: id }
          }
        />
      )}
      {preview && (
        <Modal title="Review requirement changes" close={() => view(undefined)}>
          <div className="body">
            {preview.length
              ? preview.map((r, i) => (
                  <div className="summary" key={i}>
                    <div>
                      <b>{r.name}</b>
                      <p>
                        {r.meal}{" "}
                        {r.approved ? "· Approved override retained" : ""}
                      </p>
                      {r.previous_supplier !== r.supplier && (
                        <small>
                          {r.previous_supplier || "Unassigned"} →{" "}
                          {r.supplier || "Unassigned"}
                        </small>
                      )}
                    </div>
                    <div>
                      {r.before ?? "New"} → {r.after ?? "Remove"} {r.unit}
                      {r.rate != null && (
                        <p>
                          {r.previous_rate != null
                            ? inr(r.previous_rate) + " → "
                            : ""}
                          {inr(r.rate)} / {r.unit}
                        </p>
                      )}
                    </div>
                  </div>
                ))
              : "No changes to quantities."}
          </div>
          <footer>
            <Button
              disabled={busy}
              onClick={() =>
                call("sync", { apply: true, preview }, "Synchronized")
              }
            >
              Apply synchronization
            </Button>
          </footer>
        </Modal>
      )}
      {reason !== undefined && (
        <Modal title="Cancel booking" close={() => cancel(undefined)}>
          <div className="body">
            <textarea
              placeholder="Cancellation reason"
              value={reason}
              onChange={(e) => cancel(e.target.value)}
            />
          </div>
          <footer>
            <Button
              disabled={!reason || busy}
              onClick={() =>
                call("transition", { status: "Cancelled", reason })
              }
            >
              Confirm cancellation
            </Button>
          </footer>
        </Modal>
      )}
    </>
  );
}
function OrderStock({ id }: { id: number }) {
  const { t, can } = useApp();
  const [group, set] = useState("Material");
  const [show, toggle] = useState(false);
  const [busy, wait] = useState(false);
  const q = useQuery({
    queryKey: ["stock", id, group],
    queryFn: () => action("stock", { id, group }),
    enabled: show,
  });
  async function reserve(release = false) {
    wait(true);
    await run(
      () => action("reserve", { id, release }),
      release ? "Reservations released" : "Stock reserved",
    );
    wait(false);
  }
  return (
    <div className="card mb-4 padded">
      <div className="actions">
        <button className="text-link" onClick={() => toggle(!show)}>
          {t(show ? "Hide purchase requirements" : "Show purchase requirements")}
        </button>
        <select
          aria-label="Group by"
          value={group}
          onChange={(e) => {
            set(e.target.value);
            toggle(true);
          }}
        >
          {[
            "Material",
            "Dish",
            "Meal",
            "Category",
            "Supplier",
            "Godown",
            "Agency",
            "Time",
          ].map((n) => (
            <option key={n} value={n}>
              By {n.toLowerCase()}
            </option>
          ))}
        </select>
        {can("requirement", "approve") && (
          <>
            <Button
              disabled={busy}
              variant="outline"
              onClick={() => reserve(false)}
            >
              {t("Reserve stock")}
            </Button>
            <Button
              disabled={busy}
              variant="ghost"
              onClick={() => reserve(true)}
            >
              {t("Release reservations")}
            </Button>
          </>
        )}
      </div>
      {show &&
        (!q.data ? (
          <State query={q} />
        ) : (
          <>
            <p className="muted mt-3">
              Available stock subtracts active reservations held by other
              confirmed events.
            </p>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>{group}</th>
                    <th>Item</th>
                    <th>{t("Required")}</th>
                    <th>{t("Reserved")}</th>
                    <th>{t("From stock")}</th>
                    <th>{t("To buy")}</th>
                  </tr>
                </thead>
                <tbody>
                  {q.data.map((x: Row, i: number) => (
                    <tr key={i}>
                      <td>{x.group}</td>
                      <td>{x.name}</td>
                      <td>
                        {x.required} {x.unit}
                      </td>
                      <td>{x.reserved ?? 0}</td>
                      <td>{x.stock}</td>
                      <td>{x.purchase}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ))}
    </div>
  );
}
