// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html

import {
  aiSurfacesIt,
  architectureIt,
  userGuideIt,
  changelogIt,
  apiReferenceIt,
  labImportIt,
  labGetbasedIt,
  labIt,
  todayIt,
  intakesIt,
  settingsIt,
  navIt,
  nutritionIt,
  exerciseIt,
  installIt,
  protocolIt,
  libraryIt,
  substanceIt,
  reviewIt,
  moreIt,
  therapiesIt,
  productsIt,
  checkIt,
  markerIt,
  dashboardIt,
} from "@/lib/i18n-it";
import {
  aiSurfacesZh,
  architectureZh,
  userGuideZh,
  changelogZh,
  apiReferenceZh,
  labImportZh,
  labGetbasedZh,
  labZh,
  todayZh,
  intakesZh,
  settingsZh,
  navZh,
  nutritionZh,
  exerciseZh,
  installZh,
  protocolZh,
  libraryZh,
  substanceZh,
  reviewZh,
  moreZh,
  therapiesZh,
  productsZh,
  checkZh,
  markerZh,
  dashboardZh,
} from "@/lib/i18n-zh";

export type Locale = "en" | "it" | "zh";

export interface SignInStrings {
  title: string;
  intro: string;
  continueWith: string;
  passkey: string;
  or: string;
  email: string;
  sendCode: string;
  sending: string;
  codeSent: string;
  code: string;
  confirm: string;
  error: string;
  codeError: string;
  passkeyError: string;
}

export const signInStrings: Record<Locale, SignInStrings> = {
  en: {
    title: "Sign in or create your account",
    intro: "One step: use an account you already have, or get a code by email.",
    continueWith: "Continue with",
    passkey: "Use a passkey",
    or: "or",
    email: "Email",
    sendCode: "Email me a code",
    sending: "Sending…",
    codeSent: "We sent a code to your email. Enter it below.",
    code: "Code",
    confirm: "Confirm",
    error: "Something went wrong. Please try again.",
    codeError: "That code did not work. Check it and try again.",
    passkeyError: "Passkey sign-in did not complete.",
  },
  it: {
    title: "Accedi o crea il tuo account",
    intro:
      "Un solo passaggio: usa un account che hai già, oppure ricevi un codice via email.",
    continueWith: "Continua con",
    passkey: "Usa una passkey",
    or: "oppure",
    email: "Email",
    sendCode: "Inviami un codice",
    sending: "Invio…",
    codeSent: "Ti abbiamo inviato un codice via email. Inseriscilo qui sotto.",
    code: "Codice",
    confirm: "Conferma",
    error: "Qualcosa è andato storto. Riprova.",
    codeError: "Codice non valido. Controllalo e riprova.",
    passkeyError: "Accesso con passkey non completato.",
  },
  zh: {
    title: "登录或创建账户",
    intro: "只需一步：使用已有账户，或通过邮箱获取验证码。",
    continueWith: "使用以下方式继续",
    passkey: "使用通行密钥",
    or: "或",
    email: "邮箱",
    sendCode: "发送验证码",
    sending: "发送中…",
    codeSent: "验证码已发送至您的邮箱，请在下方输入。",
    code: "验证码",
    confirm: "确认",
    error: "出错了，请重试。",
    codeError: "验证码无效，请检查后重试。",
    passkeyError: "通行密钥登录未完成。",
  },
};

export interface DemoStrings {
  banner: string;
  title: string;
  intro: string;
  choose: string;
  username: string;
  password: string;
  signIn: string;
  error: string;
  signUpClosed: string;
}

export const demoStrings: Record<Locale, DemoStrings> = {
  en: {
    banner:
      "Demo: the data on this site are examples, not real measurements and not medical advice.",
    title: "Try the demo",
    intro: "Choose an example user to fill the sign-in form.",
    choose: "Use this user",
    username: "Username",
    password: "Password",
    signIn: "Sign in",
    error: "Sign-in did not work. Please try again.",
    signUpClosed: "Sign-up is closed on the demo.",
  },
  it: {
    banner:
      "Demo: i dati di questo sito sono esempi, non misurazioni reali e non sono un consiglio medico.",
    title: "Prova la demo",
    intro: "Scegli un utente di esempio per compilare il modulo di accesso.",
    choose: "Usa questo utente",
    username: "Nome utente",
    password: "Password",
    signIn: "Accedi",
    error: "Accesso non riuscito. Riprova.",
    signUpClosed: "La registrazione è chiusa nella demo.",
  },
  zh: {
    banner: "演示：本站数据仅为示例，不是真实测量值，也不构成医疗建议。",
    title: "试用演示",
    intro: "选择一个示例用户来填写登录表单。",
    choose: "使用此用户",
    username: "用户名",
    password: "密码",
    signIn: "登录",
    error: "登录失败，请重试。",
    signUpClosed: "演示版已关闭注册。",
  },
};

export interface UsernameStrings {
  title: string;
  intro: string;
  label: string;
  hint: string;
  save: string;
  saving: string;
  problems: Record<
    "empty" | "email" | "length" | "characters" | "taken" | "unknown",
    string
  >;
}

export const usernameStrings: Record<Locale, UsernameStrings> = {
  en: {
    title: "Choose your username",
    intro:
      "Other people see this name, not your e-mail address. You can change it later.",
    label: "Username",
    hint: "3 to 30 letters, digits, dots, underscores or hyphens.",
    save: "Continue",
    saving: "Saving…",
    problems: {
      empty: "Please enter a username.",
      email: "A username cannot be an e-mail address.",
      length: "A username has 3 to 30 characters.",
      characters:
        "Use only letters, digits, dots, underscores and hyphens, starting with a letter or digit.",
      taken: "This username is taken. Please choose another one.",
      unknown: "The username could not be saved. Please try again.",
    },
  },
  it: {
    title: "Scegli il tuo nome utente",
    intro:
      "Gli altri vedono questo nome, non il tuo indirizzo e-mail. Potrai cambiarlo più tardi.",
    label: "Nome utente",
    hint: "Da 3 a 30 lettere, cifre, punti, trattini bassi o trattini.",
    save: "Continua",
    saving: "Salvataggio…",
    problems: {
      empty: "Inserisci un nome utente.",
      email: "Un nome utente non può essere un indirizzo e-mail.",
      length: "Un nome utente ha da 3 a 30 caratteri.",
      characters:
        "Usa solo lettere, cifre, punti, trattini bassi e trattini, iniziando con una lettera o una cifra.",
      taken: "Questo nome utente è già in uso. Scegline un altro.",
      unknown: "Impossibile salvare il nome utente. Riprova.",
    },
  },
  zh: {
    title: "选择您的用户名",
    intro: "其他人看到的是这个名称，而不是您的邮箱地址。您以后可以修改。",
    label: "用户名",
    hint: "3 到 30 个字母、数字、点、下划线或连字符。",
    save: "继续",
    saving: "正在保存…",
    problems: {
      empty: "请输入用户名。",
      email: "用户名不能是邮箱地址。",
      length: "用户名为 3 到 30 个字符。",
      characters: "只能使用字母、数字、点、下划线和连字符，且以字母或数字开头。",
      taken: "该用户名已被占用，请选择其他名称。",
      unknown: "无法保存用户名，请重试。",
    },
  },
};

export interface EcosystemStrings {
  title: string;
  intro: string;
  scanHeading: string;
  name: string;
  licence: string;
  agpl: string;
  decision: string;
  verified: string;
  provisional: string;
  licenceNote: string;
  giveBackHeading: string;
  giveBackIntro: string;
  approval: string;
  upstream: string;
  contribution: string;
  status: string;
  date: string;
  tableRegion: string;
  noEntries: string;
  link: string;
  back: string;
}

export const ecosystemStrings: Record<Locale, EcosystemStrings> = {
  en: {
    title: "Ecosystem",
    intro:
      "biohack.it reuses open-source projects, standards and datasets instead of rebuilding them. This page lists what we looked at, the licence, and what we decided. Where a fact could not be checked, it says unknown.",
    scanHeading: "What we build on",
    name: "Project",
    licence: "Licence",
    agpl: "AGPL-compatible",
    decision: "Decision",
    verified: "Verified",
    provisional: "Provisional",
    licenceNote: "Licence note",
    giveBackHeading: "What we give back",
    giveBackIntro:
      "Ideas for helping the projects we use. They are only proposals.",
    approval: "Nothing is posted upstream without the owner's approval.",
    upstream: "Upstream project",
    contribution: "Proposed contribution",
    status: "Status",
    date: "Date",
    tableRegion: "Scrollable table",
    noEntries: "This document has no catalogue entries.",
    link: "Link",
    back: "Back to home",
  },
  it: {
    title: "Ecosistema",
    intro:
      "biohack.it riusa progetti open source, standard e dataset invece di rifarli da zero. Questa pagina elenca cosa abbiamo valutato, la licenza e la decisione presa. Dove un dato non è stato verificato, c'è scritto unknown.",
    scanHeading: "Su cosa costruiamo",
    name: "Progetto",
    licence: "Licenza",
    agpl: "Compatibile con AGPL",
    decision: "Decisione",
    verified: "Verificato",
    provisional: "Provvisorio",
    licenceNote: "Nota sulla licenza",
    giveBackHeading: "Cosa restituiamo",
    giveBackIntro:
      "Idee per aiutare i progetti che usiamo. Sono solo proposte.",
    approval:
      "Nulla viene pubblicato presso i progetti originali senza l'approvazione del titolare.",
    upstream: "Progetto originale",
    contribution: "Contributo proposto",
    status: "Stato",
    date: "Data",
    tableRegion: "Tabella scorrevole",
    noEntries: "Questo documento non contiene voci di catalogo.",
    link: "Link",
    back: "Torna alla home",
  },
  zh: {
    title: "生态系统",
    intro:
      "biohack.it 复用开源项目、标准和数据集，而不是重新开发。本页列出我们评估过的项目、许可证和决定。无法核实的信息标为 unknown。",
    scanHeading: "我们基于什么构建",
    name: "项目",
    licence: "许可证",
    agpl: "与 AGPL 兼容",
    decision: "决定",
    verified: "核实依据",
    provisional: "暂定",
    licenceNote: "许可证说明",
    giveBackHeading: "我们回馈什么",
    giveBackIntro: "帮助我们所用项目的想法，仅为提议。",
    approval: "未经所有者批准，不会向上游发布任何内容。",
    upstream: "上游项目",
    contribution: "拟议贡献",
    status: "状态",
    date: "日期",
    tableRegion: "可滚动表格",
    noEntries: "本文档没有目录条目。",
    link: "链接",
    back: "返回首页",
  },
};

export interface AiSurfacesStrings {
  title: string;
  intro: string;
  aiCaption: string;
  deterministicCaption: string;
  surface: string;
  kind: string;
  where: string;
  status: string;
  tableRegion: string;
  docsIndex: string;
  back: string;
  kindLabels: Record<string, string>;
  statusLabels: Record<string, string>;
}

const aiSurfacesEn: AiSurfacesStrings = {
  title: "What is AI, what is not",
  intro:
    "Computed values such as safety thresholds, indexes, percentiles, trends and schedules come from deterministic code that gives the same result for the same input. AI writes explanations and evidence reviews, and reads a lab report only when its format is not yet known, with you confirming the values.",
  aiCaption: "Where AI is used",
  deterministicCaption: "Computed by code, not AI",
  surface: "Surface",
  kind: "AI or deterministic",
  where: "Where in the code or spec",
  status: "Status",
  tableRegion: "Scrollable table",
  docsIndex: "Documentation",
  back: "Back to documentation",
  kindLabels: { AI: "AI", deterministic: "Computed by code (not AI)" },
  statusLabels: { implemented: "Built", specified: "Planned, not built yet" },
};

export const aiSurfacesStrings: Record<Locale, AiSurfacesStrings> = {
  en: aiSurfacesEn,
  it: aiSurfacesIt,
  zh: aiSurfacesZh,
};

export interface ArchitectureStrings {
  title: string;
  intro: string;
  builtCaption: string;
  specifiedCaption: string;
  component: string;
  layer: string;
  path: string;
  purpose: string;
  requirement: string;
  tableRegion: string;
  back: string;
  layerLabels: Record<string, string>;
}

const architectureEn: ArchitectureStrings = {
  title: "Architecture",
  intro:
    "What the platform is made of today, with the file or folder of each part, and what is specified but not built yet. Every built part points to something that exists in the repository.",
  builtCaption: "Built components",
  specifiedCaption: "Specified, not yet built",
  component: "Component",
  layer: "Layer",
  path: "Where in the repository",
  purpose: "Purpose",
  requirement: "Requirement that specifies it",
  tableRegion: "Scrollable table",
  back: "Back to documentation",
  layerLabels: {
    backend: "Backend",
    frontend: "Frontend",
    deployment: "Deployment",
    process: "Development process",
  },
};

export const architectureStrings: Record<Locale, ArchitectureStrings> = {
  en: architectureEn,
  it: architectureIt,
  zh: architectureZh,
};

export interface UserGuideStrings {
  title: string;
  intro: string;
  stepsCaption: string;
  signinCaption: string;
  laterCaption: string;
  laterNote: string;
  step: string;
  action: string;
  route: string;
  method: string;
  availability: string;
  source: string;
  feature: string;
  requirement: string;
  tableRegion: string;
  back: string;
}

