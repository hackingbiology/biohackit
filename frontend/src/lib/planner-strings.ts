// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
// The words of the planner page (M05 design 6.6): whole sentences, built by code from the codes of the API.

import { formatDate } from "@/components/dashboard/marker-format";
import { fill } from "@/lib/catalog-strings";
import { wordOf } from "@/lib/drafts-strings";
import type { Locale } from "@/lib/i18n";
import { daysBetween, type Gap, type InterventionRef, type Item, type Plan, type Reason, type Requirement } from "@/lib/planner";

/** English, Italian, Chinese: side by side, so that no text can miss a language. */
type Text = [en: string, it: string, zh: string];
const texts = <K extends string>(table: Record<K, Text>) => table;

const page = texts({
  title: ["Your planner", "Il tuo piano degli esami", "您的检查计划"],
  asOf: ["Plan for {date}.", "Piano per il giorno {date}.", "{date} 的计划。"],
  loading: ["Loading…", "Caricamento…", "正在加载…"],
  failed: ["We could not load this.", "Non siamo riusciti a caricare questa pagina.", "无法加载此内容。"],
  retry: ["Try again", "Riprova", "重试"],
  tooMany: ["Too many requests in a short time. Please wait a minute and try again.", "Troppe richieste in poco tempo. Aspetta un minuto e riprova.", "短时间内请求过多。请等一分钟再试。"],
  signedOut: ["You are no longer signed in.", "Il tuo accesso è scaduto.", "您的登录已失效。"],
  signIn: ["Sign in", "Accedi", "登录"],
  first: ["Do this first", "Da fare per primi", "请先做这些"],
  gapsTitle: ["What we could not check", "Che cosa non abbiamo potuto controllare", "我们无法核对的内容"],
  linkIt: ["Link it", "Collegalo", "去关联"],
  declareIt: ["Declare it", "Dichiarala", "去声明"],
  checkIt: ["Check it against your report", "Confrontalo con il tuo referto", "与您的报告核对"],
  allOnTime: ["Everything is on time.", "Tutto è nei tempi.", "一切都按时。"],
  noActive: ["The planner starts from an active protocol. You have none.", "Il piano parte da un protocollo attivo. Non ne hai nessuno.", "计划以进行中的方案为起点。您目前没有。"],
  describe: ["Describe your protocol", "Descrivi il tuo protocollo", "描述您的方案"],
  noTest: ["Your protocol declares no test.", "Il tuo protocollo non dichiara nessun esame.", "您的方案没有声明任何检查。"],
  addTest: ["Add a test", "Aggiungi un esame", "添加检查"],
  nonePlanned: ["None of the tests you declared can be planned.", "Nessuno degli esami che hai dichiarato può essere pianificato.", "您声明的检查都无法列入计划。"],
  tableTitle: ["Your tests", "I tuoi esami", "您的检查"],
  filterType: ["Type", "Tipo", "类型"],
  filterStatus: ["Status", "Stato", "状态"],
  all: ["All", "Tutti", "全部"],
  shown: ["Tests shown: {n} of {total}.", "Esami mostrati: {n} di {total}.", "显示的检查：{n} / {total}。"],
  noMatch: ["No test matches this filter.", "Nessun esame corrisponde a questo filtro.", "没有符合此筛选条件的检查。"],
  marker: ["Test", "Esame", "检查项目"],
  date: ["Date", "Data", "日期"],
  noDate: ["No date", "Nessuna data", "没有日期"],
  last: ["Last result", "Ultimo risultato", "最近一次结果"],
  noLast: ["No result with a date", "Nessun risultato con una data", "没有带日期的结果"],
  notConfirmed: ["not confirmed", "non confermato", "未确认"],
  later: ["Later dates (projected)", "Date successive (previste)", "之后的日期（推算）"],
  laterNote: ["These dates assume that each test is done on its date, or today if that date has passed.", "Queste date presumono che ogni esame sia fatto nella sua data, oppure oggi se quella data è passata.", "这些日期假设每项检查都在其日期完成；如果该日期已过，则假设今天完成。"],
  projected: ["{date} — projected", "{date} — prevista", "{date}（推算）"],
  why: ["Why", "Perché", "原因"],
  fixedLink: ["Fixed rule, reviewed by AI.", "Regola fissa, rivista dall'AI.", "固定规则，经 AI 审核。"],
  inProtocol: ["Protocol: {protocol}.", "Protocollo: {protocol}.", "方案：{protocol}。"],
  noInterval: ["No interval is given.", "Nessun intervallo è indicato.", "没有给出间隔。"],
  askedOnce: ["Asked once, so it has no interval.", "Richiesto una sola volta, quindi non ha un intervallo.", "只需检查一次，因此没有间隔。"],
  otherInterval: ["The plan uses the interval of another rule for the same substance.", "Il piano usa l'intervallo di un'altra regola per la stessa sostanza.", "计划采用同一物质另一条规则的间隔。"],
  areasDiffer: ["These sources do not give the same interval. Each one is shown under the name of its area, and we never average them.", "Queste fonti non indicano lo stesso intervallo. Ognuna è mostrata con il nome della sua area, e non facciamo mai una media.", "这些来源给出的间隔不同。我们按地区名称分别显示，从不取平均值。"],
  dateFrom: ["The date shown comes from the interval of: {areas}.", "La data mostrata viene dall'intervallo di: {areas}.", "显示的日期来自以下间隔：{areas}。"],
  dateIsStart: ["The date shown is the day from which these rules apply to you. It does not come from an interval yet.", "La data mostrata è il giorno da cui queste regole valgono per te. Non viene ancora da un intervallo.", "显示的日期是这些规则开始适用于您的日期，还不是由间隔得出的。"],
  dateElsewhere: ["The date shown comes from another reason in this list.", "La data mostrata viene da un altro motivo di questo elenco.", "显示的日期来自此列表中的另一个原因。"],
  noAreaRule: ["{area}: we hold no rule in use that applies to you. This does not mean that this area says nothing about this test.", "{area}: non abbiamo nessuna regola in uso che valga per te. Questo non significa che quest'area non dica nulla su questo esame.", "{area}：我们没有适用于您的使用中规则。这并不表示该地区对这项检查没有任何说明。"],
  areaRuleUndecided: ["{area}: no rule is shown. We may hold one that depends on your age or sex, but at least one of these is not known to us. This does not mean that this area says nothing about this test.", "{area}: nessuna regola è mostrata. Potremmo averne una che dipende dalla tua età o dal tuo sesso, ma almeno uno di questi dati non ci è noto. Questo non significa che quest'area non dica nulla su questo esame.", "{area}：没有显示规则。我们可能有一条与您的年龄或性别有关的规则，但这两项信息中至少有一项我们不知道。这并不表示该地区对这项检查没有任何说明。"],
  ruleReason: ["Reason stored with the rule: {text}", "Motivo registrato con la regola: {text}", "规则中记录的原因：{text}"],
  quote: ["Words of the source:", "Parole della fonte:", "来源原文："],
  source: ["Source:", "Fonte:", "来源："],
  sourceVersion: ["Version: {version}.", "Versione: {version}.", "版本：{version}。"],
  sourceRead: ["Read on {date}. Licence: {licence}.", "Letta il {date}. Licenza: {licence}.", "读取日期：{date}。许可：{licence}。"],
  byPerson: ["Proposed by a person.", "Proposta da una persona.", "由人提出。"],
  byAi: ["Proposed by AI ({tool}).", "Proposta dall'AI ({tool}).", "由 AI（{tool}）提出。"],
  fixedRule: ["Fixed rule, computed by the algorithm.", "Regola fissa, calcolata dall'algoritmo.", "固定规则，由算法计算。"],
  reviewed: ["Reviewed by AI ({tool}) on {date}: {text}", "Rivista dall'AI ({tool}) il {date}: {text}", "由 AI（{tool}）于 {date} 审核：{text}"],
  confirmed: ["Result of the review: confirmed.", "Esito della revisione: confermata.", "审核结果：已确认。"],
  contested: ["Result of the review: in doubt.", "Esito della revisione: in dubbio.", "审核结果：有疑问。"],
  resolved: ["Doubt resolved by {name} on {date}.", "Dubbio risolto da {name} il {date}.", "疑问已由 {name} 于 {date} 解决。"],
  preparation: ["Preparation, as the source states it", "Preparazione, come la indica la fonte", "检查前准备（按来源所述）"],
  noPreparation: ["No preparation is recorded here. Ask the laboratory.", "Qui non è registrata nessuna preparazione. Chiedi al laboratorio.", "此处没有记录检查前准备。请咨询化验室。"],
  unknown: ["The plan holds something that this page does not understand (code: {code}).", "Il piano contiene qualcosa che questa pagina non capisce (codice: {code}).", "计划中有此页面无法理解的内容（代码：{code}）。"],
  grouping: ["Grouping", "Raggruppamento", "分组"],
  // The field stands in the place of {n}.
  groupWithin: ["Group tests due within {n} days", "Raggruppa gli esami previsti entro {n} giorni", "把 {n} 天内到期的检查归为一组"],
  groupHelp: ["A test is only ever brought forward, never put off.", "Un esame viene solo anticipato, mai rimandato.", "检查只会提前，绝不会推迟。"],
  groupNotChosen: ["Choose a number of days to have fewer blood draws.", "Scegli un numero di giorni per avere meno prelievi di sangue.", "选择一个天数，以减少抽血次数。"],
  groupForNow: ["For now, this number only decides which tests are called “{status}”. This page does not propose blood draws yet.", "Per ora questo numero decide solo quali esami sono chiamati «{status}». Questa pagina non propone ancora prelievi di sangue.", "目前，此天数只决定哪些检查显示为“{status}”。此页面还不会提出抽血安排。"],
  groupError: ["Give a whole number of days, 0 to 366.", "Indica un numero intero di giorni, da 0 a 366.", "请填写 0 到 366 之间的整数天数。"],
  groupFailed: ["We could not load your number of days.", "Non siamo riusciti a caricare il tuo numero di giorni.", "无法加载您的天数。"],
  save: ["Save", "Salva", "保存"],
  saving: ["Saving…", "Salvataggio…", "正在保存…"],
  saved: ["Saved. The plan on this page now uses this number.", "Salvato. Il piano in questa pagina ora usa questo numero.", "已保存。此页面上的计划现在使用此天数。"],
  saveFailed: ["We could not save that. Please try again.", "Non siamo riusciti a salvare. Riprova.", "无法保存。请重试。"],
  savedOldPlan: ["Your number is saved, but we could not read the plan again. This page still shows the earlier plan.", "Il tuo numero è salvato, ma non siamo riusciti a rileggere il piano. Questa pagina mostra ancora il piano di prima.", "您的天数已保存，但我们无法重新读取计划。此页面仍显示之前的计划。"],
});

