// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// The words of the page "What I take" (openspec/changes/mvp1-first-release/design-taking.md).

import { fill } from "@/lib/catalog-strings";
import type { Locale } from "@/lib/i18n";
import type { NotCounted, TakenItem } from "@/lib/taking";

/** English, Italian, Chinese: side by side, so that no text can miss a language. */
type Text = [en: string, it: string, zh: string];
const texts = <K extends string>(table: Record<K, Text>) => table;

const page = texts({
  title: ["What I take", "Che cosa prendo", "我在用什么"],
  intro: ["Everything in your active protocols today. To change something, open its protocol.", "Tutto quello che c'è oggi nei tuoi protocolli attivi. Per cambiare qualcosa, apri il suo protocollo.", "您今天进行中的方案里的全部内容。如需更改，请打开相应的方案。"],
  loading: ["Loading…", "Caricamento…", "正在加载…"],
  failed: ["We could not load this.", "Non siamo riusciti a caricare questa pagina.", "无法加载此内容。"],
  retry: ["Try again", "Riprova", "重试"],
  signedOut: ["You are no longer signed in.", "Il tuo accesso è scaduto.", "您的登录已失效。"],
  signIn: ["Sign in", "Accedi", "登录"],
  inUse: ["In use", "In uso", "正在使用"],
  nothing: ["Nothing is in use today. What you take comes from an active protocol.", "Oggi non c'è niente in uso. Quello che prendi viene da un protocollo attivo.", "今天没有正在使用的内容。您使用的内容来自进行中的方案。"],
  describe: ["Describe what you take", "Descrivi che cosa prendi", "描述您在用什么"],
  paused: ["Paused", "In pausa", "已暂停"],
  pausedNote: ["Not counted in the total.", "Non contato nel totale.", "不计入总量。"],
  dose: ["Amount each time", "Quantità ogni volta", "每次用量"],
  noDose: ["Not given", "Non indicata", "未填写"],
  perWeight: ["{dose}, per body weight. We do not work out an amount for you.", "{dose}, per peso corporeo. Non calcoliamo una quantità per te.", "{dose}（按体重）。我们不会为您换算用量。"],
  rhythm: ["How often", "Ogni quanto", "频率"],
  noRhythm: ["Not given", "Non indicato", "未填写"],
  daily: ["Every day", "Ogni giorno", "每天"],
  onDays: ["On {days}", "Nei giorni: {days}", "{days}"],
  everyDays: ["Every {n} days", "Ogni {n} giorni", "每 {n} 天"],
  times: ["{rhythm}, {n} times a day", "{rhythm}, {n} volte al giorno", "{rhythm}，每天 {n} 次"],
  asNeeded: ["Only when needed", "Solo quando serve", "仅在需要时"],
  ownWords: ["In your words", "Con parole tue", "您的说明"],
  since: ["First day", "Primo giorno", "第一天"],
  protocol: ["Protocol: {name}", "Protocollo: {name}", "方案：{name}"],
  product: ["Product: {name}", "Prodotto: {name}", "产品：{name}"],
  noProduct: ["No product linked", "Nessun prodotto collegato", "没有关联产品"],
  catalog: ["Catalog: {name}", "Catalogo: {name}", "目录：{name}"],
  withdrawn: ["(no longer published by its source)", "(non più pubblicata dalla sua fonte)", "（来源已不再发布）"],
  total: ["Total a day, from the labels", "Totale al giorno, dalle etichette", "每日总量（按标签）"],
  totalNote: ["This is what the labels of your products declare. It is not a recommended dose.", "È quello che dichiarano le etichette dei tuoi prodotti. Non è una dose consigliata.", "这是您的产品标签所标示的含量，不是推荐剂量。"],
  someDays: ["Some of this is not taken every day. For it, the total is that of a day when you take it.", "Qualcosa qui non si prende ogni giorno. Per quello, il totale è di un giorno in cui lo prendi.", "其中有些并非每天使用。对这些内容，总量指使用当天的量。"],
  part: ["{product}: {units} a day × {amount} = {total}", "{product}: {units} al giorno × {amount} = {total}", "{product}：每天 {units} 份 × {amount} = {total}"],
  noTotal: ["There is no amount to add up.", "Non c'è nessuna quantità da sommare.", "没有可以相加的含量。"],
  left: ["Not in the total", "Fuori dal totale", "未计入总量"],
  unknown: ["{name}: not counted, for a reason that this page does not understand (code: {code}).", "{name}: non contato, per un motivo che questa pagina non capisce (codice: {code}).", "{name}：未计入，原因此页面无法理解（代码：{code}）。"],
  protocols: ["Your protocols", "I tuoi protocolli", "您的方案"],
});