const userGuideEn: UserGuideStrings = {
  title: "User guide",
  intro:
    "How to use biohack.it today. This guide describes only what is built. Features that are planned come last, in their own list.",
  stepsCaption: "Steps you can take today",
  signinCaption: "Ways to sign in",
  laterCaption: "Coming later",
  laterNote: "These features are specified but not built. Do not look for them yet.",
  step: "Step",
  action: "What you do",
  route: "Page in the code",
  method: "Method",
  availability: "When it is available",
  source: "Where in the code",
  feature: "Feature",
  requirement: "Requirement that specifies it",
  tableRegion: "Scrollable table",
  back: "Back to documentation",
};

export const userGuideStrings: Record<Locale, UserGuideStrings> = {
  en: userGuideEn,
  it: userGuideIt,
  zh: userGuideZh,
};

export interface ChangelogStrings {
  title: string;
  intro: string;
  caption: string;
  summary: string;
  change: string;
  commit: string;
  tableRegion: string;
  back: string;
}

const changelogEn: ChangelogStrings = {
  title: "Changelog",
  intro:
    "What changed on biohack.it, newest day first. Each line names the project change it belongs to and the commit that delivered it.",
  caption: "Changes made on",
  summary: "What changed",
  change: "Project change",
  commit: "Commit",
  tableRegion: "Scrollable table",
  back: "Back to documentation",
};

export const changelogStrings: Record<Locale, ChangelogStrings> = {
  en: changelogEn,
  it: changelogIt,
  zh: changelogZh,
};

export interface ApiReferenceStrings {
  title: string;
  intro: string;
  overviewCaption: string;
  method: string;
  path: string;
  tableRegion: string;
  back: string;
}

const apiReferenceEn: ApiReferenceStrings = {
  title: "API reference",
  intro:
    "Every route of the biohack.it API under /api/, with the methods it accepts. The text comes from the API documents in the repository and is checked against the real routes.",
  overviewCaption: "All endpoints",
  method: "Method",
  path: "Path",
  tableRegion: "Scrollable table",
  back: "Back to documentation",
};

export const apiReferenceStrings: Record<Locale, ApiReferenceStrings> = {
  en: apiReferenceEn,
  it: apiReferenceIt,
  zh: apiReferenceZh,
};

export interface LabImportStrings {
  title: string;
  intro: string;
  headerHelp: string;
  fileLabel: string;
  check: string;
  checking: string;
  tableCaption: string;
  colRow: string;
  colLoinc: string;
  colValue: string;
  colUnit: string;
  colStatus: string;
  colReason: string;
  colRange: string;
  rangeWithin: string;
  rangeOutside: string;
  rangeNotChecked: string;
  rangeFlagNote: string;
  rangeSource: string;
  savedLock: string;
  recognised: string;
  notRecognised: string;
  inferred: string;
  summary: string;
  save: string;
  saving: string;
  saveBlocked: string;
  noFile: string;
  savedTitle: string;
  savedBody: string;
  originalKept: string;
  originalNotKept: string;
  undo: string;
  undoConfirm: string;
  undone: string;
  signIn: string;
  signInLink: string;
  genericError: string;
  confirmRefused: string;
  tableRegion: string;
  undoFailed: string;
}

const labImportEn: LabImportStrings = {
  title: "Import lab results (CSV)",
  intro:
    "Choose a CSV file, check it, and save it only when every row is recognised. Nothing is stored until you save, and you can undo a saved import.",
  headerHelp:
    "The first line must be: loinc_code,value,unit. Optional columns after that: collected_at, reported_at, laboratory, method. Times need a UTC offset.",
  fileLabel: "Lab results file (.csv)",
  check: "Check file",
  checking: "Checking…",
  tableCaption: "Rows of your file and whether each one is recognised",
  colRow: "Row",
  colLoinc: "LOINC code",
  colValue: "Value",
  colUnit: "Unit",
  colStatus: "Status",
  colReason: "Reason",
  colRange: "Range check",
  rangeWithin: "Within the cited reference range",
  rangeOutside: "Outside the cited reference range",
  rangeNotChecked: "Not checked",
  rangeFlagNote:
    "The range check is only a flag. It never stops you from saving.",
  rangeSource: "Range source:",
  savedLock:
    "Report number {id} is saved. Undo it before you check another file.",
  recognised: "Recognised",
  notRecognised: "Not recognised",
  inferred: "Inferred",
  summary: "{recognised} of {total} rows recognised",
  save: "Save report",
  saving: "Saving…",
  saveBlocked:
    "Save is not available because at least one row is not recognised. Fix the file and check it again.",
  noFile: "Choose a CSV file first.",
  savedTitle: "Report saved",
  savedBody: "Report number {id} was saved.",
  originalKept: "The original file was kept privately.",
  originalNotKept: "The original file was not kept.",
  undo: "Undo this import",
  undoConfirm: "Undo this import? The report and its results will be deleted.",
  undone: "Import undone. The report was deleted.",
  signIn: "Please sign in to import lab results.",
  signInLink: "Go to sign in",
  genericError: "Something went wrong. Nothing was saved. Try again.",
  confirmRefused:
    "The file was not saved because some rows are not recognised.",
  tableRegion: "Scrollable table",
  undoFailed:
    "The import was not undone. The report is still saved. Try again.",
};

export const labImportStrings: Record<Locale, LabImportStrings> = {
  en: labImportEn,
  it: labImportIt,
  zh: labImportZh,
};

export interface LabGetbasedStrings {
  title: string;
  intro: string;
  fileLabel: string;
  fileHelp: string;
  check: string;
  checking: string;
  noFile: string;
  profileLegend: string;
  profileHelp: string;
  profileChoose: string;
  profileNone: string;
  summary: string;
  tableCaption: string;
  tableRegion: string;
  colMarker: string;
  colValue: string;
  colUnit: string;
  colDate: string;
  colStatus: string;
  colFlags: string;
  matched: string;
  mappingSource: string;
  noFlags: string;
  aiDetail: string;
  save: string;
  saving: string;
  saveBlocked: string;
  refused: string;
  nothingStored: string;
  savedTitle: string;
  savedBody: string;
  leftOut: string;
  viewReport: string;
  originalNotKept: string;
  undo: string;
  undoConfirm: string;
  undone: string;
  undoFailed: string;
  savedLock: string;
  signIn: string;
  signInLink: string;
  tooMany: string;
  genericError: string;
  csvLink: string;
}

const labGetbasedEn: LabGetbasedStrings = {
  title: "Import from get-based",
  intro:
    "Choose a get-based export or an unencrypted labcharts backup. You see every row before anything is saved, and you can undo a saved import.",
  fileLabel: "get-based file (.json)",
  fileHelp:
    "Encrypted backups cannot be read. If the file holds several profiles, you choose exactly one.",
  check: "Check file",
  checking: "Checking…",
  noFile: "Choose a file first.",
  profileLegend: "Choose one profile to import",
  profileHelp: "The file holds several profiles. Only the one you choose is read.",
  profileChoose: "Show this profile",
  profileNone: "Choose a profile before you can continue.",
  summary:
    "{total} rows: {matched} matched, {notRecognised} not recognised, {leftOut} left out",
  tableCaption: "Rows of your file and what happens to each one",
  tableRegion: "Scrollable table",
  colMarker: "Marker",
  colValue: "Value",
  colUnit: "Unit",
  colDate: "Date",
  colStatus: "Status",
  colFlags: "Notes",
  matched: "Matched to LOINC code {code}",
  mappingSource: "Mapping source: {source}",
  noFlags: "None",
  aiDetail: "Model: {model}; provider: {provider}; {qualifier}",
  save: "Save report",
  saving: "Saving…",
  saveBlocked:
    "Save is not available. At least one row is not recognised, or no row can be imported.",
  refused: "The file was not saved because some rows are not recognised.",
  nothingStored: "Nothing was stored.",
  savedTitle: "Report saved",
  savedBody: "{count} results were stored in report number {id}.",
  leftOut: "Left out: {deleted} deleted in get-based, {calculated} calculated.",
  viewReport: "View report",
  originalNotKept: "The original file was not kept.",
  undo: "Undo this import",
  undoConfirm: "Undo this import? The report and its results will be deleted.",
  undone: "Import undone. The report was deleted.",
  undoFailed: "The import was not undone. The report is still saved. Try again.",
  savedLock: "Report number {id} is saved. Undo it before you check another file.",
  signIn: "Please sign in to import lab results.",
  signInLink: "Go to sign in",
  tooMany: "Too many requests. Wait a moment and try again.",
  genericError: "Something went wrong. Nothing was saved. Try again.",
  csvLink: "Import a CSV file instead",
};

export const labGetbasedStrings: Record<Locale, LabGetbasedStrings> = {
  en: labGetbasedEn,
  it: labGetbasedIt,
  zh: labGetbasedZh,
};

export interface LabStrings {
  getbasedLink: string;
  importLink: string;
  newLink: string;
  viewReport: string;
  newTitle: string;
  newIntro: string;
  reportLaboratory: string;
  resultHeading: string;
  rowRemoved: string;
  addRow: string;
  removeRow: string;
  loincCode: string;
  reportedValue: string;
  reportedUnit: string;
  laboratory: string;
  method: string;
  device: string;
  collectedAt: string;
  reportedAt: string;
  dateHelp: string;
  submit: string;
  submitting: string;
  required: string;
  fixErrors: string;
  signIn: string;
  signInLink: string;
  genericError: string;
  reportTitle: string;
  loading: string;
  notFound: string;
  origin: string;
  originManual: string;
  originCsv: string;
  originRetainedYes: string;
  originRetainedNo: string;
  laboratoryLabel: string;
  colLoinc: string;
  colValue: string;
  colUnit: string;
  colNormalised: string;
  colLaboratory: string;
  colMethod: string;
  colDevice: string;
  colCollected: string;
  colReported: string;
  colState: string;
  colAggregation: string;
  colRange: string;
  tableCaption: string;
  tableRegion: string;
  notGiven: string;
  stateEntered: string;
  stateUserConfirmed: string;
  stateSourceVerified: string;
  stateDisputed: string;
  stateRetracted: string;
  aggregationYes: string;
  aggregationNo: string;
  undo: string;
  undoConfirm: string;
  undone: string;
  undoFailed: string;
  undoManualNote: string;
  undoConflict: string;
  originUnknown: string;
  rowProblem: string;
  rangesHeading: string;
  rangesIntro: string;
  rangesLoading: string;
  rangesNotFound: string;
  rangesSignIn: string;
  rangesError: string;
  rangeReference: string;
  rangeOptimal: string;
  rangeSafety: string;
  statusInside: string;
  statusBelow: string;
  statusAbove: string;
  statusNoRange: string;
  statusNotComparable: string;
  statusAmbiguous: string;
  noOptimal: string;
  noLowerLimit: string;
  noUpperLimit: string;
  boundsLine: string;
  sourceLabel: string;
  aboutOptimal: string;
  populationLabel: string;
  endpointLabel: string;
  evidenceLabel: string;
  reviewedLabel: string;
  convertedLine: string;
  compareFor: string;
  validationHeading: string;
  actConfirm: string;
  actDispute: string;
  actRetract: string;
  retractConfirm: string;
  retractedNote: string;
  retractConfirmImport: string;
  retractedNoteImport: string;
  validationNotFound: string;
  validationSignIn: string;
  validationError: string;
  validationAnnounce: string;
  validationControlsFor: string;
  convHeading: string;
  convIntro: string;
  convLabel: string;
  convHint: string;
  convButton: string;
  convWorking: string;
  convNeed: string;
  convReportedLine: string;
  convConvertedLine: string;
  convSourceLine: string;
  convNone: string;
  convSame: string;
  convInvalid: string;
  convNotFound: string;
  convSignIn: string;
  convTooMany: string;
  convError: string;
  calcHeading: string;
  calcIntro: string;
  calcLoading: string;
  calcEmpty: string;
  calcError: string;
  calcSignIn: string;
  calcNotFound: string;
  calcTooMany: string;
  calcBadge: string;
  calcSourceLine: string;
  calcInputsLabel: string;
  calcInputLine: string;
  calcInputConverted: string;
  calcNotComputable: string;
  calcReasonUnknown: string;
  calcUnitNote: string;
  calcRoleNumerator: string;
  calcRoleDenominator: string;
  calcReasons: Record<string, string>;
  complLink: string;
  complTitle: string;
  complIntro: string;
  complLoading: string;
  complHeading: string;
  complNoDate: string;
  complSparse: string;
  complPresent: string;
  complMissing: string;
  complNone: string;
  complSource: string;
  complSourceLine: string;
  complEmpty: string;
  complSignIn: string;
  complError: string;
  complRetry: string;
  complFuture: string;
  listTitle: string;
  listIntro: string;
  listLoading: string;
  listEmpty: string;
  listSignIn: string;
  listError: string;
  listRetry: string;
  listNoDate: string;
  listNoLab: string;
  listResults: string;
  listOriginManual: string;
  listOriginImport: string;
  listOpen: string;
  listPrevious: string;
  listNext: string;
  listPage: string;
  listActions: string;
}

