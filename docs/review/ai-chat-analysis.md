# Usare biohack.it dalla propria AI: analisi

Ticket [#716](https://github.com/hackingbiology/biohackit/issues/716), parte di [#715](https://github.com/hackingbiology/biohackit/issues/715). Fonti lette il 31 dicembre 2026. Il progetto che ne deriva è in [ai-chat-design.md](ai-chat-design.md).

**Come leggere questa pagina.** «Dichiara» vuol dire che lo scrive il produttore e noi non l'abbiamo provato. Nessun prodotto è stato provato con un account. Le regole di queste piattaforme cambiano spesso: prima di costruire si rilegge la pagina ufficiale.

## 1. In breve
1. **Si può fare.** Un server MCP più alcune schede grafiche permette di registrare, consultare e confermare senza uscire dalla chat.
2. **Claude a pagamento è la prima scelta.** Si collega con un link, dal web, e poi funziona anche sul telefono. Mostra le nostre schede e carica le nostre istruzioni guidate.
3. **ChatGPT Plus e Pro sono la seconda.** Il collegamento si fa dal web, con «Developer mode».
4. **Non possiamo contare sull'elenco di ChatGPT.** Il 29 ottobre 2026 OpenAI ha rifiutato un progetto open source quasi uguale al nostro, perché sanitario.
5. **L'elenco di Claude è aperto a chi ha un piano a pagamento**, con regole severe sulle raccomandazioni mediche. L'esito per un progetto come il nostro non è ancora noto.
6. **Gemini in Italia e in Australia non si collega.** Resta il testo da copiare e incollare.
7. **Nessun prodotto esaminato dichiara tutto insieme** (farmaci, peptidi e integratori, analisi, piano con motivo e fonte, chat). È il nostro spazio. Il più vicino è Health by Dr Brad.

## 2. Che cosa permette ogni AI

| | Claude Free | Claude Pro, Max | ChatGPT Free, Go | ChatGPT Plus, Pro | Gemini |
|---|---|---|---|---|---|
| Collegare il nostro indirizzo | sì, uno solo [1] | sì [1] | no [2] | sì, «Developer mode (beta)» [2] | solo USA, 18+, in inglese, account personale [3] |
| Dove si collega | web | web | – | solo web [4] | solo web [3] |
| Si usa dal telefono dopo il collegamento | sì [5] | sì [5] | – | da provare | sì [3] |
| Servizi dell'elenco ufficiale | sì | sì | sì [2] | sì [2] | non verificato |
| Schede grafiche nella chat | sì, web e telefono [6]; piano da provare | sì [6] | sì per i servizi in elenco [7]; da provare | sì [7]; da provare con il nostro | non risulta nella tabella ufficiale [7] |
| Caricare a mano un file di istruzioni (skill) | sì, dal web | sì, dal web | da provare | da provare | sì, 18+, web e Mac |
| Istruzioni guidate dal nostro server (skill) | no [8] | sì [8] | supporto parziale [7] | supporto parziale [7] | non risulta [7] |
| Leggere foto e PDF | sì, con limiti d'uso | sì | sì, limitato [2] | sì [2] | sì |
| Video registrato | non elencato fra i formati [9] | non elencato [9] | non verificato | non verificato | sì: 5 minuti in totale gratis, 1 ora a pagamento [10] |
| Video dal vivo | non verificato | non verificato | no [2] | sì, dal telefono [2] | non verificato |
| Passare il file al nostro server | no, se collegato a mano [11] | no, se collegato a mano [11] | – | non verificato | non verificato |
| Attività programmate | non verificato | non verificato | Free no, Go sì [2] | sì [2] | non verificato |

**Che cosa ne segue**
- **Il file resta nella chat.** L'AI legge il PDF o la foto e manda a noi solo le righe lette. Costa meno a noi e protegge di più la persona.
- **Il collegamento è un'operazione da computer.** Va detto subito, con un link pronto. Dopo, il telefono basta.
- **Le istruzioni guidate non arrivano a tutti.** Le stesse regole devono stare anche nelle risposte degli strumenti e in un testo da copiare.

## 3. A chi ci rivolgiamo
Una persona esperta, che usa già un'AI a pagamento e prende almeno tre prodotti. I piani gratuiti restano possibili con Claude, ma non guidano le scelte.

| Livello | Chi | Che cosa ottiene |
|---|---|---|
| **1. Pieno** | Claude a pagamento | guida, schede, conferma nella chat, telefono |
| **2. Pieno con più passaggi** | ChatGPT Plus e Pro | come sopra, da provare; collegamento più lungo |
| **3. Base** | Claude Free | strumenti e schede da provare; senza istruzioni automatiche |
| **4. Copia e incolla** | Gemini, ChatGPT Free, qualsiasi altra | testo guida, risultato incollato nel sito |
| **5. Senza AI** | tutti | il sito, a mano |

## 4. Entrare negli elenchi ufficiali

### Claude
**Come funziona** [12][13]. Serve un piano a pagamento; non serve un accordo. Si invia l'indirizzo del server da `claude.ai/directory/manage`. Un controllo automatico, di norma, lo approva come «Community». Anthropic può poi passarlo a «Verified», dopo una prova di ogni strumento. I tempi non sono dichiarati.

**Che cosa serve**
- https, OAuth 2.0, ogni strumento con titolo e indicazione «solo lettura» o «modifica»
- strumenti di lettura e di scrittura separati, descrizioni esatte, errori che dicono come rimediare
- informativa sulla privacy, documentazione pubblica, contatto di assistenza, icona, immagini delle schede
- account di prova con dati inventati e almeno tre esempi di richiesta
- consigliato: pubblicare anche un «plugin» con le istruzioni guidate, da un repository pubblico

**Il punto difficile.** Le regole d'uso di Anthropic [14] chiedono che una persona qualificata riveda, prima della consegna, le raccomandazioni mediche ad alto rischio: diagnosi, inizio, modifica o interruzione di un farmaco, interpretazione di esami per creare un piano di cura. Il nostro piano è calcolato da regole con fonte e parla solo di **che cosa controllare**. Ma l'AI, parlando, può andare oltre. Se questo basti è una domanda per il parere legale, non una nostra conclusione.

**Che cosa cambia da «a mano» a «in elenco»:** si trova con la ricerca, ha nome e logo, e può ricevere file, dopo un'approvazione a parte. Il funzionamento è lo stesso [15].

### ChatGPT
**Come funziona** [16]. Identità verificata dello sviluppatore, dominio verificato, account di prova senza codici, cinque prove positive e tre negative, video dimostrativo.

**Perché non ci contiamo.** Il progetto Health by Dr Brad ha pubblicato la risposta ricevuta il 29 ottobre 2026: i plugin «that facilitate healthcare services or workflows (including … activities that may involve health information) are currently out of scope for third-party distribution» [17]. Altri raccontano rifiuti simili e notano che alcuni prodotti sanitari sono in elenco [18]: la regola non sembra applicata sempre allo stesso modo. Kalori, un diario alimentare, dichiara di esserci [19].

**Scelta proposta:** nessun invio a OpenAI nella prima versione. Si ricontrollano le regole a ogni versione.

### Gemini
Nessuna procedura di pubblicazione verificata. Si ricontrolla quando il collegamento apre fuori dagli Stati Uniti.

## 5. Registrarsi dalla chat
**È facile, con una precisazione:** non è l'AI a creare l'account. Durante il collegamento si apre una nostra pagina, la persona entra o si registra, dà i consensi e torna nella chat già collegata.

| Modo | Si può usare ora? | Note |
|---|---|---|
| Codice via e-mail, senza password | sì | la libreria di accesso che usiamo lo offre già ed è attivo nella configurazione |
| Passkey | sì | come sopra |
| Google | sì, se configurato | come sopra |
| **Accedi con Claude** | dopo una revisione di Anthropic | beta [20]; il pulsante può stare nella nostra pagina. La finestra dentro Claude richiede invece il livello «Verified» [21] |
| **Accedi con ChatGPT** | no | prova limitata a partner commerciali scelti [22] |

Inoltre una parte degli strumenti può funzionare **prima** dell'accesso, per esempio cercare nel catalogo. L'accesso viene chiesto solo quando serve [23]. La persona vede il valore prima di registrarsi.

## 6. Confronto con gli altri

### Prodotti che si usano dentro la chat
| Prodotto | Che cosa si fa parlando | Schede nella chat | Come si comincia | Che cosa impariamo |
|---|---|---|---|---|
| **Health by Dr Brad** [24] · open source, MIT | leggere la cartella, avere il piano, aggiungere e correggere analisi, importare un referto | non dichiarate nelle guide lette | link già compilato per Claude; accesso con Dropbox o Google Drive | nulla si scrive senza conferma; una correzione non cancella; il file resta nella chat; il server controlla unità e nomi |
| **Kalori** [19] | registrare pasti a voce o con foto, chiedere che cosa resta, vedere andamenti | sì, con pulsanti che registrano | plugin, poi Apple o Google | la conferma con un pulsante; annullare entro 24 ore; scelta di che cosa l'AI può vedere o cambiare |
| **Ziva** [25] | registrare pasti, correggere, abitudini ricorrenti, grafici | sì, porzione modificabile nella scheda | tre passi, «circa un minuto» | la fonte del dato accanto al dato; frasi di esempio da copiare |
| **Nutrition MCP** [26] · open source, MIT | pasti, acqua, peso, pianificazione, esportare, cancellare l'account | sì, dove possibile | Google, o e-mail e password | elenco corto di strumenti per i modelli piccoli; esportazione e cancellazione dalla chat |
| **Phi Longevity** [27] | leggere la propria sintesi, che cosa è da fare, preparare una visita | non verificato | link via e-mail; caselle per i permessi | permessi scelti uno per uno; collegamento che scade dopo 90 giorni; mai nome e data di nascita all'AI |
| **Biostacks** [28] | l'AI prepara l'elenco dei prodotti, la persona lo incolla nell'app | no: file da importare | nessun account, dati sul telefono | funziona con ogni AI; revisione e importazione con un tocco. È il modello del nostro livello 4 |
| **OwnHealth** [29] · open source, AGPL-3.0 | domande sui propri dati con la fonte di ogni valore | non verificato | si installa in proprio | «nessuna AI dentro»: l'agente è della persona; i valori incerti aspettano una revisione |

### Prodotti con la propria AI nella loro app
Per questi non abbiamo trovato un collegamento alla propria AI. Non trovarlo non dimostra che non esista.

| Prodotto | Funzioni AI dichiarate | Che cosa impariamo |
|---|---|---|
| **Riji Health** [30] | inizio guidato a voce, lettura di referti PDF e foto, punteggi per 9 sistemi, misure dal volto | la prima intervista a voce; evitiamo i punteggi unici |
| **Guava Health** [31] | estrazione di analisi da foto e PDF in più lingue, sintesi delle note, preparazione della visita | il foglio per il medico |
| **ByteMD** [32] | assistente a voce e video che registra pasti, sintomi, acqua e dosi GLP-1 | «parla e lo registro»: una frase, più dati |
| **VAIO Health** [33] | lettura esami, foto di cibo e flaconi, piano di integratori | mostra il confine che non superiamo: propone che cosa prendere |
| **Thrive AI Health** [34] | allenatore quotidiano, foto dei pasti, referti spiegati, promemoria GLP-1 | il primo dialogo sui motivi della persona |
| **Superpower** [35] | 100+ indicatori con prelievo, assistente sui propri risultati, medici, 199 $ l'anno | la chiarezza: che cosa va bene, che cosa guardare, prossimo passo |
| **STapp** [36] | una foto con tutti i flaconi, orari, interazioni | la foto d'insieme come primo passo |

**Non analizzati.** NuLevels: l'indirizzo provato è di un'agenzia di marketing. VitaminStacker: la pagina ha solo il titolo senza eseguire il codice. Basic Intake e Vitalix: non trovati nelle ricerche fatte. Servono i link giusti.

### Quello che gli altri fanno e noi no, per scelta
Consigliare che cosa prendere, dare un voto unico alla salute, stimare valori dal volto, vendere integratori.

## 7. Health by Dr Brad: concorrente, modello o alleato?
È la scoperta più importante. È attivo, in licenza MIT, e fa già una parte del nostro percorso: dati della persona → piano con motivo e fonti → chat.

| | Health by Dr Brad | biohack.it MVP |
|---|---|---|
| Punto di partenza | analisi ed esami di prevenzione | **che cosa prendo**, poi le analisi |
| Farmaci, peptidi, integratori | non nel piano, da quanto letto nella presentazione | 51 sostanze con regole |
| Dove sono i dati | nel Dropbox o Drive della persona | sul nostro server, visibili solo a lei |
| Gruppo e condivisione | no | sì, a scelta |
| Lingue | inglese, da quanto visto | italiano, inglese, cinese |

**Si può riusare** (MIT è compatibile con AGPL, citando la fonte): i controlli su nomi e unità delle analisi, l'ordine «prepara, mostra, conferma», l'esperienza documentata con i revisori. Prima di copiare codice si controlla file per file.

**Da decidere:** se tenere i dati della persona nel suo spazio, come loro. Riduce molto i dati sanitari che custodiamo, ma rende difficili gruppo, condivisione e studi. Proposta: non nella prima versione; intanto l'esportazione completa c'è sempre.

## 8. Rischi
| Rischio | Risposta |
|---|---|
| L'AI legge male un numero | mai scritto senza conferma; controlli del server; ciò che non si legge resta vuoto |
| L'AI dà consigli medici oltre il piano | testi del server che descrivono e citano; avviso nella scheda; parere legale |
| Un'altra fonte nella chat induce l'AI a scrivere | la conferma è un gesto della persona, non una frase dell'AI |
| La piattaforma cambia regole o chiude | il sito e il copia-incolla funzionano sempre |
| I dati passano per il fornitore dell'AI | detto prima del collegamento; permessi separati; revoca |
| Rifiuto dall'elenco di Claude | il link diretto resta, come per Dr Brad con ChatGPT |

## 9. Un'altra strada: il sito usa l'AI pagata dalla persona
Domanda di Fabio del 31 dicembre 2026. È il contrario della chat: la persona resta **dentro biohack.it**, tocca «Leggi queste foto», e il costo va sul **suo** conto. get-based fa così: la persona sceglie un fornitore (OpenRouter, Venice, PPQ, Routstr o un'AI sul proprio computer) e il browser lo chiama [37].

| Strada | Chi paga | Si può usare da noi oggi? |
|---|---|---|
| **OpenRouter, accesso con un tocco** | il credito OpenRouter della persona | **sì**: la persona autorizza il sito e riceviamo una chiave legata al suo conto [38]. Deve avere un conto OpenRouter con credito |
| **Abbonamento ChatGPT** | il piano ChatGPT della persona | **non per il sito**: OpenAI lo apre alle app open source che girano sul computer o sul server della persona. Per le app ospitate c'è un modulo di richiesta. Legge testo, immagini e file; niente audio e video [39] |
| **Conto Claude della persona** | l'organizzazione API della persona | **non per chi ha solo l'abbonamento** Claude: serve un conto API. In beta [40] |
| **AI sul proprio computer** | nessuno | solo per esperti; non dal telefono |

**A noi serve?** Sì, come seconda porta, non al posto della chat.
- **Vantaggi:** una sola app, funziona dal telefono, il percorso lo guidiamo noi, stesso comportamento per tutti, nessun elenco che ci può rifiutare, nessun costo per il progetto.
- **Limiti:** chi paga già ChatGPT o Claude dovrebbe pagare anche OpenRouter. Per la maggior parte delle persone è un conto in più.
- **Dati:** foto e referti passano da OpenRouter e dal fornitore del modello. Va detto prima, e si sceglie un fornitore che non conserva i dati.
- **Chiave:** resta nel browser della persona, mai sul nostro server. Con un tetto di spesa, che la persona può togliere quando vuole.

**Proposta** (aggiornata nella sezione 10): dopo la prova #718. Se copia e incolla o collegamento si rivelano difficili, questa diventa la prima porta per il telefono. Le bozze e la conferma sono le stesse, quindi non si butta niente. Intanto si può compilare il modulo di OpenAI per le app ospitate: se accettano, chi ha ChatGPT userebbe il proprio piano dentro biohack.it. Lo invia Fabio.

## 10. Tre porte, un solo motore
Ragionamento con Fabio del 31 dicembre 2026. **Il motore è sempre codice nostro**: database rigido, regole fisse, piano calcolato. L'AI serve solo a trasformare foto, documenti e parole in una bozza, e a coprire ciò che il codice non copre ancora. Per questo la porta si può cambiare senza cambiare il resto.

| | 1. Nella chat | 2. Nel sito, AI nostra | 3. Nel sito, AI della persona |
|---|---|---|---|
| Come | MCP e skill | pulsante «Leggi queste foto» | OpenRouter; più avanti altri |
| Chi paga | la persona | il progetto | la persona |
| Preparazione | collegamento dal computer, o copia e incolla | **nessuna** | un conto con credito |
| Dal telefono | sì, con più app | **sì, una sola** | sì |
| Conversazione, voce | **sì** | poca: domande fisse del sito | poca |
| Garanzia | dipende dall'AI | **nessuna: finché c'è credito** | dipende dal conto |
| Dati di salute passano da | l'azienda scelta dalla persona | un fornitore scelto da noi, **con nostra responsabilità** | l'azienda scelta dalla persona |

### Quanto costa la porta 2
Stima per un ingresso completo: 10 prodotti con 3 foto ciascuno, una foto d'insieme, un referto di 3 pagine, 12 chiamate con 8.000 token di istruzioni l'una e 12.000 token di risposta. Un'immagine conta da 1.600 a 4.800 token [41]. Prezzi di listino letti il 31 dicembre 2026 [42]; il ragionamento interno dei modelli può aumentare le risposte.

| Modello, esempi | Un ingresso | 100 persone |
|---|---|---|
| piccoli (Haiku 5.5, GPT-6 Luna, Mistral 5 Flash) | 0,02–0,03 $ | 2–3 $ |
| medi (Gemini 3.8 Flash) | 0,17–0,26 $ | 17–26 $ |
| grandi (Sonnet 5.6, GPT-6.2 Sol) | 0,42–0,64 $ | 42–64 $ |

**Il costo non è il problema.** Contano due altre cose: **quanti numeri sbaglia** un modello piccolo, che non sappiamo ancora, e **la responsabilità sui dati**, perché siamo noi a mandare foto e referti a un fornitore. La seconda va nel parere legale.

### «Al meglio possibile», in pratica
- limite mensile del progetto e limite per persona; finito il credito il pulsante lo dice e propone le porte 1 e 3, o l'inserimento a mano
- nessuna funzione dipende da questa porta: se si spegne, il sito funziona
- prima il codice: codice a barre, ricerca nel catalogo, testo dei PDF; l'AI solo su ciò che resta
- consenso ogni volta, foto cancellate subito dopo la lettura, fornitore che non le conserva
- l'AI scrive solo una bozza, nel formato `biohackit-draft/1`; stessi controlli e stessa conferma delle altre porte

### Il ponte via web
Esiste una proposta, **WebMCP**: il sito offre le sue azioni all'AI che la persona ha nel browser, senza server da collegare. ChatGPT la usa già nel browser della sua app **da computer** [43]; in Chrome è in sperimentazione [44]. Non risulta sul telefono. Si potrà aggiungere con poco, perché le azioni sono le stesse dell'MCP. Non è una base per l'MVP. Un'estensione nostra per il browser è da evitare: non serve sul telefono e va mantenuta.

### Proposta
1. **Porta 1**: si continua, è la prova #718.
2. **Porta 2**: si costruisce subito dopo le bozze, spenta finché Fabio non fissa il limite. Per una persona al primo ingresso dal telefono è la strada più corta.
3. **Porta 3**: solo se la 2 finisce spesso il credito. La richiesta a OpenAI per il piano ChatGPT può aspettare.
4. Nella prova si misura anche la porta 2, con gli stessi prodotti e più modelli: vince il più economico che non sbaglia numeri senza segnalarlo.

## Fonti
1. [Claude, connettori personalizzati](https://support.claude.com/en/articles/11175166)
2. [ChatGPT, prezzi e funzioni](https://chatgpt.com/pricing) (tabella Free, Go, Plus, Pro)
3. [Gemini, app personalizzate](https://support.google.com/gemini/answer/17209137)
4. [ChatGPT, MCP personalizzati](https://help.openai.com/en/articles/12584461) («web only»)
5. [Claude, iniziare con i connettori](https://claude.com/docs/connectors/getting-started)
6. [Claude, connettori interattivi](https://claude.com/docs/connectors/interactive)
7. [MCP, che cosa supporta ogni programma](https://modelcontextprotocol.io/extensions/client-matrix)
8. [Claude, skill da un server MCP](https://claude.com/docs/connectors/building/skills) (piani a pagamento)
9. [Claude, caricare file](https://support.claude.com/en/articles/8241126)
10. [Gemini, caricare file](https://support.google.com/gemini/answer/14903178)
11. [Claude, trasferire file](https://claude.com/docs/connectors/building/files) (solo per chi è in elenco)
12. [Claude, pubblicare nell'elenco](https://claude.com/docs/directory/publish)
13. [Claude, criteri di revisione](https://claude.com/docs/connectors/building/review-criteria) e [regole dell'elenco](https://support.claude.com/en/articles/13145358)
14. [Anthropic, regole d'uso](https://www.anthropic.com/legal/aup) (in vigore dall'8 dicembre 2026)
15. [Claude, in elenco o a mano](https://claude.com/docs/connectors/building/directory-vs-custom)
16. [OpenAI, inviare un plugin](https://developers.openai.com/plugins/deploy/submission) e [regole](https://developers.openai.com/plugins/plugin-guidelines)
17. [Dr Brad, storia della revisione](https://github.com/DrBradStanfield/roadmap/blob/main/docs/chatgpt-app-listing.md)
18. [Forum OpenAI](https://community.openai.com/t/1412516) (letto solo nel riassunto della ricerca)
19. [Kalori](https://kalori.jp/en/mcp/)
20. [Accedi con Claude](https://platform.claude.com/docs/en/manage-claude/oauth-apps/sign-in-with-claude)
21. [Accedi con Claude dal connettore](https://claude.com/docs/connectors/building/sign-in-with-claude)
22. [Accedi con ChatGPT](https://developers.openai.com/siwc/website)
23. [Claude, accesso solo quando serve](https://claude.com/docs/connectors/building/lazy-authentication)
24. [Health by Dr Brad, codice e guide](https://github.com/DrBradStanfield/roadmap)
25. [Ziva](https://ziva.fit/)
26. [Nutrition MCP](https://github.com/akutishevsky/nutrition-mcp)
27. [Phi Longevity](https://github.com/Philongevity/phi-mcp-server)
28. [Biostacks](https://biostacks.app/)
29. [OwnHealth](https://github.com/GeiserX/OwnHealth)
30. [Riji Health](https://apps.apple.com/us/app/riji-health/id6804877115)
31. [Guava Health](https://guavahealth.com/) e [App Store](https://apps.apple.com/us/app/guava-health-tracker/id1622255863)
32. [ByteMD](https://apps.apple.com/us/app/bytemd/id6753123908)
33. [VAIO Health](https://www.vaio.health/)
34. [Thrive AI Health](https://www.thriveaihealth.com/)
35. [Superpower](https://superpower.com/)
36. [STapp](https://apps.apple.com/us/app/stapp-supplement-tracker/id6773789726)
37. [get-based](https://github.com/elkimek/get-based) (AGPL-3.0)
38. [OpenRouter, accesso con PKCE](https://openrouter.ai/docs/use-cases/oauth-pkce)
39. [OpenAI, uso del piano ChatGPT nelle app open source](https://developers.openai.com/siwc/token-sharing-open-source) e [limiti](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)
40. [Anthropic, Linked billing](https://platform.claude.com/docs/en/manage-claude/oauth-apps/linked-billing)
41. [Anthropic, immagini e token](https://platform.claude.com/docs/en/build-with-claude/vision) (altri fornitori contano in modo diverso)
42. [OpenRouter, elenco dei modelli e prezzi](https://openrouter.ai/api/v1/models)
43. [OpenAI, Site tools e WebMCP](https://learn.chatgpt.com/docs/webmcp)
44. [Chromium, esperimento WebMCP](https://groups.google.com/a/chromium.org/g/blink-dev/c/gmYffo5WOE8) (letto nel riassunto della ricerca)
