# M09 — Dashboard e scheda per il medico

Approvato da Fabio il 2026-12-29, poi ampliato lo stesso giorno (parti segnate *nuovo*). Ticket: #12, #669. Dettagli: `openspec/changes/m09-dashboards-doctor-view/`.

## Che cosa fa l'utente
1. **Guarda come sta andando.** Apre la dashboard e vede i suoi marcatori raggruppati, con l'ultimo valore, quello precedente e il motivo per cui li controlla.
2. **Segue un marcatore nel tempo.** Vede tutti i risultati di tutti i referti, insieme a che cosa stava prendendo in quel periodo.
3. **Prepara la scheda per il medico.** Sceglie che cosa metterci, la controlla, la stampa o la condivide con un link protetto.

## Le schermate
| Schermata | Che cosa mostra |
|---|---|
| Dashboard | *Nuovo:* in cima "Che cosa fare prima": valori critici, esami in ritardo, esami mai fatti, costanza in rosso, tendenze. Poi l'età biologica, se calcolabile con un margine d'errore documentato; altrimenti quanti dati ci sono e quanto sono recenti. Poi azioni rapide, protocolli e gruppi di marcatori |
| Pagina pubblica | *Nuovo:* la stessa dashboard, che chiunque può leggere |
| Marcatore | grafico e tabella con gli stessi dati, i tre intervalli separati (laboratorio, ottimale, sicurezza) e le terapie attive |
| Orologi biologici | ogni lettura per conto suo, senza confronti fra orologi diversi |
| Prepara per il medico | scelta, anteprima, schede salvate |
| Scheda | che cosa prende, da quando, perché, marcatori, segnali, fonti. Si stampa o si salva in PDF |
| Link per il medico | chiede solo la password: nessun account |

## Come si comporta
- *Nuovo:* per ogni protocollo mostra la costanza degli ultimi 30 giorni in verde, arancione o rosso, la stessa del diario.
- *Nuovo:* se non c'è nulla da segnalare dice "Oggi niente da segnalare" e che cosa non ha potuto controllare. Non dice mai "va tutto bene".
- Se manca un dato o una fonte, lo dice. Non stima e non mostra zeri.
- Due risultati restano due risultati: non li chiama "tendenza".
- Se cambia il laboratorio, lo segnala e non unisce i punti.
- Un valore oltre la soglia di sicurezza invita a parlarne col medico. Non consiglia mai farmaci o dosi.
- Nessun testo è scritto dall'AI.

## Che cosa resta fuori per ora
Confronto con altre persone e percentili (M12), evidenze scientifiche a fianco (M07), avvisi automatici (M08), grafico di umore e sonno, chi ti segue (M11).

## Le tue scelte
Se vanno bene tutte, basta "ok M09".

| # | Scelta | Proposta |
|---|---|---|
| Q2595 | Da dove vengono i gruppi (reni, fegato, lipidi…)? | Li prendiamo da una fonte pubblicata. Ti portiamo noi la proposta; fino ad allora i marcatori stanno in un unico elenco |
| Q2596 | Nella demo, intervalli e soglie possono essere inventati? | No, solo valori veri con la fonte. Inventate sono le persone, non la scienza |
| Q2597 | Mostriamo l'età biologica senza margine d'errore? | No. Finché non troviamo una fonte, in alto c'è il riassunto dei dati |
| Q2598 | Quando si può parlare di "tendenza"? | Solo con una regola presa da una fonte e almeno tre risultati |
| Q2599 | Quanto dura il link per il medico? | A scelta 7, 30 o 90 giorni; 30 già selezionato |
| Q2600 | Dopo quante password sbagliate si blocca? | 5, per 15 minuti |
| Q2601 | La scheda si aggiorna da sola? Il PDF? | No: è una fotografia con la data, e per dati nuovi se ne fa un'altra. Il PDF si salva dal browser |
| Q2608 | Dashboard visibile a tutti? | **Deciso:** sì, tutto pubblico per chi ha accettato all'iscrizione |
| Q2609 | Se tutto è pubblico, il link per il medico ha ancora bisogno di password e scadenza? | **Da decidere.** Propongo di no: un link semplice |
| Q2603 | Dove sta nel menu? | Barra in basso con Oggi, Dashboard, Altro. Nutrizione ed Esercizio passano sotto Altro |
| Q2604 | In che lingua sono la scheda e la pagina del medico? | Italiano e inglese da subito; cinese più avanti |
