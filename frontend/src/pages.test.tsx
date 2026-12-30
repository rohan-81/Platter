/** @vitest-environment jsdom */
import { test, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { pages } from "./pages";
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
