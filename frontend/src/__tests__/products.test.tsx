// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import { test, expect, jest, beforeEach } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ProductsPage from "@/app/products/page";
import MorePage from "@/app/more/page";
import { moreStrings, productsStrings } from "@/lib/i18n";

interface Reply {
  status: number;
  body: unknown;
}

let replies: Record<string, Reply> = {};
let sent: { method: string; path: string; body: unknown }[] = [];

const t = productsStrings.en;
const PRODUCTS = "/api/substances/products/";
const SUBSTANCES = "/api/substances/";

const substance = (id: number, name: string) => ({
  id,
  name,
  substance_class: "",
  class_source: "",
  class_fetched_on: null,
  codes: [],
  catalog_entries: [],
});
const ingredient = (id: number, sub: number, amount: string | null, unit: string | null) => ({
  id,
  substance: sub,
  amount_per_unit: amount,
  unit,
  label_source: "Label of product P",
});
const product = (ingredients: unknown[]) => ({
  id: 5,
  name: "Product P",
  label_source: "Label of product P",
  label_fetched_on: "2026-02-03",
  ingredients,
});

beforeEach(() => {
  sent = [];
  replies = {
    [`GET ${PRODUCTS}`]: { status: 200, body: [] },
    [`GET ${SUBSTANCES}`]: { status: 200, body: [substance(1, "Alpha"), substance(2, "Beta")] },
  };
  global.fetch = jest.fn(async (url: unknown, init?: RequestInit) => {
    const path = new URL(String(url)).pathname;
    const method = init?.method ?? "GET";
    sent.push({ method, path, body: typeof init?.body === "string" ? JSON.parse(init.body) : null });
    const r = replies[`${method} ${path}`] ?? { status: method === "GET" ? 404 : 500, body: {} };
    return { status: r.status, json: async () => r.body } as unknown as Response;
  }) as unknown as typeof fetch;
});

const writes = () => sent.filter((s) => s.method !== "GET");

// scenario: interventions-and-catalog::a-product-is-added-with-its-label-source-and-fetch-date
test("a product is added with its label source and fetch date, and no date is filled in", async () => {
  const user = userEvent.setup();
  render(<ProductsPage />);
  const name = await screen.findByLabelText(t.productName);
  expect(screen.getByLabelText(t.fetchedOn)).toHaveValue("");
  expect(screen.getByText(t.noProducts)).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: t.addProduct }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needName);
  expect(name).toHaveFocus();
  await user.type(name, "Product P");
  await user.click(screen.getByRole("button", { name: t.addProduct }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needSource);
  await user.type(screen.getByLabelText(t.labelSource), "Label of product P");
  await user.click(screen.getByRole("button", { name: t.addProduct }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needDate);
  expect(screen.getByLabelText(t.fetchedOn)).toHaveAttribute("aria-invalid", "true");
  expect(writes()).toHaveLength(0);

  replies[`POST ${PRODUCTS}`] = { status: 201, body: product([]) };
  replies[`GET ${PRODUCTS}`] = { status: 200, body: [product([])] };
  await user.type(screen.getByLabelText(t.fetchedOn), "2026-02-03");
  await user.click(screen.getByRole("button", { name: t.addProduct }));
  const status = await screen.findByText(t.productAdded);
  expect(status).toHaveFocus();
  expect(writes()).toHaveLength(1);
  expect(writes()[0].body).toEqual({ name: "Product P", label_source: "Label of product P", label_fetched_on: "2026-02-03" });
  expect(await screen.findByRole("heading", { name: "Product P" })).toBeInTheDocument();
  expect(screen.getByText(/Label source: Label of product P, fetched on 2026-02-03/)).toBeInTheDocument();
  expect(screen.getByText(t.noIngredients)).toBeInTheDocument();
});

async function withProduct(ingredients: unknown[]) {
  replies[`GET ${PRODUCTS}`] = { status: 200, body: [product(ingredients)] };
  const user = userEvent.setup();
  render(<ProductsPage />);
  await screen.findByRole("heading", { name: "Product P" });
  return user;
}