const labEn: LabStrings = {
  getbasedLink: "Import from get-based",
  importLink: "Import a CSV file instead",
  newLink: "Type a report by hand instead",
  viewReport: "View report",
  newTitle: "Enter lab results by hand",
  newIntro: "Type each result as your lab reported it. Nothing is stored until you save. A report you type by hand cannot be undone after saving, so check each value first.",
  rowRemoved: "Result {n} removed.",
  reportLaboratory: "Laboratory for the whole report (optional)",
  resultHeading: "Result {n}",
  addRow: "Add another result",
  removeRow: "Remove result {n}",
  loincCode: "LOINC code",
  reportedValue: "Reported value",
  reportedUnit: "Reported unit",
  laboratory: "Laboratory (optional)",
  method: "Method (optional)",
  device: "Device (optional)",
  collectedAt: "Collected at (optional)",
  reportedAt: "Reported at (optional)",
  dateHelp: "Dates are sent with your browser's UTC offset, so the time you type is read as your local time.",
  submit: "Save report",
  submitting: "Saving…",
  required: "This field is required.",
  fixErrors: "The report was not saved. Fix the marked fields and try again.",
  signIn: "Please sign in to save lab results.",
  signInLink: "Go to sign in",
  genericError: "Something went wrong. Nothing was saved. Try again.",
  reportTitle: "Lab report {id}",
  loading: "Loading…",
  notFound: "Report not found",
  origin: "Origin:",
  originManual: "Typed by hand",
  originCsv: "Imported from a CSV file",
  originRetainedYes: "The original file was kept privately.",
  originRetainedNo: "No original file was kept.",
  laboratoryLabel: "Laboratory:",
  colLoinc: "LOINC code",
  colValue: "Reported value",
  colUnit: "Reported unit",
  colNormalised: "Normalised value",
  colLaboratory: "Laboratory",
  colMethod: "Method",
  colDevice: "Device",
  colCollected: "Collected at",
  colReported: "Reported at",
  colState: "Validation state",
  colAggregation: "Used in aggregations",
  colRange: "Range check",
  tableCaption: "Results of this report, as reported",
  tableRegion: "Scrollable table",
  notGiven: "Not given",
  stateEntered: "Entered, not yet confirmed",
  stateUserConfirmed: "Confirmed by the user",
  stateSourceVerified: "Verified against the source",
  stateDisputed: "Marked as possibly wrong, not counted in statistics",
  stateRetracted: "Withdrawn",
  aggregationYes: "Yes, counted in aggregations",
  aggregationNo: "No, not counted in aggregations",
  undo: "Undo this report",
  undoConfirm: "Undo this report? The report and its results will be deleted.",
  undone: "Report undone. It was deleted.",
  undoFailed: "The report was not undone. It is still saved. Try again.",
  undoManualNote: "A report you typed by hand cannot be undone.",
  undoConflict: "This report cannot be undone because it was typed by hand. It is still saved.",
  originUnknown: "Unknown origin",
  rowProblem: "Problem with this result:",
  rangesHeading: "Each result against its three ranges",
  rangesIntro: "The three ranges are shown separately and are never merged into one verdict.",
  rangesLoading: "Loading ranges…",
  rangesNotFound: "Ranges for this result were not found.",
  rangesSignIn: "Sign in to see the ranges for this result.",
  rangesError: "The ranges for this result could not be loaded.",
  rangeReference: "Laboratory reference range",
  rangeOptimal: "Longevity-optimal range",
  rangeSafety: "Safety threshold",
  statusInside: "Inside the range",
  statusBelow: "Below the range",
  statusAbove: "Above the range",
  statusNoRange: "No range available",
  statusNotComparable: "Cannot compare: no value in the analyte's unit",
  statusAmbiguous: "Several thresholds exist, none chosen",
  noOptimal: "No optimal range available",
  noLowerLimit: "no lower limit",
  noUpperLimit: "no upper limit",
  boundsLine: "From {low} to {high}",
  sourceLabel: "Source:",
  aboutOptimal: "About this optimal range",
  populationLabel: "Population:",
  endpointLabel: "Endpoint:",
  evidenceLabel: "Evidence grade:",
  reviewedLabel: "Last reviewed:",
  convertedLine: "Compared using the stored normalised value {value} {unit} (conversion source: {source})",
  compareFor: "Ranges for result {loinc}, reported {value} {unit}",
  validationHeading: "Check each result",
  actConfirm: "I checked it against my report",
  actDispute: "Mark as possibly wrong",
  actRetract: "Withdraw this result",
  retractConfirm: "Withdraw this result? It is kept for audit, no longer counts in statistics and cannot be restored.",
  retractedNote: "Withdrawn, kept for audit",
  retractConfirmImport:
    "Withdraw this result? It no longer counts in statistics and cannot be restored. It is kept only while this imported report exists: undoing the import deletes the report and all its results, withdrawn ones included.",
  retractedNoteImport: "Withdrawn, deleted if you undo this import",
  validationNotFound: "This result was not found. Nothing was changed.",
  validationSignIn: "Sign in to change this result.",
  validationError: "The change was not saved. Try again.",
  validationAnnounce: "Result {n} is now: {state}",
  validationControlsFor: "result {n}, {loinc}",
  convHeading: "Show a result in another unit",
  convIntro: "Type a UCUM unit code to see a result converted. Only conversions stored with a source are used, and the value as reported always stays visible.",
  convLabel: "Unit to show result {n} ({loinc}) in",
  convHint: "A UCUM code, for example the unit code printed on a lab report. Nothing is guessed.",
  convButton: "Show in this unit",
  convWorking: "Converting…",
  convNeed: "Type a unit code first.",
  convReportedLine: "Reported: {value} {unit}",
  convConvertedLine: "In {unit}: {value}",
  convSourceLine: "Conversion source:",
  convNone: "No conversion known, shown as reported.",
  convSame: "That is the unit it was reported in, shown as reported.",
  convInvalid: "That unit is not known. Nothing was changed.",
  convNotFound: "This result was not found. Nothing was changed.",
  convSignIn: "Sign in to convert this result.",
  convTooMany: "Too many requests in a short time. Please wait a minute and try again.",
  convError: "The conversion could not be loaded. Try again.",
  calcHeading: "Calculated markers",
  calcIntro: "These values are calculated from results in this report. They are not measured by a laboratory.",
  calcLoading: "Loading calculated markers…",
  calcEmpty: "No calculated markers are defined.",
  calcError: "The calculated markers could not be loaded.",
  calcSignIn: "Sign in to see the calculated markers.",
  calcNotFound: "Calculated markers for this report were not found.",
  calcTooMany: "Too many requests in a short time. Please wait a minute and try again.",
  calcBadge: "calculated",
  calcSourceLine: "Definition source:",
  calcInputsLabel: "Inputs",
  calcInputLine: "{role}: result {id}, {loinc}, used {value} {unit}, reported {reportedValue} {reportedUnit}, collected {collected}, reported on {reportedAt}",
  calcInputConverted: "This input was converted. Conversion source:",
  calcNotComputable: "Not computable",
  calcReasonUnknown: "An input could not be used.",
  calcUnitNote: "Units:",
  calcRoleNumerator: "Numerator",
  calcRoleDenominator: "Denominator",
  calcReasons: {
    "missing_input:numerator": "The numerator result is missing from this report.",
    "missing_input:denominator": "The denominator result is missing from this report.",
    "ambiguous_input:numerator": "The report has several numerator results, so none was chosen.",
    "ambiguous_input:denominator": "The report has several denominator results, so none was chosen.",
    "unit_not_convertible:numerator": "The numerator result is in a unit with no stored conversion.",
    "unit_not_convertible:denominator": "The denominator result is in a unit with no stored conversion.",
    "denominator_zero": "The denominator result is zero.",
  },
  complLink: "See how complete your results are",
  complTitle: "Completeness by organ system",
  complIntro: "For each organ-system group, how many of its expected markers you have a result for, and how recent the newest one is.",
  complLoading: "Loading…",
  complHeading: "{name}: {present}/{expected}, last updated {when}",
  complNoDate: "no dated result yet",
  complSparse: "Sparse data: some expected markers are missing",
  complPresent: "Markers with a result (LOINC code)",
  complMissing: "Markers without a result (LOINC code)",
  complNone: "none",
  complSource: "Source of this group",
  complSourceLine: "{name} {version} — {url}",
  complEmpty: "No organ-system groupings are defined yet, so there is nothing to show.",
  complSignIn: "Please sign in to see your completeness.",
  complError: "We could not load your completeness. Please try again.",
  complRetry: "Try again",
  complFuture: "dated in the future",
  listTitle: "Your lab reports",
  listIntro: "Every lab report you have imported or typed in, newest first.",
  listLoading: "Loading…",
  listEmpty: "You have no lab reports yet. Import a CSV file or type a report in by hand to start.",
  listSignIn: "Please sign in to see your lab reports.",
  listError: "We could not load your lab reports. Please try again.",
  listRetry: "Try again",
  listNoDate: "no collected date",
  listNoLab: "laboratory not given",
  listResults: "{n} results",
  listOriginManual: "typed by hand",
  listOriginImport: "imported",
  listOpen: "Open report {id}",
  listPrevious: "Previous page",
  listNext: "Next page",
  listPage: "Page {page}",
  listActions: "Add or check results",
};

export const labStrings: Record<Locale, LabStrings> = {
  en: labEn,
  it: labIt,
  zh: labZh,
};

/** Downloads and PhenoAge on /labs/reports/<id> (M02 TG-i part 3, TG-j part 3). */
export interface LabExportStrings {
  exportHeading: string;
  exportIntro: string;
  exportFhir: string;
  exportOmop: string;
  exportSaved: string;
  exportAllRetracted: string;
  exportSignIn: string;
  exportNotFound: string;
  exportError: string;
  phenoHeading: string;
  phenoIntro: string;
  phenoAgeLabel: string;
  phenoAgeHint: string;
  phenoCompute: string;
  phenoLoading: string;
  phenoResult: string;
  phenoMortality: string;
  phenoXb: string;
  phenoConstants: string;
  phenoMethod: string;
  phenoInputs: string;
  phenoInputLine: string;
  phenoConverted: string;
  phenoNotComputed: string;
  phenoField: string;
  phenoReasons: Record<string, string>;
  phenoReasonUnknown: string;
  phenoInvalidAge: string;
  phenoSignIn: string;
  phenoNotFound: string;
  phenoError: string;
}

