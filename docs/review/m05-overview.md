# M05 — Diario quotidiano e piano delle misurazioni

Da approvare: Fabio. Ticket: #669. Dettagli: `openspec/changes/m05-daily-log-measurement-planning/`.

## Che cosa fa l'utente
1. **Spunta quello che ha preso.** Per ogni sostanza del protocollo indica quando la prende. Da quel momento la trova ogni giorno in "Oggi", con la dose già scritta.
   Può segnare tutta la mattina con un tocco, e anche quello che prende **al bisogno** o fuori programma (non entra nella costanza).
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
| Pagina pubblica | diario e piano di una persona, in sola lettura |
| Appuntamenti | giorno, ora, esami; si chiudono collegando il referto |

## Come si comporta
- Registra solo quello che segni tu: non dà mai per presa una dose.
- Se un esame di sicurezza è in ritardo, lo dice: "rapamicina attiva da 94 giorni, pannello epatico in ritardo di 34" (esempio della specifica), con scritto "regola fissa, rivista dall'AI".
- Se un esame non è mai stato fatto, non è "in ritardo": è **"Da fare ora"**, in evidenza in cima al piano.
- La costanza ha tre colori: **verde** da 80%, **arancione** da 50%, **rosso** sotto. Se è stata segnata meno di metà delle dosi, nessun colore.
- Se metti in pausa il protocollo, si ferma anche il ritardo.
- Se manca una regola o una fonte, lo dice. Non inventa ogni quanto fare un esame.
- **Tutto è pubblico** per chi ha accettato all'iscrizione: spunte, umore, note, costanza, piano, appuntamenti. Restano fuori solo e-mail, password e data di nascita. Il luogo dell'appuntamento non si chiede proprio.
- Se cambi il protocollo a metà giornata, le spunte già fatte restano e la stessa dose non viene chiesta due volte.
- Un risultato importato, forse letto da un'AI, vale per il piano anche se non l'hai confermato; il piano però lo scrive e ti chiede di controllarlo.
- Le regole di sicurezza le propone il nostro motore di evidenze, con fonte e citazione. Un controllo automatico verifica che il numero sia nella fonte, poi una seconda AI le rivede. Se ha dubbi, la regola non si usa finché una persona non decide. Il calcolo del piano è fisso, senza AI.

## Che cosa resta fuori per ora
Studi n-of-1 nel calendario (M06), marcatori suggeriti dalle evidenze (M07), allarmi sui valori ed esami obbligatori prima di iniziare (M08), scorte in esaurimento (M11), questi dati nel dataset scaricabile (M12). Niente e-mail né notifiche push. Gli schemi come "i primi tre giorni del mese" non si possono ancora spuntare.

## Le tue scelte
Approvate da Fabio il 29 dicembre 2026 ("Ok m05").

| # | Scelta | Proposta |
|---|---|---|
| Q2620, Q2606 | Come si calcola la costanza? | **Deciso:** tre colori. Proposta per le soglie: verde da 80%, arancione da 50% |
| Q2621 | Fino a quando si può segnare un giorno passato? | Fino a 366 giorni indietro, come già per la nutrizione |
| Q2623 | Come funziona "Come stai"? | Una volta al giorno, cinque risposte a parole per umore, energia e qualità del sonno. Tutto facoltativo, e pubblico |
| Q2605 | Chi decide le regole di sicurezza? | **Deciso:** il motore di evidenze, con regole fisse e revisione AI |
| Q2625 | Se l'utente non dice in che fase è (inizio, aggiustamento, dose stabile)? | Usiamo l'intervallo più breve fra quelli della regola, e lo scriviamo |
| Q2607 | Un esame mai fatto è in ritardo? | **Deciso:** no, è "Da fare ora", in evidenza |
| Q2627 | Che cosa dice l'avviso di ritardo? | **Deciso:** che cosa prendi, da quanto, quale esame è in ritardo, e che è una regola fissa rivista dall'AI. Nessun consiglio su farmaci o dosi |
| Q2628 | Entro quanti giorni raggruppare gli esami? | Lo sceglie l'utente. Finché non sceglie, solo quelli dello stesso giorno. Un esame si anticipa, non si rimanda |
| Q2629 | Quando si chiude un appuntamento? | Quando l'utente collega il referto. La stessa data non basta |
| Q2608 | Che cosa vedono gli altri? | **Deciso:** tutto |