// scenario: interventions-and-catalog::an-ingredient-is-declared-edited-or-removed-with-a-unit-or-no-amount
test("an ingredient is declared with nothing preselected, and an amount without a unit sends no request", async () => {
  const user = await withProduct([]);
  const select = screen.getByLabelText(t.substance);
  expect(select).toHaveValue("");
  expect(within(select).getAllByRole("option").map((o) => o.textContent)).toEqual([t.chooseSubstance, "Alpha", "Beta"]);
  await user.click(screen.getByRole("button", { name: /Declare ingredient/ }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needSubstance);
  await user.selectOptions(select, "1");
  await user.type(screen.getByLabelText(t.ingredientSource), "Label of product P");
  await user.type(screen.getByLabelText(t.amount), "0.250");
  await user.click(screen.getByRole("button", { name: /Declare ingredient/ }));
  expect(await screen.findByRole("alert")).toHaveTextContent(t.needUnit);
  expect(screen.getByLabelText(t.unit)).toHaveAttribute("aria-invalid", "true");
  expect(screen.getByLabelText(t.unit)).toHaveFocus();
  expect(writes()).toHaveLength(0);

  replies[`POST ${PRODUCTS}5/ingredients/`] = { status: 201, body: ingredient(9, 1, "0.25", "mg") };
  replies[`GET ${PRODUCTS}`] = { status: 200, body: [product([ingredient(9, 1, "0.250000", "mg")])] };
  await user.type(screen.getByLabelText(t.unit), "mg");
  await user.click(screen.getByRole("button", { name: /Declare ingredient/ }));
  expect(await screen.findByText(t.ingredientAdded)).toHaveFocus();
  expect(writes()[0].body).toEqual({ substance: 1, amount_per_unit: "0.250", unit: "mg", label_source: "Label of product P" });
  // The API's text is shown as is: no rounding, no trimming of zeros.
  expect(await screen.findByText(/0\.250000 mg per unit/)).toBeInTheDocument();
});

// scenario: interventions-and-catalog::an-ingredient-is-declared-edited-or-removed-with-a-unit-or-no-amount
test("an ingredient with no amount says so, is edited without changing its substance, and sends null for no amount", async () => {
  const user = await withProduct([ingredient(4, 2, null, null), ingredient(3, 1, "500", "mg")]);
  expect(screen.getByText(new RegExp(t.noAmount))).toBeInTheDocument();
  expect(screen.getByText(/500 mg per unit/)).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: `${t.edit} (Alpha)` }));
  const form = screen.getByRole("form", { name: /Edit: Alpha/ });
  expect(within(form).queryByRole("combobox")).toBeNull();
  expect(within(form).getByText(t.substanceFixed, { exact: false })).toBeInTheDocument();
  expect(within(form).getByLabelText(t.amount)).toHaveValue("500");
  await user.clear(within(form).getByLabelText(t.amount));
  await user.clear(within(form).getByLabelText(t.unit));
  replies[`PATCH ${PRODUCTS}5/ingredients/3/`] = { status: 200, body: ingredient(3, 1, null, null) };
  replies[`GET ${PRODUCTS}`] = { status: 200, body: [product([ingredient(4, 2, null, null), ingredient(3, 1, null, null)])] };
  await user.click(within(form).getByRole("button", { name: t.save }));
  expect(await screen.findByText(t.ingredientSaved)).toHaveFocus();
  expect(writes()).toHaveLength(1);
  expect(writes()[0]).toEqual({
    method: "PATCH",
    path: `${PRODUCTS}5/ingredients/3/`,
    body: { amount_per_unit: null, unit: null, label_source: "Label of product P" },
  });
  expect(screen.getAllByText(new RegExp(t.noAmount))).toHaveLength(2);
});

// scenario: interventions-and-catalog::an-ingredient-is-declared-edited-or-removed-with-a-unit-or-no-amount
test("remove sends DELETE only after the confirm step", async () => {
  const user = await withProduct([ingredient(3, 1, "500", "mg")]);
  await user.click(screen.getByRole("button", { name: `${t.remove} (Alpha)` }));
  expect(writes()).toHaveLength(0);
  await user.click(screen.getByRole("button", { name: t.cancel }));
  expect(writes()).toHaveLength(0);
  await user.click(screen.getByRole("button", { name: `${t.remove} (Alpha)` }));
  replies[`DELETE ${PRODUCTS}5/ingredients/3/`] = { status: 204, body: null };
  replies[`GET ${PRODUCTS}`] = { status: 200, body: [product([])] };
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  expect(await screen.findByText(t.ingredientRemoved)).toHaveFocus();
  expect(writes()).toEqual([{ method: "DELETE", path: `${PRODUCTS}5/ingredients/3/`, body: null }]);
  expect(screen.getByText(t.noIngredients)).toBeInTheDocument();
});