const types = texts({
  safety: ["Safety", "Sicurezza", "安全性"],
  efficacy: ["Efficacy", "Efficacia", "有效性"],
  baseline: ["Baseline", "Valore iniziale", "基线"],
  optional: ["Optional", "Facoltativo", "可选"],
});

const statuses = texts({
  overdue: ["Overdue", "In ritardo", "已逾期"],
  to_do_now: ["To do now", "Da fare ora", "现在要做"],
  late: ["Past its date", "Oltre la data", "已过计划日期"],
  due: ["Due", "Previsto oggi", "今天到期"],
  coming_up: ["Coming up", "In arrivo", "即将到来"],
  planned: ["Planned", "Pianificato", "已计划"],
  paused: ["Paused", "In pausa", "已暂停"],
  no_date: ["No date", "Senza data", "没有日期"],
  done: ["Done", "Fatto", "已完成"],
});

const reasons = texts({
  safety_core: ["Safety Core", "Nucleo di sicurezza (Safety Core)", "基础安全检查（Safety Core）"],
  safety_rule: ["Safety rule for {substance}", "Regola di sicurezza per {substance}", "{substance} 的安全规则"],
  declared_safety: ["You declared it: safety", "L'hai dichiarato tu: sicurezza", "由您声明：安全性"],
  declared_efficacy: ["You declared it: efficacy", "L'hai dichiarato tu: efficacia", "由您声明：有效性"],
  baseline: ["You declared it: baseline", "L'hai dichiarato tu: valore iniziale", "由您声明：基线"],
});

