import { useState, useRef, useEffect } from "react";
import Select from "react-select";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, Plus, Trash2, Check, Eye, EyeOff } from "lucide-react";
import { Button } from "./components/ui/button";
import {
  State,
  api,
  action,
  client,
  display,
  Modal,
  useApp,
  useRows,
  useData,
  notify,
  inr,
  type Field,
  type Row,
} from "./lib";
import { label, page, primary, templates } from "./pages";
const login = z.object({
  code: z.string().trim(),
  handle: z.string().trim(),
  password: z.string(),
});
export function Brand() {
  return (
    <div className="brand">
      <svg width="36" height="36" viewBox="0 0 40 40" fill="none" aria-hidden>
        <rect width="40" height="40" rx="12" fill="#0baa80" />
        <path
          d="M7 26h26M9 22a11 11 0 0 1 22 0H9Zm11-11V8m-2 0h4M13 30h14"
          stroke="white"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      Platter
    </div>
  );
}
export function Login({ done }: { done: () => void }) {
  const reset = location.pathname.startsWith("/reset/");
  const [mode, set] = useState(reset ? "reset" : "login");
  const [error, err] = useState(""),
    [show, eye] = useState(false),
    [message, msg] = useState("");
  const {
    handleSubmit,
    register,
    formState: { isSubmitting },
  } = useForm({
    resolver: zodResolver(login),
    defaultValues: { code: "", handle: "", password: "" },
  });
  const title =
    mode === "login"
      ? "Welcome back"
      : mode === "forgot"
        ? "Reset your password"
        : "Choose a new password";
  return (
    <main className="login">
      <section>
        <Brand />
        <form
          onSubmit={handleSubmit(async (data) => {
            err("");
            msg("");
            try {
              const [, , id, token] = location.pathname.split("/");
              await api("session/", { ...data, action: mode, id, token });
              if (mode === "login") {
                done();
                return;
              }
              msg(
                mode === "forgot"
                  ? "If your account has an email, a reset link is on its way."
                  : "Password updated. Sign in to continue.",
              );
              set("login");
              history.replaceState({}, "", "/");
            } catch (e) {
              err((e as Error).message);
            }
          })}
        >
          <h1>{title}</h1>
          <p>
            {mode === "login"
              ? "Sign in to your catering workspace."
              : mode === "forgot"
                ? "Enter your company code and username to receive a reset link."
                : "Use at least eight characters."}
          </p>
          {mode !== "reset" && (
            <>
              <label>
                Company code
                <input
                  required
                  placeholder="Enter company code"
                  autoComplete="organization"
                  {...register("code")}
                />
              </label>
              <label>
                Username
                <input
                  required
                  placeholder="Enter username"
                  autoComplete="username"
                  {...register("handle")}
                />
              </label>
            </>
          )}
          {mode !== "forgot" && (
            <label>
              Password
              <div className="pass">
                <input
                  required
                  placeholder="Enter password"
                  type={show ? "text" : "password"}
                  autoComplete={reset ? "new-password" : "current-password"}
                  {...register("password")}
                />
                <button
                  type="button"
                  aria-label="Show password"
                  onClick={() => eye(!show)}
                >
                  {show ? <EyeOff /> : <Eye />}
                </button>
              </div>
            </label>
          )}
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {message && <p className="positive">{message}</p>}
          <Button type="submit" disabled={isSubmitting}>
            {mode === "login"
              ? "Sign in"
              : mode === "forgot"
                ? "Send reset link"
                : "Save password"}
            <ArrowRight size={18} />
          </Button>
          <button
            type="button"
            className="text-link"
            onClick={() => {
              set(mode === "login" ? "forgot" : "login");
              err("");
              msg("");
            }}
          >
            {mode === "login" ? "Forgot password?" : "Back to sign in"}
          </button>
        </form>
        <span className="muted">Platter · Catering management</span>
      </section>
      <div className="feast" />
    </main>
  );
}
export function initial(fields: Field[], source: Row = {}) {
  const values: Row = {};
  for (const f of fields) {
    const v = source[f.name] ?? f.default;
    values[f.name] =
      v ??
      (f.ref
        ? f.type === "ManyToManyField"
          ? []
          : null
        : f.type === "JSONField"
          ? {}
          : f.type === "BooleanField"
            ? false
            : f.type.includes("Date") || f.type.includes("Decimal")
              ? null
              : "");
  }
  if (source.revision) values.revision = source.revision;
  return values;
}
function Rights({
  report,
  v,
  set,
}: {
  report: boolean;
  v: Row;
  set: (v: Row) => void;
}) {
  const { meta } = useApp();
  const rows = report
    ? meta.reportNames
    : [...Object.keys(meta.models), "dashboard", "cost"];
  const verbs = report
    ? ["view", "print", "export"]
    : ["view", "create", "edit", "delete", "approve", "export", "print"];
  return (
    <div className="full">
      <h3>{report ? "Report rights" : "Page rights"}</h3>
      <div className="matrix scroll">
        <table>
          <thead>
            <tr>
              <th>Page</th>
              {verbs.map((x) => (
                <th key={x}>{label(x)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((n) => (
              <tr key={n}>
                <td>{report ? n : page(primary[n])?.title || n}</td>
                {verbs.map((x) => (
                  <td key={x}>
                    <input
                      type="checkbox"
                      aria-label={n + " " + x}
                      checked={v[n]?.includes(x) || false}
                      onChange={(e) =>
                        set({
                          ...v,
                          [n]: e.target.checked
                            ? [...(v[n] || []), x]
                            : v[n].filter((y: string) => y !== x),
                        })
                      }
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
function Rich({ value, set }: { value: string; set: (v: string) => void }) {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (el.current) el.current.innerHTML = value || "";
  }, []);
  return (
    <div className="rich">
      <div className="actions">
        {[
          "bold",
          "italic",
          "underline",
          "insertUnorderedList",
          "insertOrderedList",
          "table",
        ].map((k, i) => (
          <button
            type="button"
            key={k}
            onMouseDown={(e) => {
              e.preventDefault();
              el.current?.focus();
              if (k === "table")
                document.execCommand(
                  "insertHTML",
                  false,
                  "<table><tbody><tr><td>Item</td><td>Details</td></tr><tr><td> </td><td> </td></tr></tbody></table><p><br></p>",
                );
              else document.execCommand(k);
              set(el.current?.innerHTML || "");
            }}
          >
            {["B", "I", "U", "• List", "1. List", "Table"][i]}
          </button>
        ))}
      </div>
      <div
        role="textbox"
        contentEditable
        ref={el}
        onPaste={(e) => {
          e.preventDefault();
          document.execCommand(
            "insertText",
            false,
            e.clipboardData.getData("text/plain"),
          );
        }}
        onDrop={(e) => e.preventDefault()}
        onInput={(e) => set(e.currentTarget.innerHTML)}
      />
    </div>
  );
}
export function Lookup({
  k,
  v,
  set,
  multi = false,
  required = false,
  title,
  params = {},
}: {
  k: string;
  v: any;
  set: (v: any) => void;
  multi?: boolean;
  required?: boolean;
  title?: string;
  params?: Row;
}) {
  const { lang } = useApp();
  const rows = useRows(k, params);
  const related = useRows(
    (
      {
        meal: "mealtype",
        selection: "dish",
        recipe: "dish",
        purchase: "contact",
        ingredient: "material",
      } as Row
    )[k] || "",
  );
  const options = rows
    .filter(
      (r) =>
        r.active !== false ||
        (Array.isArray(v) ? v.includes(r.id) : v === r.id),
    )
    .map((r) => {
      const link = related.find(
        (a) => a.id === (r.meal_type || r.dish || r.supplier || r.material),
      );
      return {
        value: r.id,
        label: link
          ? display(link, lang) +
            " · " +
            (r.date?.slice(0, 10) || "") +
            " #" +
            r.id
          : display(r, lang) + (k === "order" ? " · " + r.start : ""),
      };
    });
  return (
    <Select
      classNamePrefix="lookup"
      aria-label={title || k}
      required={required}
      isMulti={multi}
      isClearable={!required}
      options={options}
      placeholder={"Select " + (title || k).toLowerCase()}
      value={
        multi
          ? options.filter((o) => v?.includes(o.value))
          : options.find((o) => o.value === v) || null
      }
      onChange={(o: any) =>
        set(multi ? o.map((a: Row) => a.value) : (o?.value ?? null))
      }
      menuPlacement="auto"
      maxMenuHeight={190}
    />
  );
}
export function Fields({
  fields,
  data,
  set,
  only,
  hide = [],
  keyName = "",
}: {
  fields: Field[];
  data: Row;
  set: (d: Row) => void;
  only?: string[];
  hide?: string[];
  keyName?: string;
}) {
  const { t, meta } = useApp();
  const packages = useRows(keyName === "meal" ? "package" : "");
  const meals = useRows(keyName === "meal" ? "mealtype" : "");
  return (
    <div className="fields">
      {(only
        ? only.map((n) => fields.find((f) => f.name === n)!).filter(Boolean)
        : fields
      )
        .filter((f) => !hide.includes(f.name))
        .map((f) => {
          const n = f.name,
            v = data[n],
            title = t(label(n)),
            id = f.name;
          function change(value: any) {
            const next = { ...data, [n]: value };
            if (n === "package" && value)
              next.price = packages.find((p) => p.id === value)?.price;
            if (n === "meal_type" && value)
              next.time = meals.find((p) => p.id === value)?.start_time;
            if (
              n === "start" &&
              (!data.end || data.end < data.start || data.end < value)
            )
              next.end = value;
            set(next);
          }
          if (f.type === "JSONField")
            return (
              <Rights
                key={n}
                report={n === "reports"}
                v={v || {}}
                set={change}
              />
            );
          const type =
            (
              {
                DateField: "date",
                DateTimeField: "datetime-local",
                TimeField: "time",
                DecimalField: "number",
                PositiveIntegerField: "number",
                EmailField: "email",
                password: "password",
              } as Row
            )[f.type] || "text";
          const choices =
            f.choices ||
            (n === "kind" && keyName === "layout"
              ? ["All", ...meta.reportNames]
              : null);
          if (f.type === "BooleanField")
            return (
              <label className="check" key={n}>
                <input
                  type="checkbox"
                  checked={!!v}
                  onChange={(e) => change(e.target.checked)}
                />
                {title}
              </label>
            );
          return (
            <div
              key={id}
              className={"control " + (f.type === "TextField" ? "full" : "")}
            >
              <label htmlFor={id}>
                {title}
                {f.required ? " *" : ""}
              </label>
              {f.ref ? (
                <Lookup
                  k={f.ref}
                  title={title}
                  v={v}
                  required={f.required}
                  set={change}
                  multi={f.type === "ManyToManyField"}
                  params={
                    f.ref === "subcategory" && data.category
                      ? { category: data.category }
                      : f.ref === "recipe" && data.dish
                        ? { dish: data.dish }
                        : {}
                  }
                />
              ) : choices ? (
                <select
                  id={id}
                  required={f.required}
                  value={v ?? ""}
                  onChange={(e) => change(e.target.value)}
                >
                  <option value="">Select…</option>
                  {choices.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              ) : ["logo", "image"].includes(n) ? (
                <div className="inline gap-2">
                  {v && (
                    <button type="button" onClick={() => change("")}>
                      <img alt="Remove" width="65" src={v} />
                      Remove
                    </button>
                  )}
                  <input
                    id={id}
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) {
                        const reader = new FileReader();
                        reader.onload = () => change(reader.result);
                        reader.readAsDataURL(file);
                      }
                    }}
                  />
                </div>
              ) : n.startsWith("body") ? (
                <Rich value={v} set={change} />
              ) : f.type === "TextField" ? (
                <textarea
                  id={id}
                  required={f.required}
                  value={v || ""}
                  onChange={(e) => change(e.target.value)}
                />
              ) : (
                <input
                  id={id}
                  required={f.required}
                  type={type}
                  step={type === "number" ? "any" : undefined}
                  value={
                    type === "datetime-local"
                      ? v?.slice(0, 16) || ""
                      : (v ?? "")
                  }
                  onChange={(e) =>
                    change(
                      e.target.value ||
                        (["number", "date", "datetime-local"].includes(type)
                          ? null
                          : ""),
                    )
                  }
                />
              )}
            </div>
          );
        })}
    </div>
  );
}
export function Editor({
  k,
  record,
  seed = {},
  close,
}: {
  k: string;
  record?: Row;
  seed?: Row;
  close: () => void;
}) {
  const { meta, t } = useApp();
  const profile = ["profile", "company"].includes(k);
  const fields: Field[] = profile
    ? (k === "company"
        ? "name address gstin logo"
        : "first_name last_name email current password"
      )
        .split(" ")
        .map((name) => ({
          name,
          type: ["current", "password"].includes(name)
            ? "password"
            : "CharField",
        }))
    : meta.models[k];
  const [data, set] = useState(() => initial(fields, record || seed));
  const [error, err] = useState(""),
    [busy, wait] = useState(false);
  return (
    <Modal
      title={
        profile
          ? label(k)
          : (record ? "Edit " : "New ") +
            (templates[seed.page]
              ? page(seed.page).title
              : page(primary[k]).title)
      }
      close={close}
      wide={k === "role"}
    >
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          wait(true);
          try {
            if (profile)
              await api("meta/", { ...data, company: k === "company" });
            else
              await api(
                "records/" + k + "/" + (record ? record.id + "/" : ""),
                data,
                record ? "PATCH" : "POST",
              );
            await client.invalidateQueries();
            notify("Saved");
            close();
          } catch (e) {
            err((e as Error).message);
          } finally {
            wait(false);
          }
        }}
      >
        <div className="body">
          <Fields
            fields={fields}
            keyName={k}
            data={data}
            set={set}
            hide={
              k === "template"
                ? ["kind"]
                : k === "requirement"
                  ? ["selection", "name", "unit", "category"]
                  : k === "selection" && seed.simple
                    ? "mode chef agency kitchen godown preparation place adjustment persons recipe agency_rate".split(
                        " ",
                      )
                    : []
            }
          />
        </div>
        <footer>
          {error && (
            <span role="alert" className="error">
              {error}
            </span>
          )}
          <Button variant="outline" onClick={close}>
            {t("Cancel")}
          </Button>
          <Button type="submit" disabled={busy}>
            {t("Save")}
          </Button>
        </footer>
      </form>
    </Modal>
  );
}
const steps = ["Event details", "Meals & pricing", "Review"];
export function Wizard({ seed, close }: { seed: Row; close: () => void }) {
  const { meta, order, t } = useApp();
  const fields = meta.models.order,
    mf = meta.models.meal;
  const base = new Date().toLocaleDateString("sv-SE");
  const [data, set] = useState<Row>(() =>
    initial(fields, { start: base, end: seed.start || base, ...seed }),
  );
  const [meals, change] = useState<Row[]>(
    seed.meals?.length
      ? seed.meals
      : [initial(mf, { date: data.start, guests: seed.guests || 100 })],
  );
  const [step, next] = useState(0),
    [error, err] = useState(""),
    [busy, wait] = useState(false);
  const [customer, add] = useState<Row | null>(null);
  const summary = useDataPreview(data, meals);
  const customers = useRows("contact");
  async function submit(proceed: boolean) {
    wait(true);
    err("");
    try {
      const saved = await action("book", {
        ...data,
        source: seed.source,
        new_contact: customer,
        meals,
        proceed,
      });
      await client.invalidateQueries();
      close();
      notify("Booking saved");
      order(saved.id);
    } catch (e) {
      err((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <Modal title={t("New booking")} close={close} wide>
      <div className="steps">
        {steps.map((x, i) => (
          <button
            key={x}
            disabled={i > step}
            className={i === step ? "on" : ""}
            onClick={() => next(i)}
          >
            <span>{i < step ? <Check size={14} /> : i + 1}</span>
            {x}
          </button>
        ))}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (step === 0) {
            change(
              meals.map((m) => ({
                ...m,
                date:
                  m.date >= data.start && m.date <= data.end
                    ? m.date
                    : data.start,
              })),
            );
            next(1);
          } else if (step === 1) next(2);
          else submit(true);
        }}
      >
        <div className="body" key={step}>
          {step === 0 && (
            <>
              <Fields
                fields={fields}
                data={data}
                set={set}
                only={[
                  "name",
                  "event_type",
                  "start",
                  "end",
                  "venue",
                  ...(customer ? [] : ["customer"]),
                  "manager",
                  "chef",
                ]}
              />
              <button
                type="button"
                className="text-link my-4"
                onClick={() =>
                  add(
                    customer
                      ? null
                      : initial(meta.models.contact, {
                          name: seed.contactName,
                          mobile: seed.mobile,
                        }),
                  )
                }
              >
                {customer ? "Choose existing customer" : "+ Add a customer"}
              </button>
              {customer && (
                <Fields
                  fields={meta.models.contact}
                  data={customer}
                  set={add}
                  only={["name", "mobile", "category", "email"]}
                />
              )}
              <details>
                <summary>Venue, wedding & meeting details</summary>
                <Fields
                  fields={fields}
                  data={data}
                  set={set}
                  only={[
                    "meeting",
                    "reference",
                    "party_plot",
                    "location",
                    "bride",
                    "groom",
                    "hindi_address",
                    "gujarati_address",
                    "notes",
                  ]}
                />
              </details>
            </>
          )}
          {step === 1 && (
            <>
              {meals.map((m, i) => (
                <div key={i} className="meal">
                  <h3>
                    Meal {i + 1}{" "}
                    {meals.length > 1 && (
                      <button
                        type="button"
                        aria-label="Remove meal"
                        onClick={() => change(meals.filter((_, n) => n !== i))}
                      >
                        <Trash2 size={16} />
                      </button>
                    )}
                  </h3>
                  <Fields
                    keyName="meal"
                    fields={mf}
                    data={m}
                    set={(v) => change(meals.map((a, j) => (j === i ? v : a)))}
                    hide={["order", "active"]}
                  />
                </div>
              ))}
              <Button
                variant="outline"
                onClick={() =>
                  change([
                    ...meals,
                    initial(mf, { date: data.start, guests: 100 }),
                  ])
                }
              >
                <Plus size={16} />
                Add meal
              </Button>
              <h3 className="mt-6">Charges & tax</h3>
              <Fields
                fields={fields}
                data={data}
                set={set}
                only={["discount", "extras", "tax", "interstate"]}
              />
            </>
          )}
          {step === 2 && (
            <>
              <h2>{data.name}</h2>
              <p className="muted mb-4">
                {data.start} – {data.end} · {data.venue} ·{" "}
                {customer?.name ||
                  customers.find((x) => x.id === data.customer)?.name}
              </p>
              {meals.map((m, i) => (
                <p className="summary" key={i}>
                  {m.date} · {m.time} · {m.guests} guests × {inr(m.price)}{" "}
                  <b>{inr(summary.data?.lines[i]?.total || 0)}</b>
                </p>
              ))}
              {["subtotal", "discount", "tax", "total"].map((k) => (
                <div className="summary" key={k}>
                  {label(k)}
                  <b>{inr(summary.data?.[k] || 0)}</b>
                </div>
              ))}
            </>
          )}
        </div>
        <footer>
          {(error || summary.error) && (
            <span className="error">{error || summary.error?.message}</span>
          )}
          {step > 0 && (
            <>
              <b className="mr-auto">
                {summary.data ? inr(summary.data.total) : "…"}
              </b>
              <Button variant="ghost" onClick={() => next(step - 1)}>
                Back
              </Button>
            </>
          )}
          {step === 2 && !seed.source && (
            <Button
              disabled={busy}
              variant="outline"
              onClick={() => submit(false)}
            >
              Save draft
            </Button>
          )}
          <Button disabled={busy} type="submit">
            {step < 2 ? "Continue" : "Save & prepare menu"}
            <ArrowRight size={16} />
          </Button>
        </footer>
      </form>
    </Modal>
  );
}
function useDataPreview(data: Row, meals: Row[]) {
  const [payload, set] = useState("");
  const [result, update] = useState<{ data?: Row; error?: Error }>({});
  useEffect(() => {
    const t = setTimeout(() => set(JSON.stringify({ ...data, meals })), 220);
    return () => clearTimeout(t);
  }, [data, meals]);
  useEffect(() => {
    let alive = true;
    if (payload)
      action("preview", JSON.parse(payload))
        .then((data) => alive && update({ data }))
        .catch((error) => alive && update({ error }));
    return () => {
      alive = false;
    };
  }, [payload]);
  return result;
}
export function Shared({ token }: { token: string }) {
  const path = "public/" + token + "/";
  const q = useData(path);
  const [d, set] = useState<Row>({}),
    [ref, sent] = useState("");
  if (!q.data) return <State query={q} />;
  const { fields, menu } = q.data;
  const values = fields ? initial(fields, d) : {};
  return (
    <div className="shared">
      <Brand />
      <div className="card padded mt-6">
        <h1>{menu ? "Event menu" : "Catering inquiry"}</h1>
        {menu ? (
          menu.map((x: Row, i: number) => (
            <div key={i}>
              <h3>
                {x.date} · {x.meal}
              </h3>
              {x.dishes.join(" · ")}
            </div>
          ))
        ) : ref ? (
          <p>Thank you. Your reference is {ref}.</p>
        ) : (
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                sent((await api(path, values)).reference);
              } catch (e) {
                notify(String(e), true);
              }
            }}
          >
            <Fields fields={fields} data={values} set={set} />
            <Button className="mt-6" type="submit">
              Send inquiry
            </Button>
          </form>
        )}
      </div>
    </div>
  );
}
