// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { EvidenceLevel, Kind } from "@/lib/catalog";
import type { Locale } from "@/lib/i18n";

export interface CatalogStrings {
  lang: string;
  title: string;
  intro: string;
  search: string;
  searchHint: string;
  searchButton: string;
  all: string;
  categories: string;
  latest: string;
  found: string;
  noMatch: string;
  empty: string;
  loading: string;
  notFound: string;
  throttled: string;
  error: string;
  back: string;
  kinds: Record<Kind, string>;
  levels: Record<EvidenceLevel, string>;
  benefits: string;
  risks: string;
  none: string;
  noneAtLevel: string;
  conflicted: string;
  notCentral: string;
  levelNote: string;
  sourceLine: string;
  aiNote: string;
  original: string;
  otherNames: string;
  ambiguous: string;
  noCompound: string;
  conclusion: string;
  measure: string;
  measureNote: string;
  sections: string;
  studies: string;
  whoCites: string;
  withdrawn: string;
  withdrawnLast: string;
  codes: string;
  noCodes: string;
  codeSource: string;
  codeFetched: string;
  codeProvisional: string;
  codesToday: string;
  history: string;
  historyIntro: string;
  historyLine: string;
  historyCurrent: string;
  historyShown: string;
  historyError: string;
  oldVersion: string;
  openCurrent: string;
  addToProtocol: string;
  addToProtocolNote: string;
  unknownShape: string;
  effectsTitle: string;
  effectsIntro: string;
  markersTitle: string;
  markersIntro: string;
  studyTitle: string;
  studyIntro: string;
  openStudy: string;
  reviewed: string;
  sourceText: string;
  side: string;
  level: string;
  any: string;
  previous: string;
  next: string;
  pageOf: string;
  why: string;
  range: string;
  linksLabel: string;
}

const en: CatalogStrings = {
  lang: "en",
  title: "Evidence catalog",
  intro: "What is known about each intervention: benefits, risks, what to measure, and the studies behind it.",
  search: "Search by name",
  searchHint: "For example a substance, a brand name or a practice.",
  searchButton: "Search",
  all: "All entries",
  categories: "Categories",
  latest: "Latest changes",
  found: "{n} found",
  noMatch: "Nothing has this name.",
  empty: "The catalog has not been loaded yet.",
  loading: "Loading…",
  notFound: "This page of the catalog does not exist.",
  throttled: "Too many requests. Wait a minute and try again.",
  error: "The catalog could not be read. Try again.",
  back: "Back to the catalog",
  kinds: {
    substance: "Substance",
    combination: "Combination",
    practice: "Practice",
    procedure: "Procedure",
    avoidance: "Something to avoid",
    comparison: "Comparison",
    unknown: "Kind not stated",
  },
  levels: { high: "High", medium: "Medium", low: "Low", speculative: "Speculative" },
  benefits: "Benefits",
  risks: "Risks",
  none: "none",
  noneAtLevel: "Nothing at this level.",
  conflicted: "Studies disagree",
  notCentral: "Not central to: {goal}",
  levelNote: "The levels say how strong the evidence is. They are given by {source}.",
  sourceLine: "Evidence review by {source} ({publisher}), {licence}, reviewed on {date}.",
  aiNote: "Written with AI by the source. Not medical advice.",
  original: "Open the original",
  otherNames: "Also called",
  ambiguous: "can also mean something else",
  noCompound: "No single compound",
  conclusion: "Conclusion",
  measure: "What to measure",
  measureNote: "This is what the review suggests to measure. It is not a safety rule of this site.",
  sections: "The full review",
  studies: "Studies cited",
  whoCites: "Who else cites it",
  withdrawn: "{source} no longer publishes this review.",
  withdrawnLast: "This is the last version we hold.",
  codes: "Codes",
  noCodes: "No code is stored for this entry.",
  codeSource: "Source",
  codeFetched: "Taken on {date}",
  codeProvisional: "Provisional: not yet confirmed by a reviewer.",
  codesToday: "These are the codes stored today, not those of the day of this old version.",
  history: "History",
  historyIntro: "Every version of this review that we stored, newest first. Dates of the text are given by the source.",
  historyLine: "Version {n}: text of {date}, stored here on {loaded}",
  historyCurrent: "current version",
  historyShown: "shown on this page",
  historyError: "The list of versions could not be read. Try again later.",
  oldVersion: "This is an old version of this review, of {date}.",
  openCurrent: "Open the current version",
  addToProtocol: "Add to a protocol",
  addToProtocolNote: "Opens a new draft with only this name. You need to be signed in. Nothing is saved until you create the draft.",
  unknownShape: "This review has a different structure, so it is shown whole.",
  effectsTitle: "Benefits and risks",
  effectsIntro: "Search an effect to see which interventions report it, and how strong the evidence is.",
  markersTitle: "What to measure",
  markersIntro: "Search a test to see which interventions name it, and why. These are not safety rules.",
  studyTitle: "Study",
  studyIntro: "Entries of the catalog that cite this study.",
  openStudy: "Open the study",
  reviewed: "Reviewed on {date}",
  sourceText: "Texts are in the language of the source.",
  side: "Show",
  level: "Evidence level",
  any: "All",
  previous: "Previous page",
  next: "Next page",
  pageOf: "Page {page} of {pages}",
  why: "Why",
  range: "Range written by the source",
  linksLabel: "Browse the catalog",
};

