# M05 — Diario quotidiano e piano delle misurazioni

Da approvare: Fabio. Ticket: #669. Dettagli: `openspec/changes/m05-daily-log-measurement-planning/`.

## Che cosa fa l'utente
1. **Spunta quello che ha preso.** Per ogni sostanza del protocollo indica quando la prende. Da quel momento la trova ogni giorno in "Oggi", con la dose già scritta.
2. **Dice come sta.** Umore, energia e sonno in mezzo minuto.
3. **Guarda quanto è stato costante.** Giorno per giorno e nel tempo.
4. **Sa che cosa misurare, quando e perché.** Il piano nasce dal protocollo: l'utente non deve costruirlo.
5. **Fa meno prelievi.** Il piano raggruppa gli esami vicini, prepara l'elenco da portare al laboratorio e segna l'appuntamento.

## Le schermate
| Schermata | Che cosa mostra |
|---|---|
| Protocollo (modificata) | per ogni sostanza: quando si prende, a quale voce del catalogo corrisponde, in che fase è |
| Oggi e Assunzioni (modificate) | che cosa è previsto oggi, comprese le misurazioni; una spunta si può cancellare |
| Come stai | umore, energia, sonno, nota |
| Storico | costanza del mese e tabella dei giorni |
| Piano | prima che cosa non è stato possibile controllare, poi gli esami con stato, data e motivo |
| Calendario | mese, settimana, anno: assunzioni, terapie, esercizio, esami |
| Prelievi | esami raggruppati, preparazione, elenco da stampare |
| Appuntamenti | giorno, luogo, esami; si chiudono collegando il referto |

## Come si comporta
- Registra solo quello che segni tu: non dà mai per presa una dose.
- Se un esame di sicurezza è in ritardo, lo dice così: "rapamicina attiva da 94 giorni, pannello epatico in ritardo di 34" (esempio della specifica).
- Se metti in pausa il protocollo, si ferma anche il ritardo.
- Se manca una regola o una fonte, lo dice. Non inventa ogni quanto fare un esame.
- Spunte, benessere, costanza, piano e appuntamenti sono visibili solo a te. Se pubblichi un protocollo, diventano pubblici anche gli orari di assunzione e la voce del catalogo (Q2638).
- Se cambi il protocollo a metà giornata, le spunte già fatte restano e la stessa dose non viene chiesta due volte.
- Un risultato importato, forse letto da un'AI, vale per il piano anche se non l'hai confermato; il piano però lo scrive e ti chiede di controllarlo.
- Il piano è calcolato senza AI; se una regola è stata proposta da un'AI, è scritto accanto alla regola.

## Che cosa resta fuori per ora
Studi n-of-1 nel calendario (M06), marcatori suggeriti dalle evidenze (M07), allarmi sui valori ed esami obbligatori prima di iniziare (M08), costanza e benessere nella dashboard (M09), scorte in esaurimento (M11), dati pubblici (M12). Niente e-mail né notifiche push. Gli schemi come "i primi tre giorni del mese" non si possono ancora spuntare.

## Le tue scelte
Se vanno bene tutte, basta "ok M05".

| # | Scelta | Proposta |
|---|---|---|
| Q2620 | Come si calcola la costanza? | Dosi prese come previsto, diviso dosi segnate. Quelle non segnate non entrano nel conto, ma il loro numero è sempre scritto accanto |
| Q2621 | Fino a quando si può segnare un giorno passato? | Fino a 366 giorni indietro, come già per la nutrizione |
| Q2623 | Come funziona "Come stai"? | Una volta al giorno, cinque risposte a parole per umore, energia e qualità del sonno. Tutto facoltativo e privato |
| Q2624 | Da dove vengono le regole di sicurezza e la loro frequenza? | Le proponiamo noi con fonte e citazione, e le approvi tu. Fino ad allora il piano usa solo gli esami dichiarati dall'utente e avvisa che non è un controllo di sicurezza |
| Q2625 | Se l'utente non dice in che fase è (inizio, aggiustamento, dose stabile)? | Usiamo l'intervallo più breve fra quelli della regola, e lo scriviamo |
| Q2626 | Un esame mai fatto è subito "in ritardo"? | No. È da fare dal giorno in cui si comincia a usare il sito, o da quando la regola è approvata; il ritardo si conta da lì |
| Q2627 | Che cosa dice l'avviso di ritardo? | Solo il fatto: che cosa prendi, da quanto, quale esame manca. Nessun consiglio su farmaci o dosi |
| Q2628 | Entro quanti giorni raggruppare gli esami? | Lo sceglie l'utente. Finché non sceglie, solo quelli dello stesso giorno. Un esame si anticipa, non si rimanda |
| Q2629 | Quando si chiude un appuntamento? | Quando l'utente collega il referto. La stessa data non basta |
| Q2638 | Che cosa si vede se pubblico un protocollo? | In più rispetto a oggi: gli orari di assunzione e la voce del catalogo. Restano privati la fase, il primo giorno e ogni quanto ripeti un esame. Il modulo lo dice, e puoi tenere privata una sostanza intera |
