// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// The page reads the invented example of the contract itself, so page and contract cannot drift apart.
import { beforeEach, describe, expect, jest, test } from "@jest/globals";
import "@testing-library/jest-dom/jest-globals";
import { fireEvent, render, screen, within } from "@testing-library/react";
import axe from "axe-core";
import { readFileSync } from "fs";
import { join } from "path";
import { PlannerView } from "@/components/planner/PlannerView";
import type { Locale } from "@/lib/i18n";
import { REFERENCE_AREAS, STATUSES, TYPES, type Gap, type Item, type Plan, type Reason } from "@/lib/planner";
import { gapSentence, leading, plannerStrings, preparationLabel, reasonLabel, statusSentence } from "@/lib/planner-strings";
import { loadFixture } from "../../e2e/routes";

const ROOT = join(__dirname, "..", "..", "..");
const read = (path: string) => JSON.parse(readFileSync(join(ROOT, path), "utf8"));
const PLAN: Plan = read("backend/tests/fixtures/m05/plan.json");
const EMPTY: Plan = read("backend/tests/fixtures/m05/plan_empty.json");
const SCHEMAS = read("openspec/contracts/m05/api.json").components.schemas;
const LOCALES: Locale[] = ["en", "it", "zh"];
const t = plannerStrings.en;

const copy = <T,>(value: T): T => JSON.parse(JSON.stringify(value));
const itemOf = (status: string): Item => copy(PLAN.items.find((i) => i.status === status) as Item);
const gapOf = (code: string): Gap => copy(PLAN.gaps.find((g) => g.code === code) as Gap);
const say = (item: Item, locale: Locale = "en") => statusSentence(leading(item), item, PLAN.as_of, plannerStrings[locale]);
/** A test whose status rests on this reason. */
function resting(status: string, reason: Partial<Reason>, item: Partial<Item> = {}): Item {
  const base = itemOf(status);
  return { ...base, ...item, reasons: [{ ...base.reasons[0], ...reason }] };
}

type Reply = [status: number, body?: unknown];
let asked: string[];

/** Answers by path; a path with several answers gives them in order. Status 0: the server is not reached. */
function server(given: Record<string, Reply[]>) {
  const answers: Record<string, Reply[]> = { "/api/planner/setting/": [[200, { window_days: null }]], ...given };
  asked = [];
  global.fetch = jest.fn(async (url: string) => {
    const { pathname, search } = new URL(url);
    asked.push(pathname + search);
    const [status, body] = (answers[pathname].length > 1 ? answers[pathname].shift() : answers[pathname][0]) as Reply;
    if (status === 0) throw new TypeError("offline");
    return { status, json: async () => body };
  }) as unknown as typeof fetch;
}

async function open(plan: Plan, protocols: unknown = []) {
  server({ "/api/planner/plan/": [[200, plan]], "/api/protocols/": [[200, protocols]] });
  const view = render(<PlannerView />);
  await screen.findByText(/^Plan for|^Piano per|的计划。$/);
  await screen.findByRole("textbox");
  return view;
}

function speak(language: string) {
  jest.spyOn(window.navigator, "languages", "get").mockReturnValue([language]);
}

const section = (name: string) => screen.getByRole("region", { name });
const rowsOf = (marker: string) =>
  screen.getByRole("rowheader", { name: new RegExp(`^${marker} `) }).closest("tbody") as HTMLElement;

beforeEach(() => {
  jest.restoreAllMocks();
  speak("en");
  window.history.replaceState(null, "", "/planner");
});

