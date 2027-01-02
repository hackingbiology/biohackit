// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { Locale } from "@/lib/i18n";

/** English, Italian, Chinese: side by side, so that no text can miss a language. */
type Text = [en: string, it: string, zh: string];
const texts = <K extends string>(table: Record<K, Text>) => table;

const page = texts({
  title: ["About me", "Su di me", "关于我"],
  intro: ["You can leave any field empty. What you do not give stays unknown: we do not guess it.", "Puoi lasciare vuoto ogni campo. Quello che non indichi resta sconosciuto: non lo indoviniamo.", "每一项都可以留空。你没有填写的内容会保持未知，我们不会猜测。"],
  notDemo: ["During the trial, only you can see what you write here.", "Durante la prova, solo tu vedi quello che scrivi qui.", "试用期间，只有你能看到你在这里填写的内容。"],
  demo: ["This is a demo: everybody shares these accounts. Do not write your own data here. The example data come back when the demo is loaded again.", "Questa è una demo: tutti usano gli stessi account. Non scrivere qui i tuoi dati. I dati di esempio tornano quando la demo viene ricaricata.", "这是演示网站：所有人共用这些账号。请不要在这里填写你自己的数据。演示重新加载后，示例数据会恢复。"],
  unknown: ["We could not check if this is a demo site, where everybody shares the accounts. If it is, do not write your own data here.", "Non siamo riusciti a controllare se questo è un sito demo, dove tutti usano gli stessi account. Se lo è, non scrivere qui i tuoi dati.", "我们无法确认这是不是演示网站。演示网站的账号由所有人共用。如果是，请不要在这里填写你自己的数据。"],
  loading: ["Loading…", "Caricamento…", "正在加载…"],
  loadFailed: ["We could not load your data.", "Non siamo riusciti a caricare i tuoi dati.", "无法加载你的数据。"],
  retry: ["Try again", "Riprova", "重试"],
  nothingGiven: ["You have not given anything yet.", "Non hai ancora indicato niente.", "你还没有填写任何内容。"],
  birth: ["Date of birth", "Data di nascita", "出生日期"],
  birthWhy: ["Gives your age. Some ranges and some rules of the test plan are for an age group.", "Serve a calcolare la tua età. Alcuni intervalli e alcune regole del piano dei test valgono per una fascia di età.", "用于计算你的年龄。部分参考范围和检测计划中的部分规则只适用于某个年龄段。"],
  sex: ["Sex", "Sesso", "性别"],
  sexWhy: ["Some ranges and some rules of the test plan are only for women or only for men. They are used only if you choose Female or Male.", "Alcuni intervalli e alcune regole del piano dei test valgono solo per le donne o solo per gli uomini. Si usano solo se scegli Femmina o Maschio.", "部分参考范围和检测计划中的部分规则只适用于女性或只适用于男性。只有选择“女”或“男”时才会使用它们。"],
  height: ["Height in centimetres", "Altezza in centimetri", "身高（厘米）"],
  heightWhy: ["An estimate of the energy you use needs it. The site does not calculate one yet. No range and no rule uses your height.", "Serve per una stima dell'energia che consumi. Il sito non la calcola ancora. Nessun intervallo e nessuna regola usa la tua altezza.", "估算你的能量消耗时需要它。网站目前还不计算。没有任何参考范围或规则使用你的身高。"],
  save: ["Save", "Salva", "保存"],
  saving: ["Saving…", "Salvataggio…", "正在保存…"],
  saved: ["Saved.", "Salvato.", "已保存。"],
  unchanged: ["Nothing to save: no field was changed.", "Niente da salvare: nessun campo è cambiato.", "没有需要保存的内容：没有任何改动。"],
  signIn: ["You are no longer signed in. Nothing was changed.", "Il tuo accesso è scaduto. Niente è cambiato.", "你的登录已失效。没有任何改动。"],
  signInLink: ["Sign in", "Accedi", "登录"],
  tooFast: ["Too many requests. Nothing was changed. Try again later.", "Troppe richieste. Niente è cambiato. Riprova più tardi.", "请求太多。没有任何改动。请稍后再试。"],
  refused: ["This did not work. Nothing was changed. Load the page again.", "Non ha funzionato. Niente è cambiato. Ricarica la pagina.", "操作没有成功。没有任何改动。请重新加载页面。"],
  uncertain: ["The answer did not arrive: we do not know if it was saved. You can press Save again.", "La risposta non è arrivata: non sappiamo se è stato salvato. Puoi premere di nuovo Salva.", "没有收到答复，不知道是否已保存。你可以再次点击“保存”。"],
});

/** By value of the list; the empty one is "not given". */
const sexes = texts({
  "": ["Not given", "Non indicato", "未填写"],
  F: ["Female", "Femmina", "女"],
  M: ["Male", "Maschio", "男"],
  I: ["Intersex", "Intersessuale", "间性"],
  X: ["Other", "Altro", "其他"],
  N: ["Prefer not to say", "Preferisco non dirlo", "不愿透露"],
});

const refusals = texts({
  date_invalid: ["Not saved. This is not a complete date that exists.", "Non salvato. Questa non è una data completa che esiste.", "未保存。这不是一个完整且存在的日期。"],
  date_in_future: ["Not saved. This date is in the future.", "Non salvato. Questa data è nel futuro.", "未保存。这个日期在将来。"],
  sex_unknown: ["Not saved. Choose one of the answers in the list.", "Non salvato. Scegli una delle risposte dell'elenco.", "未保存。请从列表中选择一项。"],
  height_invalid: ["Not saved. Write a number greater than zero, for example 170.", "Non salvato. Scrivi un numero maggiore di zero, per esempio 170.", "未保存。请填写大于零的数字，例如 170。"],
  height_does_not_fit: ["Not saved. Write at most four digits, and one more after the point.", "Non salvato. Scrivi al massimo quattro cifre, e una dopo la virgola.", "未保存。小数点前最多四位，小数点后最多一位。"],
});

function pick<K extends string>(table: Record<K, Text>, column: number): Record<K, string> {
  const entries = Object.entries<Text>(table).map(([key, text]) => [key, text[column]]);
  return Object.fromEntries(entries) as Record<K, string>;
}

const words = (lang: Locale, column: number) => ({
  lang,
  ...pick(page, column),
  sexes: pick(sexes, column),
  refusals: pick(refusals, column),
});

export type AboutText = ReturnType<typeof words>;
export const aboutStrings: Record<Locale, AboutText> = { en: words("en", 0), it: words("it", 1), zh: words("zh", 2) };