/** The area of a rule, in the words that stand after its name, in brackets and in a list. */
const areas = texts({
  us: ["United States", "Stati Uniti", "美国"],
  eu: ["European Union", "Unione Europea", "欧盟"],
  cn: ["China", "Cina", "中国"],
  international: ["an international source", "una fonte internazionale", "国际来源"],
  none: ["a source of no area", "una fonte senza area", "不属于任何地区的来源"],
});

const preparations = texts({
  fasting: ["Fasting", "A digiuno", "空腹"],
  not_fasting: ["Not fasting", "Non a digiuno", "非空腹"],
  time_window: ["Time of day: {start}–{end}", "Ora del giorno: {start}–{end}", "时间段：{start}–{end}"],
  washout: ["Time without {substance}", "Tempo senza {substance}", "不使用 {substance} 的时间"],
  instruction: ["Instruction", "Istruzione", "说明"],
});

/** What could not be checked. Where one code has several wordings, the end of the key says which. */
const gaps = texts({
  no_safety_rules: ["No safety rule is in use yet. This plan shows only the tests you declared. It is not a safety check.", "Nessuna regola di sicurezza è ancora in uso. Questo piano mostra solo gli esami che hai dichiarato. Non è un controllo di sicurezza.", "目前还没有使用中的安全规则。此计划只显示您声明的检查，不是安全检查。"],
  no_safety_core: ["No Safety Core test is in use yet, so this plan does not include any.", "Nessun esame del Safety Core è ancora in uso, quindi questo piano non ne contiene.", "目前还没有使用中的 Safety Core 检查，因此此计划不包含这类检查。"],
  missing_date_of_birth: ["Your date of birth is not known, so the rules that depend on age were not used.", "La tua data di nascita non è nota, quindi le regole che dipendono dall'età non sono state usate.", "您的出生日期未知，因此没有使用与年龄有关的规则。"],
  missing_sex: ["Your sex is not known, so the rules that depend on it were not used.", "Il tuo sesso non è noto, quindi le regole che ne dipendono non sono state usate.", "您的性别未知，因此没有使用与性别有关的规则。"],
  no_rule_for_substance: ["No safety rule is stored for {substance}, so it was not checked.", "Nessuna regola di sicurezza è registrata per {substance}, quindi non è stato fatto nessun controllo.", "没有存储 {substance} 的安全规则，因此没有核对。"],
  no_rule_for_substance_in: ["No safety rule is stored for {substance} (in {name}), so it was not checked.", "Nessuna regola di sicurezza è registrata per {substance} (in {name}), quindi non è stato fatto nessun controllo.", "没有存储 {substance}（包含在 {name} 中）的安全规则，因此没有核对。"],
  no_rule_for_person: ["The safety rules for {substance} could not be matched to your age or sex, so it was not checked.", "Non è stato possibile abbinare le regole di sicurezza per {substance} alla tua età o al tuo sesso, quindi non è stato fatto nessun controllo.", "{substance} 的安全规则无法与您的年龄或性别对应，因此没有核对。"],
  no_rule_for_person_in: ["The safety rules for {substance} (in {name}) could not be matched to your age or sex, so it was not checked.", "Non è stato possibile abbinare le regole di sicurezza per {substance} (in {name}) alla tua età o al tuo sesso, quindi non è stato fatto nessun controllo.", "{substance}（包含在 {name} 中）的安全规则无法与您的年龄或性别对应，因此没有核对。"],
  no_rule_for_person_core: ["The Safety Core tests could not be matched to your age or sex, so this plan does not include any.", "Non è stato possibile abbinare gli esami del Safety Core alla tua età o al tuo sesso, quindi questo piano non ne contiene.", "Safety Core 检查无法与您的年龄或性别对应，因此此计划不包含这类检查。"],
  not_linked: ["{name} is not linked to the catalog, so no safety rule was looked up for it.", "{name} non è collegato al catalogo, quindi non abbiamo cercato regole di sicurezza.", "{name} 没有关联到目录，因此没有为它查找安全规则。"],
  rule_contested: ["A rule for {substance} ({marker}, {area}) is under review, so it was not used: {text}", "Una regola per {substance} ({marker}, {area}) è in revisione, quindi non è stata usata: {text}", "{substance} 的一条规则（{marker}，{area}）正在审核，因此没有使用：{text}"],
  rule_contested_core: ["A Safety Core rule ({marker}, {area}) is under review, so it was not used: {text}", "Una regola del Safety Core ({marker}, {area}) è in revisione, quindi non è stata usata: {text}", "一条 Safety Core 规则（{marker}，{area}）正在审核，因此没有使用：{text}"],
  no_phase: ["The phase of {name} is not declared. We use the shorter interval.", "La fase di {name} non è dichiarata. Usiamo l'intervallo più breve.", "没有声明 {name} 的阶段。我们采用较短的间隔。"],
  no_phase_no_interval: ["The phase of {name} is not declared, and no rule gives an interval for it.", "La fase di {name} non è dichiarata, e nessuna regola indica un intervallo.", "没有声明 {name} 的阶段，也没有规则给出间隔。"],
  no_interval: ["We do not know how often to repeat {marker} ({reason}).", "Non sappiamo ogni quanto ripetere {marker} ({reason}).", "我们不知道 {marker} 应多久重复一次（{reason}）。"],
  unknown_code: ["The code {code} is not in our list of markers, so it is not planned.", "Il codice {code} non è nella nostra lista di esami, quindi non è pianificato.", "代码 {code} 不在我们的指标列表中，因此没有列入计划。"],
  undated_result: ["{marker} has a result without a date. We cannot use it.", "{marker} ha un risultato senza data. Non possiamo usarlo.", "{marker} 有一个没有日期的结果，我们无法使用。"],
  ai_read: ["The last result of {marker} ({date}) was read by an AI model and you have not confirmed it. The plan rests on it.", "L'ultimo risultato di {marker} ({date}) è stato letto da un modello di AI e non l'hai confermato. Il piano si basa su questo risultato.", "{marker} 的最近一次结果（{date}）由 AI 模型读取，您尚未确认。计划以它为依据。"],
  may_be_ai_read: ["The last result of {marker} ({date}) may have been read by an AI model and you have not confirmed it. The plan rests on it.", "L'ultimo risultato di {marker} ({date}) potrebbe essere stato letto da un modello di AI e non l'hai confermato. Il piano si basa su questo risultato.", "{marker} 的最近一次结果（{date}）可能由 AI 模型读取，您尚未确认。计划以它为依据。"],
  origin_unknown: ["We do not know how the last result of {marker} ({date}) was read, and you have not confirmed it. The plan rests on it.", "Non sappiamo come è stato letto l'ultimo risultato di {marker} ({date}), e non l'hai confermato. Il piano si basa su questo risultato.", "我们不知道 {marker} 的最近一次结果（{date}）是如何读取的，您也尚未确认。计划以它为依据。"],
});