const reasons = texts({
  not_started: ["{name}: its first day has not come yet.", "{name}: il suo primo giorno non è ancora arrivato.", "{name}：还没有到第一天。"],
  as_needed: ["{name}: taken only when needed.", "{name}: si prende solo quando serve.", "{name}：仅在需要时使用。"],
  no_product: ["{name}: no product is linked to it.", "{name}: nessun prodotto è collegato.", "{name}：没有关联产品。"],
  no_units_per_day: ["{name}: the number of units of {product} a day is not given.", "{name}: non è indicato quante unità di {product} al giorno.", "{name}：未填写每天使用多少份 {product}。"],
  no_ingredients: ["{name}: what {product} contains is not recorded.", "{name}: non è registrato che cosa contiene {product}.", "{name}：没有记录 {product} 的成分。"],
  no_label_amount: ["{name}: the label of {product} gives no amount for {substance}.", "{name}: l'etichetta di {product} non indica la quantità di {substance}.", "{name}：{product} 的标签没有标明 {substance} 的含量。"],
});

/** Monday first, as ISO weekdays 1 to 7. */
const weekdays = texts({
  d1: ["Monday", "lunedì", "星期一"],
  d2: ["Tuesday", "martedì", "星期二"],
  d3: ["Wednesday", "mercoledì", "星期三"],
  d4: ["Thursday", "giovedì", "星期四"],
  d5: ["Friday", "venerdì", "星期五"],
  d6: ["Saturday", "sabato", "星期六"],
  d7: ["Sunday", "domenica", "星期日"],
});

function pick<K extends string>(table: Record<K, Text>, column: number): Record<K, string> {
  const entries = Object.entries<Text>(table).map(([key, text]) => [key, text[column]]);
  return Object.fromEntries(entries) as Record<K, string>;
}

const words = (lang: Locale, column: number) => ({
  lang,
  ...pick(page, column),
  reasons: pick(reasons, column),
  weekdays: pick(weekdays, column),
});

export type TakingText = ReturnType<typeof words>;
export const takingStrings: Record<Locale, TakingText> = { en: words("en", 0), it: words("it", 1), zh: words("zh", 2) };

/** The stored amount with its unit; nothing is worked out from a dose per body weight. */
export function doseText({ dose }: TakenItem, t: TakingText): string {
  if (dose.amount === "") return t.noDose;
  const text = `${dose.amount} ${dose.unit}`;
  return dose.basis === "per_body_weight" ? fill(t.perWeight, { dose: text }) : text;
}

/** Null when only the person's own words say the rhythm: they have their own row. */
export function rhythmText({ as_needed, cadence, schedule }: TakenItem, t: TakingText): string | null {
  if (as_needed) return t.asNeeded;
  if (cadence === null) return schedule === "" ? t.noRhythm : null;
  let rhythm = t.daily;
  if (cadence.mode === "interval") rhythm = cadence.interval_days === 1 ? t.daily : fill(t.everyDays, { n: cadence.interval_days ?? "" });
  if (cadence.mode === "days_of_week") {
    const days = [...(cadence.days_of_week ?? [])].sort((a, b) => a - b);
    const names = days.map((n) => t.weekdays[`d${n}` as keyof TakingText["weekdays"]]);
    rhythm = fill(t.onDays, { days: names.join(t.lang === "zh" ? "、" : ", ") });
  }
  return Number(cadence.times_per_day) > 1 ? fill(t.times, { rhythm, n: cadence.times_per_day }) : rhythm;
}

export function reasonText({ name, product, substance, reason }: NotCounted, t: TakingText): string {
  const known = (t.reasons as Record<string, string>)[reason];
  if (known === undefined) return fill(t.unknown, { name, code: reason });
  return fill(known, { name, product: product?.name ?? "", substance: substance?.name ?? "" });
}
