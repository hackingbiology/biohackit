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

- [ ] c1 Bozze: tabella, controlli, conferma, annullamento, scadenza. Usate anche dal PDF
- [ ] c2 Pagina «Controlla e conferma» nel sito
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

## 14. Domande per Fabio
1. **Conferma con un pulsante nella chat?** Proposta: sì, più il sito.
2. **Claude per primo, ChatGPT Plus subito dopo?** Proposta: sì.
3. **Dati sul nostro server?** Proposta: sì per la prima versione, con esportazione completa.
4. **Chi possiede la scheda nell'elenco di Claude?** Va inviata da un account a pagamento e resta legata a quello. Proposta: un account dell'associazione, non personale.
5. **Scrivere a Dr Brad Stanfield?** Il progetto è molto vicino al nostro. Il contatto lo decidi tu.
