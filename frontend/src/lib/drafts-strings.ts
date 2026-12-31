// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { Locale } from "@/lib/i18n";

/** English, Italian, Chinese: side by side, so that no text can miss a language. */
type Text = [en: string, it: string, zh: string];
const texts = <K extends string>(table: Record<K, Text>) => table;

const page = texts({
  pasteTitle: ["Paste from your AI", "Incolla dalla tua AI", "粘贴 AI 给你的文字"],
  field: ["Text from your AI", "Testo della tua AI", "AI 给你的文字"],
  check: ["Check the text", "Controlla il testo", "检查文字"],
  empty: ["Paste the text first. Nothing was sent.", "Prima incolla il testo. Niente è stato inviato.", "请先粘贴文字。没有发送任何内容。"],
  invalid: ["The text was not accepted. Nothing was stored.", "Il testo non è stato accettato. Niente è stato conservato.", "这段文字未被接受。没有存储任何内容。"],
  where: ["Where: {place}.", "Dove: {place}.", "位置：{place}。"],
  wholeText: ["the whole text", "tutto il testo", "整段文字"],
  forAi: ["Give this line to your AI and ask for a new text:", "Dai questa riga alla tua AI e chiedi un testo nuovo:", "把这一行发给你的 AI，请它重新给出文字："],
  tooMany: ["You have too many drafts. Discard one below and try again.", "Hai troppe bozze. Scartane una qui sotto e riprova.", "草稿太多。请丢弃下面的一份，然后重试。"],
  stillThere: ["Your text is still in the field: copy it before you leave.", "Il testo è ancora nel campo: copialo prima di uscire.", "文字仍在输入框中：离开前请先复制。"],
  uncertain: ["The answer did not arrive: we do not know if it worked. Load the page again.", "La risposta non è arrivata: non sappiamo se ha funzionato. Ricarica la pagina.", "没有收到答复，不知道是否成功。请重新加载页面。"],
  signIn: ["You are no longer signed in. Nothing was changed.", "Il tuo accesso è scaduto. Niente è cambiato.", "你的登录已失效。没有任何改动。"],
  tooFast: ["Too many requests. Nothing was changed. Try again later.", "Troppe richieste. Niente è cambiato. Riprova più tardi.", "请求太多。没有任何改动。请稍后再试。"],
  refused: ["This did not work. Nothing was changed. Load the page again.", "Non ha funzionato. Niente è cambiato. Ricarica la pagina.", "操作没有成功。没有任何改动。请重新加载页面。"],
  draftsTitle: ["Your drafts", "Le tue bozze", "你的草稿"],
  draftsEmpty: ["You have no drafts.", "Non hai bozze.", "你没有草稿。"],
  draftOf: ["Draft of {date}", "Bozza del {date}", "{date} 的草稿"],
  openUntil: ["Open until {date}.", "Aperta fino al {date}.", "有效期至 {date}。"],
  expiredOn: ["Expired on {date}.", "Scaduta il {date}.", "已于 {date} 过期。"],
  loading: ["Loading…", "Caricamento…", "正在加载…"],
  reviewTitle: ["Check and confirm", "Controlla e conferma", "检查并确认"],
  reviewIntro: ["Compare each line with your report. Only what you save enters your record.", "Confronta ogni riga con il referto. Entra nei tuoi dati solo quello che salvi.", "请将每一行与化验单核对。只有你保存的内容才会进入你的记录。"],
  correct: ["To correct a line, ask your AI in the chat and paste the new text. If you already saved that line, undo the save first: a new text does not replace it.", "Per correggere una riga, chiedi alla tua AI nella chat e incolla il testo nuovo. Se hai già salvato quella riga, prima annulla il salvataggio: un testo nuovo non la sostituisce.", "要修改某一行，请在对话中让 AI 改正，然后粘贴新的文字。如果已经保存了那一行，请先撤销那次保存：新的文字不会替换它。"],
  expired: ["You can no longer save from it. To go on, paste the text again.", "Non puoi più salvarne i dati. Per continuare, incolla di nuovo il testo.", "不能再从中保存。要继续，请重新粘贴文字。"],
  products: ["Products", "Prodotti", "产品"],
  notYet: ["Cannot be saved yet.", "Non si può ancora salvare.", "还不能保存。"],
  notGiven: ["not given", "non indicato", "未提供"],
  yes: ["yes", "sì", "是"],
  no: ["no", "no, non più", "否"],
  match: ["In our catalog", "Nel nostro catalogo", "在我们的目录中"],
  noMatch: ["not found", "non trovato", "未找到"],
  toLookAt: ["To look at", "Da guardare", "需要查看"],
  choose: ["Choose {name}", "Scegli {name}", "选择 {name}"],
  inRecord: ["{name}: in your record", "{name}: nei tuoi dati", "{name}：已在你的记录中"],
  allReports: ["All your lab reports", "Tutti i tuoi referti", "你的所有化验报告"],
  save: ["Save the chosen results ({n})", "Salva i risultati scelti ({n})", "保存所选结果（{n}）"],
  noneChosen: ["Tick a result first. Nothing was sent.", "Prima spunta un risultato. Niente è stato inviato.", "请先勾选一个结果。没有发送任何内容。"],
  blocked: ["Nothing was saved. These results cannot be saved as they are. Untick them:", "Niente è stato salvato. Questi risultati non si possono salvare così. Togli la spunta:", "没有保存任何内容。以下结果目前无法保存。请取消勾选："],
  duplicates: ["Nothing was saved. These results are already there. Untick them, or tick “again anyway”:", "Niente è stato salvato. Questi risultati ci sono già. Togli la spunta, o spunta «salva di nuovo»:", "没有保存任何内容。以下结果已经存在。请取消勾选，或勾选“仍再次保存”："],
  already: ["Already in your record: same day, value and unit.", "Già nei tuoi dati: stesso giorno, valore e unità.", "已在你的记录中：日期、数值和单位都相同。"],
  twin: ["The same as another result you chose.", "Uguale a un altro risultato che hai scelto.", "与你选择的另一个结果相同。"],
  sameDay: ["{name}: for the same day, your record also has {value}.", "{name}: per lo stesso giorno, nei tuoi dati c'è anche {value}.", "{name}：同一天，你的记录中还有 {value}。"],
  state: ["Its state there: {state}.", "Il suo stato lì: {state}.", "它在记录中的状态：{state}。"],
  again: ["Save {name} again anyway", "Salva di nuovo {name}", "仍再次保存 {name}"],
  changed: ["The draft had changed: we loaded it again. Look below at what is saved now.", "La bozza era cambiata: l'abbiamo ricaricata. Guarda qui sotto che cosa è salvato ora.", "草稿已有变化，已重新加载。请在下面查看现在已保存的内容。"],
  undoGone: ["This save is no longer there. We loaded the draft again.", "Questo salvataggio non c'è più. Abbiamo ricaricato la bozza.", "这次保存已不存在。草稿已重新加载。"],
  saved: ["Saved in your record.", "Salvato nei tuoi dati.", "已保存到你的记录。"],
  savedTitle: ["Saved from this draft", "Salvato da questa bozza", "从这份草稿保存的内容"],
  savedOn: ["Saved on {date}. Number of results: {n}.", "Salvato il {date}. Numero di risultati: {n}.", "保存于 {date}。结果数量：{n}。"],
  undoUntil: ["You can undo until {date}.", "Puoi annullare fino al {date}.", "在 {date} 之前可以撤销。"],
  undo: ["Undo this save", "Annulla questo salvataggio", "撤销这次保存"],
  undone: ["Undone: no longer in your record.", "Annullato: non è più nei tuoi dati.", "已撤销：不再在你的记录中。"],
  undoLate: ["Nothing was undone: the 24 hours have passed.", "Niente è stato annullato: sono passate le 24 ore.", "没有撤销：已超过 24 小时。"],
  undoChanged: ["Nothing was undone: a result was changed after you saved it.", "Niente è stato annullato: un risultato è cambiato dopo il salvataggio.", "没有撤销：保存之后有一个结果被更改。"],
  discard: ["Discard this draft", "Scarta questa bozza", "丢弃这份草稿"],
  discardAsk: ["Discard this draft? Results you confirmed stay in your record, but you cannot undo them from here any more.", "Scartare questa bozza? I risultati confermati restano nei tuoi dati, ma da qui non potrai più annullarli.", "要丢弃这份草稿吗？已确认的结果会留在你的记录中，但不能再从这里撤销。"],
  discarded: ["Draft discarded.", "Bozza scartata.", "草稿已丢弃。"],
  notFound: ["This draft is not there.", "Questa bozza non c'è.", "找不到这份草稿。"],
});

