# Usare biohack.it dal telefono, AI per AI

Ticket [#717](https://github.com/hackingbiology/biohackit/issues/717). Fatti letti sulle pagine ufficiali il 31 dicembre 2026, con le fonti in [`skills/clients.json`](../../skills/clients.json). **Nessun percorso è ancora stato provato su un telefono vero:** lo fa la prova [#718](https://github.com/hackingbiology/biohackit/issues/718). Qui sotto, «ostacolo» è una previsione da confermare.

## Il percorso più breve per ognuna
| AI | Prima volta, dal telefono | Le volte dopo | Ostacolo principale |
|---|---|---|---|
| **Claude** | copia, incolla, foto | collegata dal computer una volta, poi basta parlarle | il primo collegamento è dal computer |
| **ChatGPT** Plus, Pro | copia, incolla, foto o video dal vivo | collegata dal web con «Developer mode» | molti passaggi; non si sa se il collegamento va dal telefono |
| **ChatGPT** Free, Go | copia, incolla, poche foto | di nuovo copia e incolla | nessun collegamento |
| **Gemini** | copia, incolla, foto o video registrato | istruzioni caricate dal computer; il risultato si incolla | nessun collegamento in Italia |
| **Mistral** (Vibe, prima Le Chat) | copia, incolla, foto | collegata dal web, anche gratis | non si sa se il collegamento va dal telefono |
| **Qwen** (千问) | copia, incolla, più foto insieme | di nuovo copia e incolla | due app diverse, in Cina e fuori |
| **DeepSeek** | copia, incolla, racconto a voce o scritto | di nuovo copia e incolla | potrebbe non leggere le foto delle etichette |

## I punti in cui ci si può fermare
| Momento | Rischio | Che cosa facciamo |
|---|---|---|
| Copiare un testo lungo sul telefono | la selezione a mano è scomoda | un solo pulsante «Copia»; serve l'indirizzo https, perché senza il browser non lo permette |
| Passare fra due app | ci si perde | la pagina resta aperta e i passi sono numerati |
| Mostrare 10 scatole | stanca | foto d'insieme, poi solo ciò che manca |
| Parlare mentre si mostra | la voce potrebbe non usare il collegamento | lo misura la prova; se no, si chiude con il testo |
| Riportare il risultato nel sito | un blocco di testo spaventa | con il collegamento sparisce; senza, il sito dice che cosa ha capito |
| Controllare i numeri | si conferma senza guardare | prima i punti dubbi, poi il resto |

## Ordine di lavoro
1. **Claude**: è l'unica con collegamento, schede e telefono confermati dalle pagine ufficiali.
2. **ChatGPT Plus e Mistral**: stesso servizio; da provare schede e telefono.
3. **Gemini, Qwen, DeepSeek**: si migliora il copia e incolla, che vale per tutte.

## Come resta aggiornato
- I fatti stanno in un file solo. La pagina `/start` li prende da lì.
- Un controllo automatico non passa se pagina e istruzioni sono diverse, o se un fatto non ha una fonte.
- I fatti più vecchi di 45 giorni vengono segnalati e riletti.
- La regola è in [`AGENTS.md`](../../AGENTS.md): chi cambia una funzione usabile da un'AI aggiorna tutto nella stessa modifica.
