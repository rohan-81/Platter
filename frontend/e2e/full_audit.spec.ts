import { test, expect, type Page } from "@playwright/test";

const BASE = process.env.TEST_ORIGIN || "http://127.0.0.1:3001";
const ADMIN_CODE = process.env.E2E_CODE || "E2E1";
const ADMIN_USER = process.env.E2E_USER || "admin";
const ADMIN_PASS = process.env.E2E_PASS || "";
const OTHER_CODE = process.env.E2E_OTHER_CODE || "E2E2";
const OTHER_USER = process.env.E2E_OTHER_USER || "otheradmin";
const OTHER_PASS = process.env.E2E_OTHER_PASS || "";

async function signin(page: Page, code: string, user: string, pass: string) {
  await page.goto(BASE + "/");
  await page.getByPlaceholder("Enter company code").fill(code);
  await page.getByPlaceholder("Enter username").fill(user);
  await page.getByPlaceholder("Enter password").fill(pass);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
}

async function apiPost(page: Page, path: string, data: Record<string, any>) {
  return page.evaluate(
    async ({ base, p, body }) => {
      const s = await (await fetch(base + "/api/session/")).json();
      const res = await fetch(base + "/api/" + p, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": s.csrf,
        },
        body: JSON.stringify(body),
      });
      return { status: res.status, json: await res.json().catch(() => null) };
    },
    { base: BASE, p: path, body: data },
  );
}

async function apiGet(page: Page, path: string) {
  return page.evaluate(
    async ({ base, p }) => {
      const res = await fetch(base + "/api/" + p);
      return {
        status: res.status,
        contentType: res.headers.get("content-type") || "",
        size: (await res.clone().arrayBuffer()).byteLength,
        text: await res.text().catch(() => ""),
      };
    },
    { base: BASE, p: path },
  );
}

