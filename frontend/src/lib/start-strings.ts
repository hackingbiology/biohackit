// SPDX-License-Identifier: AGPL-3.0-or-later
// biohack.it — open-source biohacking platform
// Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
// Full license text: https://www.gnu.org/licenses/agpl-3.0.html
import type { Locale } from "@/lib/i18n";

export type ClientId = "claude" | "chatgpt" | "gemini" | "mistral" | "qwen" | "deepseek";
export type FactName =
  | "photos" | "pdf" | "video_file" | "live_video" | "skill_upload" | "mcp" | "mcp_on_phone" | "cards" | "scheduled";

export interface StartText {
  lang: string;
  title: string;
  intro: string;
  bring: string;
  which: string;
  now: string;
  steps: { copy: string; open: string; paste: string; show: string; check: string; finish: string };
  copyButton: string;
  copied: string;
  copyFailed: string;
  openButton: string;
  read: string;
  readLabel: string;
  sees: string;
  seesText: string;
  easier: string;
  easierIntro: string;
  skillTitle: string;
  mcpTitle: string;
  notReady: string;
  facts: string;
  factNames: Record<FactName, string>;
  values: Record<"yes" | "limited" | "no" | "unknown", string>;
  source: string;
  checked: string;
  noAi: string;
  noAiLink: string;
  clients: Record<ClientId, { tip: string; skill: string; mcp: string }>;
}