describe("words for the codes of the contract", () => {
  test("the lists of the page are those of the contract, and the example holds each code", () => {
    expect([...STATUSES].sort()).toEqual([...SCHEMAS.Status.enum].sort());
    expect([...TYPES].sort()).toEqual([...SCHEMAS.ReasonType.enum].sort());
    for (const locale of LOCALES) {
      const words = plannerStrings[locale];
      expect(Object.keys(words.statuses).sort()).toEqual([...SCHEMAS.Status.enum].sort());
      expect(Object.keys(words.types).sort()).toEqual([...SCHEMAS.ReasonType.enum].sort());
      expect(Object.keys(words.reasons).sort()).toEqual([...SCHEMAS.ReasonCode.enum].sort());
      expect(Object.keys(words.preparations).sort()).toEqual([...SCHEMAS.RequirementKind.enum].sort());
      expect(Object.keys(words.areas)).toEqual(SCHEMAS.Area.enum);
    }
    expect([...new Set(PLAN.gaps.map((g) => g.code))]).toEqual(SCHEMAS.GapCode.enum);
    expect(PLAN.items.map((i) => i.status).sort()).toEqual([...SCHEMAS.Status.enum].sort());
  });

  test("each status of the example has its sentence", () => {
    expect(PLAN.items.map((item) => say(item))).toEqual([
      "Substance A active for 92 days, Marker A overdue by 21.",
      "Marker B is 5 days past its planned date.",
      "Do this test now: you have never measured Marker C. Product of Substance C active for 92 days.",
      "Due today.",
      "Due on 7 Mar 2026, in 5 days.",
      "Due on 1 Apr 2026, in 30 days.",
      "Paused with Protocol Q.",
      "To measure. We do not know when.",
      "Measured on 12 Dec 2025.",
    ]);
  });

  test("each gap of the example has its sentence", () => {
    expect(PLAN.gaps.map((gap) => gapSentence(gap, PLAN, t))).toEqual([
      "No safety rule is in use yet. This plan shows only the tests you declared. It is not a safety check.",
      "No Safety Core test is in use yet, so this plan does not include any.",
      "Your date of birth is not known, so the rules that depend on age were not used.",
      "Your sex is not known, so the rules that depend on it were not used.",
      "No safety rule is stored for Substance E, so it was not checked.",
      "The safety rules for Substance F could not be matched to your age or sex, so it was not checked.",
      "Substance D is not linked to the catalog, so no safety rule was looked up for it.",
      "A rule for Substance G (Marker A, European Union) is under review, so it was not used: Invented doubt.",
      "The phase of Product of Substance C is not declared. We use the shorter interval.",
      "We do not know how often to repeat Marker H (Safety rule for Substance A).",
      "The code 0000-Z is not in our list of markers, so it is not planned.",
      "Marker H has a result without a date. We cannot use it.",
      "The last result of Marker F (20 Feb 2026) was read by an AI model and you have not confirmed it. The plan rests on it.",
    ]);
  });

  test.each(LOCALES)("in %s every sentence is there, is its own, and holds no empty place", (locale) => {
    const words = plannerStrings[locale];
    const reasons = PLAN.items.flatMap((i) => i.reasons);
    const byCode = [...new Map(reasons.map((r) => [r.code, r])).values()];
    const groups = [
      PLAN.items.map((item) => say(item, locale)),
      PLAN.gaps.map((gap) => gapSentence(gap, PLAN, words)),
      byCode.map((r) => reasonLabel(r, words)),
      PLAN.items.flatMap((i) => i.requirements).map((r) => preparationLabel(r, words)),
    ];
    expect(groups.map((g) => g.length)).toEqual([9, 13, 5, 5]);
    const unknown = words.unknown.split("{code}")[0];
    for (const group of groups) {
      expect(new Set(group).size).toBe(group.length);
      for (const sentence of group) {
        expect(sentence).not.toMatch(/[{}]|undefined|null|NaN/);
        expect(sentence.startsWith(unknown)).toBe(false);
      }
    }
  });

  test("the three wordings of an unconfirmed result follow the flag", () => {
    const flagged = (flag: string) => {
      const gap = gapOf("unconfirmed_result");
      return gapSentence({ ...gap, result: { ...gap.result!, flag } }, PLAN, t);
    };
    expect(flagged("ai_read")).toContain("was read by an AI model");
    expect(flagged("may_be_ai_read")).toContain("may have been read by an AI model");
    expect(flagged("origin_not_shown")).toMatch(/^We do not know how the last result of Marker F \(20 Feb 2026\) was read/);
    expect(flagged("origin_unknown")).toBe(flagged("origin_not_shown"));
  });

  test("second wordings: ingredient, Safety Core, no interval for an undeclared phase", () => {
    const product = [{ protocol_id: 1, position: 4, name: "Product E" }];
    const sentence = (code: string, over: Partial<Gap>, plan = PLAN) => gapSentence({ ...gapOf(code), ...over }, plan, t);
    expect(sentence("no_rule_for_substance", { as_ingredient: true, interventions: product })).toBe(
      "No safety rule is stored for Substance E (in Product E), so it was not checked.",
    );
    expect(sentence("no_rule_for_person", { as_ingredient: true, interventions: product })).toContain("Substance F (in Product E)");
    expect(sentence("no_rule_for_person", { substance: null, interventions: [] })).toMatch(/^The Safety Core tests could not/);
    expect(sentence("rule_contested", { substance: null })).toBe(
      "A Safety Core rule (Marker A, European Union) is under review, so it was not used: Invented doubt.",
    );
    expect(sentence("no_phase", {}, { ...PLAN, items: [] })).toBe(
      "The phase of Product of Substance C is not declared, and no rule gives an interval for it.",
    );
    expect(sentence("no_interval", { reason: "declared_efficacy", substance: null })).toContain("(You declared it: efficacy)");
    expect(say(resting("paused", { code: "safety_core", protocol: null }))).toBe("Paused: no protocol is active.");
  });

  test("one day is singular", () => {
    expect(say(resting("late", {}, { days_overdue: 1 }))).toBe("Marker B is 1 day past its planned date.");
    expect(say(resting("coming_up", {}, { due_on: "2026-03-03" }))).toBe("Due on 3 Mar 2026, in 1 day.");
    expect(say(resting("overdue", { days_active: 1 }, { days_overdue: 1 }), "it")).toBe(
      "Substance A in corso da 1 giorno, Marker A in ritardo di 1.",
    );
    expect(say(resting("overdue", { days_active: 1 }))).toBe("Substance A active for 1 day, Marker A overdue by 21.");
  });

  test("to do now names the Safety Core, or since when the test is in the protocol", () => {
    expect(say(resting("to_do_now", { code: "safety_core" }))).toBe("Do this test now: you have never measured Marker C (Safety Core).");
    for (const code of ["baseline", "declared_safety", "declared_efficacy"]) {
      expect(say(resting("to_do_now", { code }))).toBe(
        "Do this test now: you have never measured Marker C. In your protocol since 15 Jan 2026.",
      );
    }
  });
});