const it: CatalogStrings = {
  lang: "it",
  title: "Catalogo delle evidenze",
  intro: "Che cosa si sa di ogni intervento: benefici, rischi, che cosa misurare e gli studi che lo sostengono.",
  search: "Cerca per nome",
  searchHint: "Per esempio una sostanza, una marca o una pratica.",
  searchButton: "Cerca",
  all: "Tutte le voci",
  categories: "Categorie",
  latest: "Ultime modifiche",
  found: "{n} risultati",
  noMatch: "Nessuna voce ha questo nome.",
  empty: "Il catalogo non è ancora stato caricato.",
  loading: "Caricamento…",
  notFound: "Questa pagina del catalogo non esiste.",
  throttled: "Troppe richieste. Aspetta un minuto e riprova.",
  error: "Non è stato possibile leggere il catalogo. Riprova.",
  back: "Torna al catalogo",
  kinds: {
    substance: "Sostanza",
    combination: "Combinazione",
    practice: "Pratica",
    procedure: "Procedura",
    avoidance: "Da evitare",
    comparison: "Confronto",
    unknown: "Tipo non indicato",
  },
  levels: { high: "Alto", medium: "Medio", low: "Basso", speculative: "Ipotetico" },
  benefits: "Benefici",
  risks: "Rischi",
  none: "nessuno",
  noneAtLevel: "Niente a questo livello.",
  conflicted: "Gli studi non concordano",
  notCentral: "Non centrale per: {goal}",
  levelNote: "I livelli dicono quanto sono solide le prove. Li assegna {source}.",
  sourceLine: "Revisione delle evidenze di {source} ({publisher}), {licence}, rivista il {date}.",
  aiNote: "Scritta dalla fonte con l'AI. Non è un consiglio medico.",
  original: "Apri l'originale",
  otherNames: "Altri nomi",
  ambiguous: "può indicare anche altro",
  noCompound: "Nessun composto singolo",
  conclusion: "Conclusione",
  measure: "Che cosa misurare",
  measureNote: "È quello che la revisione suggerisce di misurare. Non è una regola di sicurezza di questo sito.",
  sections: "La revisione completa",
  studies: "Studi citati",
  whoCites: "Chi altro lo cita",
  withdrawn: "{source} non pubblica più questa revisione.",
  withdrawnLast: "Questa è l'ultima versione che abbiamo.",
  codes: "Codici",
  noCodes: "Nessun codice è memorizzato per questa voce.",
  codeSource: "Fonte",
  codeFetched: "Preso il {date}",
  codeProvisional: "Provvisorio: non ancora confermato da un revisore.",
  codesToday: "Questi sono i codici memorizzati oggi, non quelli del giorno di questa vecchia versione.",
  history: "Storia",
  historyIntro: "Tutte le versioni di questa revisione che abbiamo memorizzato, dalla più recente. Le date del testo sono indicate dalla fonte.",
  historyLine: "Versione {n}: testo del {date}, memorizzata qui il {loaded}",
  historyCurrent: "versione attuale",
  historyShown: "mostrata in questa pagina",
  historyError: "Non è stato possibile leggere l'elenco delle versioni. Riprova più tardi.",
  oldVersion: "Questa è una vecchia versione di questa revisione, del {date}.",
  openCurrent: "Apri la versione attuale",
  addToProtocol: "Aggiungi a un protocollo",
  addToProtocolNote: "Apre una nuova bozza con solo questo nome. Devi aver effettuato l'accesso. Niente viene salvato finché non crei la bozza.",
  unknownShape: "Questa revisione ha una struttura diversa, quindi è mostrata per intero.",
  effectsTitle: "Benefici e rischi",
  effectsIntro: "Cerca un effetto per vedere quali interventi lo riportano e quanto sono solide le prove. I testi sono in inglese.",
  markersTitle: "Che cosa misurare",
  markersIntro: "Cerca un esame per vedere quali interventi lo nominano e perché. Non sono regole di sicurezza. I testi sono in inglese.",
  studyTitle: "Studio",
  studyIntro: "Voci del catalogo che citano questo studio.",
  openStudy: "Apri lo studio",
  reviewed: "Rivista il {date}",
  sourceText: "I testi sono nella lingua della fonte (inglese).",
  side: "Mostra",
  level: "Solidità delle prove",
  any: "Tutti",
  previous: "Pagina precedente",
  next: "Pagina successiva",
  pageOf: "Pagina {page} di {pages}",
  why: "Perché",
  range: "Intervallo scritto dalla fonte",
  linksLabel: "Esplora il catalogo",
};

