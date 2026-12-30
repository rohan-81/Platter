import { test, expect, type Page } from "@playwright/test";
import fs from "node:fs";
import { pages } from "../src/pages";
async function signin(page: Page) {
  const [code, handle, password] = fs
    .readFileSync("../.local/access.txt", "utf-8")
    .trim()
    .split(/\r?\n/)
    .map((line) => line.split(/\s+/).at(-1)!);
  await page.goto("/");
  await page.getByPlaceholder("Enter company code").fill(code);
  await page.getByPlaceholder("Enter username").fill(handle);
  await page.getByPlaceholder("Enter password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
}
test("authenticated routes, responsive calendar and logout", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400 && r.status() !== 401)
      errors.push(r.url() + " " + r.status());
  });
  await signin(page);
  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 920 });
    await expect(page.locator(".calendar")).toBeVisible();
    expect(
      await page.evaluate(() => document.body.scrollWidth),
    ).toBeLessThanOrEqual(width);
  }
  for (const p of pages.slice(1, 59)) {
    await page.evaluate((path) => {
      history.pushState(null, "", path);
      window.dispatchEvent(new PopStateEvent("popstate"));
    }, p.path);
    await expect(page.locator("main h1")).toHaveText(p.title);
    await expect(page.locator("main .skeleton")).toHaveCount(0);
    await expect(page.locator("main .error")).toHaveCount(0);
  }
  expect(errors).toEqual([]);
  await page.locator("aside .user").click();
  await page.getByText("Sign out").click();
  await expect(page.getByPlaceholder("Enter username")).toBeVisible();
});
test("book a synthetic event, select a dish, synchronize, cost and quote", async ({
  page,
}) => {
  await signin(page);
  const title = "QA Lunch " + Date.now();
  await page.getByText("New booking", { exact: true }).click();
  const dialog = page.getByRole("dialog");
  async function pick(label: string, value: string) {
    const select = dialog.getByRole("combobox", { name: label, exact: true });
    await select.fill(value);
    await page.getByRole("option", { name: value, exact: true }).click();
  }
  await dialog.locator("#name").fill(title);
  await pick("Event type", "Corporate");
  await dialog.locator("#venue").fill("QA Hall");
  await pick("Customer", "Neha Kapoor");
  await dialog.getByText("Continue").click();
  await pick("Meal type", "Lunch");
  await dialog.locator("#price").fill("500");
  await dialog.getByText("Continue").click();
  await expect(dialog.getByText("₹50,000").first()).toBeVisible();
  await dialog.getByText("Save & prepare menu").click();
  await expect(page.locator("main h1")).toHaveText(title);
  await page.getByRole("button", { name: "+ Dhokla" }).click();
  await dialog.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText("1 selected dishes")).toBeVisible();
  await page.reload();
  await expect(page.getByText("1 selected dishes")).toBeVisible();
  await page.getByText("Preview customer menu").click();
  await expect(page.locator("main tbody")).toContainText("Dhokla");
  await page.getByRole("button", { name: "Confirmed", exact: true }).click();
  await expect(page.locator(".heading .badge")).toHaveText("Confirmed");
  await page.locator(".tabs").getByText("Material allocation").click();
  await page.getByText("Preview synchronization").click();
  await dialog.getByText("Apply synchronization").click();
  await expect(page.locator("main tbody tr")).toHaveCount(3);
  await page.locator(".tabs").getByText("Dish costing").click();
  await expect(page.getByText("Meal breakdown")).toBeVisible();
  await page.locator(".tabs").getByText("Invoices & quotes").click();
  page.on("dialog", (d) => d.accept());
  await page.getByText("Issue document").click();
  await expect(page.locator("main tbody")).toContainText("Quotation");
});