/** What the AI reads before the instructions, in the language of the person. */
export const startStrings: Record<Locale, StartText> = {
  en: {
    lang: "en",
    title: "Start with your AI",
    intro: "Show the AI you already use what you take and your blood tests. It asks you the questions, one at a time.",
    bring: "At the end you get a text. Paste it here and save the blood test results you choose. Products and data about you cannot be saved yet.",
    which: "Which AI do you use?",
    now: "Try now with {name}",
    steps: {
      copy: "Copy the instructions.",
      open: "Open a new chat.",
      paste: "Paste and send. The AI asks where you want to start.",
      show: "Show one product at a time, front and back. Cover name and address on pharmacy labels.",
      check: "Answer by typing or by voice: how much, when, since when.",
      finish: "Check the final table with the boxes in your hand. Correct what is wrong.",
    },
    copyButton: "Copy the instructions",
    copied: "Instructions copied",
    copyFailed: "The copy did not work. Select the text below and copy it.",
    openButton: "Open {name}",
    read: "Read the instructions",
    readLabel: "Instructions for your AI",
    sees: "What your AI sees",
    seesText: "Everything you show or write goes to the company that offers the AI and follows its privacy rules. You can try with two or three products only.",
    easier: "Make it easier next time",
    easierIntro: "You need a computer for these steps. After that, the phone is enough.",
    skillTitle: "Load the instructions once",
    mcpTitle: "Connect biohack.it",
    notReady: "The connection is not ready yet: we are testing it.",
    facts: "What {name} can do",
    factNames: {
      photos: "Read photos", pdf: "Read a PDF", video_file: "Read a recorded video", live_video: "Live video",
      skill_upload: "Keep our instructions", mcp: "Connect to biohack.it", mcp_on_phone: "Connection on the phone",
      cards: "Show our cards in the chat", scheduled: "Reminders",
    },
    values: { yes: "yes", limited: "with limits", no: "no", unknown: "not known yet" },
    source: "official page",
    checked: "Read on the official pages on {date}. We have not tried these steps on every phone.",
    noAi: "No AI?",
    noAiLink: "Search a substance in the catalog",
    clients: {
      claude: {
        tip: "The free plan is enough. Photos and PDF work; the official page does not list videos.",
        skill: "On claude.ai: Settings → Capabilities, turn on code execution. Then Customize → Skills → + → Create skill → Upload a skill.",
        mcp: "On claude.ai: Settings → Connectors → Add custom connector. Works on every plan; the free plan allows one.",
      },
      chatgpt: {
        tip: "The free plan reads a limited number of photos. Live video is on the phone with Plus and Pro.",
        skill: "Not clear yet: the pages of OpenAI do not agree on personal plans.",
        mcp: "On chatgpt.com, only with Plus or Pro: turn on Developer mode, then Plugins → + → Add custom MCP server.",
      },
      gemini: {
        tip: "It also reads a recorded video: up to 5 minutes in total without a paid plan.",
        skill: "On gemini.google.com, if you are 18 or over: Skills → upload the file. Not possible from the phone.",
        mcp: "Google allows it only in the United States and in English. Elsewhere, copy and paste.",
      },
      mistral: {
        tip: "It was called Le Chat. It reads photos and PDF.",
        skill: "Create a skill in the editor of Vibe and paste our instructions.",
        mcp: "On the web: Connectors → + Add Connector → Custom MCP Connector. Also on the free plan.",
      },
      qwen: {
        tip: "In the app you can load several photos together. In China the app is called 千问.",
        skill: "We found no official page for personal accounts. Copy and paste each time.",
        mcp: "We found no official page for personal accounts. Use copy and paste.",
      },
      deepseek: {
        tip: "It may not read photos of labels. Tell it by voice or by typing what you take, and load the PDF of the report.",
        skill: "We found no official page for the app. Copy and paste each time.",
        mcp: "We found no official page for the app. Use copy and paste.",
      },
    },
  },
  it: {
    lang: "it",
    title: "Inizia con la tua AI",
    intro: "Mostra all'AI che usi già quello che prendi e le tue analisi. Ti fa le domande lei, una alla volta.",
    bring: "Alla fine ottieni un testo. Incollalo qui e salva i risultati delle analisi che scegli. Prodotti e dati su di te non si possono ancora salvare.",
    which: "Quale AI usi?",
    now: "Prova subito con {name}",
    steps: {
      copy: "Copia le istruzioni.",
      open: "Apri una chat nuova.",
      paste: "Incolla e invia. L'AI ti chiede da dove vuoi partire.",
      show: "Mostra un prodotto alla volta, fronte e retro. Copri nome e indirizzo sulle etichette di farmacia.",
      check: "Rispondi scrivendo o a voce: quanto, quando, da quando.",
      finish: "Controlla la tabella finale con le scatole in mano. Correggi quello che non torna.",
    },
    copyButton: "Copia le istruzioni",
    copied: "Istruzioni copiate",
    copyFailed: "La copia non è riuscita. Seleziona il testo qui sotto e copialo.",
    openButton: "Apri {name}",
    read: "Leggi le istruzioni",
    readLabel: "Istruzioni per la tua AI",
    sees: "Che cosa vede la tua AI",
    seesText: "Tutto quello che mostri o scrivi arriva all'azienda che offre l'AI e segue le sue regole sulla privacy. Puoi provare anche solo con due o tre prodotti.",
    easier: "Rendilo più comodo per la prossima volta",
    easierIntro: "Per questi passi serve un computer. Dopo basta il telefono.",
    skillTitle: "Carica le istruzioni una volta sola",
    mcpTitle: "Collega biohack.it",
    notReady: "Il collegamento non è ancora pronto: lo stiamo provando.",
    facts: "Che cosa sa fare {name}",
    factNames: {
      photos: "Legge le foto", pdf: "Legge un PDF", video_file: "Legge un video registrato", live_video: "Video dal vivo",
      skill_upload: "Conserva le nostre istruzioni", mcp: "Si collega a biohack.it", mcp_on_phone: "Collegamento dal telefono",
      cards: "Mostra le nostre schede nella chat", scheduled: "Promemoria",
    },
    values: { yes: "sì", limited: "con limiti", no: "no, non può", unknown: "non si sa ancora" },
    source: "pagina ufficiale",
    checked: "Letto sulle pagine ufficiali il {date}. Non abbiamo provato questi passi su ogni telefono.",
    noAi: "Niente AI?",
    noAiLink: "Cerca una sostanza nel catalogo",
    clients: {
      claude: {
        tip: "Basta il piano gratuito. Foto e PDF funzionano; la pagina ufficiale non elenca i video.",
        skill: "Su claude.ai: Settings → Capabilities, attiva l'esecuzione di codice. Poi Customize → Skills → + → Create skill → Upload a skill.",
        mcp: "Su claude.ai: Settings → Connectors → Add custom connector. Vale per tutti i piani; quello gratuito ne permette uno.",
      },
      chatgpt: {
        tip: "Il piano gratuito legge un numero limitato di foto. Il video dal vivo c'è sul telefono con Plus e Pro.",
        skill: "Non è ancora chiaro: le pagine di OpenAI non sono concordi sui piani personali.",
        mcp: "Su chatgpt.com, solo con Plus o Pro: attiva Developer mode, poi Plugins → + → Add custom MCP server.",
      },
      gemini: {
        tip: "Legge anche un video registrato: fino a 5 minuti in tutto senza un piano a pagamento.",
        skill: "Su gemini.google.com, se hai almeno 18 anni: Skills → carica il file. Dal telefono non si può.",
        mcp: "Google lo permette solo negli Stati Uniti e in inglese. Altrove si copia e incolla.",
      },
      mistral: {
        tip: "Prima si chiamava Le Chat. Legge foto e PDF.",
        skill: "Crea una skill nell'editor di Vibe e incolla le nostre istruzioni.",
        mcp: "Sul web: Connectors → + Add Connector → Custom MCP Connector. Anche con il piano gratuito.",
      },
      qwen: {
        tip: "Nell'app puoi caricare più foto insieme. In Cina l'app si chiama 千问.",
        skill: "Non abbiamo trovato una pagina ufficiale per gli account personali. Copia e incolla ogni volta.",
        mcp: "Non abbiamo trovato una pagina ufficiale per gli account personali. Usa copia e incolla.",
      },
      deepseek: {
        tip: "Potrebbe non leggere le foto delle etichette. Racconta a voce o scrivi che cosa prendi, e carica il PDF del referto.",
        skill: "Non abbiamo trovato una pagina ufficiale per l'app. Copia e incolla ogni volta.",
        mcp: "Non abbiamo trovato una pagina ufficiale per l'app. Usa copia e incolla.",
      },
    },
  },
  zh: {
    lang: "zh",
    title: "用你的 AI 开始",
    intro: "把你正在服用的产品和化验单给你常用的 AI 看。它会一次问你一个问题。",
    bring: "最后你会得到一段文字。把它粘贴到这里，保存你选择的化验结果。产品和关于你的信息还不能保存。",
    which: "你用哪个 AI？",
    now: "现在就用 {name} 试试",
    steps: {
      copy: "复制说明。",
      open: "打开一个新对话。",
      paste: "粘贴并发送。AI 会问你想从哪里开始。",
      show: "一次展示一个产品，正面和背面。遮住药房标签上的姓名和地址。",
      check: "打字或用语音回答：吃多少、什么时候吃、从什么时候开始。",
      finish: "手里拿着包装，核对最后的表格。改正不对的地方。",
    },
    copyButton: "复制说明",
    copied: "说明已复制",
    copyFailed: "复制没有成功。请选中下面的文字并复制。",
    openButton: "打开 {name}",
    read: "阅读说明",
    readLabel: "给你的 AI 的说明",
    sees: "你的 AI 能看到什么",
    seesText: "你展示或写下的一切都会发送给提供该 AI 的公司，并遵守它的隐私规则。你也可以只用两三个产品试试。",
    easier: "让下次更方便",
    easierIntro: "这些步骤需要用电脑。之后用手机就够了。",
    skillTitle: "只加载一次说明",
    mcpTitle: "连接 biohack.it",
    notReady: "连接功能还没准备好：我们正在测试。",
    facts: "{name} 能做什么",
    factNames: {
      photos: "读取照片", pdf: "读取 PDF", video_file: "读取录好的视频", live_video: "实时视频",
      skill_upload: "保存我们的说明", mcp: "连接 biohack.it", mcp_on_phone: "在手机上使用连接",
      cards: "在对话中显示我们的卡片", scheduled: "提醒",
    },
    values: { yes: "可以", limited: "有限制", no: "不可以", unknown: "还不清楚" },
    source: "官方页面",
    checked: "{date} 查阅官方页面。我们没有在每种手机上试过这些步骤。",
    noAi: "不用 AI？",
    noAiLink: "在目录中查找物质",
    clients: {
      claude: {
        tip: "免费版就够用。可以读照片和 PDF；官方页面没有列出视频。",
        skill: "在 claude.ai：Settings → Capabilities，打开代码执行。然后 Customize → Skills → + → Create skill → Upload a skill。",
        mcp: "在 claude.ai：Settings → Connectors → Add custom connector。所有版本都可以；免费版只能加一个。",
      },
      chatgpt: {
        tip: "免费版能读的照片数量有限。手机上的实时视频需要 Plus 或 Pro。",
        skill: "还不清楚：OpenAI 的页面对个人版的说法不一致。",
        mcp: "在 chatgpt.com，仅限 Plus 或 Pro：打开 Developer mode，然后 Plugins → + → Add custom MCP server。",
      },
      gemini: {
        tip: "也能读录好的视频：没有付费版时总共最多 5 分钟。",
        skill: "在 gemini.google.com，需年满 18 岁：Skills → 上传文件。手机上不能上传。",
        mcp: "Google 目前只在美国、用英语时允许。其他地方请复制粘贴。",
      },
      mistral: {
        tip: "以前叫 Le Chat。可以读照片和 PDF。",
        skill: "在 Vibe 的编辑器里新建一个 skill，粘贴我们的说明。",
        mcp: "在网页上：Connectors → + Add Connector → Custom MCP Connector。免费版也可以。",
      },
      qwen: {
        tip: "在应用里可以一次上传多张照片。在中国，应用名为千问。",
        skill: "我们没有找到面向个人账户的官方页面。请每次复制粘贴。",
        mcp: "我们没有找到面向个人账户的官方页面。请使用复制粘贴。",
      },
      deepseek: {
        tip: "它可能读不了标签照片。请用语音或文字告诉它你在吃什么，并上传化验单 PDF。",
        skill: "我们没有找到该应用的官方页面。请每次复制粘贴。",
        mcp: "我们没有找到该应用的官方页面。请使用复制粘贴。",
      },
    },
  },
};

/** First line of what is copied: it fixes the language of the conversation. */
export const PROMPT_START: Record<Locale, string> = {
  en: "Follow these instructions with me now. Speak English.",
  it: "Follow these instructions with me now. Speak Italian.",
  zh: "Follow these instructions with me now. Speak Simplified Chinese.",
};