const zh: CatalogStrings = {
  lang: "zh",
  title: "证据目录",
  intro: "关于每项干预措施的已知信息：益处、风险、应测量的项目以及背后的研究。",
  search: "按名称搜索",
  searchHint: "例如物质、品牌名称或某种做法。",
  searchButton: "搜索",
  all: "所有条目",
  categories: "类别",
  latest: "最近更改",
  found: "找到 {n} 项",
  noMatch: "没有条目使用此名称。",
  empty: "目录尚未加载。",
  loading: "正在加载…",
  notFound: "目录中没有此页面。",
  throttled: "请求过多。请等待一分钟后重试。",
  error: "无法读取目录。请重试。",
  back: "返回目录",
  kinds: {
    substance: "物质",
    combination: "组合",
    practice: "做法",
    procedure: "医疗操作",
    avoidance: "应避免的事物",
    comparison: "比较",
    unknown: "未注明类型",
  },
  levels: { high: "高", medium: "中", low: "低", speculative: "推测性" },
  benefits: "益处",
  risks: "风险",
  none: "无",
  noneAtLevel: "此级别没有内容。",
  conflicted: "研究结果不一致",
  notCentral: "并非以下目标的核心：{goal}",
  levelNote: "级别表示证据的强度，由 {source} 给出。",
  sourceLine: "证据综述来自 {source}（{publisher}），{licence}，审阅于 {date}。",
  aiNote: "由来源方借助 AI 撰写。不构成医疗建议。",
  original: "打开原文",
  otherNames: "其他名称",
  ambiguous: "也可能指其他事物",
  noCompound: "没有单一化合物",
  conclusion: "结论",
  measure: "应测量的项目",
  measureNote: "这是综述建议测量的内容，不是本站的安全规则。",
  sections: "完整综述",
  studies: "引用的研究",
  whoCites: "还有谁引用了它",
  withdrawn: "{source} 已不再发布此综述。",
  withdrawnLast: "这是我们保存的最后一个版本。",
  codes: "代码",
  noCodes: "没有为此条目存储代码。",
  codeSource: "来源",
  codeFetched: "获取于 {date}",
  codeProvisional: "暂定：尚未经审阅者确认。",
  codesToday: "这些是今天存储的代码，而不是此旧版本当时的代码。",
  history: "历史",
  historyIntro: "我们存储的此综述的所有版本，最新的在前。文本日期由来源给出。",
  historyLine: "版本 {n}：文本日期 {date}，本站存储于 {loaded}",
  historyCurrent: "当前版本",
  historyShown: "本页显示的版本",
  historyError: "无法读取版本列表。请稍后重试。",
  oldVersion: "这是此综述的旧版本，日期为 {date}。",
  openCurrent: "打开当前版本",
  addToProtocol: "添加到方案",
  addToProtocolNote: "打开一份只包含此名称的新草稿。您需要先登录。在您创建草稿之前，不会保存任何内容。",
  unknownShape: "此综述的结构不同，因此完整显示。",
  effectsTitle: "益处和风险",
  effectsIntro: "搜索一种效果，查看哪些干预措施提到它，以及证据有多强。文本为英文。",
  markersTitle: "应测量的项目",
  markersIntro: "搜索一项检查，查看哪些干预措施提到它以及原因。这些不是安全规则。文本为英文。",
  studyTitle: "研究",
  studyIntro: "目录中引用此研究的条目。",
  openStudy: "打开研究",
  reviewed: "审阅于 {date}",
  sourceText: "文本使用来源的语言（英文）。",
  side: "显示",
  level: "证据强度",
  any: "全部",
  previous: "上一页",
  next: "下一页",
  pageOf: "第 {page} 页，共 {pages} 页",
  why: "原因",
  range: "来源写明的范围",
  linksLabel: "浏览目录",
};

export const catalogStrings: Record<Locale, CatalogStrings> = { en, it, zh };

export function fill(text: string, values: Record<string, string | number>): string {
  return text.replace(/\{(\w+)\}/g, (whole, key: string) => String(values[key] ?? whole));
}
