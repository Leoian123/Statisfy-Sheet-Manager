# Passo 8 — I modificatori

Applica [DECISIONI.md](../DECISIONI.md) D9, D17, D25, D27, D33, D50, D53, D57, D58 e [SCHEMA.md](../SCHEMA.md) §3.8. Le scelte di costruzione sono le righe 600–628 di «Scelte tecniche». È unito sopra le correzioni dell'audit (revisione `0016`).

## Cosa è stato migrato

Revisione `0017` (precedente: `0016`). Nessun valore salvato dei personaggi cambia.

- **La tabella `modificatore`**, com'è in SCHEMA §3.8.
  - Chi lo concede: una voce del catalogo oppure una specializzazione. Esattamente uno.
  - Che cosa cambia: una statistica, una derivata (o un parametro della sua formula), il massimo di una risorsa, la potenza di un miracolo. Un solo bersaglio per riga, per id.
  - Come: `imposta`, `somma` o `aumenta`; fonte `passiva` o `attiva`.
- **I due status della morte** ricevono i loro modificatori (D50).
  - «Debolezza post-mortem»: −10% a ogni statistica del catalogo, una riga per statistica.
  - «Slancio di rinascita»: +50 al Bonus EXP.
- **Il flag «potenza dei miracoli»** del passo 7d diventa una riga sulla potenza. Nei dati reali nessuno status lo aveva.

## Cosa fa ora il programma

- **Una sola funzione calcola** (`app/calcolo.py`): base → `imposta` → `+ somma` → `× (1 + somma delle percentuali)`.
  - Fra più `imposta` un attivo prevale su un passivo; a parità vince l'ultimo attivato.
  - Nessun tetto sui modificatori.
  - Dice che cosa ha applicato e che cosa ha scartato, con il motivo.
- **Ci passano tutti i numeri**: i totali delle statistiche, le derivate, i massimi delle risorse, la potenza dei miracoli, le statistiche di combattimento nel motore.
- **Da dove arrivano i modificatori di un personaggio**:
  - dagli status che ha addosso (attivi);
  - dalle specializzazioni delle sue abilità (passive);
  - dai titoli, dalla razza, dalle classi e dai talenti quando arriveranno (passi 9–11): il punto di aggancio c'è già.
- **Le formule dichiarano i loro parametri.** `bonusFortuna(divisore=100)`: «Re dei Giochi» sarà `imposta divisore = 50`, «All In» `imposta divisore = 1`. Nessun caso speciale.
- **Gli editor.**
  - Mondo → Catalogo → Status: la sezione «Cosa cambia ai numeri».
  - La specializzazione, nella richiesta («Definisci e accetta») e nel modulo del Master sulla scheda: la stessa sezione.
  - Statistiche, risorse e miracoli si scelgono dal catalogo; derivate e parametri da un elenco chiuso.
- **La scheda spiega.** Una statistica o una derivata cambiata ha un punto viola; passandoci sopra si legge chi l'ha cambiata e chi è stato scartato.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 600–612. In breve:

1. **Morire costa davvero il 10% di ogni statistica per un'ora.** Due morti, 20%. Scendono anche massimi, derivate e Fede.
2. **Chi rinasce al checkpoint ha la metà dei massimi da indebolito.**
3. **Lo «Slancio di rinascita» si vede**: Bonus EXP +50 per mezz'ora.
4. **Uno status può cambiare i numeri della scheda**, e la scheda dice quale.
5. **Una specializzazione può dare un bonus fisso o percentuale** a una statistica, a una derivata, a un massimo, alla potenza del suo miracolo.
6. **Lo status «Modifica» su una statistica del catalogo ora agisce** («+10% STR»).
7. **A scontro aperto la scheda si rilegge a ogni azione.**
8. **Un valore non si legge mai sopra il suo massimo.**

## Che cosa è passato sui modificatori e che cosa no

| Prima | Adesso |
|---|---|
| «−10% a tutte le statistiche», solo testo | righe `aumenta −10` sullo status, per stack |
| «+50% EXP», solo testo | riga `somma +50` sulla derivata Bonus EXP |
| flag «potenza dei miracoli» letto dal motore | riga `aumenta` sulla potenza; vale l'intensità dello status |
| «Modifica» su una statistica di combattimento, letto dal motore | un `aumenta` attivo portato dall'istanza, nella funzione unica |
| «Modifica» su una statistica del catalogo, salvato e inerte | lo stesso: ora cambia il totale |