test("full isolated E2E: CRUD, booking, sync, stock reserve, billing, PDF, template rollback, i18n, platform & isolation", async ({
  page,
}) => {
  test.skip(!ADMIN_PASS || !OTHER_PASS, "Isolated E2E credentials not provided");
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));

  // 1. Login as primary E2E company admin (also platform admin)
  await signin(page, ADMIN_CODE, ADMIN_USER, ADMIN_PASS);

  // 2. Responsive check at 390, 768, 1440px
  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(page.locator(".calendar")).toBeVisible();
    expect(
      await page.evaluate(() => document.body.scrollWidth),
    ).toBeLessThanOrEqual(width);
  }

  // 3. Language switching en -> hi -> gu
  const langSelect = page.getByLabel("Language");
  await langSelect.selectOption("hi");
  await expect(page.locator("main h1")).toHaveText("डैशबोर्ड");
  await langSelect.selectOption("gu");
  await expect(page.locator("main h1")).toHaveText("ડેશબોર્ડ");
  await langSelect.selectOption("en");
  await expect(page.locator("main h1")).toHaveText("Dashboard");

  // 4. Master CRUD + persistence after reload (Contact Category)
  const cc = await apiPost(page, "records/contactcategory/", {
    name: "E2E Cat " + Date.now(),
    kind: "Customer",
  });
  expect(cc.status).toBe(201);
  const custCatId = cc.json.id;
  await page.goto(BASE + "/contact-categories");
  await expect(page.locator("main tbody")).toContainText(cc.json.name);
  await page.reload();
  await expect(page.locator("main tbody")).toContainText(cc.json.name);

  // 5. Create Customer, Supplier, Unit, Material, MenuCategory, Dish, Recipe, Ingredient, MealType, EventType, PO (receive stock)
  const supCat = (
    await apiPost(page, "records/contactcategory/", {
      name: "E2E SupCat",
      kind: "Supplier",
    })
  ).json.id;
  const cust = (
    await apiPost(page, "records/contact/", {
      name: "E2E Customer",
      mobile: "9900000001",
      category: custCatId,
    })
  ).json;
  const sup = (
    await apiPost(page, "records/contact/", {
      name: "E2E Supplier",
      mobile: "9900000002",
      category: supCat,
    })
  ).json;
  const kg = (
    await apiPost(page, "records/unit/", { name: "E2E Kilogram", symbol: "kg" })
  ).json;
  const mcat = (
    await apiPost(page, "records/materialcategory/", {
      name: "E2E Food",
      kind: "Food",
    })
  ).json;
  const mat = (
    await apiPost(page, "records/material/", {
      name: "E2E Rice",
      category: mcat.id,
      unit: kg.id,
      rate: "80.00",
      default_supplier: sup.id,
    })
  ).json;
  const dcat = (
    await apiPost(page, "records/menucategory/", {
      name: "E2E Main",
      hindi: "मुख्य",
      gujarati: "મુખ્ય",
    })
  ).json;
  const dish = (
    await apiPost(page, "records/dish/", {
      name: "E2E Pulao",
      hindi: "पुलाव",
      gujarati: "પુલાવ",
      category: dcat.id,
      price: "150.00",
    })
  ).json;
  const rec = (
    await apiPost(page, "records/recipe/", { dish: dish.id, base_guests: 100 })
  ).json;
  await apiPost(page, "records/ingredient/", {
    recipe: rec.id,
    material: mat.id,
    unit: kg.id,
    quantity: "10",
  });
  const mt = (
    await apiPost(page, "records/mealtype/", {
      name: "E2E Lunch",
      start_time: "12:00",
      end_time: "15:00",
    })
  ).json;
  const et = (
    await apiPost(page, "records/eventtype/", { name: "E2E Wedding" })
  ).json;
  const tax = (
    await apiPost(page, "records/tax/", {
      name: "E2E GST5",
      cgst: "2.50",
      sgst: "2.50",
      effective: "2020-01-01",
    })
  ).json;

  // Purchase Order -> Approve -> Receive (15 kg)
  const po = (
    await apiPost(page, "records/purchase/", { supplier: sup.id })
  ).json;
  await apiPost(page, "records/purchaseline/", {
    purchase: po.id,
    material: mat.id,
    quantity: "15",
    rate: "80.00",
  });
  expect((await apiPost(page, "actions/approve/", { id: po.id })).status).toBe(
    200,
  );
  expect((await apiPost(page, "actions/receive/", { id: po.id })).status).toBe(
    200,
  );

  // 6. Inquiry -> Convert to multi-meal Order
  const today = new Date().toISOString().slice(0, 10);
  const inq = (
    await apiPost(page, "records/inquiry/", {
      name: "E2E Inquiry",
      mobile: "9900000001",
      event: "E2E Wedding",
      date: today,
      venue: "E2E Palace",
      guests: 100,
    })
  ).json;
  const ordRes = await apiPost(page, "actions/book/", {
    name: "E2E Grand Event",
    source: inq.id,
    customer: cust.id,
    event_type: et.id,
    start: today,
    end: today,
    venue: "E2E Palace",
    tax: tax.id,
    meals: [
      {
        meal_type: mt.id,
        date: today,
        time: "12:00",
        guests: 100,
        price: "500.00",
      },
      {
        meal_type: mt.id,
        date: today,
        time: "19:00",
        guests: 50,
        price: "400.00",
      },
    ],
  });
  expect(ordRes.status).toBe(201);
  const orderId = ordRes.json.id;

  // Open booking UI & verify tabs
  await page.goto(BASE + `/booking/${orderId}?tab=19`);
  await expect(page.locator("main h1")).toHaveText("E2E Grand Event");

  // 7. Select dish for both meals, confirm, sync, approve staffing, reserve stock
  const mealsRes = JSON.parse(
    (await apiGet(page, `records/meal/?order=${orderId}`)).text,
  );
  expect(mealsRes.results.length).toBe(2);
  for (const m of mealsRes.results) {
    const sel = await apiPost(page, "records/selection/", {
      meal: m.id,
      dish: dish.id,
      rate: "150.00",
    });
    expect(sel.status).toBe(201);
  }
  expect(
    (
      await apiPost(page, "actions/transition/", {
        id: orderId,
        status: "Confirmed",
      })
    ).status,
  ).toBe(200);
  const syncRes = await apiPost(page, "actions/sync/", {
    id: orderId,
    apply: true,
  });
  expect(syncRes.status).toBe(200);
  expect(syncRes.json.length).toBe(2); // 10 kg + 5 kg = 15 kg

  // Labour assignment + approve
  const stf = (
    await apiPost(page, "records/staffing/", {
      meal: mealsRes.results[0].id,
      kind: "Chef",
      required: 2,
      rate: "500.00",
    })
  ).json;
  expect((await apiPost(page, "actions/staff/", { id: stf.id })).status).toBe(
    200,
  );

  // Reserve stock via UI on Material allocation tab (15 kg reserved, 0 left)
  await page.goto(BASE + `/booking/${orderId}?tab=21`);
  await page.getByRole("button", { name: "Reserve stock" }).click();
  await expect(page.getByText("Stock reserved")).toBeVisible();
  const matCheck = JSON.parse(
    (await apiGet(page, `records/material/${mat.id}/`)).text,
  );
  expect(Number(matCheck.reserved_stock)).toBe(15);
  expect(Number(matCheck.stock)).toBe(0);

  // 8. Costing verification
  const costRes = await apiPost(page, "actions/cost/", { id: orderId });
  expect(costRes.status).toBe(200);
  expect(Number(costRes.json.taxable)).toBe(70000); // 100*500 + 50*400
  expect(Number(costRes.json.cost)).toBe(2200); // 15*80 + 2*500

  // 9. Quotation -> Invoice -> Payment -> Complete Order
  const qDoc = await apiPost(page, "actions/issue/", {
    id: orderId,
    kind: "Quotation",
  });
  expect(qDoc.status).toBe(200);
  const invDoc = await apiPost(page, "actions/issue/", {
    id: orderId,
    kind: "Invoice",
  });
  expect(invDoc.status).toBe(200);
  const payRes = await apiPost(page, "actions/pay/", {
    id: invDoc.json.id,
    kind: "Payment",
    amount: "10000.00",
    reference: "UTR-E2E-1",
  });
  expect(payRes.status).toBe(200);
  for (const st of ["Preparation", "Ready", "In progress", "Completed"]) {
    expect(
      (await apiPost(page, "actions/transition/", { id: orderId, status: st }))
        .status,
    ).toBe(200);
  }
  // Completed order converts reserved -> consumed
  const matDone = JSON.parse(
    (await apiGet(page, `records/material/${mat.id}/`)).text,
  );
  expect(Number(matDone.reserved_stock)).toBe(0);
  expect(Number(matDone.consumed_stock)).toBe(15);

  // 10. Real PDF & Excel export verification on Pages 24, 26, 27 + Indic PDFs
  for (const lang of ["en", "hi", "gu"]) {
    const pdf = await apiGet(
      page,
      `report/?name=Menu%20catalog&language=${lang}&file=pdf`,
    );
    expect(pdf.status).toBe(200);
    expect(pdf.contentType).toContain("application/pdf");
    expect(pdf.size).toBeGreaterThan(5000);
    expect(pdf.text.startsWith("%PDF-")).toBe(true);
  }
  const xlsx = await apiGet(
    page,
    `report/?name=Booking%20report&order=${orderId}&file=xlsx`,
  );
  expect(xlsx.status).toBe(200);
  expect(xlsx.size).toBeGreaterThan(2000);
  for (const route of [
    "/booking-reports",
    "/date-wise-reports",
    "/all-data-reports",
  ]) {
    await page.goto(BASE + route);
    await expect(page.locator("main tbody tr").first()).toBeVisible();
  }

  // 11. Template Version Rollback via UI
  const tpl = (
    await apiPost(page, "records/template/", {
      name: "E2E Terms v1",
      kind: "Terms",
      body: "<p>Original v1 text</p>",
    })
  ).json;
  await page.evaluate(
    async ({ base, id, rev }) => {
      const s = await (await fetch(base + "/api/session/")).json();
      await fetch(base + `/api/records/template/${id}/`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": s.csrf,
        },
        body: JSON.stringify({
          revision: rev,
          name: "E2E Terms v2",
          body: "<p>Edited v2 text</p>",
        }),
      });
    },
    { base: BASE, id: tpl.id, rev: tpl.revision },
  );
  await page.goto(BASE + "/terms-conditions");
  await page.getByText("E2E Terms v2").click();
  await expect(page.getByText("Version history")).toBeVisible();
  await page
    .getByRole("row", { name: /v1/i })
    .getByRole("button", { name: "Restore version" })
    .click();
  await expect(page.getByText("Template restored to v1")).toBeVisible();
  await page.reload();
  await expect(page.locator("main tbody")).toContainText("E2E Terms v1");

  // 12. Platform Super Admin Console UI
  await page.goto(BASE + "/platform");
  await expect(page.locator("main h1")).toHaveText("Platform Admin");
  await expect(page.locator("main tbody").first()).toContainText(ADMIN_CODE);
  await expect(page.locator("main tbody").first()).toContainText(OTHER_CODE);

  // Logout & verify Cross-Tenant Isolation (Company 2 sees 0 records from Company 1 and gets 403 on /api/platform/)
  await page.locator("aside .user").click();
  await page.getByText("Sign out").click();
  await expect(page.getByPlaceholder("Enter username")).toBeVisible();

  await signin(page, OTHER_CODE, OTHER_USER, OTHER_PASS);
  const otherOrders = JSON.parse((await apiGet(page, "records/order/")).text);
  expect(otherOrders.count).toBe(0);
  const platDenied = await apiGet(page, "platform/");
  expect(platDenied.status).toBe(403);

  expect(errors).toEqual([]);
});