export const labExportStrings: Record<Locale, LabExportStrings> = {
  en: {
    exportHeading: "Download this report",
    exportIntro: "Save the report as a file in a standard health data format. The file holds exactly what the server sent.",
    exportFhir: "Download as FHIR (.json)",
    exportOmop: "Download as OMOP rows (.json)",
    exportSaved: "Saved {file}.",
    exportAllRetracted: "All results are retracted, so the OMOP file has no rows.",
    exportSignIn: "Please sign in to download this report.",
    exportNotFound: "This report was not found, so nothing was downloaded.",
    exportError: "The file could not be downloaded. Please try again.",
    phenoHeading: "PhenoAge",
    phenoIntro: "PhenoAge is an estimate of biological age calculated by the server from nine results of this report and your age. Your age is used only for this calculation and is not saved.",
    phenoAgeLabel: "Your age in years",
    phenoAgeHint: "A number, for example 42 or 42.5.",
    phenoCompute: "Compute",
    phenoLoading: "Computing…",
    phenoResult: "PhenoAge: {value} years",
    phenoMortality: "Mortality score:",
    phenoXb: "Linear predictor (xb):",
    phenoConstants: "Constants version:",
    phenoMethod: "Method:",
    phenoInputs: "Inputs used",
    phenoInputLine: "{field}: result {id}, {value} {unit}",
    phenoConverted: "(converted)",
    phenoNotComputed: "Not computed",
    phenoField: "Input concerned:",
    phenoReasons: {
      analyte_not_mapped: "Not computed: the analyte codes are not verified yet.",
      ambiguous_analyte: "Not computed: this report has more than one result for an input, so none was chosen.",
      unit_not_convertible: "Not computed: an input is in a unit with no stored conversion.",
      missing_input: "Not computed: a required result is missing from this report.",
      not_finite_input: "Not computed: an input is not a usable number.",
      crp_not_positive: "Not computed: the C-reactive protein value must be above zero.",
      mortality_score_out_of_range: "Not computed: the results give a score outside the range the method can use.",
    },
    phenoReasonUnknown: "Not computed: the server gave a reason this page does not know.",
    phenoInvalidAge: "Enter your age as a number.",
    phenoSignIn: "Please sign in to compute PhenoAge.",
    phenoNotFound: "This report was not found.",
    phenoError: "PhenoAge could not be loaded. Please try again.",
  },
  it: {
    exportHeading: "Scarica questo referto",
    exportIntro: "Salva il referto come file in un formato standard per i dati sanitari. Il file contiene esattamente ciò che ha inviato il server.",
    exportFhir: "Scarica come FHIR (.json)",
    exportOmop: "Scarica come righe OMOP (.json)",
    exportSaved: "Salvato {file}.",
    exportAllRetracted: "Tutti i risultati sono ritirati, quindi il file OMOP non ha righe.",
    exportSignIn: "Accedi per scaricare questo referto.",
    exportNotFound: "Questo referto non è stato trovato, quindi non è stato scaricato nulla.",
    exportError: "Non è stato possibile scaricare il file. Riprova.",
    phenoHeading: "PhenoAge",
    phenoIntro: "PhenoAge è una stima dell'età biologica calcolata dal server da nove risultati di questo referto e dalla tua età. La tua età serve solo per questo calcolo e non viene salvata.",
    phenoAgeLabel: "La tua età in anni",
    phenoAgeHint: "Un numero, per esempio 42 o 42.5.",
    phenoCompute: "Calcola",
    phenoLoading: "Calcolo in corso…",
    phenoResult: "PhenoAge: {value} anni",
    phenoMortality: "Punteggio di mortalità:",
    phenoXb: "Predittore lineare (xb):",
    phenoConstants: "Versione delle costanti:",
    phenoMethod: "Metodo:",
    phenoInputs: "Dati usati",
    phenoInputLine: "{field}: risultato {id}, {value} {unit}",
    phenoConverted: "(convertito)",
    phenoNotComputed: "Non calcolato",
    phenoField: "Dato interessato:",
    phenoReasons: {
      analyte_not_mapped: "Non calcolato: i codici degli analiti non sono ancora verificati.",
      ambiguous_analyte: "Non calcolato: questo referto ha più di un risultato per un dato, quindi non ne è stato scelto nessuno.",
      unit_not_convertible: "Non calcolato: un dato è in un'unità senza conversione salvata.",
      missing_input: "Non calcolato: manca un risultato necessario in questo referto.",
      not_finite_input: "Non calcolato: un dato non è un numero utilizzabile.",
      crp_not_positive: "Non calcolato: il valore della proteina C reattiva deve essere maggiore di zero.",
      mortality_score_out_of_range: "Non calcolato: i risultati danno un punteggio fuori dall'intervallo che il metodo può usare.",
    },
    phenoReasonUnknown: "Non calcolato: il server ha dato un motivo che questa pagina non conosce.",
    phenoInvalidAge: "Inserisci la tua età come numero.",
    phenoSignIn: "Accedi per calcolare PhenoAge.",
    phenoNotFound: "Questo referto non è stato trovato.",
    phenoError: "Non è stato possibile caricare PhenoAge. Riprova.",
  },
  zh: {
    exportHeading: "下载此报告",
    exportIntro: "将报告保存为标准健康数据格式的文件。文件内容与服务器发送的完全一致。",
    exportFhir: "下载为 FHIR (.json)",
    exportOmop: "下载为 OMOP 行 (.json)",
    exportSaved: "已保存 {file}。",
    exportAllRetracted: "所有结果均已撤回，因此 OMOP 文件中没有行。",
    exportSignIn: "请登录以下载此报告。",
    exportNotFound: "未找到此报告，因此没有下载任何内容。",
    exportError: "无法下载文件。请重试。",
    phenoHeading: "PhenoAge",
    phenoIntro: "PhenoAge 是由服务器根据此报告中的九项结果和您的年龄计算出的生物年龄估计值。您的年龄仅用于此次计算，不会被保存。",
    phenoAgeLabel: "您的年龄（岁）",
    phenoAgeHint: "一个数字，例如 42 或 42.5。",
    phenoCompute: "计算",
    phenoLoading: "正在计算…",
    phenoResult: "PhenoAge：{value} 岁",
    phenoMortality: "死亡风险评分：",
    phenoXb: "线性预测值 (xb)：",
    phenoConstants: "常数版本：",
    phenoMethod: "方法：",
    phenoInputs: "使用的数据",
    phenoInputLine: "{field}：结果 {id}，{value} {unit}",
    phenoConverted: "（已换算）",
    phenoNotComputed: "未计算",
    phenoField: "相关数据：",
    phenoReasons: {
      analyte_not_mapped: "未计算：分析物代码尚未经过核实。",
      ambiguous_analyte: "未计算：此报告中某项数据有多个结果，因此没有选择任何一个。",
      unit_not_convertible: "未计算：某项数据的单位没有已保存的换算。",
      missing_input: "未计算：此报告缺少一项必需的结果。",
      not_finite_input: "未计算：某项数据不是可用的数字。",
      crp_not_positive: "未计算：C 反应蛋白的数值必须大于零。",
      mortality_score_out_of_range: "未计算：这些结果得出的评分超出了该方法可用的范围。",
    },
    phenoReasonUnknown: "未计算：服务器给出了此页面无法识别的原因。",
    phenoInvalidAge: "请以数字形式输入您的年龄。",
    phenoSignIn: "请登录以计算 PhenoAge。",
    phenoNotFound: "未找到此报告。",
    phenoError: "无法加载 PhenoAge。请重试。",
  },
};

export interface TodayStrings {
  title: string;
  loading: string;
  signedOut: string;
  signIn: string;
  empty: string;
  loadError: string;
  noSetTime: string;
  notMarked: string;
  done: string;
  markDone: string;
  markError: string;
  /** The notice for one intervention without a schedule, and for {n} of them. */
  noScheduleOne: string;
  noScheduleMany: string;
  addSchedule: string;
  /** One action for a time of day: on all its {n} intakes, or on the {n} not marked yet. */
  markAll: string;
  markOthers: string;
  groupMarked: string;
  undo: string;
  groupUndone: string;
  listChanged: string;
  plannerLink: string;
  groups: { intake: string; therapy_session: string; exercise_session: string };
  states: Record<string, string>;
  exerciseKinds: Record<string, string>;
}

const todayEn: TodayStrings = {
  title: "Today",
  loading: "Loading…",
  signedOut: "Sign in to see what is due today.",
  signIn: "Sign in",
  empty: "Nothing is due today.",
  loadError: "We could not load today's list. Please try again.",
  noSetTime: "No set time",
  notMarked: "Not marked",
  done: "Done",
  markDone: "Mark as done",
  markError: "We could not save that. Please try again.",
  noScheduleOne: "1 of your interventions has no schedule to tick off.",
  noScheduleMany: "{n} of your interventions have no schedule to tick off.",
  addSchedule: "Add a schedule",
  markAll: "Mark all {n} as taken",
  markOthers: "Mark the other {n} as taken",
  groupMarked: "{n} marked.",
  undo: "Undo",
  groupUndone: "{n} no longer marked.",
  listChanged: "The list had changed. We reloaded it.",
  plannerLink: "Your planner",
  groups: {
    intake: "Intakes",
    therapy_session: "Therapy sessions",
    exercise_session: "Exercise sessions",
  },
  states: {
    done: "Done",
    partial: "Partly done",
    skipped: "Skipped",
    missed: "Missed",
  },
  exerciseKinds: {
    strength: "Strength",
    cardio: "Cardio",
    mobility: "Mobility",
  },
};

export const todayStrings: Record<Locale, TodayStrings> = {
  en: todayEn,
  it: todayIt,
  zh: todayZh,
};

export interface IntakesStrings {
  lang: string;
  title: string;
  intro: string;
  todayLink: string;
  loading: string;
  loadError: string;
  empty: string;
  /** Instead of `empty`, when no active protocol has a schedule. */
  emptyNoSchedule: string;
  noSchedule: string;
  addSchedule: string;
  dateLabel: string;
  unscheduled: string;
  slotLabel: string;
  /** Tells apart the intakes of a day that share a name; {n} counts from 1 in list order. */
  occurrence: string;
  doseLabel: string;
  noDose: string;
  notMarked: string;
  stateLegend: string;
  states: Record<string, string>;
  amountLabel: string;
  unitLabel: string;
  amountHint: string;
  save: string;
  chooseFirst: string;
  perBodyWeight: string;
  saved: string;
  clear: string;
  cleared: string;
  needUnit: string;
  badAmount: string;
  badDate: string;
  dayTooOld: string;
  dayNotYet: string;
  gone: string;
  beforeChange: string;
  alreadyMarked: string;
  tooMany: string;
  saveError: string;
}

const intakesEn: IntakesStrings = {
  lang: "en",
  title: "Intakes",
  intro: "What is due on the day you choose, with the dose from your plan. Choose what happened for each one.",
  todayLink: "Check off intakes",
  loading: "Loading…",
  loadError: "We could not load the intakes. Please try again.",
  empty: "No intakes are due on this day.",
  emptyNoSchedule: "Your protocol has no schedule to tick off. Add one to see your intakes here.",
  noSchedule: "No schedule to tick off",
  addSchedule: "Add a schedule",
  dateLabel: "Day",
  unscheduled: "No set time of day",
  slotLabel: "Slot",
  occurrence: "intake {n}",
  doseLabel: "Dose",
  noDose: "No dose in the plan",
  notMarked: "Not marked",
  stateLegend: "What happened",
  states: {
    done: "Done",
    partial: "Partly done",
    skipped: "Skipped (on purpose)",
    missed: "Missed (forgot)",
  },
  amountLabel: "Amount taken (optional)",
  unitLabel: "Unit",
  amountHint: "Leave the amount empty if you do not know it.",
  save: "Save",
  chooseFirst: "Choose what happened first.",
  perBodyWeight: "per body weight",
  saved: "Saved",
  clear: "Clear",
  cleared: "Cleared",
  needUnit: "Give a unit with the amount, for example mg.",
  badAmount: "Give the amount as a plain number such as 2 or 0.5.",
  badDate: "Choose a valid day.",
  dayTooOld: "You can mark a day up to 366 days back.",
  dayNotYet: "This day has not come yet.",
  gone: "This intake no longer exists. Reload the day.",
  beforeChange: "Marked before the plan changed",
  alreadyMarked: "This intake was already marked on this day. We reloaded the list.",
  tooMany: "Too many requests in a short time. Please wait a minute and try again.",
  saveError: "We could not save that. Please try again.",
};

export const intakesStrings: Record<Locale, IntakesStrings> = {
  en: intakesEn,
  it: intakesIt,
  zh: intakesZh,
};

export interface NavStrings {
  label: string;
  today: string;
  substances: string;
  nutrition: string;
  exercise: string;
  more: string;
  settings: string;
}

const navEn: NavStrings = {
  label: "Main",
  today: "Today",
  substances: "Substances",
  nutrition: "Nutrition",
  exercise: "Exercise",
  more: "More",
  settings: "Settings",
};

export interface SettingsStrings {
  title: string;
  intro: string;
  current: string;
  none: string;
  loading: string;
  loadFailed: string;
  save: string;
  saved: string;
  servicesHeading: string;
  servicesIntro: string;
  servicesLoading: string;
  servicesFailed: string;
  emailLabel: string;
  aiLabel: string;
  ocrLabel: string;
  notConfigured: string;
  mailKinds: Record<"file" | "console" | "smtp" | "other", string>;
}

const settingsEn: SettingsStrings = {
  title: "Settings",
  intro: "Other people see your username, not your e-mail address.",
  current: "Your username:",
  none: "not set yet",
  loading: "loading…",
  loadFailed: "could not load",
  save: "Save username",
  saved: "Username saved. It is now",
  servicesHeading: "Optional services",
  servicesIntro:
    "Everything core works without these. A service that is not set up says so here.",
  servicesLoading: "loading…",
  servicesFailed: "could not load",
  emailLabel: "E-mail",
  aiLabel: "AI-written text",
  ocrLabel: "Reading text from scans (OCR)",
  notConfigured: "not configured",
  mailKinds: {
    file: "messages are saved as files on this computer",
    console: "messages are printed to the server log",
    smtp: "messages are sent by an e-mail server",
    other: "a custom e-mail setup is in use",
  },
};

export const settingsStrings: Record<Locale, SettingsStrings> = {
  en: settingsEn,
  it: settingsIt,
  zh: settingsZh,
};

export const navStrings: Record<Locale, NavStrings> = {
  en: navEn,
  it: navIt,
  zh: navZh,
};

export interface NutritionStrings {
  lang: string;
  title: string;
  intro: string;
  loading: string;
  loadError: string;
  planHeading: string;
  noPlan: string;
  pattern: string;
  patternChoose: string;
  patterns: Record<string, string>;
  windowStart: string;
  windowEnd: string;
  windowHint: string;
  carbohydrate: string;
  protein: string;
  fat: string;
  splitHint: string;
  savePlan: string;
  saving: string;
  planSaved: string;
  saveError: string;
  adherenceHeading: string;
  day: string;
  dayHint: string;
  noEntry: string;
  pickDay: string;
  note: string;
  noteHint: string;
  markFollowed: string;
  markDeviated: string;
  clearDay: string;
  daySaved: string;
  dayCleared: string;
  recentHeading: string;
  states: Record<string, string>;
  tdeeHeading: string;
  tdeeNone: string;
  tdeeMissingIntro: string;
  tdeeFields: string;
  profileFields: Record<string, string>;
}