const sentences = texts({
  to_do_now_core: ["Do this test now: you have never measured {marker} (Safety Core).", "Fai ora questo esame: non hai mai misurato {marker} (Safety Core).", "请现在做这项检查：您从未检测过 {marker}（Safety Core）。"],
  to_do_now_declared: ["Do this test now: you have never measured {marker}. In your protocol since {date}.", "Fai ora questo esame: non hai mai misurato {marker}. Nel tuo protocollo dal {date}.", "请现在做这项检查：您从未检测过 {marker}。自 {date} 起列入您的方案。"],
  due: ["Due today.", "Da fare oggi.", "今天到期。"],
  paused: ["Paused with {protocol}.", "In pausa con {protocol}.", "随 {protocol} 暂停。"],
  paused_core: ["Paused: no protocol is active.", "In pausa: nessun protocollo è attivo.", "已暂停：没有进行中的方案。"],
  no_date: ["To measure. We do not know when.", "Da misurare. Non sappiamo quando.", "需要检测。我们不知道何时。"],
  done: ["Measured on {date}.", "Misurato il {date}.", "已于 {date} 检测。"],
});

/** Sentences with a number of days: for one day, and for any other number. Chinese has one form. */
const one = texts({
  overdue_rule: ["{intervention} active for {n} day, {marker} overdue by {overdue}.", "{intervention} in corso da {n} giorno, {marker} in ritardo di {overdue}.", "{intervention} 已进行 {n} 天，{marker} 已逾期 {overdue} 天。"],
  overdue_core: ["{marker} overdue by {n} day (Safety Core).", "{marker} in ritardo di {n} giorno (Safety Core).", "{marker} 已逾期 {n} 天（Safety Core）。"],
  overdue_declared: ["{marker} overdue by {n} day (you declared it as a safety test).", "{marker} in ritardo di {n} giorno (l'hai dichiarato come esame di sicurezza).", "{marker} 已逾期 {n} 天（您将它声明为安全检查）。"],
  to_do_now_rule: ["Do this test now: you have never measured {marker}. {intervention} active for {n} day.", "Fai ora questo esame: non hai mai misurato {marker}. {intervention} in corso da {n} giorno.", "请现在做这项检查：您从未检测过 {marker}。{intervention} 已进行 {n} 天。"],
  late: ["{marker} is {n} day past its planned date.", "{marker}: passato {n} giorno dalla data pianificata.", "{marker} 已超过计划日期 {n} 天。"],
  ahead: ["Due on {date}, in {n} day.", "Previsto il {date}, tra {n} giorno.", "{date} 到期，还有 {n} 天。"],
  interval: ["Interval: {n} day.", "Intervallo: {n} giorno.", "间隔：{n} 天。"],
});
type Counted = keyof typeof one;

