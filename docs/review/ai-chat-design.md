# Usare biohack.it dalla propria AI: design

Ticket [#716](https://github.com/hackingbiology/biohackit/issues/716), parte di [#715](https://github.com/hackingbiology/biohackit/issues/715). Nasce dall'[analisi](ai-chat-analysis.md). È una proposta: le scelte segnate **[Fabio]** aspettano una risposta. Da qui si scrive la modifica OpenSpec `mvp1-first-release`.

## 1. Il principio
> **L'AI della persona legge e parla. biohack.it controlla, calcola e conserva. La persona conferma.**

Il sito e la chat sono due porte sugli stessi dati e sulle stesse funzioni. Tutto ciò che si fa nella chat si può fare anche nel sito.

## 2. Chi fa il lavoro
| Lavoro | Chi | Costo di AI per noi |
|---|---|---|
| Leggere foto, video, referti scansionati, voce | AI della persona | nessuno |
| Capire una frase e preparare i dati | AI della persona | nessuno |
| Spiegare con parole semplici, tradurre, riassumere | AI della persona, sui nostri testi | nessuno |
| Collegare i nomi a sostanze e indicatori | biohack.it, con ricerca fissa nel catalogo | nessuno |
| Controllare unità, doppioni, valori impossibili | biohack.it, regole fisse | nessuno |
| Calcolare piano, totali, andamenti | biohack.it, regole fisse | nessuno |
| Leggere PDF che contengono già testo | biohack.it, senza AI | nessuno |
| Schede del catalogo Evipedia | già pronte | nessuno |
| Leggere scansioni al posto della persona | AI pagata dal progetto | **spenta** finché manca un limite mensile |

**L'AI non calcola e non decide mai:** se un valore è dentro l'intervallo, ogni quanto controllare, quale fonte vale, la conversione di un'unità. Lo chiede a biohack.it.

## 3. Le funzioni, nella chat e nel sito
| Funzione | Nella chat | Nel sito | Prima versione |
|---|---|---|---|
| Provare senza account | cercare nel catalogo | pagine pubbliche del catalogo | sì |
| Registrarsi ed entrare | dalla finestra di collegamento | pagina di accesso | sì |
| Consensi | solo nella nostra pagina | sì | sì |
| Dati di base | bozza | sì | sì |
| Che cosa prendo: aggiungere, cambiare, terminare | bozza | sì | sì |
| Analisi: aggiungere da referto | bozza | sì, PDF o a mano | sì |
| Correggere un valore | bozza; il vecchio resta segnato | sì | sì |
| Attività fisica settimanale | bozza | sì | sì |
| Il mio quadro | scheda | sì | sì |
| Il mio piano | scheda | sì, anche stampa | sì |
| Spiegare un indicatore o una sostanza | risposta con fonte | sì | sì |
| Preparare la visita dal medico | testo dal piano, con fonti | foglio da stampare | sì |
| Segnalare un bisogno | bozza | sì | sì |
| Condividere con il gruppo | solo link al sito | sì | sì, solo sito |
| Esportare | link al sito | sì | sì, solo sito |
| Cancellare dati o account | link al sito | sì | sì, solo sito |
| Vedere e revocare le AI collegate | link al sito | sì | sì, solo sito |
| Promemoria «ricontrolla fra tre mesi» | attività programmata dell'AI, se c'è | – | da provare |
| Diario quotidiano | – | – | dopo |

**Perché alcune solo nel sito:** cambiano chi vede i dati o non si possono annullare. Un errore dell'AI lì costerebbe troppo.

## 4. Il primo ingresso, dalla chat
Obiettivo: dal primo messaggio al piano in meno di 10 minuti, con 5 prodotti e 15 valori, **escluso** il collegamento, che si misura a parte.

1. **Collega.** Nel sito il pulsante «Collega Claude» apre la finestra di Claude già compilata. Per ChatGPT una guida con immagini. Testo: «Fallo dal computer. Dopo potrai usarlo dal telefono.»
2. **Entra o registrati.** La nostra pagina offre codice via e-mail, passkey, Google e, quando approvato, «Accedi con Claude». Chi non ha un invito lo scopre qui, con un modo per chiederlo.
3. **Acconsenti.** Tre scelte separate: trattare i dati di salute; far leggere i dati alla propria AI; permetterle di preparare bozze. Con una frase chiara: «Quello che la tua AI legge passa anche dall'azienda che la offre.»
4. **Torna nella chat.** La persona scrive «iniziamo». L'AI chiede lo stato a biohack.it e propone un passo alla volta.
5. **Su di te:** sesso, anno di nascita, altezza, peso. Una sola domanda, una bozza.
6. **Che cosa prendi:** foto d'insieme, poi fronte e retro solo per ciò che manca (guida nella sezione J di #715), oppure a voce.
7. **Conferma** la scheda dei prodotti.
8. **Le analisi:** PDF o foto nella chat. Conferma dei valori. Si può saltare.
9. **Il piano**, subito, anche senza analisi: basta sapere che cosa prende.
10. **Che cosa manca:** un solo suggerimento per il passo dopo.

Ogni passo si può interrompere. Alla ripresa `get_status` dice dove si era, anche con un'altra AI.

## 5. La conferma
| Situazione | Che cosa succede |
|---|---|
| La chat mostra le schede | la persona controlla e tocca «Conferma» nella scheda **[Fabio]** |
| La chat non le mostra | l'AI dà un link alla bozza nel sito |
| La persona scrive «sì, conferma» | non basta: riceve la scheda o il link |

Il pulsante chiama uno strumento **nascosto all'AI**: lo standard delle schede MCP lo prevede, e il programma di chat deve impedire al modello di usarlo. Così l'AI non può confermare da sola. Il server controlla comunque permesso, persona, versione della bozza e scadenza.

**Una bozza** contiene per ogni dato: valore, origine (letto, detto dalla persona, non leggibile), testo originale, voce del catalogo trovata, avvisi. Scade dopo 7 giorni. Non entra mai nel piano. Si conferma tutta o in parte.

**Dopo la conferma** si può annullare entro 24 ore. Le correzioni non cancellano: il valore vecchio resta, segnato come errore.

## 6. Gli strumenti del server
Nomi in inglese, come il resto delle interfacce. Pochi: ogni strumento in più confonde l'AI.

| Strumento | Tipo | Che cosa fa | Accesso |
|---|---|---|---|
| `search_catalog` | lettura | cerca sostanze e indicatori | libero |
| `explain_item` | lettura | scheda breve con fonti, per sostanza o indicatore | libero |
| `get_status` | lettura | che cosa c'è, bozze aperte, prossimo passo | personale |
| `get_overview` | lettura, scheda | il quadro degli indicatori | personale |
| `get_plan` | lettura, scheda | il piano, con motivo, cadenza e fonte per riga | personale |
| `get_roadmap` | lettura | bisogni già noti | libero |
| `draft_profile` | bozza, scheda | dati di base e attività fisica | personale |
| `draft_intakes` | bozza, scheda | prodotti e sostanze: nuovo, modifica, fine | personale |
| `draft_lab_report` | bozza, scheda | valori di un referto, massimo 50 per volta | personale |
| `draft_need` | bozza, scheda | richiesta alla squadra, senza dati personali | personale |
| `confirm_draft`, `discard_draft`, `undo_confirm` | scrittura, **solo dalla scheda** | gesto della persona | personale |

**Permessi separati:** `read` e `draft`. La conferma dipende dalla scheda aperta dalla persona, non da un permesso dato all'AI.

**Risposte.** Ogni risposta ha un testo breve per l'AI, i dati e la fonte. Dice sempre che cosa **non** si sa. Gli errori dicono come rimediare: «Unità mancante per ferritina: chiedi alla persona l'unità scritta sul referto.»

**Che cosa non esce mai verso l'AI:** e-mail, nome, data di nascita completa, dati di altre persone.

**Doppioni:** stessa bozza inviata due volte, stesso referto, stesso prodotto già presente. Il server li riconosce e chiede.

## 7. Le istruzioni guidate
Un solo testo sorgente, tre modi di consegnarlo:
1. **skill** servita dal nostro server, per Claude a pagamento;
2. **prompt da copiare**, per tutte le altre AI;
3. **indicazioni brevi nelle risposte**, che valgono sempre: `get_status` dice il prossimo passo.

**Percorsi:** primo ingresso · registra i prodotti · registra le analisi · spiega il mio piano · qualcosa è cambiato · prepara la visita · manca una funzione.

**Regole nel testo:** una domanda alla volta; mai completare un numero a memoria; citare la fonte ricevuta; non dire di iniziare, smettere o cambiare dose; se la persona descrive sintomi gravi, dire di rivolgersi subito ai soccorsi o a un medico. Le descrizioni degli strumenti dicono solo che cosa fa lo strumento: istruzioni nascoste lì fanno rifiutare la pubblicazione.

## 8. Le schede nella chat
Quattro: **bozza**, **quadro**, **piano**, **richiesta alla squadra**. Stessi testi e stessi codici del sito, in tre lingue.
- larghezza da telefono, controlli alti almeno 44 px, usabili da tastiera e lettore di schermo
- nessun significato affidato solo al colore
- massimo 7 righe, poi «Vedi tutto nel sito»
- stati previsti: vuoto, in corso, errore, bozza scaduta, già confermata, collegamento revocato
- nessun contenuto esterno e nessun tracciamento

L'aspetto è nella [simulazione](https://claude.ai/artifact/3zNAyaq99GJFbASK8mk5mr) (privata).

## 9. Senza collegamento: copia e incolla
Per Gemini, ChatGPT gratuito e chi non vuole collegare nulla.
1. Il sito mostra il testo guida, con «Copia».
2. La persona lo incolla nella sua AI e mostra scatole o referto.
3. L'AI produce un blocco di testo in un formato pubblico e semplice.
4. La persona lo incolla nel sito: **stessa bozza, stessa conferma**.

Si costruisce per primo: prova le bozze senza bisogno di MCP, e copre tutte le AI.

## 10. Sicurezza
- OAuth con PKCE, solo indirizzi di ritorno registrati, token legati al nostro server. Collegamento che scade dopo 90 giorni.
- Pagina «Le mie AI collegate»: quale, da quando, ultimo uso, che cosa può fare, revoca immediata.
- Registro delle azioni con strumento, ora ed esito, **senza valori sanitari**.
- Limiti di frequenza per persona. Dimensione massima di una bozza.
- Tutto il testo che arriva dall'AI è dato, mai istruzione. Vale anche per i nomi dei prodotti e per i bisogni.
- Prove con testi ostili dentro un referto e dentro un'etichetta.

## 11. Tecnica
- **Nessun servizio nuovo:** il server MCP vive nel processo Django, su `/mcp`, e chiama gli stessi servizi interni del sito.
- **Libreria:** SDK ufficiale `mcp` per Python (2.4.1, licenza MIT, Python 3.11 o superiore). È una dipendenza nuova: va approvata in #716. Prima si prova che conviva con Django in un solo processo.
- **Accesso:** il fornitore OpenID Connect di `django-allauth`, già installato. Da provare con Claude e ChatGPT.
- **Versioni del protocollo:** la 2026-07-28 e le precedenti insieme, perché i programmi non sono allineati.
- **Specifica da cambiare:** `agent-access` oggi dice «solo lettura, mai scrittura». Diventa «lettura e bozze; scrive solo la persona».
- **Serve prima:** indirizzo https pubblico. Senza, nessuna AI si collega.

## 12. Lavori
Ordine di costruzione. Sostituiscono i punti 4.1–4.8, 6.3, 7.1–7.3 e 8.1–8.3 di #714 e #715, che dicevano le stesse cose in più posti.

- [x] c1 parte 1 Bozze: tabella, lettura del formato, controlli, voci del catalogo, correzione, scarto, scadenza ([design-drafts.md](../../openspec/changes/mvp1-first-release/design-drafts.md)). Usate anche dal PDF
- [x] c1 parte 2a Referti: conferma di tutti i valori o solo di alcuni nei dati veri, doppioni con ciò che c'è già, annullamento entro 24 ore ([design-drafts.md](../../openspec/changes/mvp1-first-release/design-drafts.md), sezione 7)
- [ ] c1 parte 2b Lo stesso per prodotti, assunzioni e dati di base. Dopo il design c1b
- [ ] c2 Pagina «Controlla e conferma» nel sito, con la bozza di prova di una persona inventata (rimandata a qui perché `backend/demo` è in uso in un altro lavoro)
- [ ] c3 Formato pubblico, testo guida, pagina «Incolla dalla tua AI»
- [ ] c4 Prova tecnica: `mcp` dentro Django e accesso con allauth, con Claude vero su indirizzo https
- [ ] c5 Strumenti di lettura, anche senza account per il catalogo
- [ ] c6 Pagina di collegamento: registrazione, invito, tre consensi, ritorno alla chat
- [ ] c7 Strumenti per le bozze
- [ ] c8 Schede: bozza e piano
- [ ] c9 Schede: quadro e richiesta alla squadra
- [ ] c10 Istruzioni guidate in tre lingue, servite come skill e come testo
- [ ] c11 «Le mie AI collegate», registro e limiti
- [ ] c12 Prove di sicurezza con testi ostili
- [ ] c13 Prova completa con Claude Pro, ChatGPT Plus, Claude Free e copia-incolla: minuti, errori, passaggi abbandonati
- [ ] c14 Materiale per l'elenco di Claude: informativa, documentazione, account di prova, immagini. **Invio solo con l'ok di Fabio e dopo il parere legale**

**Se siamo in ritardo** si tolgono, in quest'ordine: c9, le schede in ChatGPT, c14. Restano sempre c1–c3: con quelli ogni AI può già riempire biohack.it.

**Fuori dalla prima versione:** elenco di ChatGPT, invio di file dalla chat, «Accedi con ChatGPT», diario quotidiano, dati nello spazio della persona.

## 13. Fatto quando
- Una persona inventata arriva dal primo messaggio al piano in meno di 10 minuti con Claude, senza aprire il sito tranne che per collegarsi.
- Lo stesso referto produce la stessa bozza da chat, da copia-incolla e da PDF, a parità di valori letti.
- Nessuna prova riesce a far confermare un dato all'AI da sola.
- Con 10 confezioni e 3 referti di prova si conoscono errori di lettura e minuti. L'errore non notato dalla persona conta più di quello corretto.
- Revocato il collegamento, la richiesta successiva è rifiutata.

## 14. Decisioni di Fabio (31 dicembre 2026)
1. Conferma con un pulsante nella chat, oltre che nel sito: **sì**.
2. Prima Claude, poi ChatGPT Plus; la pagina di inizio copre **Claude, ChatGPT e Gemini**.
3. I dati stanno **solo sul nostro server**.
4. L'account per l'elenco di Claude si decide più avanti.
5. Agli autori dei progetti si scrive più avanti. Intanto l'elenco è in [open-health-mcp.md](../research/open-health-mcp.md).
6. Se l'MCP è troppo difficile per le persone, la strada è il file di istruzioni (skill). L'esperienza parte comunque dalla chat e si ripete nel tempo.

## 15. MCP o skill? Servono a due cose diverse
La **skill** insegna all'AI come accompagnare la persona. L'**MCP** è il filo che porta i dati a biohack.it. Si comincia dalla skill, il filo si aggiunge.

| | Istruzioni copiate | Skill caricata | Skill più MCP |
|---|---|---|---|
| Che cosa fa la persona la prima volta | copia e incolla un testo | carica un file, dal computer | collega un servizio, dal computer |
| Intervista guidata, foto, referti | sì | sì | sì |
| Come arrivano i dati a noi | incolla il risultato nel sito | incolla il risultato nel sito | da soli, poi conferma |
| La volta dopo | copia dal sito il testo con lo stato | come a sinistra, ma senza ripetere le istruzioni | dice «aggiorna biohack.it» |
| Vedere piano e quadro nella chat | solo se li incolla | solo se li incolla | sì, con le schede |
| Funziona se la piattaforma ci rifiuta | sì | sì | sì, se collegato a mano |

**Dove si può usare** (pagine ufficiali del 31/12/2026)
| AI | Istruzioni copiate | Skill caricata | MCP |
|---|---|---|---|
| Claude Free | sì | [sì](https://support.claude.com/en/articles/12512180) | sì, uno |
| Claude a pagamento | sì | sì | sì |
| ChatGPT Free, Go | sì | **da provare**: la [tabella dei prezzi](https://chatgpt.com/pricing) dice sì, la [guida](https://help.openai.com/en/articles/20001066) parla solo di piani aziendali | no |
| ChatGPT Plus, Pro | sì | da provare, come sopra | sì, «Developer mode» |
| Gemini | sì | [sì, 18+](https://support.google.com/gemini/answer/17094296), dal web o da Mac; non dal telefono | solo Stati Uniti |

**Una skill che chiama da sola il nostro server?** Esclusa. In Claude la persona dovrebbe aprire l'accesso a Internet nelle impostazioni, e la chiave personale starebbe scritta in un file. È più difficile e meno sicuro dell'MCP.

**Scelta:** un solo testo, [`skills/biohackit/SKILL.md`](../../skills/biohackit/SKILL.md), che usa l'MCP se c'è e altrimenti scrive il blocco da incollare. La persona comincia dal livello più facile e sale quando vuole. La prima volta le si propone **«prova subito»** (istruzioni copiate); il collegamento si propone **dopo il primo piano**, quando ha visto che serve.

## 16. La sessione che si ripete
1. **Quando.** Qualcosa cambia, arrivano analisi nuove, o il piano dice che un controllo è vicino.
2. **Chi ricorda.** Il sito, con una e-mail o un evento di calendario, calcolato dal piano e solo se la persona lo chiede. Funziona con ogni AI. Le attività programmate dell'AI sono un di più.
3. **Come riparte.** Con MCP: `get_status`. Senza: il sito ha il pulsante «Continua con la tua AI», che copia istruzioni e stato (`BIOHACKIT STATUS`): che cosa risulta preso, data delle ultime analisi, che cosa manca. **Prima di copiare si vede il testo**, perché contiene dati di salute.
4. **Quanto dura.** Solo le novità: obiettivo sotto i 2 minuti.

## 17. La pagina «Inizia con la tua AI»
Indirizzo `/start`. Sostituisce `/onboarding`, che oggi dice «il profilo è pubblico» e «puoi rendere privato»: entrambe le frasi non valgono più.

1. **Quale AI usi?** Claude, ChatGPT, Gemini, un'altra, nessuna.
2. **Prova subito:** «Copia le istruzioni», «Apri la chat», incolla, e che cosa succederà. Sul telefono è l'unica strada proposta.
3. **Rendilo più comodo**, dal computer: carica la skill oppure collega il servizio, con i passi di quella AI e la data in cui sono stati controllati.
4. **Che cosa vede la tua AI:** una frase chiara, prima di copiare.
5. **Preferisco senza AI:** porta ai moduli del sito.

Stati: istruzioni copiate, copia non riuscita (testo selezionabile), AI non disponibile nel Paese. Tre lingue. Prototipo collegato in #716.

## 18. Che cosa espongono gli altri, e che cosa abbiamo già
| Funzione | Nutrition MCP | Kalori | Dr Brad | Nel nostro codice |
|---|---|---|---|---|
| Aggiungere un dato | `log_meal`, `log_weight`, `log_sleep`… | `log_meals`, `analyze_and_log_meal` | `add_measurement` | referti, prodotti, protocolli, terapie, esercizio |
| Molti dati insieme | `start_meal_import`, `bulk_import_meals` con prova e totale atteso | fino a 10 pasti | `add_lab_values`, `file_results`, fino a 50 | elenco di nomi fino a 50 con decisione riga per riga (`/api/substances/extractions/`); CSV e getbased con anteprima e conferma |
| Correggere | `update_meal` | `update_meal`, annulla per 24 ore | `correct_value`, il vecchio resta | versioni dei protocolli; correzione dei valori **da verificare** |
| Leggere e riassumere | `get_digest`, `get_trends`, `get_goal_progress` | `get_nutrition_summary` | `read_record` | referti, intervalli, completezza; andamenti in arrivo con M09 a2–a5 |
| Il piano | – | `suggest_meal_set` | `get_plan` | **manca**: è il centro dell'MVP |
| Cercare nel riferimento | `search_foods`, `lookup_barcode` | `search_foods` | `search_knowledge` | catalogo e ricerca di sostanze; codice a barre **manca** |
| Conferma | la chiede l'AI | la scheda, per ciò che non si annulla | due chiamate con ricevuta | da fare: c1 |
| Segnalare un bisogno | – | – | `report_feedback`, su GitHub | da fare |
| Esportare e cancellare | `export_all_data`, `delete_account` | dal sito | file della persona | cancellazione dell'account; esportazione completa **da verificare** |

**Che cosa prendiamo**
- da **Nutrition MCP**: la prova prima di importare con il numero di righe attese, la chiave contro i doppi invii, l'elenco corto di strumenti
- da **Kalori**: l'annullamento sulla scheda, la conferma obbligatoria per ciò che non si annulla, i permessi per tipo di dato
- da **Dr Brad**: la ricevuta fra anteprima e conferma, il nome come stampato sul referto, il dubbio sull'unità posto come domanda

**Che cosa non prendiamo:** decine di strumenti. Nutrition MCP ne dichiara 61; noi restiamo sotto i 15.

**c1 non parte da zero:** le bozze estendono il meccanismo di `backend/substances/extraction.py`, che ha già invio, decisione per riga e conferma finale.

## 19. È utile e fattibile? La prova prima di costruire
Le istruzioni si possono provare **oggi**, senza server: l'AI fa l'intervista e scrive il blocco. Niente viene salvato.

**Prova:** 3 AI, 5 prodotti e un referto, almeno 2 persone. Si annota: minuti, domande inutili, numeri sbagliati, quanti sbagli la persona non ha visto, se il blocco è valido, dove si è fermata.

| Esito | Che cosa facciamo |
|---|---|
| meno di 10 minuti e nessun numero sbagliato non notato | avanti come da progetto |
| lento, ma giusto | foto d'insieme più ricerca nel catalogo; meno domande |
| numeri sbagliati non notati | doppia lettura e confronto con la scheda del prodotto prima della conferma |
| la persona si ferma al copia e incolla | l'MCP passa davanti, e i moduli del sito restano la prima porta |

## 20. Lavori aggiunti
- [ ] c0 Prova con le AI vere (sezione 19), con il banco di prova di [#718](https://github.com/hackingbiology/biohackit/issues/718). Più avanti (Fabio, 31/12/2026): non blocca gli altri lavori
- [ ] c15 Pagina `/start` in tre lingue per sei AI: fatta ([#717](https://github.com/hackingbiology/biohackit/issues/717)); `/onboarding` mostra la stessa pagina. Resta il pulsante «Continua con la tua AI». [Usabilità AI per AI](ai-clients-usability.md)
- [ ] c16 Controllo automatico del formato `biohackit-draft/1`: schema pubblico ed esempi inventati. Con c3
- [ ] c17 Promemoria dal piano: e-mail o calendario, solo su richiesta. Dopo il piano
- [ ] c18 Lettura dentro il sito con l'AI pagata dalla persona, prima OpenRouter: chiave solo nel browser, consenso, tetto di spesa, stesse bozze ([analisi, sezione 9](ai-chat-analysis.md)). **Fuori dai lavori: Fabio, 31/12/2026, OpenRouter ora non serve. Si riprende solo se lo chiede lui**
- [ ] c19 Lettura dentro il sito con l'AI del progetto, «finché c'è credito»: limiti per mese e per persona, consenso, foto cancellate, stesse bozze ([analisi, sezione 10](ai-chat-analysis.md)). **Prima di c18.** Limite deciso da Fabio il 31/12/2026: **100 $ al mese**, imposto dal codice e dal fornitore. Fino al parere legale solo per Fabio e Michele