const nutritionEn: NutritionStrings = {
  lang: "en",
  title: "Nutrition",
  intro:
    "Declare how you plan to eat, then note each day whether you followed it. Nothing is filled in for you.",
  loading: "Loading…",
  loadError: "Could not load this part. Try again later.",
  planHeading: "Your plan",
  noPlan: "You have not declared a plan yet.",
  pattern: "Eating pattern",
  patternChoose: "Choose a pattern",
  patterns: {
    omad: "One meal a day",
    calorie_restriction: "Calorie restriction",
    intermittent_fasting: "Intermittent fasting",
    conventional: "Conventional meals",
  },
  windowStart: "Eating window starts (optional)",
  windowEnd: "Eating window ends (optional)",
  windowHint: "Give both times, or leave both empty.",
  carbohydrate: "Carbohydrate, % (optional)",
  protein: "Protein, % (optional)",
  fat: "Fat, % (optional)",
  splitHint: "Give all three shares, or leave all empty. They must add up to 100.",
  savePlan: "Save plan",
  saving: "Saving…",
  planSaved: "Plan saved.",
  saveError: "The plan could not be saved.",
  adherenceHeading: "Daily log",
  day: "Day",
  dayHint: "Pick a day to say whether you followed your plan.",
  noEntry: "No entry",
  pickDay: "Pick a day first.",
  note: "What was different (optional)",
  noteHint: "The note is kept only when you mark the day as deviated.",
  markFollowed: "Mark as followed",
  markDeviated: "Mark as deviated",
  clearDay: "Clear this day",
  daySaved: "Day saved.",
  dayCleared: "Day cleared.",
  recentHeading: "Last 7 days",
  states: { followed: "Followed", deviated: "Deviated" },
  tdeeHeading: "Energy expenditure (TDEE)",
  tdeeNone: "No number yet.",
  tdeeMissingIntro: "What is missing:",
  tdeeFields: "Empty profile parts:",
  profileFields: {
    date_of_birth: "date of birth",
    sex: "sex",
    ethnicity: "ethnicity",
    height_cm: "height",
  },
};

export const nutritionStrings: Record<Locale, NutritionStrings> = {
  en: nutritionEn,
  it: nutritionIt,
  zh: nutritionZh,
};

export interface ExerciseStrings {
  lang: string;
  title: string;
  intro: string;
  loading: string;
  loadError: string;
  saveError: string;
  profileHeading: string;
  noProfile: string;
  activitiesLegend: string;
  kinds: Record<string, string>;
  hiit: string;
  scheduleHint: string;
  schedule: string;
  modes: Record<string, string>;
  modeNone: string;
  timesPerDay: string;
  weekdays: string;
  weekdayNames: string[];
  intervalDays: string;
  startDate: string;
  startDateHint: string;
  saveProfile: string;
  saving: string;
  profileSaved: string;
  sessionsHeading: string;
  day: string;
  dayHint: string;
  pickDay: string;
  noSessions: string;
  noState: string;
  states: Record<string, string>;
  occurrence: string;
  note: string;
  noteHint: string;
  clear: string;
  sessionSaved: string;
  sessionCleared: string;
  notDue: string;
}

const exerciseEn: ExerciseStrings = {
  lang: "en",
  title: "Exercise",
  intro:
    "Say which kinds of exercise you do, optionally when, then mark each session as done, partial, skipped or missed. Nothing is filled in for you, and only the state of each session is kept.",
  loading: "Loading…",
  loadError: "Could not load this part. Try again later.",
  saveError: "This could not be saved.",
  profileHeading: "Your activity",
  noProfile: "You have not declared your activity yet.",
  activitiesLegend: "What do you do?",
  kinds: { strength: "Strength", cardio: "Cardio", mobility: "Mobility" },
  hiit: "I do HIIT (high-intensity interval training)",
  scheduleHint: "A schedule is optional. Without one, no sessions are listed for you to mark.",
  schedule: "Schedule",
  modes: { daily: "Every day", days_of_week: "On certain weekdays", interval: "Every few days" },
  modeNone: "No schedule",
  timesPerDay: "Sessions per day",
  weekdays: "Weekdays",
  weekdayNames: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
  intervalDays: "Days between sessions",
  startDate: "Schedule starts on",
  startDateHint: "Needed when any activity has a schedule.",
  saveProfile: "Save activity",
  saving: "Saving…",
  profileSaved: "Activity saved.",
  sessionsHeading: "Sessions",
  day: "Day",
  dayHint: "Pick a day to see its sessions.",
  pickDay: "Pick a day first.",
  noSessions: "No sessions are planned for this day. Add a schedule to your activity to get some.",
  noState: "No state",
  states: { done: "Done", partial: "Partial", skipped: "Skipped", missed: "Missed" },
  occurrence: "session",
  note: "Note (optional)",
  noteHint: "Free text, up to 500 characters.",
  clear: "Clear",
  sessionSaved: "Session saved.",
  sessionCleared: "Session cleared.",
  notDue: "This session is no longer planned.",
};

export const exerciseStrings: Record<Locale, ExerciseStrings> = {
  en: exerciseEn,
  it: exerciseIt,
  zh: exerciseZh,
};

export interface OfflineStrings {
  title: string;
  body: string;
  works: string;
  retry: string;
}

export const offlineStrings: Record<Locale, OfflineStrings> = {
  en: {
    title: "You are offline",
    body: "There is no internet connection right now, so this page cannot load.",
    works: "Pages you already opened may still work. Check your connection and try again.",
    retry: "Try again",
  },
  it: {
    title: "Sei offline",
    body: "Al momento non c'è connessione a internet, quindi questa pagina non può caricarsi.",
    works:
      "Le pagine che hai già aperto potrebbero funzionare ancora. Controlla la connessione e riprova.",
    retry: "Riprova",
  },
  zh: {
    title: "您已离线",
    body: "当前没有网络连接，因此无法加载此页面。",
    works: "您已打开过的页面可能仍可使用。请检查网络连接后重试。",
    retry: "重试",
  },
};

export interface InstallStrings {
  text: string;
  install: string;
  dismiss: string;
}

const installEn: InstallStrings = {
  text: "Install biohack.it on your device for quick access.",
  install: "Install",
  dismiss: "Do not show again",
};

export const installStrings: Record<Locale, InstallStrings> = {
  en: installEn,
  it: installIt,
  zh: installZh,
};

export interface ProtocolStrings {
  lang: string;
  listTitle: string;
  titleList: string;
  titleDetail: string;
  titleDiff: string;
  history: string;
  historyAnalytic: string;
  historySynthesized: string;
  lineageNote: string;
  cyclesHeading: string;
  noCycles: string;
  cycleLine: string;
  listIntro: string;
  loading: string;
  empty: string;
  notFound: string;
  signIn: string;
  signInLink: string;
  genericError: string;
  refused: string;
  backToList: string;
  backToProtocol: string;
  state: string;
  origin: string;
  level: string;
  levelNone: string;
  originCurated: string;
  originCommunity: string;
  levelMedical: string;
  levelResearch: string;
  stateDraft: string;
  stateActive: string;
  statePaused: string;
  stateCompleted: string;
  currentHeading: string;
  currentVersion: string;
  noVersion: string;
  trackedSince: string;
  inEffectSince: string;
  notGiven: string;
  stillMissing: string;
  interventionsHeading: string;
  noInterventions: string;
  interventionsCaption: string;
  colName: string;
  colAmount: string;
  colUnit: string;
  colSchedule: string;
  colRoute: string;
  colBasis: string;
  colProvenance: string;
  colFormulation: string;
  basisAbsolute: string;
  basisPerBodyWeight: string;
  provenanceHuman: string;
  provenanceAnimal: string;
  asEntered: string;
  historyHeading: string;
  noHistory: string;
  historyCaption: string;
  colVersion: string;
  colDate: string;
  colReason: string;
  colCompare: string;
  compareWithPrevious: string;
  diffTitle: string;
  diffIntro: string;
  facetInterventions: string;
  facetDoses: string;
  facetCycles: string;
  facetMeasures: string;
  facetUnchanged: string;
  changesHeading: string;
  noChanges: string;
  fieldChange: string;
  emptyValue: string;
  diffMissingQuery: string;
  diffNotFound: string;
  shareHeading: string;
  sharedNow: string;
  notSharedNow: string;
  reasonLabel: string;
  reasonHint: string;
  reasonRequired: string;
  publishHeading: string;
  publishIntro: string;
  withholdLegend: string;
  withholdHint: string;
  withholdChange: string;
  withholdIntervention: string;
  withholdMeasure: string;
  publishButton: string;
  publishDone: string;
  unpublishHeading: string;
  unpublishIntro: string;
  unpublishButton: string;
  unpublishDone: string;
  forkHeading: string;
  forkIntro: string;
  forkButton: string;
  forkDone: string;
  working: string;
  actionRefused: string;
  actionSignIn: string;
  actionNotFound: string;
  newProtocol: string;
  titleNew: string;
  newTitle: string;
  newIntro: string;
  editHeading: string;
  editIntro: string;
  fieldTitle: string;
  fieldLevel: string;
  levelHint: string;
  fieldGoals: string;
  goalLabel: string;
  addGoal: string;
  removeGoal: string;
  interventionLegend: string;
  addIntervention: string;
  removeIntervention: string;
  amountHint: string;
  unitHint: string;
  fieldBasis: string;
  fieldProvenance: string;
  provenanceNone: string;
  fieldProvenanceSource: string;
  fieldRoute: string;
  routeNone: string;
  measureLegend: string;
  addMeasure: string;
  removeMeasure: string;
  fieldLoinc: string;
  loincHint: string;
  fieldPurpose: string;
  purposeEfficacy: string;
  purposeSafety: string;
  purposeBaseline: string;
  cycleLegend: string;
  addCycle: string;
  removeCycle: string;
  fieldCycleLabel: string;
  fieldOnDays: string;
  fieldOffDays: string;
  createButton: string;
  prefilled: string;
  prefillFailed: string;
  saveButton: string;
  saved: string;
  created: string;
  nothingChanged: string;
  needTitle: string;
  needName: string;
  needSource: string;
  needProvenance: string;
  needLoinc: string;
  needCycleLabel: string;
  needDays: string;
  measuresHeading: string;
  protocolGone: string;
  saveFailed: string;
  savedVersion: string;
  versionedHeading: string;
  versionedIntro: string;
  saveVersionButton: string;
  stateChangeHeading: string;
  leaveDraftIntro: string;
  stateChangeIntro: string;
  stateTargetLabel: string;
  stateChangeButton: string;
  stateChanged: string;
  needLevelFirst: string;
  ackExpected: string;
  ackNeeded: string;
  ackLabel: string;
  routeOral: string;
  routeSublingual: string;
  routeTopical: string;
  routeIntranasal: string;
  routeInhaled: string;
  routeSubcutaneous: string;
  routeIntramuscular: string;
  routeOther: string;
  fieldWhen: string;
  whenNone: string;
  whenDaily: string;
  whenWeekdays: string;
  whenInterval: string;
  whenNeeded: string;
  fieldTimes: string;
  fieldWeekdays: string;
  fieldEvery: string;
  fieldFirstDay: string;
  fieldSubstance: string;
  substanceNone: string;
  substanceHint: string;
  substanceSaved: string;
  substancesEmpty: string;
  substancesFailed: string;
  substancesRetry: string;
  fieldPhase: string;
  phaseNone: string;
  phaseInitiation: string;
  phaseTitration: string;
  phaseMaintenance: string;
  phaseHint: string;
  planningPublic: string;
  fieldRepeat: string;
  repeatHint: string;
  fieldOptionalTest: string;
  needFirstDay: string;
  needWeekday: string;
  needInterval: string;
  needFirstDayFirst: string;
  /** Monday first, as ISO weekdays 1 to 7. */
  weekdayNames: string[];
}

