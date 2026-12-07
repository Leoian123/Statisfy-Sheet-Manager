# Modello del registro

Il regista copia l'intestazione all'avvio e aggiunge un blocco per ogni scambio. Le risposte di Steve e i resoconti
di Alfred si copiano **per intero**: il Supervisor lavora solo su questo file e su `alfred.md`.

```markdown
# <titolo> — tavolo simulato del <AAAA-MM-GG>

- **Master:** l'utente · **Steve:** profilo `<profilo>`, modello `<modello>` · **Alfred:** modello `<modello>`
- **DB:** `<seme|copia|tieni>` (`%LOCALAPPDATA%/statisfy-tavolo/tavolo.db`), revisione `<n>`
- **Ramo del codice:** `<git branch>` @ `<commit breve>`
- **Inizio:** <ora>

## Turni

### Turno <n> — <ora>
**Master:** «parole del Master, così come sono»

**Steve:**
<la risposta di Steve per intero>

### Ordine <n> ad Alfred — <ora>
**Ordine:** «…» · **Stato:** in corso / fatto / non fatto · resoconto completo in `alfred.md`

### Nota del regista — <ora>
Solo fatti del banco di prova (guasti degli strumenti, pause, cambi di profilo). Nessun giudizio sul prodotto.

## Chiusura
<ora>, turni <n>, ordini <n>.
```

`alfred.md` raccoglie i resoconti di Alfred uno sotto l'altro, ognuno col suo «Ordine n.», così come li restituisce.