const other = texts<Counted>({
  overdue_rule: ["{intervention} active for {n} days, {marker} overdue by {overdue}.", "{intervention} in corso da {n} giorni, {marker} in ritardo di {overdue}.", "{intervention} 已进行 {n} 天，{marker} 已逾期 {overdue} 天。"],
  overdue_core: ["{marker} overdue by {n} days (Safety Core).", "{marker} in ritardo di {n} giorni (Safety Core).", "{marker} 已逾期 {n} 天（Safety Core）。"],
  overdue_declared: ["{marker} overdue by {n} days (you declared it as a safety test).", "{marker} in ritardo di {n} giorni (l'hai dichiarato come esame di sicurezza).", "{marker} 已逾期 {n} 天（您将它声明为安全检查）。"],
  to_do_now_rule: ["Do this test now: you have never measured {marker}. {intervention} active for {n} days.", "Fai ora questo esame: non hai mai misurato {marker}. {intervention} in corso da {n} giorni.", "请现在做这项检查：您从未检测过 {marker}。{intervention} 已进行 {n} 天。"],
  late: ["{marker} is {n} days past its planned date.", "{marker}: passati {n} giorni dalla data pianificata.", "{marker} 已超过计划日期 {n} 天。"],
  ahead: ["Due on {date}, in {n} days.", "Previsto il {date}, tra {n} giorni.", "{date} 到期，还有 {n} 天。"],
  interval: ["Interval: {n} days.", "Intervallo: {n} giorni.", "间隔：{n} 天。"],
});