Restano nel motore, perché non sono statistiche, derivate, massimi o potenza:

- Potenziato e Indebolito (danni inflitti), Marchio, Vulnerabile, Resistente (danni subiti);
- Ferita grave (cure), Furto di vita, Spine, Scudo, Salvavita, Legame;
- Azione extra, Reazione extra, Lancio doppio;
- tutti i controlli (Stordito, Sonno, Immobilizzato che azzera l'evasione, Silenzio…);
- danno e cura a turno.

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura, alla revisione 0011.

- **Migrazione**, due copie: dalla 0011 e dal database com'era prima di ogni revisione. In tutti e due i casi fino alla `0017`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Confronto delle risposte.** Prima = programma delle correzioni dell'audit alla `0016`. Dopo = programma nuovo alla `0017`. Stesse 30 abilità di prova date dal catalogo a Kelvin ed Eric.
  - Stesso copione dei passi precedenti (`p8_dump.py`, nato da `7c_dump.py`): schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore. In coda, per ogni PG: due morti e un'ora di tempo.
  - **691.780 valori confrontati. 439 numeri diversi, tutti nella parte della morte**: totali delle statistiche al 90% e all'80%, derivate e massimi che ne dipendono, risorse alla rinascita, Bonus EXP +50, rigenerazione dell'ora successiva. Sono D50 e D57.
  - Fuori dalla morte nessun numero cambia: danni, cure, punti vita, risorse, status, durate.
  - 115 campi presenti da una parte sola: `calcolo` nello stato interno del motore (la base e i bonus degli oggetti di una statistica di combattimento) e il flag «potenza dei miracoli» sparito dai dati della Forgia.
- **Rigenerazione** (`c1_tempo.py`): 123 valori, nessuna differenza.

## Prova nel browser

Su un database di prova, come Master. Il pannello non era a schermo: ho letto testi ed elementi, senza immagini.

- **Mondo → Catalogo → Status**, «Debolezza post-mortem»: undici righe, «STR −10%» … «LCK −10%», ognuna con statistica, tipo e valore.
- «Nuovo status» → «All In», «+ Modificatore» → Valore derivato → Bonus Fortuna sui tiri → parametro «divisore» → «imposta a» 1. La riga si legge «Bonus Fortuna sui tiri: divisore = 1». Creato: nell'elenco ha il chip «±1».
- **Scheda di Dante** (Fortuna 1500) con «All In»: Bonus Fortuna 1500, in viola. Nel dettaglio: «LCK / 1 = 1500 … All In: divisore = 1».
- **Scheda di Kelvin** con due stack del malus: STR 136 invece di 170; nel dettaglio «Debolezza post-mortem ×2 −20%».
- **Abilità → «Arco» → «+ Specializzazione»**: la sezione «Cosa cambia ai numeri» propone statistica, valore derivato e massimo (non la potenza: non è un miracolo). «STR +25%», «Assegna e chiudi il ciclo». Ricaricata la scheda: STR 179, con le due righe nel dettaglio.
- **Richieste → «Specializzazione: Spada» → «Definisci e accetta»**: la stessa sezione.
- A 375 punti di larghezza l'editor non fa scorrere la pagina; le undici righe scorrono nel loro riquadro.

Trovato e corretto durante la prova: dopo aver salvato una specializzazione la scheda non rileggeva i numeri. Ora la rilegge.

Non provati nel browser: la potenza di un miracolo modificata, il valore «di chi applica», «A tutte le statistiche», l'accettazione della richiesta fino in fondo, lo scontro. Sono coperti dai test.

## Test

- Backend: 837 test. I nuovi sono in `tests/test_passo8.py` (36), con i sette casi di D17 alla lettera. Sette test di prima sono stati aggiornati: due sulla morte (i massimi ora scendono), tre sul seed degli status, due del passo 7d (il favore, e il contenuto della richiesta di specializzazione).
- Frontend: controllo dei tipi senza errori, 113 test. I nuovi sono in `tests/modificatori.test.ts` (8).

## Rimane da fare

- **Quattro domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 8».
- **Titoli, razza, classi e talenti come fonti** (passi 9–11). La colonna «Titoli» resta salvata fino al passo 9.
- **Le immunità** (D41: «chi è immune a Veleno è immune al suo danno»): non sono uno dei quattro bersagli. Restano da progettare.
- **`status.mech`** resta vuoto: gli effetti numerici di uno status sono le righe di `modificatore`. Si può togliere con le contrazioni finali.
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 8».