const protocolEn: ProtocolStrings = {
  // The strings are English for every locale until translated, so the content says so (WCAG 3.1.1).
  lang: "en",
  titleList: "My protocols — biohack.it",
  titleDetail: "Protocol — biohack.it",
  titleDiff: "Compare versions — biohack.it",
  history: "History:",
  historyAnalytic: "recorded as it happened",
  historySynthesized: "rebuilt afterwards",
  lineageNote: "Note on origin:",
  cyclesHeading: "Cycles",
  noCycles: "This protocol has no cycles.",
  cycleLine: "{label}: {on} days on, {off} days off",
  listTitle: "My protocols",
  listIntro: "These are the protocols you own. This page only shows them; it changes nothing.",
  loading: "Loading…",
  empty: "You have no protocols yet.",
  notFound: "This protocol was not found. It may not exist, or it may belong to someone else.",
  signIn: "Please sign in to see your protocols.",
  signInLink: "Sign in",
  genericError: "Something went wrong while loading. Please try again later.",
  refused: "These two versions cannot be compared.",
  backToList: "Back to my protocols",
  backToProtocol: "Back to the protocol",
  state: "State:",
  origin: "Origin:",
  level: "Level:",
  levelNone: "not chosen",
  originCurated: "curated",
  originCommunity: "community",
  levelMedical: "medical",
  levelResearch: "research",
  stateDraft: "draft",
  stateActive: "active",
  statePaused: "paused",
  stateCompleted: "completed",
  currentHeading: "Current version",
  currentVersion: "Latest version: {n}",
  noVersion: "This protocol is a draft and has no saved version yet.",
  trackedSince: "Tracked since:",
  inEffectSince: "In effect since:",
  notGiven: "not given",
  stillMissing: "Still missing:",
  interventionsHeading: "Interventions",
  noInterventions: "This protocol has no interventions.",
  interventionsCaption: "Interventions of the current version",
  colName: "Name",
  colAmount: "Amount",
  colUnit: "Unit",
  colSchedule: "Schedule",
  colRoute: "Route",
  colBasis: "Dose basis",
  colProvenance: "Provenance",
  colFormulation: "Formulation",
  basisAbsolute: "absolute",
  basisPerBodyWeight: "per body weight",
  provenanceHuman: "human-derived",
  provenanceAnimal: "animal-derived",
  asEntered: "Unit and schedule are shown as they were entered. They are not converted.",
  historyHeading: "Version history",
  noHistory: "No version has been saved yet.",
  historyCaption: "Saved versions of this protocol",
  colVersion: "Version",
  colDate: "Saved on",
  colReason: "Reason",
  colCompare: "Compare",
  compareWithPrevious: "Compare version {from} with version {to}",
  diffTitle: "Compare version {from} with version {to}",
  diffIntro: "Lines starting with - were removed and lines starting with + were added.",
  facetInterventions: "Interventions",
  facetDoses: "Doses",
  facetCycles: "Cycles",
  facetMeasures: "Measures",
  facetUnchanged: "unchanged",
  changesHeading: "Field changes",
  noChanges: "No field changed.",
  fieldChange: "{field}: {old} → {new}",
  emptyValue: "empty",
  diffMissingQuery: "Choose two versions from the version history of the protocol.",
  diffNotFound:
    "This comparison was not found. The protocol or one of the two versions may not exist, or the protocol may belong to someone else.",
  shareHeading: "Sharing",
  sharedNow: "This protocol is published. Other people can see its public view and copy it.",
  notSharedNow: "This protocol is not published. Only you can see it.",
  reasonLabel: "Reason (required)",
  reasonHint: "Say in a few words why you are doing this. The reason is kept in the record.",
  reasonRequired: "Please give a reason.",
  publishHeading: "Publish",
  publishIntro:
    "Publishing shares the latest saved version. Genomic items are never shared. Items stay as they were chosen before. To change which items are kept private, tick the box below, then tick the items to keep private.",
  withholdLegend: "Keep these items private",
  withholdHint:
    "Ticking items here replaces any earlier choice for this protocol. Leave the box above unticked to keep the earlier choice.",
  withholdChange: "Change which items are kept private (otherwise earlier choices stay as they are)",
  withholdIntervention: "Intervention {n}: {name}",
  withholdMeasure: "Measure {n}: {name}",
  publishButton: "Publish",
  publishDone: "Published. The latest saved version is now shared.",
  unpublishHeading: "Unpublish",
  unpublishIntro: "Unpublishing takes the public view down. Copies that others already made stay theirs.",
  unpublishButton: "Unpublish",
  unpublishDone: "Unpublished. The protocol is private again.",
  forkHeading: "Copy",
  forkIntro: "Make your own draft copy of the published version. Withheld and genomic items are not copied.",
  forkButton: "Copy as my draft",
  forkDone: "Copy created. Opening it now.",
  working: "Working…",
  actionRefused: "The request was refused.",
  actionSignIn: "Your session has ended. Please sign in again.",
  actionNotFound: "This protocol is not published or was not found, so nothing was done.",
  newProtocol: "New protocol",
  titleNew: "New protocol — biohack.it",
  newTitle: "New protocol",
  newIntro: "Start a draft. Only the title is required. A draft is private and you can change it as often as you like. Amounts, units and codes are saved exactly as you type them; nothing is converted or looked up.",
  editHeading: "Edit this draft",
  editIntro: "You can change this draft in place. No reason is needed while it is a draft.",
  fieldTitle: "Title (required)",
  fieldLevel: "Level",
  levelHint: "Medical or research. It is your choice; nothing is inferred.",
  fieldGoals: "Goals",
  goalLabel: "Goal {n}",
  addGoal: "Add a goal",
  removeGoal: "Remove goal {n}",
  interventionLegend: "Intervention {n}",
  addIntervention: "Add an intervention",
  removeIntervention: "Remove intervention {n}",
  amountHint: "Type the amount as a plain number such as 0.5. It is saved as typed.",
  unitHint: "As you write it, for example mg. It is not converted.",
  fieldBasis: "Dose basis",
  fieldProvenance: "Provenance",
  provenanceNone: "not given",
  fieldProvenanceSource: "Source of the provenance",
  fieldRoute: "Route",
  routeNone: "not given",
  measureLegend: "Measure {n}",
  addMeasure: "Add a measure",
  removeMeasure: "Remove measure {n}",
  fieldLoinc: "LOINC code",
  loincHint: "Typed as given. It is not looked up.",
  fieldPurpose: "Purpose",
  purposeEfficacy: "efficacy",
  purposeSafety: "safety",
  purposeBaseline: "baseline",
  cycleLegend: "Cycle {n}",
  addCycle: "Add a cycle",
  removeCycle: "Remove cycle {n}",
  fieldCycleLabel: "Cycle name",
  fieldOnDays: "Days on",
  fieldOffDays: "Days off",
  createButton: "Create draft",
  prefilled: "The name of the intervention comes from the evidence catalog. Amount, unit and schedule are empty. Nothing is saved until you create the draft.",
  prefillFailed: "The name could not be read from the evidence catalog, so the form is empty. You can type the name yourself.",
  saveButton: "Save changes",
  saved: "Draft saved.",
  created: "Draft created. Opening it now.",
  nothingChanged: "Nothing has changed, so nothing was saved.",
  needTitle: "Please give the protocol a title.",
  needName: "Please give each intervention a name.",
  needSource: "Please give the source of the provenance, or set the provenance to not given.",
  needProvenance: "Please choose the provenance for this source, or clear the source.",
  needLoinc: "Please give each measure a LOINC code.",
  needCycleLabel: "Please give each cycle a name.",
  needDays: "Please type days on and days off as whole numbers, zero or more.",
  measuresHeading: "Measures",
  protocolGone: "This draft was not found, so nothing was saved.",
  saveFailed: "Something went wrong. Nothing was saved. Try again.",
  savedVersion: "Saved as a new version.",
  versionedHeading: "Edit as a new version",
  versionedIntro: "Every saved change becomes a new version in the history. Say why in the reason. Earlier versions are never changed.",
  saveVersionButton: "Save as a new version",
  stateChangeHeading: "Change the state",
  leaveDraftIntro: "Leaving draft makes this the first version of the protocol. It needs a level and a reason.",
  stateChangeIntro: "Each change of state is a new version in the history, with your reason.",
  stateTargetLabel: "Move to",
  stateChangeButton: "Change the state",
  stateChanged: "State changed. The new version is in the history.",
  needLevelFirst: "Please choose a level (medical or research) in the form above and save it first.",
  ackExpected: "This protocol is research level or has animal-derived items. Starting it needs your explicit confirmation.",
  ackNeeded: "Your confirmation is needed. Read the statement, tick the box and send again.",
  ackLabel: "I have read this and I confirm.",
  routeOral: "oral",
  routeSublingual: "sublingual",
  routeTopical: "topical",
  routeIntranasal: "intranasal",
  routeInhaled: "inhaled",
  routeSubcutaneous: "subcutaneous",
  routeIntramuscular: "intramuscular",
  routeOther: "other",
  fieldWhen: "When do you take it?",
  whenNone: "No schedule to tick off",
  whenDaily: "Every day",
  whenWeekdays: "On some days of the week",
  whenInterval: "Every few days",
  whenNeeded: "Only when I need it",
  fieldTimes: "Times a day",
  fieldWeekdays: "Days of the week",
  fieldEvery: "Every n days",
  fieldFirstDay: "First day",
  fieldSubstance: "Which substance is it?",
  substanceNone: "Not linked",
  substanceHint: "Linking lets the planner look for safety rules. We never guess from the name.",
  substanceSaved: "Saved link (catalog number {id})",
  substancesEmpty: "The catalog is empty, so nothing can be linked yet.",
  substancesFailed: "We could not load the catalog. A link you already saved is kept.",
  substancesRetry: "Try again",
  fieldPhase: "Phase",
  phaseNone: "Not declared",
  phaseInitiation: "Starting",
  phaseTitration: "Adjusting the dose",
  phaseMaintenance: "Stable dose",
  phaseHint: "Your safety tests can be closer together while you start or change a dose.",
  planningPublic: "Everybody can see a published protocol: what you take, when, since when and in which phase.",
  fieldRepeat: "Repeat every n days (optional)",
  repeatHint: "Your own choice. We do not suggest a number.",
  fieldOptionalTest: "Optional test",
  needFirstDay: "Choose the first day.",
  needWeekday: "Choose at least one day of the week.",
  needInterval: "Give a whole number of days, 1 to 366.",
  needFirstDayFirst: "Please choose the first day of intervention {n} in the form above and save it first.",
  weekdayNames: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
};

export const protocolStrings: Record<Locale, ProtocolStrings> = {
  en: protocolEn,
  it: protocolIt,
  zh: protocolZh,
};

export interface LibraryStrings {
  lang: string;
  titleList: string;
  titleDetail: string;
  listTitle: string;
  listIntro: string;
  loading: string;
  empty: string;
  levelResearch: string;
  levelMedical: string;
  levelNone: string;
  levelNote: string;
  publishedVersion: string;
  goalsHeading: string;
  noGoals: string;
  noMeasures: string;
  interventionsCaption: string;
  measuresCaption: string;
  colLoinc: string;
  colPurpose: string;
  forkedFrom: string;
  notForked: string;
  publicOnly: string;
  missingId: string;
  notFound: string;
  throttled: string;
  genericError: string;
  backToLibrary: string;
  forkHeading: string;
  forkIntro: string;
  forkButton: string;
  forkWorking: string;
  forkDone: string;
  forkSignIn: string;
  forkSignInLink: string;
  forkSessionEnded: string;
  forkNotFound: string;
  forkThrottled: string;
  forkFailed: string;
  checkingSession: string;
}

const libraryEn: LibraryStrings = {
  // The strings are English for every locale until translated, so the content says so (WCAG 3.1.1).
  lang: "en",
  titleList: "Protocol library — biohack.it",
  titleDetail: "Library protocol — biohack.it",
  listTitle: "Protocol library",
  listIntro:
    "Protocols that their authors have published. Anyone can read them. Each one shows only what its author chose to share.",
  loading: "Loading…",
  empty: "No protocol has been published yet.",
  levelResearch: "Research level (experimental)",
  levelMedical: "Medical level",
  levelNone: "Level not chosen",
  levelNote: "The author chose the level. It is not checked by anyone.",
  publishedVersion: "Published version: {n}",
  goalsHeading: "Goals",
  noGoals: "No goals are shared.",
  noMeasures: "No measures are shared.",
  interventionsCaption: "Interventions of the published version",
  measuresCaption: "Measures of the published version",
  colLoinc: "LOINC code",
  colPurpose: "Purpose",
  forkedFrom: "Copied from library protocol {id}, version {version}",
  notForked: "Not copied from a protocol in the library.",
  publicOnly: "Items the author kept private and genomic items are never shown here.",
  missingId: "No protocol was chosen. Pick one from the library.",
  notFound: "This protocol was not found. It may not exist, or it may no longer be published.",
  throttled: "Too many requests were made in a short time. Please wait a minute and try again.",
  genericError: "Something went wrong while loading. Please try again later.",
  backToLibrary: "Back to the library",
  forkHeading: "Copy",
  forkIntro:
    "Make your own private draft from the published version. Its interventions and measures are copied. Goals, cycles, items the author kept private and genomic items are not copied.",
  forkButton: "Copy as my draft",
  forkWorking: "Copying…",
  forkDone: "Copy created. Opening it now.",
  forkSignIn: "To copy this protocol into your own protocols, please sign in.",
  forkSignInLink: "Sign in to copy",
  forkSessionEnded: "You are not signed in, so nothing was copied. Please sign in and try again.",
  forkNotFound: "This protocol is no longer published or was not found, so nothing was copied.",
  forkThrottled: "Too many requests were made in a short time, so nothing was copied. Please wait a minute and try again.",
  forkFailed: "Something went wrong, so nothing was copied. Please try again later.",
  checkingSession: "Checking whether you are signed in…",
};

export const libraryStrings: Record<Locale, LibraryStrings> = {
  en: libraryEn,
  it: libraryIt,
  zh: libraryZh,
};

export interface SubstanceStrings {
  lang: string;
  title: string;
  heading: string;
  intro: string;
  loading: string;
  signIn: string;
  signInLink: string;
  genericError: string;
  empty: string;
  filterLabel: string;
  filterHint: string;
  noMatch: string;
  count: string;
  listHeading: string;
  classLabel: string;
  classNone: string;
  classFrom: string;
  fetchedOn: string;
  codesHeading: string;
  noCodes: string;
  codeSystem: string;
  codeValue: string;
  codeSource: string;
  codeFetched: string;
  provisional: string;
  entriesLabel: string;
  entryWithdrawn: string;
  lookupHeading: string;
  lookupIntro: string;
  lookupLabel: string;
  lookupButton: string;
  working: string;
  needName: string;
  tooMany: string;
  signedOut: string;
  failed: string;
  resolvedLine: string;
  notUnderstood: string;
  reviewItem: string;
  reviewLink: string;
  checkLink: string;
}