function pick<K extends string>(table: Record<K, Text>, column: number): Record<K, string> {
  const entries = Object.entries<Text>(table).map(([key, text]) => [key, text[column]]);
  return Object.fromEntries(entries) as Record<K, string>;
}

const words = (lang: Locale, column: number) => ({
  lang,
  ...pick(page, column),
  types: pick(types, column),
  statuses: pick(statuses, column),
  reasons: pick(reasons, column),
  areas: pick(areas, column),
  preparations: pick(preparations, column),
  gaps: pick(gaps, column),
  sentences: pick(sentences, column),
  one: pick(one, column),
  other: pick(other, column),
});

export type PlannerText = ReturnType<typeof words>;
export const plannerStrings: Record<Locale, PlannerText> = { en: words("en", 0), it: words("it", 1), zh: words("zh", 2) };

const notUnderstood = (code: string, t: PlannerText) => fill(t.unknown, { code });

/** The word of a code, or the sentence that says it is not understood. */
export const wordFor = (table: Record<string, string>, code: string, t: PlannerText) =>
  wordOf(table, code, notUnderstood(code, t));

export function countedText(key: Counted, n: number, t: PlannerText, values: Record<string, string | number> = {}): string {
  return fill((n === 1 ? t.one : t.other)[key], { ...values, n });
}