describe("overdue", () => {
  // scenario: measurement-planning::overdue-framed-against-the-drug
  test("the sentence names the intervention and the two numbers, and leads to the rule", async () => {
    await open(PLAN);
    for (const [place, id] of [[section(t.first), "first-0000-A"], [rowsOf("Marker A"), "row-0000-A"]] as const) {
      expect(within(place).getAllByText("Substance A active for 92 days, Marker A overdue by 21.")[0]).toBeVisible();
      const link = within(place).getByRole("link", { name: t.fixedLink });
      expect(link).toHaveAttribute("href", `#${id}`);
      const reason = document.getElementById(id) as HTMLElement;
      expect(reason).not.toBeVisible();
      fireEvent.click(link);
      expect(reason).toBeVisible();
      expect(reason).toHaveFocus();
      expect(reason).toHaveTextContent("Safety rule for Substance A");
    }
  });

  // scenario: measurement-planning::overdue-wording-gives-no-advice
  test("no overdue sentence tells what to take, stop or change, in any language", () => {
    const advice = /\b(take|stop|change|reduce|increase|dose|skip|prendi|smetti|cambia|riduci|aumenta|sospendi)\b|服用|停止|停药|更改|减少|增加|剂量/i;
    for (const locale of LOCALES) {
      const { one, other } = plannerStrings[locale];
      for (const words of [one, other]) {
        for (const key of ["overdue_rule", "overdue_core", "overdue_declared"] as const) expect(words[key]).not.toMatch(advice);
      }
      const sentence = say(itemOf("overdue"), locale);
      for (const part of ["Substance A", "Marker A", "92", "21"]) expect(sentence).toContain(part);
    }
  });

  // scenario: measurement-planning::overdue-without-a-responsible-substance
  test("a Safety Core test and a declared safety test name the reason and no intervention", () => {
    expect(say(resting("overdue", { code: "safety_core", intervention: null, days_active: null }))).toBe(
      "Marker A overdue by 21 days (Safety Core).",
    );
    expect(say(resting("overdue", { code: "declared_safety", intervention: null, days_active: null, rule: null }))).toBe(
      "Marker A overdue by 21 days (you declared it as a safety test).",
    );
  });

  // scenario: measurement-planning::a-sentence-in-another-language-keeps-its-numbers
  test.each<[string, Locale, string]>([
    ["it-IT", "it", "Substance A in corso da 92 giorni, Marker A in ritardo di 21."],
    ["zh-CN", "zh", "Substance A 已进行 92 天，Marker A 已逾期 21 天。"],
  ])("in %s the page shows the numbers of the API", async (language, locale, sentence) => {
    speak(language);
    await open(PLAN);
    const first = await screen.findByRole("region", { name: plannerStrings[locale].first });
    expect(within(first).getAllByText(sentence)[0]).toBeVisible();
    expect(screen.getByRole("main")).toHaveAttribute("lang", locale);
  });
});