const substanceEn: SubstanceStrings = {
  lang: "en",
  title: "Substances — biohack.it",
  heading: "Substance catalog",
  intro: "The substances the platform knows, with the codes stored for each, where each code comes from and when it was fetched. Nothing here is advice.",
  loading: "Loading…",
  signIn: "Please sign in to see the substance catalog.",
  signInLink: "Sign in",
  genericError: "Something went wrong while loading. Please try again later.",
  empty: "The catalog has no substances yet.",
  filterLabel: "Filter the list by name",
  filterHint: "Shows the substances whose name contains what you type. It does not search synonyms; use the lookup below for that.",
  noMatch: "No substance name contains that text.",
  count: "Substances shown:",
  listHeading: "Substances",
  classLabel: "Class:",
  classNone: "not recorded",
  classFrom: "source",
  fetchedOn: "fetched on",
  codesHeading: "Codes",
  noCodes: "No code is stored for this substance.",
  codeSystem: "System",
  codeValue: "Code",
  codeSource: "Source",
  codeFetched: "Fetched on",
  provisional: "Provisional: not yet confirmed by a reviewer.",
  entriesLabel: "In the evidence catalog:",
  entryWithdrawn: "no longer published by the source",
  lookupHeading: "Look up a name",
  lookupIntro: "Type a substance name. It is matched exactly against names checked by a reviewer or accepted by a fixed rule from the evidence catalog; a name that is not matched is not guessed.",
  lookupLabel: "Substance name",
  lookupButton: "Look up",
  working: "Working…",
  needName: "Please type a name to look up.",
  tooMany: "Too many lookups in a short time. Please wait a minute and try again.",
  signedOut: "Please sign in again to look up a name.",
  failed: "The lookup did not work. Nothing was changed. Please try again.",
  resolvedLine: "Found:",
  notUnderstood: "This name was not understood. It has been queued for review by a person; nothing was guessed.",
  reviewItem: "Review item number:",
  reviewLink: "For reviewers: the review queue and synonym approval",
  checkLink: "Check a list of names",
};

export const substanceStrings: Record<Locale, SubstanceStrings> = {
  en: substanceEn,
  it: substanceIt,
  zh: substanceZh,
};

export function pickLocale(lang: string | undefined): Locale {
  const l = (lang ?? "en").toLowerCase();
  if (l.startsWith("it")) return "it";
  if (l.startsWith("zh")) return "zh";
  return "en";
}

export interface ReviewStrings {
  lang: string;
  title: string;
  heading: string;
  intro: string;
  back: string;
  loading: string;
  signIn: string;
  signInLink: string;
  forbidden: string;
  genericError: string;
  tooMany: string;
  notFound: string;
  failed: string;
  working: string;
  queueHeading: string;
  queueEmpty: string;
  submittedName: string;
  language: string;
  languageNone: string;
  reason: string;
  reasonNames: Record<string, string>;
  reasonUnknown: string;
  candidates: string;
  candidatesNone: string;
  chooseLabel: string;
  choosePrompt: string;
  chooseCandidates: string;
  chooseOthers: string;
  needChoice: string;
  resolveButton: string;
  rejectButton: string;
  rejectAsk: string;
  rejectConfirm: string;
  rejectCancel: string;
  resolvedTo: string;
  rejected: string;
  substanceNumber: string;
  synonymHeading: string;
  synonymIntro: string;
  synonymEmpty: string;
  synonymFor: string;
  synonymSource: string;
  synonymShown: string;
  synonymMore: string;
  sourceNone: string;
  approveButton: string;
  approved: string;
  codesHeading: string;
  codesIntro: string;
  codesEmpty: string;
  codesPage: string;
  codesOutcome: string;
  outcomeNames: Record<string, string>;
  outcomeUnknown: string;
  codesFound: string;
  codesNotFound: string;
  codesCid: string;
  codesSame: string;
  codesChecked: string;
  codesRetry: string;
  codesPrevious: string;
  codesNext: string;
}

const reviewEn: ReviewStrings = {
  lang: "en",
  title: "Review names — biohack.it",
  heading: "Review queue and synonyms",
  intro:
    "For reviewers. Names that the lookup did not understand wait here. Choose the substance yourself, or reject the name; nothing is chosen for you. Suggested substances are only suggestions.",
  back: "Back to the substance catalog",
  loading: "Loading…",
  signIn: "Please sign in to use this page.",
  signInLink: "Sign in",
  forbidden: "This page is for reviewers only. Your account is not a reviewer account.",
  genericError: "Something went wrong while loading. Please try again later.",
  tooMany: "Too many requests in a short time. Please wait a minute and try again.",
  notFound: "This entry no longer exists. Nothing was changed. Please reload the page.",
  failed: "That did not work. Nothing was changed. Please try again.",
  working: "Working…",
  queueHeading: "Names waiting for review",
  queueEmpty: "No name is waiting for review.",
  submittedName: "Submitted name:",
  language: "Language:",
  languageNone: "not given",
  reason: "Why it was queued:",
  reasonNames: {
    no_match: "No substance in the catalog matches this name.",
    unreviewed_synonym: "The name matches a synonym that no reviewer has approved yet.",
    near_match: "The name is close to a known name but not the same.",
    several_substances: "The name matches more than one substance.",
    no_code: "The matching substance has no stored code.",
  },
  reasonUnknown: "The system gave a reason this page does not know.",
  candidates: "Suggested substances (not chosen):",
  candidatesNone: "none suggested",
  chooseLabel: "Substance for this name",
  choosePrompt: "Choose a substance",
  chooseCandidates: "Suggested",
  chooseOthers: "All other substances",
  needChoice: "Please choose a substance first. Nothing was sent.",
  resolveButton: "Resolve to the chosen substance",
  rejectButton: "Reject this name",
  rejectAsk: "Reject this name? It leaves the queue and is not linked to any substance.",
  rejectConfirm: "Yes, reject it",
  rejectCancel: "Keep it in the queue",
  resolvedTo: "Resolved to:",
  rejected: "Rejected. It is no longer in the queue.",
  substanceNumber: "Substance number",
  synonymHeading: "Synonyms not yet reviewed",
  synonymIntro: "Two kinds of names from the evidence catalog are accepted by a fixed rule and are not listed here: a clear main name, and a name that two sources give for the same compound. The names below find a substance only after a reviewer approves them. Check the language and the source before you approve.",
  synonymEmpty: "No synonym is waiting for approval.",
  synonymFor: "For substance:",
  synonymSource: "Source:",
  synonymShown: "Synonyms shown:",
  synonymMore: "Show more synonyms",
  sourceNone: "not given",
  approveButton: "Approve this synonym",
  approved: "Approved. This synonym is now marked as reviewed.",
  codesHeading: "Catalog entries without a clear compound code",
  codesIntro: "The names of each entry in the evidence catalog are looked up on PubChem, a public database of compounds. The entries below need a person to look at them. This list only shows what was found: nothing is chosen, merged or changed here.",
  codesEmpty: "No entry needs a look.",
  codesPage: "Entries: {count}. Page {page} of {pages}.",
  codesOutcome: "What happened:",
  outcomeNames: {
    agreed: "The names agree on one compound, but another substance has the same one.",
    no_compound: "No name leads to a compound.",
    only_main_name: "Only the main name leads to a compound. No other name confirms it.",
    main_name_not_found: "The main name leads to no compound, but another name does.",
    main_name_several: "The main name leads to more than one compound.",
    names_disagree: "Another name leads to a different compound, or to more than one.",
    stored_code_differs: "The substance has a compound number that a person entered, and the names do not lead to the same one.",
  },
  outcomeUnknown: "The system gave an outcome this page does not know.",
  codesFound: "Compound numbers on PubChem (CID) for each name:",
  codesNotFound: "none found",
  codesCid: "Number the names agree on:",
  codesSame: "Other substances with the same compound:",
  codesChecked: "Date of this result:",
  codesRetry: "Load this list again",
  codesPrevious: "Previous entries",
  codesNext: "Next entries",
};

export const reviewStrings: Record<Locale, ReviewStrings> = {
  en: reviewEn,
  it: reviewIt,
  zh: reviewZh,
};

export interface MoreStrings {
  lang: string;
  title: string;
  intro: string;
  sections: { href: string; label: string }[];
}

const moreEn: MoreStrings = {
  lang: "en",
  title: "More",
  intro: "All sections of the app.",
  sections: [
    { href: "/start", label: "Start with your AI" },
    { href: "/drafts", label: "Paste from your AI" },
    { href: "/catalog", label: "Evidence catalog" },
    { href: "/library", label: "Protocol library" },
    { href: "/substances", label: "Substances" },
    { href: "/therapies", label: "Therapies" },
    { href: "/products", label: "Products" },
    { href: "/labs", label: "Lab reports" },
    { href: "/labs/completeness", label: "Lab completeness" },
    { href: "/planner", label: "Your planner" },
    { href: "/intakes", label: "Intakes" },
    { href: "/exercise", label: "Exercise" },
    { href: "/nutrition", label: "Nutrition" },
    { href: "/settings", label: "Settings" },
  ],
};

export const moreStrings: Record<Locale, MoreStrings> = { en: moreEn, it: moreIt, zh: moreZh };

export interface TherapiesStrings {
  lang: string;
  title: string;
  intro: string;
  loading: string;
  loadError: string;
  saveError: string;
  typeHeading: string;
  typeHint: string;
  typeName: string;
  parameterLegend: string;
  parameterName: string;
  parameterUnit: string;
  addParameter: string;
  removeParameter: string;
  addType: string;
  typeAdded: string;
  needTypeName: string;
  setupHeading: string;
  needType: string;
  therapyType: string;
  chooseType: string;
  cadenceMode: string;
  modes: Record<string, string>;
  timesPerDay: string;
  weekdays: string;
  weekdayNames: string[];
  intervalDays: string;
  startDate: string;
  valuesLegend: string;
  valuesHint: string;
  value: string;
  unit: string;
  definedUnit: string;
  needUnitFor: string;
  needStart: string;
  needMode: string;
  needDays: string;
  addTherapy: string;
  therapyAdded: string;
  listHeading: string;
  noTherapies: string;
  startsOn: string;
  noValues: string;
  showSessions: string;
  hideSessions: string;
  sessionsLoading: string;
  sessionsError: string;
  noSessions: string;
  noState: string;
  states: Record<string, string>;
  nextPage: string;
  working: string;
  createLegend: string;
  fromDate: string;
  toDate: string;
  createSessions: string;
  needWindow: string;
  sessionsCreated: string;
  noneInWindow: string;
  windowReversed: string;
  stateSetAt: string;
  stateSaved: string;
  sessionGone: string;
  tooMany: string;
}

const therapiesEn: TherapiesStrings = {
  lang: "en",
  title: "Therapies",
  intro:
    "Add your own kinds of therapy, set one up with its schedule and values, and see its stored sessions. Nothing is filled in for you: no dose, no default and no range comes from this app.",
  loading: "Loading…",
  loadError: "Could not load this part. Try again later.",
  saveError: "This could not be saved.",
  typeHeading: "Add a kind of therapy",
  typeHint: "A kind of therapy has a name and parameters. Each parameter has a name and a unit.",
  typeName: "Name of the kind of therapy",
  parameterLegend: "Parameters",
  parameterName: "Parameter name",
  parameterUnit: "Parameter unit",
  addParameter: "Add a parameter",
  removeParameter: "Remove parameter",
  addType: "Add kind of therapy",
  typeAdded: "Kind of therapy added.",
  needTypeName: "Give the kind of therapy a name.",
  setupHeading: "Set up a therapy",
  needType: "Add a kind of therapy first.",
  therapyType: "Kind of therapy",
  chooseType: "Choose one",
  cadenceMode: "How often",
  modes: { daily: "Every day", days_of_week: "On certain weekdays", interval: "Every few days" },
  timesPerDay: "Sessions per day",
  weekdays: "Weekdays",
  weekdayNames: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
  intervalDays: "Days between sessions",
  startDate: "Starts on",
  valuesLegend: "Values",
  valuesHint: "Optional. A value needs its unit. Leave a value empty to store none.",
  value: "Value",
  unit: "Unit",
  definedUnit: "unit of this parameter:",
  needUnitFor: "Give a unit for the value of",
  needStart: "Give a start date.",
  needMode: "Choose how often.",
  needDays: "Choose at least one weekday.",
  addTherapy: "Set up therapy",
  therapyAdded: "Therapy set up.",
  listHeading: "Your therapies",
  noTherapies: "You have not set up a therapy yet.",
  startsOn: "starts",
  noValues: "No values stored.",
  showSessions: "Show sessions",
  hideSessions: "Hide sessions",
  sessionsLoading: "Loading sessions…",
  sessionsError: "Could not load the sessions.",
  noSessions: "No sessions are stored for this therapy.",
  noState: "No state",
  states: { done: "Done", partial: "Partial", skipped: "Skipped", missed: "Missed" },
  nextPage: "Next sessions",
  working: "Saving…",
  createLegend: "Create sessions for a window",
  fromDate: "First day",
  toDate: "Last day",
  createSessions: "Create sessions",
  needWindow: "Give the first and the last day.",
  sessionsCreated: "Sessions for this window are stored, none marked yet unless you marked them.",
  noneInWindow: "No sessions fall in this window. Check the days and the therapy start date.",
  windowReversed: "The first day must not be after the last day.",
  stateSetAt: "set at",
  stateSaved: "State saved.",
  sessionGone: "This therapy or session was not found. Reload the page.",
  tooMany: "Too many requests. Wait a moment and try again.",
};