// scenario: interventions-and-catalog::an-ingredient-is-declared-edited-or-removed-with-a-unit-or-no-amount
test("a double click on the remove confirm sends one DELETE", async () => {
  const user = await withProduct([ingredient(3, 1, "500", "mg")]);
  await user.click(screen.getByRole("button", { name: `${t.remove} (Alpha)` }));
  replies[`DELETE ${PRODUCTS}5/ingredients/3/`] = { status: 204, body: null };
  replies[`GET ${PRODUCTS}`] = { status: 200, body: [product([])] };
  const yes = screen.getByRole("button", { name: new RegExp(t.confirmYes) });
  await user.dblClick(yes);
  expect(await screen.findByText(t.ingredientRemoved)).toBeInTheDocument();
  expect(writes()).toHaveLength(1);
});

// scenario: interventions-and-catalog::the-product-pages-refuse-and-fail-in-plain-language
test.each([
  [400, { unit: ["is required when an amount is given."], label_source: "This is required." }, `Unit: is required when an amount is given. Label source: This is required. ${t.nothingChanged}`],
  [404, { detail: "Not found." }, `${t.notFound} ${t.nothingChanged}`],
  [429, { detail: "Request was throttled." }, `${t.tooMany} ${t.nothingChanged}`],
  [500, {}, t.saveError],
])("a %i answer to an ingredient action is announced once in plain words", async (status, body, words) => {
  const user = await withProduct([ingredient(3, 1, "500", "mg")]);
  replies[`PATCH ${PRODUCTS}5/ingredients/3/`] = { status, body };
  await user.click(screen.getByRole("button", { name: `${t.edit} (Alpha)` }));
  await user.click(screen.getByRole("button", { name: t.save }));
  const notice = await screen.findByText(words);
  expect(notice).toHaveAttribute("role", "status");
  expect(notice).toHaveFocus();
  expect(screen.getByRole("form", { name: /Edit: Alpha/ })).toBeInTheDocument();
});