describe("the page", () => {
  // scenario: measurement-planning::gaps-come-first
  test("what was not checked stands before the table, and nothing says that all is on time", async () => {
    await open(PLAN);
    const gaps = section(t.gapsTitle);
    expect(within(gaps).getAllByRole("listitem")).toHaveLength(13);
    expect(gaps.compareDocumentPosition(screen.getByRole("table")) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(section(t.first).compareDocumentPosition(gaps) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.queryByText(t.allOnTime)).toBeNull();
    const href = (name: string) => within(gaps).getByRole("link", { name }).getAttribute("href");
    expect([t.linkIt, t.declareIt, t.checkIt].map(href)).toEqual(["/protocols/1", "/protocols/1", "/labs/reports/3"]);
  });

  test("'Everything is on time.' needs no gap and no status that asks for a test or is unknown", async () => {
    const calm = PLAN.items.filter((i) => ["coming_up", "planned", "paused", "no_date", "done"].includes(i.status));
    const shown = async (plan: Plan) => {
      const { unmount } = await open(plan);
      const found = screen.queryByText(t.allOnTime) !== null;
      unmount();
      return found;
    };
    expect(await shown({ ...PLAN, gaps: [], items: calm })).toBe(true);
    for (const gap of PLAN.gaps) expect(await shown({ ...PLAN, gaps: [gap], items: calm })).toBe(false);
    for (const status of ["overdue", "to_do_now", "late", "due"]) {
      expect(await shown({ ...PLAN, gaps: [], items: [...calm, itemOf(status)] })).toBe(false);
    }
    expect(await shown({ ...PLAN, gaps: [], items: [{ ...calm[0], status: "new_status" }] })).toBe(false);
  });

  test("first come the overdue tests, then those to do now, and only when there are some", async () => {
    const { unmount } = await open({ ...PLAN, items: [...PLAN.items].reverse() });
    const cards = within(section(t.first)).getAllByRole("heading", { level: 3 });
    expect(cards.map((h) => h.textContent)).toEqual(["Marker A", "Marker C"]);
    expect(within(section(t.first)).getByText(t.statuses.overdue)).toBeVisible();
    unmount();
    await open({ ...PLAN, items: [itemOf("planned")] });
    expect(screen.queryByText(t.first)).toBeNull();
  });

  // scenario: measurement-planning::a-reason-shows-its-source-and-its-review
  test("'Why' shows every reason with interval, quotation, source, origin and review", async () => {
    await open(PLAN);
    const why = (marker: string) => within(rowsOf(marker)).getByText(t.why).closest("details") as HTMLElement;
    const a = why("Marker A");
    fireEvent.click(within(a).getByText(t.why));
    for (const text of [
      "Safety rule for Substance A · United States", "Interval: 100 days.", "Safety Core · an international source",
      "Interval: 125 days.", "Due on 6 Mar 2026, in 4 days.", "Fasting", "Invented preparation.",
    ]) expect(within(a).getByText(text)).toBeInTheDocument();
    for (const text of [
      "Reason stored with the rule: Invented reason.", "Read on 1 Jan 2026. Licence: Invented licence.", "Proposed by a person.",
      "Fixed rule, computed by the algorithm. Reviewed by AI (invented-tool) on 2 Jan 2026: Invented review.",
    ]) expect(within(a).getAllByText(text).length).toBeGreaterThanOrEqual(2);
    // Three areas for the substance, the Safety Core and the preparation.
    expect(within(a).getAllByText("Protocol: Protocol P.")).toHaveLength(3);
    expect(within(a).getAllByText("Invented quotation.")).toHaveLength(5);
    expect(within(a).getAllByText("Result of the review: confirmed.")).toHaveLength(5);
    const source = within(a).getAllByRole("link", { name: "Invented source" })[0];
    expect(source).toHaveAttribute("href", "https://example.org/invented");

    const c = why("Marker C");
    for (const text of [
      "Safety rule for Substance C (Product of Substance C) · European Union", "Proposed by AI (invented-model).", "Result of the review: in doubt.",
      "Doubt resolved by Person X on 3 Jan 2026.", t.noPreparation,
    ]) expect(within(c).getByText(text)).toBeInTheDocument();
    expect(within(why("Marker E")).getByText("You declared it: efficacy · Optional")).toBeInTheDocument();
    expect(within(why("Marker H")).getByText(t.noInterval)).toBeInTheDocument();
    expect(within(why("Marker I")).getByText(t.askedOnce)).toBeInTheDocument();
    expect(within(why("Marker D")).getByText("Time of day: 07:00–10:00")).toBeInTheDocument();
  });

  test("a rule whose interval is not used does not say that the day is unknown, when another rule gives it", async () => {
    const unknownDay = "To measure. We do not know when.";
    const item = itemOf("planned");
    const giver = item.reasons[0];
    const unused: Reason = {
      ...copy(giver), interval_days: 90, gives_interval: false, status: "no_date", due_on: null, days_overdue: 0,
    };
    const whyWith = async (other: Partial<Reason>) => {
      const { unmount } = await open({ ...PLAN, items: [{ ...item, reasons: [giver, { ...unused, ...other }] }] });
      const why = within(rowsOf("Marker F")).getByText(t.why).closest("details") as HTMLElement;
      const texts = [...why.querySelectorAll("p")].map((p) => p.textContent);
      unmount();
      return texts;
    };
    const same = await whyWith({});
    expect(same).toContain("Due on 1 Apr 2026, in 30 days.");
    expect(same).toContain(`Interval: 90 days. ${t.otherInterval}`);
    expect(same).not.toContain(unknownDay);

    const elsewhere: Partial<Reason>[] = [
      { code: "safety_core" },
      { protocol: { id: 99, title: "Protocol Z" } },
      { intervention: { ...giver.intervention!, position: 99 } },
      { substance: { id: 99, name: "Substance Z" } },
    ];
    for (const other of elsewhere) expect(await whyWith(other)).toContain(unknownDay);
  });

  test("a declared test without an interval says that the day is unknown, also beside another one that has it", async () => {
    const item = itemOf("due");
    const dated = item.reasons[0];
    const undated: Reason = {
      ...copy(dated), measure_position: 9, interval_days: null, gives_interval: false, status: "no_date", due_on: null,
    };
    await open({ ...PLAN, items: [{ ...item, reasons: [dated, undated] }] });
    const why = within(rowsOf("Marker D")).getByText(t.why).closest("details") as HTMLElement;
    for (const text of ["Due today.", "To measure. We do not know when.", t.noInterval]) {
      expect(within(why).getByText(text)).toBeInTheDocument();
    }
  });

  test("stored text is plain text, and only a web address becomes a link", async () => {
    const item = itemOf("overdue");
    const rule = item.reasons[0].rule!;
    rule.quote = "<b>bold</b> [x](https://example.org/x)";
    rule.source.url = "javascript:alert(1)";
    await open({ ...PLAN, items: [{ ...item, status: "planned", reasons: [item.reasons[0]], requirements: [] }] });
    expect(screen.getByText(rule.quote)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Invented source" })).toBeNull();
    expect(screen.getByText(/Invented source/)).toBeInTheDocument();
  });

  test("a row holds code, types, status, date, last result and the closed list of projected dates", async () => {
    await open(PLAN);
    const f = within(rowsOf("Marker F"));
    expect(f.getByText("LOINC 0000-F")).toBeVisible();
    expect(f.getByText("Planned")).toBeVisible();
    expect(f.getByText("1 Apr 2026")).toBeVisible();
    expect(f.getByText("20 Feb 2026 (not confirmed)")).toBeVisible();
    const first = f.getByText("11 May 2026 — projected · Safety · Safety rule for Substance B · United States");
    expect(first).not.toBeVisible();
    fireEvent.click(f.getByText(t.later));
    expect(first).toBeVisible();
    expect(f.getByText(t.laterNote)).toBeVisible();
    const g = within(rowsOf("Marker G"));
    expect(g.queryByText(t.later)).toBeNull();
    expect(g.getByText(t.noLast)).toBeVisible();
    expect(within(rowsOf("Marker H")).getAllByText(t.noDate)).toHaveLength(2);
  });

  test("the page has no button for a function that does not exist, and asks for the plan without a day", async () => {
    await open(PLAN);
    expect(screen.getAllByRole("button").map((b) => b.textContent)).toEqual([t.save]);
    expect(asked).toEqual(["/api/planner/plan/", "/api/planner/setting/"]);
  });

  test("a code the page does not know is shown as not understood, never hidden", async () => {
    const item = { ...itemOf("planned"), status: "new_status", types: ["new_type"] };
    item.reasons[0].code = "new_reason";
    await open({ ...PLAN, gaps: [{ ...gapOf("not_linked"), code: "new_gap" }], items: [item] });
    for (const code of ["new_gap", "new_status", "new_type", "new_reason"]) {
      expect(screen.getAllByText(t.unknown.replace("{code}", code)).length).toBeGreaterThan(0);
    }
  });

  test("axe finds nothing on the filled page", async () => {
    const { container } = await open(PLAN);
    const { violations } = await axe.run(container, { rules: { "color-contrast": { enabled: false } } });
    expect(violations.map((v) => v.id)).toEqual([]);
  });
});

describe("the areas of the rules", () => {
  const AREA_NOTE = { en: "we hold no rule in use", it: "non abbiamo nessuna regola in uso", zh: "使用中规则" };
  const a = itemOf("overdue");
  const american = a.reasons[0];
  const from = (area: string, over: Partial<Reason> = {}): Reason => ({
    ...copy(american), ...over, rule: { ...copy(american.rule!), area },
  });
  const whyOf = async (reasons: Reason[], over: Partial<Item> = {}, locale: Locale = "en", gaps: Gap[] = []) => {
    speak(locale);
    const view = await open({ ...PLAN, gaps, items: [{ ...a, ...over, due_on: reasons[0].due_on, reasons }] });
    const label = plannerStrings[locale].why;
    const why = within(rowsOf("Marker A")).getByText(label).closest("details") as HTMLElement;
    const texts = [...why.querySelectorAll("p")].map((p) => p.textContent ?? "");
    view.unmount();
    return texts;
  };
  const later = { interval_days: 150, status: "planned", due_on: "2026-03-31", days_overdue: 0 };
  const noInterval = { interval_days: null, gives_interval: false, status: "no_date", due_on: null, days_overdue: 0 };
  const starting = { due_on: "2025-12-01", start: "2025-12-01" };

  // scenario: measurement-planning::rules-of-two-areas-stand-side-by-side
  test.each<[Locale, string, string, string]>([
    ["en", "Safety rule for Substance A · United States", "Safety rule for Substance A · European Union", "United States."],
    ["it", "Regola di sicurezza per Substance A · Stati Uniti", "Regola di sicurezza per Substance A · Unione Europea", "Stati Uniti."],
    ["zh", "Substance A 的安全规则 · 美国", "Substance A 的安全规则 · 欧盟", "美国。"],
  ])("in %s each area has its block, they differ, and one gives the date", async (locale, us, eu, giver) => {
    const words = plannerStrings[locale];
    const texts = await whyOf([from("us"), from("eu", later)], {}, locale);
    const interval = (n: number) => words.other.interval.replace("{n}", String(n));
    // Each name stands before its own interval.
    const order = [us, interval(100), eu, interval(150)].map((text) => texts.indexOf(text));
    expect(order).toEqual([...order].sort((x, y) => x - y));
    expect(order).not.toContain(-1);
    const [note] = texts.filter((text) => text.startsWith(words.areasDiffer));
    expect(note.endsWith(giver)).toBe(true);
    expect(texts.join(" ")).not.toContain("125");
  });

  test("the blocks of one substance stay together, whatever stands between them", async () => {
    const texts = await whyOf(copy(a.reasons));
    const labels = texts.filter((text) => / · /.test(text));
    expect(labels).toEqual([
      "Safety rule for Substance A · United States", "Safety rule for Substance A · European Union",
      "Safety rule for Substance A · China", "Safety Core · an international source",
    ]);
    // China gives no interval: said in its block, without "we do not know when", because the test has a date.
    expect(texts).toContain(t.noInterval);
    expect(texts).not.toContain(t.sentences.no_date);
  });

  test("equal intervals are not called different", async () => {
    const texts = await whyOf([from("us"), from("eu")]);
    expect(texts.join(" ")).not.toContain(t.areasDiffer);
  });

  test("an area with an interval and one without are called different", async () => {
    const texts = await whyOf([from("us"), from("eu", noInterval)]);
    expect(texts).toContain(`${t.areasDiffer} The date shown comes from the interval of: United States.`);
  });

  test.each<[Locale, string]>([
    ["en", "The date shown is the day from which these rules apply to you. It does not come from an interval yet."],
    ["it", "La data mostrata è il giorno da cui queste regole valgono per te. Non viene ancora da un intervallo."],
    ["zh", "显示的日期是这些规则开始适用于您的日期，还不是由间隔得出的。"],
  ])("in %s without a result no interval is said to give the date", async (locale, sentence) => {
    const reasons = [from("us", starting), from("eu", { ...later, ...starting })];
    const texts = await whyOf(reasons, { last_result: null }, locale);
    expect(texts).toContain(`${plannerStrings[locale].areasDiffer} ${sentence}`);
  });

  test("a date that another reason gives is not said to come from an area", async () => {
    const core: Reason = { ...from("none", { due_on: "2026-02-01" }), code: "safety_core", substance: null, intervention: null };
    const texts = await whyOf([core, from("us"), from("eu", later)]);
    expect(texts).toContain(`${t.areasDiffer} ${t.dateElsewhere}`);
  });

  // scenario: measurement-planning::an-area-without-a-rule-is-named
  test.each(LOCALES)("in %s each of the three areas without a rule is named, and not as saying nothing", async (locale) => {
    const words = plannerStrings[locale];
    const missing = (texts: string[]) => texts.filter((text) => text.includes(AREA_NOTE[locale]));
    const sentence = (area: "us" | "eu" | "cn") => words.noAreaRule.replace("{area}", words.areas[area]);
    expect(missing(await whyOf([from("us")], {}, locale))).toEqual([sentence("eu"), sentence("cn")]);
    expect(missing(await whyOf([from("international")], {}, locale))).toEqual(REFERENCE_AREAS.map(sentence));
    expect(missing(await whyOf([from("us"), from("eu"), from("cn")], {}, locale))).toEqual([]);
  });

  test.each(LOCALES)("in %s an area with a rule in one reason is not called missing because of another", async (locale) => {
    const words = plannerStrings[locale];
    const noted = (texts: string[]) => texts.filter((text) => text.includes(AREA_NOTE[locale]));
    // Marker A of the example, unchanged: three areas for the substance, an international source for the Safety Core.
    expect(a.reasons.map((r) => r.rule?.area).sort()).toEqual(["cn", "eu", "international", "us"]);
    expect(noted(await whyOf(copy(a.reasons), {}, locale))).toEqual([]);
    // Without China, it is named once for the test and not once for each reason.
    const rest = a.reasons.filter((r) => r.rule?.area !== "cn");
    expect(noted(await whyOf(copy(rest), {}, locale))).toEqual([words.noAreaRule.replace("{area}", words.areas.cn)]);
  });

  // A rule for everybody is shown; the engine leaves out one with an age band and names the missing field.
  test.each(LOCALES)("in %s with the age or the sex unknown, the page does not say that no rule applies", async (locale) => {
    const words = plannerStrings[locale];
    const undecided = (["eu", "cn"] as const).map((area) => words.areaRuleUndecided.replace("{area}", words.areas[area]));
    for (const profile_field of ["date_of_birth", "sex"]) {
      const texts = await whyOf([from("us")], {}, locale, [{ ...gapOf("missing_profile_field"), profile_field }]);
      expect(texts.filter((text) => undecided.includes(text))).toEqual(undecided);
      expect(texts.filter((text) => text.includes(AREA_NOTE[locale]))).toEqual([]);
    }
  });

  test("a declared test names no area", async () => {
    const declared = { ...copy(american), code: "declared_safety", rule: null, substance: null, intervention: null };
    const texts = await whyOf([declared]);
    expect(texts.join(" ")).not.toMatch(/United States|European Union|China|we hold no rule/);
  });

  // scenario: measurement-planning::a-contested-rule-is-not-used
  test.each<[Locale, string]>([
    ["en", "A rule for Substance G (Marker A, China) is under review, so it was not used: Invented doubt."],
    ["it", "Una regola per Substance G (Marker A, Cina) è in revisione, quindi non è stata usata: Invented doubt."],
    ["zh", "Substance G 的一条规则（Marker A，中国）正在审核，因此没有使用：Invented doubt."],
  ])("in %s a rule under review names its area", (locale, sentence) => {
    expect(gapSentence({ ...gapOf("rule_contested"), area: "cn" }, PLAN, plannerStrings[locale])).toBe(sentence);
  });

  test("an area the page does not know is shown as not understood", async () => {
    const texts = await whyOf([from("zz")]);
    expect(texts[0]).toContain(t.unknown.replace("{code}", "zz"));
  });

  test("no sentence on the areas is advice", () => {
    for (const locale of LOCALES) {
      const { areasDiffer, dateFrom, dateIsStart, dateElsewhere, noAreaRule, areaRuleUndecided } = plannerStrings[locale];
      for (const text of [areasDiffer, dateFrom, dateIsStart, dateElsewhere, noAreaRule, areaRuleUndecided]) {
        expect(text).not.toMatch(/\b(take|stop|should|must|better|prendi|smetti|devi|meglio)\b|应该|必须|停止|服用/i);
      }
    }
  });
});

describe("filters", () => {
  const choose = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });

  test("they are kept in the address and read from it", async () => {
    window.history.replaceState(null, "", "/planner?type=safety&status=overdue");
    await open(PLAN);
    expect(screen.getAllByRole("rowheader")).toHaveLength(1);
    expect(within(section(t.tableTitle)).getByRole("status")).toHaveTextContent("Tests shown: 1 of 9.");
    choose(t.filterStatus, "");
    expect(window.location.search).toBe("?type=safety");
    expect(screen.getAllByRole("rowheader")).toHaveLength(6);
    choose(t.filterType, "optional");
    expect(window.location.search).toBe("?type=optional");
    expect(screen.getByRole("rowheader")).toHaveTextContent("Marker E");
  });

  test("no result says so, and a word it does not know counts as 'All'", async () => {
    window.history.replaceState(null, "", "/planner?status=nonsense");
    await open(PLAN);
    expect(screen.getAllByRole("rowheader")).toHaveLength(9);
    choose(t.filterType, "baseline");
    choose(t.filterStatus, "overdue");
    expect(within(section(t.tableTitle)).getByRole("status")).toHaveTextContent(t.noMatch);
    expect(screen.queryByRole("table")).toBeNull();
    expect(section(t.first)).toBeVisible();
  });
});

