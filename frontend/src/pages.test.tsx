/** @vitest-environment jsdom */
import { test, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { pages, dictionaries, titles } from "./pages";
import { Login, initial } from "./Forms";
test("unique primary routes", () => {
  expect(new Set(pages.slice(0, 59).map((p) => p.path)).size).toBe(59);
  expect(pages.every((p) => !!p.key)).toBe(true);
});
test("company identity is mandatory", () => {
  render(<Login done={() => {}} />);
  expect(screen.getByLabelText("Company code").hasAttribute("required")).toBe(
    true,
  );
  expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
});
test("preserves false, zero and revision", () => {
  expect(
    initial(
      [
        { name: "active", type: "BooleanField", default: true },
        { name: "rate", type: "DecimalField" },
      ],
      { active: false, rate: 0, revision: 2 },
    ),
  ).toEqual({ active: false, rate: 0, revision: 2 });
});
test("hi and gu dictionaries cover all page titles and core workflow labels", () => {
  const core = [
    "Reserve stock",
    "Release reservations",
    "Version history",
    "Restore version",
    "Platform admin",
    "Companies",
    "Confirmed",
    "Cancelled",
    "Completed",
    "Quotation",
    "Invoice",
    "Preview synchronization",
    "Apply synchronization",
  ];
  for (const lang of ["hi", "gu"]) {
    for (const title of titles) {
      expect(dictionaries[lang][title], `${lang} missing ${title}`).toBeTruthy();
    }
    for (const label of core) {
      expect(dictionaries[lang][label], `${lang} missing ${label}`).toBeTruthy();
    }
  }
});
