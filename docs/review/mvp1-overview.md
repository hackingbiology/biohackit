# MVP 1 — Che cosa prendo, come sto, che cosa controllare

Decisioni di Fabio del 30 dicembre 2026. Specifica completa: [#715](https://github.com/hackingbiology/biohackit/issues/715).

## L'idea
Chi prende integratori, farmaci o peptidi spesso ha un cassetto pieno di scatole e qualche referto, ma non sa rispondere a una domanda semplice: **che cosa devo tenere sotto controllo, ogni quanto e perché?**

biohack.it risponde a quella domanda. La persona mostra che cosa prende e carica le analisi. In cambio riceve un quadro dei suoi indicatori e un piano di controllo, in cui ogni riga ha un motivo e una fonte.

> **Mostra che cosa prendi. Carica le analisi. Scopri che cosa controllare, quando e perché.**

## L'obiettivo
**Entro il 20 gennaio 2027 una persona nuova, dal telefono, arriva dal primo accesso al suo piano in meno di 10 minuti**, con 5 prodotti e 15 valori del sangue.

In queste tre settimane si prova con persone inventate. Subito dopo entrano 5-10 persone invitate, quando ci sono il parere legale e un indirizzo sicuro. Poi la versione 0.1 va in una comunità online, come beta.

Vogliamo imparare tre cose:
1. Il piano è utile? La persona scopre almeno un controllo a cui non aveva pensato?
2. È abbastanza facile? Finisce il percorso senza aiuto?
3. Che cosa manca di più? Lo dicono le persone e le loro AI, non le nostre ipotesi.

## Che cosa fa la persona
| Passo | Che cosa fa | Che cosa ottiene |
|---|---|---|
| **1. Su di me** | sesso, età, altezza, peso; se vuole girovita e pressione | intervalli adatti a lei |
| **2. Che cosa prendo** | mostra le scatole in video o in foto, lo racconta a voce o lo cerca per nome | l'elenco con dosi e orari, e il totale al giorno per sostanza |
| **3. Le mie analisi** | carica il PDF, usa la propria AI o scrive i valori | i valori con unità e intervallo del laboratorio |
| **4. Il mio quadro** | legge | ogni indicatore: dove si trova, come cambia, che cosa può influire |
| **5. Il mio piano** | legge, stampa, porta al medico | che cosa controllare, ogni quanto, perché, con quale fonte |

**Un esempio.** Chi prende metformina legge: «Funzione dei reni: almeno ogni 12 mesi, più spesso dopo i 65 anni, perché decide se e quanta se ne può prendere. Fonte: etichetta FDA. Mai misurata: da fare ora».

## Che cosa c'è dentro
- **40 indicatori di salute**: che cosa sono, perché contano, intervalli con fonte. Il secondo gruppo, altri 20, viene dopo.
- **51 sostanze** fra le più usate: 18 farmaci e ormoni, 10 peptidi, 23 integratori, con le regole su che cosa controllare. Le altre del catalogo si possono registrare, ma il piano dice che per loro le regole mancano.
- **Il piano**, calcolato con regole fisse: stessi dati, stesso risultato.
- **La propria AI collegata** ([analisi](ai-chat-analysis.md) e [design](ai-chat-design.md); MCP e skill file): legge il piano, prepara le bozze, risponde alle domande.
- **Video, foto, PDF e voce**: la persona mostra o racconta, l'AI prepara, la persona conferma.
- **Il video guidato**: la persona prende in mano i prodotti uno per uno, fronte e retro, e la sua AI le dice che cosa fare. Se la sua AI non accetta video, la guida con le foto. Il video non arriva a biohack.it.
- **I bisogni**: la propria AI può segnalare che cosa manca e collegarlo alla roadmap. La squadra decide.
- **Italiano, inglese e cinese**, prima di tutto per il telefono.

## Le regole che non cambiano
- Nessun numero entra senza una fonte o senza la conferma della persona.
- Non dice mai di iniziare, smettere o cambiare una dose, e non fa diagnosi.
- Ciò che non sa, lo scrive.
- Durante la prova ognuno vede solo i propri dati, e può scegliere di condividerli con il gruppo.
- Tutto si può fare anche senza AI, a mano.

## Le tre settimane
| Settimana | Si costruisce | Alla fine si vede |
|---|---|---|
| **1** · 31 dic – 6 gen | dati di riferimento, «Su di me», «Che cosa prendo», «Le mie analisi» | una persona inventata inserisce tutto a mano |
| **2** · 7 – 13 gen | quadro, piano, stampa, lettura dei PDF | il primo piano completo, con motivi e fonti |
| **3** · 14 – 20 gen | collegamento alla propria AI, foto, voce, bisogni, prove | il percorso intero, dal telefono |

Sono circa 40 lavori. Al ritmo attuale, circa 3 al giorno, servono 13-14 giorni: resta circa una settimana per errori e imprevisti. È una stima, non una promessa.

**Se siamo in ritardo** non si toglie l'AI. Si riducono, in quest'ordine: programma di esercizio raccontato a voce, schede pronte dei multivitaminici, età biologica, numero di sostanze con regole. Non si riducono mai i controlli sui dati.

## Come acceleriamo
1. **Una cosa sola.** Il resto di M05, M09 e M11 aspetta. Le idee nuove vanno in una lista «dopo la 0.1».
2. **Prima i dati.** Il software c'è in buona parte; mancano indicatori, intervalli e regole. Senza, ogni schermata è vuota.
3. **Riusare.** Catalogo Evipedia, etichette NIH e FDA, grafici già pronti di M09.
4. **Più mani.** Il contributore di M09 continua con grafici e pagine, che servono anche qui.
5. **Una dimostrazione a settimana.** Ogni lunedì un collegamento da provare, e decisioni prese entro un giorno.

## Che cosa può fermarci
| Rischio | Che cosa facciamo |
|---|---|
| Interpretare analisi può rientrare nelle norme sui dispositivi medici | parere legale da chiedere subito; senza, nessuna persona vera |
| Una regola o un intervallo sbagliato | pochi indicatori, citazione controllata dal codice, seconda revisione, casi dubbi a una persona |
| L'AI legge male un'etichetta o un referto | è sempre una bozza da confermare |
| Le AI non si collegano tutte allo stesso modo | si parte da quella che funziona con ogni piano; per le altre una guida |

## Che cosa resta fuori
Diario quotidiano e costanza, calendario, prelievi raggruppati, studi su se stessi, genetica, scorte, comunità, dispositivi indossabili, registro degli allenamenti, pagine pubbliche.

## Che cosa serve da Fabio
- **Subito:** chi ci dà il parere legale; il contatto con il primo tester.
- **Entro il 6 gennaio:** un'occhiata ai 40 indicatori e alle 51 sostanze; l'indirizzo https.
- **Entro il 13 gennaio:** il limite di spesa mensile per l'AI del sito. Senza, il sito invita solo a usare la propria.
