import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  useReactTable,
  type CellContext,
  getCoreRowModel,
  flexRender,
} from "@tanstack/react-table";
import {
  ChevronLeft,
  ChevronRight,
  Plus,
  FileSpreadsheet,
  Printer,
  Search,
  Upload,
  ArrowUpDown,
} from "lucide-react";
import {
  useData,
  useApp,
  api,
  action,
  records,
  useRows,
  download,
  run,
  display,
  Modal,
  State,
  inr,
  notify,
  type Row,
  type Field,
} from "./lib";
import { label, page, templates, bulk, primary } from "./pages";
import { Fields, Lookup } from "./Forms";
import { Button } from "./components/ui/button";
const columns: Record<string, string> = {
  order: "name start venue customer status",
  contact: "name business_name mobile category email",
  material: "name category unit rate stock reserved_stock default_supplier",
  inquiry: "name date event venue guests status",
  selection: "meal dish quantity rate mode chef agency",
  requirement:
    "name meal calculated quantity unit rate supplier agency approved",
  staffing: "meal kind shift people required rate approved",
  purchase: "supplier date totals status",
  dish: "name category food price kitchen chef",
  package: "name price vegetarian total_items notes",
  recipe: "dish base_guests yield_percent waste_percent cost",
  ingredient: "recipe material quantity unit rate cost",
  template: "name kind order default revision",
  link: "channel order expires opened active",
  audit: "timestamp actor resource action object_id",
  meal: "meal_type date time guests price order",
  menuversion: "meal created_at",
  costsnapshot: "order final created_at totals",
  document: "number kind order total paid balance",
  payment: "document kind amount reference created_at",
};
function Value({ f, v }: { f?: Field; v: any }) {
  const { lang } = useApp();
  const opts = useRows(f?.ref || "");
  if (v === null || v === undefined || v === "") return <>—</>;
  if (f?.ref) {
    return (
      <>
        {(Array.isArray(v) ? v : [v])
          .map((id) => {
            const r = opts.find((r) => r.id === id);
            return r ? display(r, lang) : "#" + id;
          })
          .join(", ")}
      </>
    );
  }
  if (f?.name === "image") return <img width={50} src={v} />;
  if (f?.name.startsWith("body"))
    return <div className="rich" dangerouslySetInnerHTML={{ __html: v }} />;
  if (typeof v === "boolean" || f?.name === "status")
    return (
      <span
        className={
          "badge " +
          (v === false || ["Lost", "Cancelled"].includes(v)
            ? "red"
            : ["Draft", "New", "Pending", "Confirmed without menu"].includes(v)
              ? "amber"
              : "")
        }
      >
        {typeof v === "boolean" ? (v ? "Yes" : "No") : v}
      </span>
    );
  if (Array.isArray(v))
    return (
      <div>
        {v.map((line, i) => (
          <div key={i} className="mb-2">
            {Object.entries(line)
              .filter(
                ([n, a]) =>
                  a &&
                  !["company", "created_at", "revision", "active"].includes(n),
              )
              .map(([n, a]) => (
                <div key={n}>
                  {label(n)} · {String(a)}
                </div>
              ))}
          </div>
        ))}
      </div>
    );
  if (typeof v === "object")
    return (
      <span className="wrap">
        {v.total != null ? inr(v.total) : JSON.stringify(v)}
      </span>
    );
  if (typeof v === "string" && v.includes("T") && /^\d{4}-/.test(v))
    return <>{new Date(v).toLocaleString("en-IN")}</>;
  return <>{String(v)}</>;
}
function TemplateVersions({
  templateId,
  onRestored,
}: {
  templateId: number;
  onRestored: () => void;
}) {
  const { can, t } = useApp();
  const [preview, setPreview] = useState<Row | null>(null);
  const [reason, setReason] = useState("");
  const [busy, wait] = useState(false);
  const q = useData(records("templateversion", { template: templateId, sort: "-version_number" }));
  const versions: Row[] = q.data?.results || [];
  if (!versions.length) return null;
  return (
    <div className="mt-4 mb-4">
      <h3>{t("Version history")}</h3>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>v#</th>
              <th>{t("Name")}</th>
              <th>Reason</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {versions.map((v) => (
              <tr key={v.id}>
                <td>v{v.version_number}</td>
                <td>{v.name}</td>
                <td>{v.reason || "—"}</td>
                <td className="actions">
                  <button
                    type="button"
                    className="text-link"
                    onClick={() => setPreview(preview?.id === v.id ? null : v)}
                  >
                    Preview
                  </button>
                  {can("template", "edit") && can("template", "approve") && (
                    <Button
                      variant="outline"
                      disabled={busy}
                      onClick={async () => {
                        wait(true);
                        const ok = await run(
                          () =>
                            action("rollback-template", {
                              id: v.id,
                              reason:
                                reason || "Rolled back to v" + v.version_number,
                            }),
                          "Template restored to v" + v.version_number,
                        );
                        wait(false);
                        if (ok) onRestored();
                      }}
                    >
                      {t("Restore version")}
                    </Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {can("template", "edit") && can("template", "approve") && (
        <input
          className="mt-2"
          placeholder="Rollback reason (optional)"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      )}
      {preview && (
        <div className="card padded mt-2">
          <small className="muted">
            Preview v{preview.version_number} · {preview.name}
          </small>
          <div
            className="rich mt-2"
            dangerouslySetInnerHTML={{ __html: preview.body || "" }}
          />
        </div>
      )}
    </div>
  );
}
export function Details({
  k,
  record,
  close,
}: {
  k: string;
  record: Row;
  close: () => void;
}) {
  const { meta, open, book, can, lang } = useApp();
  const nav = useNavigate();
  const [data, set] = useState<Row>(
    k === "requirement"
      ? {
          revision: record.revision,
          required_at: record.required_at,
          quantity: record.quantity,
          supplier: record.supplier,
          godown: record.godown,
        }
      : k === "document"
        ? { kind: record.kind === "Invoice" ? "Payment" : "Advance" }
        : {},
  );
  const [busy, wait] = useState(false);
  const ref = record.id;
  const go = (id: number, filter: string, value = ref) => {
    close();
    nav(page(id).path + "?" + filter + "=" + value);
  };
  const call = async (op: string) => {
    wait(true);
    if (await run(() => action(op, { id: ref, ...data }))) close();
    wait(false);
  };
  const url = location.origin + "/share/" + record.token;
  const actions: Record<string, [string, number, string][]> = {
    dish: [["Recipes", 60, "dish"]],
    recipe: [["Ingredients", 61, "recipe"]],
    material: [["Supplier rates", 63, "material"]],
    package: [["Package items", 62, "package"]],
    inquiry: [["Follow-ups", 64, "inquiry"]],
    purchase: [["Purchase lines", 66, "purchase"]],
    document: [
      ["Payments", 69, "document"],
      ["Line items", 76, "document"],
    ],
    meal: [["Prepare menu", 19, "meal"]],
    contact: [["Bookings", 18, "customer"]],
  };
  const readonly =
    meta.readonly.includes(k) ||
    ["ingredient", "recipe", "supplierrate", "requirement"].includes(k) ||
    record.administrator;
  return (
    <Modal title={page(primary[k]).title + " · #" + ref} close={close}>
      <div className="body">
        <div className="actions mb-4">
          {actions[k]?.map(([name, id, filter]) => (
            <Button key={name} variant="outline" onClick={() => go(id, filter)}>
              {name} →
            </Button>
          ))}
          {k === "inquiry" && record.status !== "Converted" && (
            <Button
              onClick={() => {
                close();
                book({
                  source: ref,
                  contactName: record.name,
                  mobile: record.mobile,
                  name: record.name + " · " + record.event,
                  venue: record.venue,
                  start: record.date,
                  guests: record.guests,
                });
              }}
            >
              Convert to booking
            </Button>
          )}
          {k === "purchase" &&
            can(k, "approve") &&
            record.status !== "Received" && (
              <Button
                disabled={busy}
                onClick={() =>
                  confirm("Confirm purchase action?") &&
                  call(record.status === "Pending" ? "approve" : "receive")
                }
              >
                {record.status === "Pending" ? "Approve" : "Receive stock"}
              </Button>
            )}
          {k === "selection" && can(k, "create") && (
            <Button variant="outline" onClick={() => call("sides")}>
              Add served-with dishes
            </Button>
          )}
          {k === "staffing" && !record.approved && can(k, "approve") && (
            <Button disabled={busy} onClick={() => call("staff")}>
              Approve labour
            </Button>
          )}
          {k === "link" && record.active && (
            <>
              <a href={url} className="text-link">
                Open link
              </a>
              <Button
                onClick={() =>
                  navigator.clipboard
                    .writeText(url)
                    .then(() => notify("Copied"))
                    .catch(() => prompt("Share this link", url))
                }
              >
                Copy link
              </Button>
              <Button
                variant="outline"
                onClick={async () => {
                  if (
                    await run(() =>
                      api(
                        "records/link/" + ref + "/",
                        { revision: record.revision, active: false },
                        "PATCH",
                      ),
                    )
                  )
                    close();
                }}
              >
                Revoke
              </Button>
            </>
          )}
          {["purchase", "document", "payment"].includes(k) && (
            <Button
              variant="outline"
              onClick={() =>
                download(
                  "report/?name=" +
                    encodeURIComponent(
                      k === "purchase"
                        ? "Purchase order"
                        : k === "payment"
                          ? "Payment receipt"
                          : record.kind,
                    ) +
                    "&" +
                    k +
                    "=" +
                    ref +
                    "&language=" +
                    lang,
                  "pdf",
                )
              }
            >
              Print PDF
            </Button>
          )}
        </div>
        {k === "template" && (
          <TemplateVersions templateId={ref} onRestored={close} />
        )}
        {k === "recipe" && (
          <div className="actions mb-4">
            <Lookup
              k="dish"
              title="Target dish"
              v={data.dish}
              set={(dish) => set({ dish })}
            />
            <Button
              disabled={!data.dish || busy}
              onClick={() => call("copy-recipe")}
            >
              Copy recipe
            </Button>
          </div>
        )}
        {k === "requirement" && can(k, "approve") && (
          <>
            <Fields
              fields={[
                ...meta.models[k],
                { name: "reason", type: "CharField" },
                { name: "release", type: "BooleanField" },
              ]}
              data={data}
              set={set}
              only={[
                "quantity",
                "reason",
                "supplier",
                "godown",
                "required_at",
                "release",
              ]}
            />
            <Button
              className="my-4"
              disabled={busy}
              onClick={() => call("adjust")}
            >
              Approve adjustment
            </Button>
          </>
        )}
        {k === "document" && can("payment", "create") && (
          <>
            <Fields
              fields={meta.models.payment.map((f) =>
                f.name === "kind" && record.kind !== "Invoice"
                  ? { ...f, choices: ["Advance", "Refund"] }
                  : f,
              )}
              data={data}
              set={set}
              only={["kind", "amount", "reference"]}
            />
            <Button
              className="my-4"
              disabled={busy}
              onClick={() => call("pay")}
            >
              Record payment or credit
            </Button>
          </>
        )}
        {Object.entries(record)
          .filter(([n]) => n !== "token")
          .map(([n, v]) => (
            <div key={n} className="summary">
              <span>{label(n)}</span>
              <div>
                <Value
                  f={
                    meta.models[k].find((f) => f.name === n) || {
                      name: n,
                      type: "string",
                    }
                  }
                  v={v}
                />
              </div>
            </div>
          ))}
      </div>
      <footer>
        {can(k, "delete") && !readonly && !["account", "role"].includes(k) && (
          <button
            className="error mr-auto"
            onClick={async () => {
              if (
                confirm("Archive this record?") &&
                (await run(
                  () =>
                    api("records/" + k + "/" + ref + "/", undefined, "DELETE"),
                  "Archived",
                ))
              )
                close();
            }}
          >
            Archive
          </button>
        )}
        {can("audit") && k !== "audit" && (
          <Button
            variant="outline"
            onClick={() => {
              nav(page(70).path + "?resource=" + k + "&object_id=" + ref);
              close();
            }}
          >
            History
          </Button>
        )}
        {!readonly && can(k, "edit") && (
          <Button
            onClick={() => {
              close();
              open(k, record);
            }}
          >
            Edit
          </Button>
        )}
      </footer>
    </Modal>
  );
}
function Batch({
  k,
  field,
  items,
  close,
}: {
  k: string;
  field: string;
  items: Row[];
  close: () => void;
}) {
  const { meta, can } = useApp();
  const [supplierMode, chooseSupplier] = useState(false);
  const [values, set] = useState<Row>({}),
    [preview, view] = useState<Row[]>();
  async function submit() {
    const result = await run(
      () =>
        action("bulk", {
          items: items.map((x) => ({ id: x.id, revision: x.revision })),
          key: supplierMode ? "supplierrate" : k,
          values,
          preview,
          apply: !!preview,
        }),
      preview ? "Changes saved" : "Preview ready",
    );
    if (result) {
      if (preview) close();
      else view(result);
    }
  }
  return (
    <Modal title={"Update " + items.length + " records"} close={close}>
      <div className="body">
        {k === "material" &&
          field === "rate" &&
          can("supplierrate") &&
          can("supplierrate", "create") && (
            <label className="actions mb-4">
              <input
                type="checkbox"
                checked={supplierMode}
                onChange={(e) => {
                  chooseSupplier(e.target.checked);
                  set({});
                  view(undefined);
                }}
              />
              Save as dated supplier rates
            </label>
          )}
        <Fields
          fields={meta.models[supplierMode ? "supplierrate" : k]}
          only={supplierMode ? ["supplier", "effective", "rate"] : [field]}
          data={values}
          set={(v) => {
            set(v);
            view(undefined);
          }}
        />
        {preview?.map((x) => (
          <div key={x.id} className="summary">
            #{x.id}{" "}
            <Value
              f={meta.models[k].find((f) => f.name === field)}
              v={x.before[field] ?? x.before.rate}
            />{" "}
            →{" "}
            {supplierMode ? (
              <span>
                {inr(x.after.rate)} · {x.after.effective}
              </span>
            ) : (
              <>
                <Value
                  f={meta.models[k].find((f) => f.name === field)}
                  v={x.after[field]}
                />
                {"subcategory" in x.after && x.after.subcategory === null && (
                  <small className="muted"> (subcategory cleared)</small>
                )}
              </>
            )}
          </div>
        ))}
      </div>
      <footer>
        <Button disabled={!Object.keys(values).length} onClick={submit}>
          {preview ? "Apply changes" : "Preview changes"}
        </Button>
      </footer>
    </Modal>
  );
}
export function Table({ id, embedded }: { id: number; embedded?: Row }) {
  const { meta, can, open, book, order, t } = useApp();
  const k = page(id).key;
  const navigate = useNavigate();
  const [params, change] = useSearchParams();
  const [filters, filter] = useState<Row>(
    embedded || Object.fromEntries(params),
  );
  const [selected, select] = useState<Row[]>([]),
    [batch, apply] = useState(false);
  const [detail, show] = useState<Row>();
  const [sort, by] = useState("-id"),
    [offset, start] = useState(0);
  const [search, find] = useState("");
  const fields = meta.models[k] || [];
  const path = records(k, {
    ...filters,
    kind: templates[id] || filters.kind,
    sort,
    offset,
    search,
    limit: 15,
  });
  const q = useData(path, !!meta.models[k]);
  const rows: Row[] = q.data?.results || [];
  const count = q.data?.count || 0;
  const view = (r: Row) => (k === "order" ? order(r.id) : show(r));
  const names = (
    id === 20
      ? "dish meal mode chef agency kitchen godown preparation"
      : columns[k] ||
        fields
          .filter(
            (f) =>
              !["hindi", "gujarati", "active", "priority", "image"].includes(
                f.name,
              ),
          )
          .slice(0, 6)
          .map((f) => f.name)
          .join(" ")
  ).split(" ");
  const table = useReactTable({
    data: rows,
    columns: names.filter(Boolean).map((n) => ({
      accessorKey: n,
      header: t(label(n)),
      cell: (info: CellContext<Row, any>) => (
        <Value
          f={fields.find((f) => f.name === n) || { name: n, type: "string" }}
          v={info.getValue()}
        />
      ),
    })),
    getCoreRowModel: getCoreRowModel(),
  });
  const create = () => {
    if (k === "order") book();
    else
      open(k, undefined, {
        ...Object.fromEntries(
          Object.entries(filters).map(([key, v]) => [key, Number(v) || v]),
        ),
        kind: templates[id] || fields.find((f) => f.name === "kind")?.default,
        page: id,
        simple: id === 19,
      });
  };
  const choices =
    fields.find((f) => f.name === "status")?.choices ||
    (k === "order" ? meta.states : null);
  const newBtn = can(k, "create") &&
    !meta.readonly.includes(k) &&
    !bulk[id] && (
      <Button onClick={create}>
        <Plus size={17} />
        {k === "order"
          ? t("New booking")
          : k === "selection"
            ? t("Add dish")
            : k === "requirement"
              ? "Additional material"
              : t("Add record")}
      </Button>
    );
  const exports = (
    <>
      {can(k, "print") && (
        <button
          className="icon bordered"
          title="Print PDF"
          onClick={() => download(path, "pdf")}
        >
          <Printer />
        </button>
      )}
      {can(k, "export") && (
        <button
          className="icon bordered"
          title="Export Excel"
          onClick={() => download(path, "xlsx")}
        >
          <FileSpreadsheet />
        </button>
      )}
      {["contact", "material"].includes(k) && can(k, "create") && (
        <label title="Import Excel" className="icon bordered">
          <Upload />
          <input
            hidden
            type="file"
            accept=".xlsx"
            onChange={async (e) => {
              const f = e.target.files?.[0];
              if (f) {
                const form = new FormData();
                form.append("file", f);
                await run(
                  () => api("records/" + k + "/", form),
                  "Import complete",
                );
              }
            }}
          />
        </label>
      )}
    </>
  );
  const refs = fields
    .filter((f) => f.ref && f.type !== "ManyToManyField" && !embedded?.[f.name])
    .slice(0, 3);
  const update = (d: Row) => {
    filter(d);
    start(0);
    select([]);
    if (!embedded)
      change(Object.fromEntries(Object.entries(d).filter(([, v]) => v)));
  };
  if (!meta.models[k]) return <div className="empty">Access restricted</div>;
  return (
    <>
      {!embedded && (
        <div className="heading">
          <div>
            <h1>{t(page(id).title)}</h1>
            <p>{count} records</p>
          </div>
          <div className="actions">
            {exports}
            {newBtn}
          </div>
        </div>
      )}
      {!embedded && [19, 20, 21, 22].includes(id) && (
        <div className="actions card padded mb-4">
          <b>Open a booking</b>
          <Lookup
            k="order"
            title="Booking"
            v={null}
            set={(v) => v && navigate("/booking/" + v + "?tab=" + id)}
          />
        </div>
      )}
      {id === 17 && (
        <div className="actions mb-4">
          <Link className="text-link" to={page(16).path}>
            Inquiry analytics →
          </Link>
          <button
            className="text-link"
            onClick={() => open("link", undefined, { channel: "Inquiry" })}
          >
            Create inquiry link
          </button>
        </div>
      )}
      <section className="card data">
        <div className="actions padded">
          <div className="find">
            <Search />
            <input
              aria-label="Search records"
              value={search}
              placeholder={t("Search") + "…"}
              onChange={(e) => {
                find(e.target.value);
                start(0);
              }}
            />
          </div>
          {choices && (
            <select
              aria-label="Filter status"
              value={filters.status || ""}
              onChange={(e) => update({ ...filters, status: e.target.value })}
            >
              <option value="">All statuses</option>
              {choices.map((s: string) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          )}
          {refs.map((f) => (
            <Lookup
              key={f.name}
              k={f.ref!}
              title={label(f.name)}
              v={Number(filters[f.name])}
              set={(v) => update({ ...filters, [f.name]: v })}
            />
          ))}
          {Object.keys(filters).length > Object.keys(embedded || {}).length && (
            <button
              className="text-link"
              onClick={() => update(embedded || {})}
            >
              Clear filters
            </button>
          )}
          {embedded && <div className="ml-auto actions">{newBtn}</div>}
          {bulk[id] && (
            <Button disabled={!selected.length} onClick={() => apply(true)}>
              Update {label(bulk[id])} ({selected.length})
            </Button>
          )}
        </div>
        {!q.data ? (
          <State query={q} />
        ) : !count ? (
          <div className="empty">No matching records</div>
        ) : (
          <div className="scroll">
            <table>
              <thead>
                {table.getHeaderGroups().map((group) => (
                  <tr key={group.id}>
                    {bulk[id] && (
                      <th>
                        <input
                          type="checkbox"
                          aria-label="Select page"
                          checked={selected.length === rows.length}
                          onChange={(e) => select(e.target.checked ? rows : [])}
                        />
                      </th>
                    )}
                    {group.headers.map((h) => (
                      <th key={h.id}>
                        <button
                          disabled={[
                            "total",
                            "cost",
                            "total_items",
                            "balance",
                            "paid",
                            "stock",
                            "totals",
                            "people",
                          ].includes(h.id)}
                          onClick={() => by(sort === h.id ? "-" + h.id : h.id)}
                        >
                          {flexRender(
                            h.column.columnDef.header,
                            h.getContext(),
                          )}
                          <ArrowUpDown size={12} />
                        </button>
                      </th>
                    ))}
                    <th />
                  </tr>
                ))}
              </thead>
              <tbody>
                {table.getRowModel().rows.map((r) => (
                  <tr key={r.id} onClick={() => view(r.original)}>
                    {bulk[id] && (
                      <td onClick={(e) => e.stopPropagation()}>
                        <input
                          aria-label="Select row"
                          type="checkbox"
                          checked={selected.some((x) => x.id === r.original.id)}
                          onChange={(e) =>
                            select(
                              e.target.checked
                                ? [...selected, r.original]
                                : selected.filter(
                                    (x) => x.id !== r.original.id,
                                  ),
                            )
                          }
                        />
                      </td>
                    )}
                    {r.getVisibleCells().map((c) => (
                      <td key={c.id}>
                        {flexRender(c.column.columnDef.cell, c.getContext())}
                      </td>
                    ))}
                    <td>
                      <button aria-label="Open record">
                        <ChevronRight size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="pagination">
          {count ? offset + 1 : 0}–{Math.min(offset + 15, count)} of {count}
          <button
            aria-label="Previous page"
            disabled={!offset}
            onClick={() => {
              start(offset - 15);
              select([]);
            }}
          >
            <ChevronLeft />
          </button>
          <button
            aria-label="Next page"
            disabled={offset + 15 >= count}
            onClick={() => {
              start(offset + 15);
              select([]);
            }}
          >
            <ChevronRight />
          </button>
        </div>
      </section>
      {detail && (
        <Details k={k} record={detail} close={() => show(undefined)} />
      )}
      {batch && (
        <Batch
          k={k}
          field={bulk[id]}
          items={selected}
          close={() => apply(false)}
        />
      )}
    </>
  );
}
export function Reports({ order, id = 24 }: { order?: number; id?: number }) {
  const { meta, lang } = useApp();
  const names = meta.reportNames.filter(
    (n) => meta.admin || meta.reports[n]?.includes("view"),
  );
  const [params] = useSearchParams();
  const requested = params.get("report") || "";
  const [filters, set] = useState<Row>({
    name: names.includes(requested)
      ? requested
      : id === 27 && names.includes("Menu catalog")
        ? "Menu catalog"
        : names.includes("Booking report")
          ? "Booking report"
          : names[0],
    order,
    language: lang,
  });
  const [expanded, expand] = useState(id === 26);
  const path =
    "report/?" +
    new URLSearchParams(Object.entries(filters).filter(([, v]) => v));
  const q = useData(path, !!filters.name);
  if (!names.length) return <div className="empty">No reports assigned</div>;
  return (
    <>
      {!order && (
        <div className="heading">
          <h1>{page(id).title}</h1>
        </div>
      )}
      <div className="card padded">
        <div className="actions mb-4">
          <select
            aria-label="Report"
            value={filters.name}
            onChange={(e) => set({ ...filters, name: e.target.value })}
          >
            {names.map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
          <select
            aria-label="Report language"
            value={filters.language}
            onChange={(e) => set({ ...filters, language: e.target.value })}
          >
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
            <option value="gu">ગુજરાતી</option>
          </select>
          <Button variant="outline" onClick={() => expand(!expanded)}>
            Filters
          </Button>
          {(meta.admin || meta.reports[filters.name]?.includes("print")) && (
            <Button onClick={() => download(path, "pdf")}>
              <Printer size={16} />
              PDF
            </Button>
          )}
          {(meta.admin || meta.reports[filters.name]?.includes("export")) && (
            <Button variant="outline" onClick={() => download(path, "xlsx")}>
              Excel
            </Button>
          )}
        </div>
        {expanded && (
          <Fields
            fields={[
              ...Object.entries({
                order: "order",
                customer: "contact",
                manager: "contact",
                supplier: "contact",
                agency: "contact",
                kitchen: "kitchen",
                godown: "godown",
                meal_type: "mealtype",
                category: "menucategory",
                materialcategory: "materialcategory",
              }).map(([name, ref]) => ({ name, ref, type: "ForeignKey" })),
              { name: "start", type: "DateField" },
              { name: "end", type: "DateField" },
              { name: "venue", type: "CharField" },
              { name: "status", type: "choices", choices: meta.states },
            ]}
            hide={order ? ["order"] : []}
            data={filters}
            set={set}
          />
        )}
        {!q.data ? (
          <State query={q} />
        ) : (
          <div className="mt-6">
            <h2>{q.data.title}</h2>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {q.data.columns.map((n: string, i: number) => (
                      <th key={i}>{n}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {q.data.values.map((line: string[], i: number) => (
                    <tr key={i}>
                      {line.map((x, j) => (
                        <td key={j}>
                          {x.startsWith("data:image/jpeg;") ? (
                            <img width="60" src={x} />
                          ) : (
                            x
                          )}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!q.data.values.length && (
              <div className="empty">No matching data</div>
            )}
            <div
              className="rich"
              dangerouslySetInnerHTML={{ __html: q.data.notes }}
            />
          </div>
        )}
      </div>
    </>
  );
}
export function Analytics() {
  const data = useRows("inquiry");
  const stats = ["New", "Contacted", "Proposal", "Converted", "Lost"].map(
    (n) => ({ n, count: data.filter((x) => x.status === n).length }),
  );
  return (
    <>
      <div className="heading">
        <h1>Inquiry analytics</h1>
        <Link to={page(17).path}>Open inquiries →</Link>
      </div>
      <div className="card padded">
        <h2>
          {data.length} inquiries ·{" "}
          {data.length ? Math.round((stats[3].count / data.length) * 100) : 0}%
          conversion
        </h2>
        {stats.map(({ n, count }) => (
          <div className="summary" key={n}>
            {n}
            <progress max={data.length || 1} value={count} />
            {count}
          </div>
        ))}
      </div>
    </>
  );
}