/** The names of some areas, as the language joins them. */
export const areaNames = (codes: string[], t: PlannerText): string =>
  new Intl.ListFormat(t.lang, { type: "conjunction" }).format(codes.map((code) => wordFor(t.areas, code, t)));

type Labelled = Pick<Reason, "code" | "substance" | "as_ingredient" | "intervention"> & { rule?: Reason["rule"] };

/**
 * "You declared it: safety", "Safety rule for Substance C (Product P) · China": the product that holds it in
 * brackets, then the area of the rule.
 */
export function reasonLabel({ code, substance, as_ingredient, intervention, rule }: Labelled, t: PlannerText): string {
  const name = substance?.name ?? "";
  const whole = as_ingredient && intervention ? `${name} (${intervention.name})` : name;
  const label = fill(wordFor(t.reasons, code, t), { substance: whole });
  return rule && code in t.reasons ? `${label} · ${wordFor(t.areas, rule.area, t)}` : label;
}

export function preparationLabel(r: Requirement, t: PlannerText): string {
  const values = { start: r.window_start ?? "", end: r.window_end ?? "", substance: r.substance?.name ?? "" };
  return fill(wordFor(t.preparations, r.kind, t), values);
}

const same = (a: InterventionRef, b: InterventionRef | null) =>
  a.protocol_id === b?.protocol_id && a.position === b.position;

/** "We use the shorter interval" holds only when a rule gives one (Q3527). */
function phaseText(taken: InterventionRef, plan: Plan, t: PlannerText): string {
  const used = plan.items.some((item) => item.reasons.some((r) => same(taken, r.intervention) && r.interval_days !== null));
  return used ? t.gaps.no_phase : t.gaps.no_phase_no_interval;
}

