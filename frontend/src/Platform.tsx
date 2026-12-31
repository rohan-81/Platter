import { useState } from "react";
import { Building2, Plus, ShieldCheck } from "lucide-react";
import { useData, api, run, State, type Row } from "./lib";
import { Button } from "./components/ui/button";

export function PlatformConsole() {
  const q = useData("platform/");
  const [companyForm, setCompanyForm] = useState({
    code: "",
    name: "",
    handle: "",
    email: "",
    password: "",
  });
  const [adminForm, setAdminForm] = useState({
    company_id: "",
    handle: "",
    email: "",
    password: "",
  });
  const [settingKey, setSettingKey] = useState("general");
  const [settingVal, setSettingVal] = useState('{"maintenance_mode": false}');
  const [busy, wait] = useState(false);

  if (!q.data) return <State query={q} />;
  const { companies, settings, audit } = q.data;

  async function submit(payload: Row, msg: string, after?: () => void) {
    wait(true);
    const res = await run(() => api("platform/", payload), msg);
    wait(false);
    if (res && after) after();
  }

  return (
    <>
      <div className="heading">
        <div>
          <h1>Platform Admin</h1>
          <p>
            Manage tenant companies, administrators, settings, and platform
            audit logs (no private tenant business data exposed).
          </p>
        </div>
      </div>

      <div className="metrics">
        <div className="card padded">
          <p className="muted">Companies</p>
          <h2 className="mt-2">{companies.length}</h2>
        </div>
        <div className="card padded">
          <p className="muted">Active companies</p>
          <h2 className="mt-2">
            {companies.filter((c: Row) => c.active).length}
          </h2>
        </div>
        <div className="card padded">
          <p className="muted">Total users</p>
          <h2 className="mt-2">
            {companies.reduce((n: number, c: Row) => n + c.user_count, 0)}
          </h2>
        </div>
      </div>

      <section className="card padded mb-4">
        <div className="section-head">
          <h2>
            <Building2 size={18} /> Companies
          </h2>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Name</th>
                <th>Status</th>
                <th>Users (active / total)</th>
                <th>Admins</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {companies.map((c: Row) => (
                <tr key={c.id}>
                  <td>{c.code}</td>
                  <td>{c.name}</td>
                  <td>
                    <span className={"badge " + (c.active ? "" : "red")}>
                      {c.active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td>
                    {c.active_user_count} / {c.user_count}
                  </td>
                  <td>
                    {c.admins.map((a: Row) => a.handle).join(", ") || "—"}
                  </td>
                  <td>
                    <Button
                      variant="outline"
                      disabled={busy}
                      onClick={() =>
                        submit(
                          {
                            action: "toggle_company",
                            id: c.id,
                            active: !c.active,
                          },
                          c.active
                            ? "Company deactivated"
                            : "Company activated",
                        )
                      }
                    >
                      {c.active ? "Deactivate" : "Activate"}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="dashboard-grid">
        <section className="card padded mb-4">
          <h2>
            <Plus size={18} /> Create company
          </h2>
          <form
            className="fields mt-4"
            onSubmit={(e) => {
              e.preventDefault();
              submit(
                { action: "create_company", ...companyForm },
                "Company created",
                () =>
                  setCompanyForm({
                    code: "",
                    name: "",
                    handle: "",
                    email: "",
                    password: "",
                  }),
              );
            }}
          >
            {(["code", "name", "handle", "email", "password"] as const).map(
              (f) => (
                <div className="control" key={f}>
                  <label htmlFor={"pc-" + f}>{f.toUpperCase()}</label>
                  <input
                    id={"pc-" + f}
                    required={f !== "email"}
                    type={f === "password" ? "password" : f === "email" ? "email" : "text"}
                    value={companyForm[f]}
                    onChange={(e) =>
                      setCompanyForm({ ...companyForm, [f]: e.target.value })
                    }
                  />
                </div>
              ),
            )}
            <div className="control full">
              <Button type="submit" disabled={busy}>
                Create company
              </Button>
            </div>
          </form>
        </section>

        <section className="card padded mb-4">
          <h2>
            <ShieldCheck size={18} /> Add company administrator
          </h2>
          <form
            className="fields mt-4"
            onSubmit={(e) => {
              e.preventDefault();
              submit(
                {
                  action: "create_admin",
                  ...adminForm,
                  company_id: Number(adminForm.company_id),
                },
                "Administrator created",
                () =>
                  setAdminForm({
                    company_id: "",
                    handle: "",
                    email: "",
                    password: "",
                  }),
              );
            }}
          >
            <div className="control">
              <label htmlFor="pa-company">Company</label>
              <select
                id="pa-company"
                required
                value={adminForm.company_id}
                onChange={(e) =>
                  setAdminForm({ ...adminForm, company_id: e.target.value })
                }
              >
                <option value="">Select…</option>
                {companies.map((c: Row) => (
                  <option key={c.id} value={c.id}>
                    {c.code} · {c.name}
                  </option>
                ))}
              </select>
            </div>
            {(["handle", "email", "password"] as const).map((f) => (
              <div className="control" key={f}>
                <label htmlFor={"pa-" + f}>{f.toUpperCase()}</label>
                <input
                  id={"pa-" + f}
                  required={f !== "email"}
                  type={f === "password" ? "password" : f === "email" ? "email" : "text"}
                  value={adminForm[f]}
                  onChange={(e) =>
                    setAdminForm({ ...adminForm, [f]: e.target.value })
                  }
                />
              </div>
            ))}
            <div className="control full">
              <Button type="submit" disabled={busy}>
                Add admin
              </Button>
            </div>
          </form>
        </section>
      </div>

      <section className="card padded mb-4">
        <h2>Platform settings</h2>
        <pre className="mt-2">{JSON.stringify(settings, null, 2)}</pre>
        <div className="fields mt-4">
          <div className="control">
            <label htmlFor="ps-key">Key</label>
            <input
              id="ps-key"
              value={settingKey}
              onChange={(e) => setSettingKey(e.target.value)}
            />
          </div>
          <div className="control full">
            <label htmlFor="ps-val">JSON value</label>
            <textarea
              id="ps-val"
              value={settingVal}
              onChange={(e) => setSettingVal(e.target.value)}
            />
          </div>
          <Button
            disabled={busy}
            onClick={() => {
              try {
                const parsed = JSON.parse(settingVal);
                submit(
                  { action: "update_settings", key: settingKey, value: parsed },
                  "Settings updated",
                );
              } catch {
                alert("Enter valid JSON");
              }
            }}
          >
            Save setting
          </Button>
        </div>
      </section>

      <section className="card padded">
        <h2>Platform audit history</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Actor</th>
                <th>Action</th>
                <th>Company</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {audit.map((a: Row) => (
                <tr key={a.id}>
                  <td>{new Date(a.timestamp).toLocaleString("en-IN")}</td>
                  <td>{a.actor__handle || "—"}</td>
                  <td>{a.action}</td>
                  <td>{a.target_company__code || "—"}</td>
                  <td>{JSON.stringify(a.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