export const therapiesStrings: Record<Locale, TherapiesStrings> = {
  en: therapiesEn,
  it: therapiesIt,
  zh: therapiesZh,
};

export interface ProductsStrings {
  lang: string;
  title: string;
  intro: string;
  loading: string;
  loadError: string;
  signIn: string;
  signInLink: string;
  notFound: string;
  tooMany: string;
  saveError: string;
  working: string;
  addHeading: string;
  productName: string;
  labelSource: string;
  fetchedOn: string;
  addProduct: string;
  productAdded: string;
  needName: string;
  needSource: string;
  needDate: string;
  listHeading: string;
  noProducts: string;
  labelFrom: string;
  fetched: string;
  noIngredients: string;
  ingredientsHeading: string;
  noAmount: string;
  perUnit: string;
  noUnit: string;
  ingredientSource: string;
  substance: string;
  chooseSubstance: string;
  noCatalog: string;
  amount: string;
  amountHint: string;
  unit: string;
  addIngredient: string;
  ingredientAdded: string;
  needSubstance: string;
  needUnit: string;
  edit: string;
  save: string;
  cancel: string;
  ingredientSaved: string;
  substanceFixed: string;
  remove: string;
  confirmRemove: string;
  confirmYes: string;
  ingredientRemoved: string;
  nothingChanged: string;
  refreshFailed: string;
  fields: Record<string, string>;
}

const productsEn: ProductsStrings = {
  lang: "en",
  title: "Products",
  intro:
    "Your own products and the ingredients their labels declare. Every product and every ingredient carries the label it comes from. Amounts are shown exactly as stored: nothing is estimated, added up or converted.",
  loading: "Loading…",
  loadError: "Could not load your products. Try again later.",
  signIn: "Please sign in to see your products.",
  signInLink: "Sign in",
  notFound: "This product or ingredient was not found. Reload the page.",
  tooMany: "Too many requests. Wait a moment and try again.",
  saveError: "This could not be saved. Nothing was changed.",
  working: "Saving…",
  addHeading: "Add a product",
  productName: "Product name",
  labelSource: "Label source",
  fetchedOn: "Label fetch date",
  addProduct: "Add product",
  productAdded: "Product added.",
  needName: "Give the product a name.",
  needSource: "Say where the label comes from.",
  needDate: "Give the date you fetched the label.",
  listHeading: "Your products",
  noProducts: "You have not added a product yet.",
  labelFrom: "Label source:",
  fetched: "fetched on",
  noIngredients: "No ingredients declared yet.",
  ingredientsHeading: "Ingredients",
  noAmount: "no amount on the label",
  perUnit: "per unit",
  noUnit: "no unit",
  ingredientSource: "Label source:",
  substance: "Substance",
  chooseSubstance: "Choose a substance",
  noCatalog: "The substance catalog is empty, so no ingredient can be declared yet.",
  amount: "Amount per unit",
  amountHint: "As printed on the label, for example 500 or 0.25. Leave empty if the label gives no amount.",
  unit: "Unit",
  addIngredient: "Declare ingredient",
  ingredientAdded: "Ingredient declared.",
  needSubstance: "Choose a substance.",
  needUnit: "Give a unit for the amount, or empty the amount.",
  edit: "Edit",
  save: "Save",
  cancel: "Cancel",
  ingredientSaved: "Ingredient saved.",
  substanceFixed: "The substance cannot be changed. Remove this ingredient and declare another.",
  remove: "Remove",
  confirmRemove: "Remove this ingredient from the product?",
  confirmYes: "Yes, remove",
  ingredientRemoved: "Ingredient removed.",
  nothingChanged: "Nothing was changed.",
  refreshFailed: "The list could not be refreshed, so it may be out of date. Reload the page to see it.",
  fields: {
    name: "Name",
    label_source: "Label source",
    label_fetched_on: "Fetch date",
    substance: "Substance",
    amount_per_unit: "Amount per unit",
    unit: "Unit",
    detail: "Request",
  },
};

export const productsStrings: Record<Locale, ProductsStrings> = {
  en: productsEn,
  it: productsIt,
  zh: productsZh,
};

export interface CheckStrings {
  lang: string;
  title: string;
  heading: string;
  intro: string;
  namesLabel: string;
  namesHint: string;
  languageLabel: string;
  languageHint: string;
  checkButton: string;
  working: string;
  needNames: string;
  tooManyNames: string;
  catalogFailed: string;
  summaryHeading: string;
  submitted: string;
  recognised: string;
  notUnderstood: string;
  itemsHeading: string;
  recognisedAs: string;
  correctedTo: string;
  leftOut: string;
  chooseLabel: string;
  chooseSubstance: string;
  needSubstance: string;
  correctButton: string;
  leaveOutButton: string;
  confirmLeaveOut: string;
  confirmYes: string;
  cancel: string;
  decided: string;
  saveButton: string;
  saveHint: string;
  saved: string;
  checkAnother: string;
  signIn: string;
  signInLink: string;
  notFound: string;
  tooMany: string;
  failed: string;
  nothingChanged: string;
  refreshFailed: string;
  readAgain: string;
  readAgainDone: string;
  backLink: string;
}

const checkEn: CheckStrings = {
  lang: "en",
  title: "Check a list of substances — biohack.it",
  heading: "Check a list of substances",
  intro:
    "Paste substance names, one per line. Each name is matched exactly against the catalog, as in the name lookup; a name that is not matched is not guessed, and is queued for review by a person. You decide each name that was not understood, then save the list.",
  namesLabel: "Substance names, one per line",
  namesHint: "At most 50 names. Blank lines are ignored.",
  languageLabel: "Language of the names (optional)",
  languageHint: "For example en or it. It is sent with every name and does not change how names are matched.",
  checkButton: "Check the list",
  working: "Working…",
  needNames: "Please type at least one name.",
  tooManyNames: "Too many names. Please send at most 50 at a time.",
  catalogFailed: "The catalog could not be read, so a name cannot be corrected now. You can still leave names out.",
  summaryHeading: "Result",
  submitted: "submitted",
  recognised: "recognised",
  notUnderstood: "not understood",
  itemsHeading: "Names",
  recognisedAs: "Recognised as",
  correctedTo: "Corrected to",
  leftOut: "Left out of the list.",
  chooseLabel: "Correct to a substance",
  chooseSubstance: "Choose a substance",
  needSubstance: "Choose a substance.",
  correctButton: "Use this substance",
  leaveOutButton: "Leave this name out",
  confirmLeaveOut: "Leave this name out of the list?",
  confirmYes: "Yes, leave it out",
  cancel: "Cancel",
  decided: "Decision saved. The same name elsewhere in the list follows it.",
  saveButton: "Save the list",
  saveHint: "Decide every name that was not understood to save the list.",
  saved: "The list is saved. It cannot be changed any more.",
  checkAnother: "Check another list",
  signIn: "Please sign in again.",
  signInLink: "Sign in",
  notFound: "This list was not found.",
  tooMany: "Too many requests in a short time. Please wait a minute and try again.",
  failed: "That did not work. Please try again.",
  nothingChanged: "Nothing was changed.",
  refreshFailed: "Your decision was saved, but the list could not be refreshed. Press “Read the list again” to see it.",
  readAgain: "Read the list again",
  readAgainDone: "The list was read again.",
  backLink: "Back to the substance catalog",
};

export const checkStrings: Record<Locale, CheckStrings> = {
  en: checkEn,
  it: checkIt,
  zh: checkZh,
};

/** The marker chart and its table (M09 f3). */
export interface MarkerStrings {
  summary: string;
  summaryOne: string;
  oneResult: string;
  axisNote: string;
  showTable: string;
  moreSpans: string;
  colDate: string;
  colValue: string;
  colUnit: string;
  colLaboratory: string;
  colMethod: string;
  colState: string;
  colActive: string;
  colLabRange: string;
  colOptimalRange: string;
  colSafety: string;
  rangeLaboratory: string;
  rangeOptimal: string;
  rangeSafety: string;
  statusInside: string;
  statusAbove: string;
  statusBelow: string;
  statusNotComparable: string;
  statusNone: string;
}

const markerEn: MarkerStrings = {
  summary: "{n} results, from {first} to {last}. Latest: {value} {unit} on {date}.",
  summaryOne: "1 result, from {first} to {last}. Latest: {value} {unit} on {date}.",
  oneResult: "One result. A second one is needed to compare.",
  axisNote: "The vertical axis does not start at zero.",
  showTable: "Show as table",
  moreSpans: "{n} more in the table",
  colDate: "Date",
  colValue: "Value",
  colUnit: "Unit",
  colLaboratory: "Laboratory",
  colMethod: "Method",
  colState: "State",
  colActive: "Active interventions",
  colLabRange: "Laboratory range",
  colOptimalRange: "Optimal range",
  colSafety: "Safety threshold",
  rangeLaboratory: "Laboratory range",
  rangeOptimal: "Optimal range",
  rangeSafety: "Safety threshold",
  statusInside: "inside",
  statusAbove: "above",
  statusBelow: "below",
  statusNotComparable: "not comparable",
  statusNone: "none stored",
};

export const markerStrings: Record<Locale, MarkerStrings> = {
  en: markerEn,
  it: markerIt,
  zh: markerZh,
};

/** Sentences for every status, reason, signal, action and contract code of M09 (f1). */
export interface DashboardStrings {
  code: Record<string, string>;
}

const dashboardEn: DashboardStrings = {
  code: {
    ok: "Available",
    not_determinable: "Not determinable from the stored data",
    unavailable: "Not available on this instance",
    inside: "Inside the range",
    above: "Above the limit",
    below: "Below the limit",
    not_comparable: "Not comparable in this unit",
    none: "None stored",
    no_results: "No results are stored for this marker.",
    no_dated_result: "No result has a date.",
    no_value_in_analyte_unit: "No result has a value in the marker's unit.",
    all_results_excluded: "Every result is withdrawn or marked as possibly wrong.",
    no_range: "No range with a source is stored.",
    no_reference_range: "We have no range with a source. The range of your laboratory is shown if you entered it.",
    no_range_for_person: "Our ranges do not cover your age or sex, or your profile does not say them.",
    range_contested: "A range is being checked. We do not use it yet.",
    no_safety_threshold: "We have no critical limit with a source for this indicator. Critical values are not checked.",
    threshold_contested: "A critical limit is being checked. Until then critical values are not checked for this indicator.",
    threshold_one_side_only: "We only check one side. We have no limit for the other side.",
    unchecked_side_low: "We only check values that are too high. We have no limit for values that are too low.",
    unchecked_side_high: "We only check values that are too low. We have no limit for values that are too high.",
    ambiguous_several_thresholds: "Several safety thresholds are stored, so none is shown.",
    no_birth_date: "The date of birth is missing.",
    no_sex: "The sex is missing.",
    no_groups_defined: "No grouping is defined yet.",
    no_clock_reading: "No biological clock reading is available.",
    inputs_undated: "The clock inputs have no date.",
    no_uncertainty_source: "No uncertainty with a source is stored.",
    analyte_not_mapped: "An input of the clock is not mapped to a marker.",
    missing_input: "An input of the clock is missing.",
    not_finite_input: "An input of the clock is not a finite number.",
    ambiguous_analyte: "More than one marker matches an input of the clock.",
    unit_not_convertible: "An input of the clock is in a unit that cannot be converted.",
    crp_not_positive: "The C-reactive protein value must be above zero.",
    mortality_score_out_of_range: "The mortality score is outside the range of the clock.",
    no_rule: "No trend rule with a source is stored.",
    insufficient_points: "Too few results are available for a trend.",
    insufficient_span: "The results cover too few days for a trend.",
    module_not_available: "This part is not available on this instance yet.",
    critical_value: "The latest value is outside the stored safety threshold.",
    sustained_trend: "The results follow a trend that passes the stored rule.",
    sudden_jump: "The latest value differs from the previous one by more than the stored rule allows.",
    overdue: "A planned test is past its date.",
    to_do_now: "A planned test is due now.",
    off_track: "The marked intakes were below the plan.",
    add_lab_report: "Add a lab report: type in the results of a blood test.",
    import_csv: "Import a file: read results from a CSV file.",
    describe_protocol: "Describe your protocol: write down what you take and why.",
    mark_today: "Mark today: say what you took today.",
    confirm_results: "Confirm your results: some results are not confirmed yet.",
    prepare_for_doctor: "Prepare for my doctor: make a sheet you can print or share.",
    cohort: "Comparison with other people",
    percentile: "Population percentile",
    evidence: "Published evidence",
    not_an_object: "The request was not a JSON object.",
    unknown_key: "The request held a field that is not allowed.",
    unknown_selection: "The selection names an item that cannot be chosen.",
    empty_selection: "Choose at least one item for the sheet.",
    too_long: "A text is too long for the sheet.",
    wrong_type: "A field has the wrong type.",
    too_many_sheets: "You already have the maximum number of sheets.",
  },
};

export const dashboardStrings: Record<Locale, DashboardStrings> = {
  en: dashboardEn,
  it: dashboardIt,
  zh: dashboardZh,
};