describe("other states", () => {
  test.each([
    ["404", [404, {}]],
    ["500", [500, null]],
    ["403", [403, { detail: "x" }]],
    ["no network", [0]],
    ["a body that is not a plan", [200, { as_of: "2026-03-02" }]],
  ] as [string, Reply][])("%s shows the failure, and 'Try again' works", async (_name, reply) => {
    server({ "/api/planner/plan/": [reply, [200, PLAN]] });
    render(<PlannerView />);
    expect(screen.getByRole("status")).toHaveTextContent(t.loading);
    expect(await screen.findByRole("alert")).toHaveTextContent(t.failed);
    expect(screen.queryByText(t.noActive)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: t.retry }));
    expect(screen.getByRole("heading", { level: 1 })).toHaveFocus();
    expect(await screen.findByRole("table")).toBeInTheDocument();
  });

  test("429 and 401 have their own words", async () => {
    server({ "/api/planner/plan/": [[429, { detail: "x" }]] });
    const { unmount } = render(<PlannerView />);
    expect(await screen.findByRole("alert")).toHaveTextContent(t.tooMany);
    unmount();
    server({ "/api/planner/plan/": [[401, { detail: "x" }]] });
    render(<PlannerView />);
    expect(await screen.findByRole("link", { name: t.signIn })).toHaveAttribute("href", "/sign-in?next=%2Fplanner");
  });

  test("without an active protocol the page says so, after the gaps", async () => {
    await open(EMPTY, [{ id: 4, state: "draft" }, { id: 5, state: "paused" }]);
    expect(screen.getByText(t.noActive)).toBeVisible();
    expect(screen.getByRole("link", { name: t.describe })).toHaveAttribute("href", "/protocols/new");
    expect(section(t.gapsTitle)).toBeVisible();
    expect(screen.queryByText(t.allOnTime)).toBeNull();
    expect(asked).toEqual(["/api/planner/plan/", "/api/protocols/", "/api/planner/setting/"]);
  });

  test("an active protocol without tests leads to the protocol", async () => {
    const { unmount } = await open(EMPTY, [{ id: 7, state: "active" }, { id: 8, state: "draft" }]);
    expect(screen.getByText(t.noTest)).toBeVisible();
    expect(screen.getByRole("link", { name: t.addTest })).toHaveAttribute("href", "/protocols/7");
    unmount();
    await open(EMPTY, [{ id: 7, state: "active" }, { id: 8, state: "active" }]);
    expect(screen.getByRole("link", { name: t.addTest })).toHaveAttribute("href", "/protocols");
  });

  test("declared tests with unknown codes are not called 'no test'", async () => {
    await open({ ...EMPTY, gaps: [gapOf("unknown_code")] }, [{ id: 7, state: "active" }]);
    expect(screen.getByText(t.nonePlanned)).toBeVisible();
    expect(screen.queryByText(t.noTest)).toBeNull();
  });

  test("when the protocols cannot be read, the page does not guess why the plan is empty", async () => {
    server({ "/api/planner/plan/": [[200, EMPTY]], "/api/protocols/": [[500, null]] });
    render(<PlannerView />);
    expect(await screen.findByRole("alert")).toHaveTextContent(t.failed);
  });
});

test("the mobile gate opens the page with the example of the contract", () => {
  expect(loadFixture("planner.json")).toEqual([
    { pathname: "/api/planner/setting/", status: 200, body: { window_days: null } },
    { pathname: "/api/planner/plan/", status: 200, body: PLAN },
  ]);
});