// scenario: interventions-and-catalog::the-product-pages-refuse-and-fail-in-plain-language
test("a 401 links to sign-in, a failed call says nothing was changed, and a failed load says so", async () => {
  const user = await withProduct([ingredient(3, 1, "500", "mg")]);
  replies[`DELETE ${PRODUCTS}5/ingredients/3/`] = { status: 401, body: {} };
  await user.click(screen.getByRole("button", { name: `${t.remove} (Alpha)` }));
  await user.click(screen.getByRole("button", { name: new RegExp(t.confirmYes) }));
  const notice = await screen.findByText(t.signIn, { exact: false });
  expect(within(notice).getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
  expect(notice).toHaveTextContent(t.nothingChanged);
  expect(t.saveError).toContain(t.nothingChanged);
});

// scenario: interventions-and-catalog::the-product-pages-refuse-and-fail-in-plain-language
test("a signed-out list links to sign-in and a failed load never says there are no products", async () => {
  replies[`GET ${PRODUCTS}`] = { status: 401, body: {} };
  const first = render(<ProductsPage />);
  const alert = await screen.findByRole("alert");
  expect(within(alert).getByRole("link", { name: t.signInLink })).toHaveAttribute("href", "/sign-in");
  first.unmount();
  replies[`GET ${PRODUCTS}`] = { status: 500, body: {} };
  render(<ProductsPage />);
  expect(await screen.findByText(t.loadError)).toBeInTheDocument();
  expect(screen.queryByText(t.noProducts)).toBeNull();
});

// scenario: interventions-and-catalog::the-product-pages-refuse-and-fail-in-plain-language
test("a refused add-product is shown field by field and the form keeps what was typed", async () => {
  const user = userEvent.setup();
  render(<ProductsPage />);
  await user.type(await screen.findByLabelText(t.productName), "Product P");
  await user.type(screen.getByLabelText(t.labelSource), "Label");
  await user.type(screen.getByLabelText(t.fetchedOn), "2026-02-03");
  replies[`POST ${PRODUCTS}`] = { status: 400, body: { label_fetched_on: "The fetch date cannot be in the future." } };
  await user.click(screen.getByRole("button", { name: t.addProduct }));
  const notice = await screen.findByText(`${t.fields.label_fetched_on}: The fetch date cannot be in the future. ${t.nothingChanged}`);
  expect(notice).toHaveFocus();
  await waitFor(() => expect(screen.getByLabelText(t.productName)).toHaveValue("Product P"));
});

test("an empty catalog says so and /more links to the products page", async () => {
  replies[`GET ${SUBSTANCES}`] = { status: 200, body: [] };
  replies[`GET ${PRODUCTS}`] = { status: 200, body: [product([])] };
  render(<ProductsPage />);
  expect(await screen.findByText(t.noCatalog)).toBeInTheDocument();
  expect(moreStrings.en.sections.some((s) => s.href === "/products")).toBe(true);
  render(<MorePage />);
  expect(screen.getByRole("link", { name: "Products" })).toHaveAttribute("href", "/products");
});

// scenario: interventions-and-catalog::an-ingredient-is-declared-edited-or-removed-with-a-unit-or-no-amount
test("an ingredient with a unit but no amount shows its unit", async () => {
  await withProduct([ingredient(3, 1, null, "mg")]);
  expect(screen.getByText(new RegExp(`${t.noAmount} \\(${t.unit}: mg\\)`))).toBeInTheDocument();
});

// scenario: interventions-and-catalog::an-ingredient-is-declared-edited-or-removed-with-a-unit-or-no-amount
test("focus moves into the edit form and the confirm group, and returns to the opening button on cancel", async () => {
  const user = await withProduct([ingredient(3, 1, "500", "mg")]);
  await user.click(screen.getByRole("button", { name: `${t.edit} (Alpha)` }));
  const form = screen.getByRole("form", { name: /Edit: Alpha/ });
  expect(within(form).getByLabelText(t.amount)).toHaveFocus();
  await user.click(within(form).getByRole("button", { name: t.cancel }));
  expect(screen.getByRole("button", { name: `${t.edit} (Alpha)` })).toHaveFocus();
  await user.click(screen.getByRole("button", { name: `${t.remove} (Alpha)` }));
  expect(screen.getByRole("group", { name: new RegExp(t.confirmRemove) })).toHaveFocus();
  await user.click(screen.getByRole("button", { name: t.cancel }));
  expect(screen.getByRole("button", { name: `${t.remove} (Alpha)` })).toHaveFocus();
});

// scenario: interventions-and-catalog::the-product-pages-refuse-and-fail-in-plain-language
test("a saved change whose reload fails keeps the list and says the list could not be refreshed", async () => {
  const user = await withProduct([ingredient(3, 1, "500", "mg")]);
  replies[`PATCH ${PRODUCTS}5/ingredients/3/`] = { status: 200, body: ingredient(3, 1, "500", "mg") };
  replies[`GET ${PRODUCTS}`] = { status: 500, body: {} };
  await user.click(screen.getByRole("button", { name: `${t.edit} (Alpha)` }));
  await user.click(screen.getByRole("button", { name: t.save }));
  expect(await screen.findByText(`${t.ingredientSaved} ${t.refreshFailed}`)).toHaveFocus();
  expect(screen.getByRole("heading", { name: "Product P" })).toBeInTheDocument();
  expect(screen.queryByText(t.loadError)).toBeNull();
});

// scenario: interventions-and-catalog::the-product-pages-refuse-and-fail-in-plain-language
test("an added product whose reload fails keeps the form and says the list could not be refreshed", async () => {
  const user = userEvent.setup();
  render(<ProductsPage />);
  await user.type(await screen.findByLabelText(t.productName), "Product P");
  await user.type(screen.getByLabelText(t.labelSource), "Label of product P");
  await user.type(screen.getByLabelText(t.fetchedOn), "2026-02-03");
  replies[`POST ${PRODUCTS}`] = { status: 201, body: product([]) };
  replies[`GET ${PRODUCTS}`] = { status: 500, body: {} };
  await user.click(screen.getByRole("button", { name: t.addProduct }));
  expect(await screen.findByText(`${t.productAdded} ${t.refreshFailed}`)).toHaveFocus();
  expect(screen.getByLabelText(t.productName)).toBeInTheDocument();
  expect(screen.queryByText(t.loadError)).toBeNull();
});