/** Words for the codes of the API and for the keys of a block. */
const codes = texts({
  read: ["read by your AI", "letto dalla tua AI", "由 AI 读取"],
  told: ["told by you", "detto da te", "由你告知"],
  unreadable: ["not readable", "non leggibile", "无法辨认"],
  add: ["new", "nuovo", "新增"],
  change: ["changed", "cambiato", "有变化"],
  stop: ["stopped", "smesso", "已停止"],
  sex: ["Sex", "Sesso", "性别"],
  birth_year: ["Year of birth", "Anno di nascita", "出生年份"],
  height: ["Height", "Altezza", "身高"],
  height_unit: ["Unit of height", "Unità dell'altezza", "身高单位"],
  weight: ["Weight", "Peso", "体重"],
  weight_unit: ["Unit of weight", "Unità del peso", "体重单位"],
  action: ["What happened", "Che cosa è successo", "发生了什么"],
  brand: ["Brand", "Marca", "品牌"],
  product: ["Product", "Prodotto", "产品"],
  barcode: ["Barcode", "Codice a barre", "条形码"],
  note: ["Note", "Nota", "备注"],
  amount: ["Amount", "Quantità", "数量"],
  unit: ["Unit", "Unità", "单位"],
  times: ["When", "Quando", "何时"],
  since: ["Since", "Da", "开始于"],
  until: ["Until", "Fino a", "直到"],
  still_taking: ["Still taken", "Lo prendi ancora", "仍在服用"],
  name: ["Name", "Nome", "名称"],
  per: ["Amount refers to", "Quantità riferita a", "数量对应"],
  sample_date: ["Date of the sample", "Data del prelievo", "采样日期"],
  laboratory: ["Laboratory", "Laboratorio", "化验室"],
  value: ["Value", "Valore", "数值"],
  range_as_printed: ["Range printed on the report", "Intervallo stampato sul referto", "报告上印的范围"],
  origin: ["How your AI knows it", "Come lo sa la tua AI", "AI 如何得知"],
  profile: ["About you", "Su di te", "关于你"],
  intakes: ["Product {n}", "Prodotto {n}", "产品 {n}"],
  ingredients: ["Ingredient {n}", "Ingrediente {n}", "成分 {n}"],
  taken: ["How you take it", "Come lo prendi", "服用方式"],
  lab_reports: ["Blood test report {n}", "Referto {n}", "化验报告 {n}"],
  results: ["Result {n}", "Risultato {n}", "结果 {n}"],
  missing: ["What is missing {n}", "Che cosa manca {n}", "缺少的内容 {n}"],
  not_json: ["It is not complete, or has other words around it.", "Non è completo, o ha altre parole intorno.", "文字不完整，或前后有其他内容。"],
  unknown_format: ["It is not a text for biohack.it.", "Non è un testo per biohack.it.", "这不是给 biohack.it 的文字。"],
  too_long: ["This is too long.", "È troppo lungo.", "太长了。"],
  empty: ["There is nothing to check.", "Non c'è niente da controllare.", "没有可检查的内容。"],
  bad_date: ["The date is not written as year-month-day.", "La data non è scritta come anno-mese-giorno.", "日期没有按“年-月-日”书写。"],
  other: ["It is not written as we expect.", "Non è scritto come ci aspettiamo.", "写法与我们预期的不同。"],
  name_missing: ["The name is missing.", "Manca il nome.", "缺少名称。"],
  name_not_matched: ["Our catalog does not know this name.", "Il nostro catalogo non conosce questo nome.", "我们的目录中没有这个名称。"],
  value_missing: ["The value is missing.", "Manca il valore.", "缺少数值。"],
  value_unreadable: ["Your AI could not read the value.", "La tua AI non è riuscita a leggere il valore.", "你的 AI 无法读出这个数值。"],
  unit_missing: ["The unit is missing.", "Manca l'unità.", "缺少单位。"],
  unit_unknown: ["We do not know this unit. It stays as written.", "Non conosciamo questa unità. Resta come è scritta.", "我们不认识这个单位。它会按原样保留。"],
  date_missing: ["The date of the sample is missing.", "Manca la data del prelievo.", "缺少采样日期。"],
  ingredients_missing: ["The ingredients are missing.", "Mancano gli ingredienti.", "缺少成分。"],
  value_not_plain: ["For now only plain numbers such as 4.5 can be saved, without < or commas.", "Per ora si salvano solo numeri semplici come 4.5, senza < o virgole.", "目前只能保存像 4.5 这样的普通数字，不能有 < 或逗号。"],
  date_not_full: ["The day of the sample is missing.", "Manca il giorno del prelievo.", "缺少采样的具体日期。"],
  refused_by_record: ["The rules for lab results refuse it: for example, too many decimals.", "Le regole dei risultati lo rifiutano: per esempio, troppi decimali.", "化验结果的规则不接受它：例如小数位太多。"],
});

function pick<K extends string>(table: Record<K, Text>, column: number): Record<K, string> {
  const entries = Object.entries<Text>(table).map(([key, text]) => [key, text[column]]);
  return Object.fromEntries(entries) as Record<K, string>;
}

const words = (lang: Locale, column: number) => ({ lang, ...pick(page, column), codes: pick(codes, column) });

export type DraftsText = ReturnType<typeof words>;
export const draftsStrings: Record<Locale, DraftsText> = { en: words("en", 0), it: words("it", 1), zh: words("zh", 2) };

/** The words for a code, or `unknown`. */
export function wordOf(table: Record<string, string>, code: string, unknown = code): string {
  return Object.prototype.hasOwnProperty.call(table, code) ? table[code] : unknown;
}

/** `lab_reports[0].results[3].value` as "Blood test report 1, Result 4, Value". */
export function placeInWords(path: string, t: DraftsText): string {
  if (path === "" || path === "block") return t.wholeText;
  const place = (part: string) => {
    const [, name = part, index] = /^(\w+)\[(\d+)\]$/.exec(part) ?? [];
    return wordOf(t.codes, name).replace("{n}", index ? String(Number(index) + 1) : "").trim();
  };
  return path.split(".").map(place).join(", ");
}