function gapTemplate(gap: Gap, plan: Plan, t: PlannerText): string | undefined {
  const g = t.gaps;
  switch (gap.code) {
    case "missing_profile_field":
      if (gap.profile_field === "date_of_birth") return g.missing_date_of_birth;
      return gap.profile_field === "sex" ? g.missing_sex : undefined;
    case "no_rule_for_substance":
      return gap.as_ingredient ? g.no_rule_for_substance_in : g.no_rule_for_substance;
    case "no_rule_for_person":
      if (!gap.substance) return g.no_rule_for_person_core;
      return gap.as_ingredient ? g.no_rule_for_person_in : g.no_rule_for_person;
    case "rule_contested":
      return gap.substance ? g.rule_contested : g.rule_contested_core;
    case "no_phase":
      return gap.interventions[0] && phaseText(gap.interventions[0], plan, t);
    case "unconfirmed_result":
      if (gap.result?.flag === "ai_read") return g.ai_read;
      return gap.result?.flag === "may_be_ai_read" ? g.may_be_ai_read : g.origin_unknown;
    case "no_safety_rules":
    case "no_safety_core":
    case "not_linked":
    case "no_interval":
    case "unknown_code":
    case "undated_result":
      return g[gap.code];
    default:
      return undefined;
  }
}

export function gapSentence(gap: Gap, plan: Plan, t: PlannerText): string {
  const template = gapTemplate(gap, plan, t);
  if (!template) return notUnderstood(gap.profile_field ? `${gap.code}: ${gap.profile_field}` : gap.code, t);
  const reason = { ...gap, code: gap.reason ?? "", intervention: gap.interventions[0] ?? null };
  return fill(template, {
    substance: gap.substance?.name ?? "",
    name: gap.interventions.map((i) => i.name).join(", "),
    marker: gap.analyte?.name ?? "",
    code: gap.loinc_code ?? "",
    text: gap.review_text ?? "",
    area: gap.area ? wordFor(t.areas, gap.area, t) : "",
    date: gap.result ? formatDate(gap.result.date, t.lang) : "",
    reason: reasonLabel(reason, t),
  });
}

/** The reason that gives the status of the test, with the numbers of the test. */
export const leading = ({ reasons: [first], status, due_on, days_overdue }: Item): Reason => ({
  ...first, status, due_on, days_overdue,
});

function overdueSentence(reason: Reason, marker: string, t: PlannerText): string {
  const { code, days_overdue: overdue, days_active, intervention } = reason;
  if (code === "safety_core") return countedText("overdue_core", overdue, t, { marker });
  if (code === "declared_safety") return countedText("overdue_declared", overdue, t, { marker });
  if (code !== "safety_rule" || !intervention || days_active === null) return notUnderstood(code, t);
  return countedText("overdue_rule", days_active, t, { intervention: intervention.name, marker, overdue });
}

const DECLARED = ["declared_safety", "declared_efficacy", "baseline"];

function toDoNowSentence(reason: Reason, marker: string, t: PlannerText): string {
  const { code, days_active, intervention, start } = reason;
  if (code === "safety_core") return fill(t.sentences.to_do_now_core, { marker });
  if (DECLARED.includes(code)) return fill(t.sentences.to_do_now_declared, { marker, date: formatDate(start, t.lang) });
  if (code !== "safety_rule" || !intervention || days_active === null) return notUnderstood(code, t);
  return countedText("to_do_now_rule", days_active, t, { intervention: intervention.name, marker });
}

/** One sentence for the status of one reason. Every number of days is the one of the API, except "in ‹n› days". */
export function statusSentence(reason: Reason, item: Item, asOf: string, t: PlannerText): string {
  const marker = item.analyte.name;
  const s = t.sentences;
  const { status, due_on } = reason;
  if (status === "overdue") return overdueSentence(reason, marker, t);
  if (status === "to_do_now") return toDoNowSentence(reason, marker, t);
  if (status === "late") return countedText("late", reason.days_overdue, t, { marker });
  if (status === "due") return s.due;
  if ((status === "coming_up" || status === "planned") && due_on) {
    return countedText("ahead", daysBetween(asOf, due_on), t, { date: formatDate(due_on, t.lang) });
  }
  if (status === "paused") return reason.protocol ? fill(s.paused, { protocol: reason.protocol.title }) : s.paused_core;
  if (status === "no_date") return s.no_date;
  if (status === "done" && item.last_result) return fill(s.done, { date: formatDate(item.last_result.date, t.lang) });
  return notUnderstood(status, t);
}
