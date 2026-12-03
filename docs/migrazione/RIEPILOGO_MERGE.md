# Riepilogo della migrazione: siamo pronti al merge?

*Scritto il 03/12/2026 sul ramo `migrazione/entita` (tip 721711f; D368 in corso in un worktree a parte).*

## 1. Stato e verdetto

**Pronti con riserve.** Il lavoro che serviva al gioco è fatto e testato: catalogo, id, revisioni fino alla 0077, prove al tavolo. Prima del merge vanno chiusi due lavori: D368, che sta girando ora, e una pulizia finale breve. Nessuna domanda di regola blocca il merge. Le questioni ancora aperte sono pezzi nuovi, che possono arrivare dopo.

## 2. Fatto

- **Ogni entità ha un id e si indica per id** (D1–D6, «entità, non stringhe»): statistiche, risorse e formule, sfere, dei e domini, abilità (incantesimi, miracoli, skill, passive e attive), status, talenti, classi, razze, titoli, concessioni, modificatori, oggetti, creature ed esemplari, gruppi, missioni, regni, organizzazioni, reputazione, maledizioni, specie e famigli, inneschi.
- **Catalogo aperto con editor** (Mondo → Forgia, Abilità, Catalogo):
  - abbozzi nati al volo (D6) e l'elenco unico «Da completare» (D360);
  - import ed export JSON del catalogo (D355).
- **Motore**: nucleo headless (D224–D228), status che agiscono e concedono (D113), tempo e rigenerazione, scontro con gli esemplari.
- **Contrazione delle colonne vecchie**: fatta con D107 (0031), 0035 e 0049–0050. Nulla è stato convertito, come vuole D59.
- **Revisioni**: catena 0001 → 0077 senza buchi. Il DB vero si aggiorna da solo a ogni riavvio del tuo server. La copia del DB vero (alla 0071) è stata migrata fino alla 0077 e la verifica dice «Tutto a posto».
- **Test** sul tip 33e6d2c: 1585 backend, 140 storici (`-m storico`), 300 frontend, `tsc -b` pulito. Tutti verdi.
- **Documenti**:
  - DECISIONI (D1–D368, scelte tecniche fino a 4803);
  - REGOLE/ (17 argomenti, ognuno con il suo test);
  - DA_RIVEDERE (82 sezioni);
  - DOMANDE_IN_SOSPESO: «nessuna domanda aperta».

## 3. Aperto e bloccante per il merge

1. **D368 in corso** (etichette come voci del catalogo, revisione 0078, editor delle meccaniche per id). Il merge avviene dopo che D368 è unito e verificato:
   - test, compresi gli storici;
   - 0078 sulla copia del DB vero;
   - prova al tavolo.
   
   In alternativa si fa il merge prima di D368, ma allora D368 entra in main a parte.
2. **Ultimo giro completo** sul tip finale: test (`-n 2` e `-m storico`), `python -m migrations verifica` su una copia nuova del DB vero, frontend (`npx tsc -b`, `npm test`, `npm run build`).
3. **Il DB vero è alla 0071** (questa è la revisione della copia usata nelle prove). Al prossimo riavvio salterà da 0071 a 0077, o alla 0078. Prima serve un backup manuale, come per le volte precedenti. Questo non dipende dal merge, perché il server gira già dal ramo, ma va fatto prima di riavviare.
4. **Piccole incoerenze nei documenti**, da sistemare in 10 minuti:
   - DA_RIVEDERE ha due sezioni «giro 6»: «Ottimizzazione, giro 6: D367» e «Prove al tavolo e TRIZ, giro 6». Una va rinominata;
   - l'ipotesi 5 di D357 è segnata come risolta;
   - va controllato che API.md copra le rotte delle ultime notti.

**Non serve un merge da main**: main non ha commit che il ramo non abbia (0 commit avanti), quindi il merge è un fast-forward possibile, oppure un `--no-ff` pulito.

## 4. Aperto ma non bloccante (dopo il merge)

| Punto | Dove è scritto |
|---|---|
| Una fonte che concede un'altra fonte (una razza che concede un talento) | DA_RIVEDERE, TRIZ giro 6, punto 4; «Non deciso» in REGOLE/fonti_e_concessioni |
| Polarità «neutra» degli status | DA_RIVEDERE, D356, ipotesi 4 |
| L'esclusiva di regno si perde archiviando | DA_RIVEDERE, TRIZ giro 6, punto 6 (da verificare) |
| Parametri del controllo dei pet nella tabella `regola` | DA_RIVEDERE, TRIZ giro 6, punto 5. Nota: D364 dice «regola del Master, modificabile»; va controllato se il codice lo rispetta già |
| **D354 visione** (un pezzo solo: chi vede cosa e perché). Copre: status nascosti, PNG fra i bersagli, percezione D243, segreti delle missioni, legame dei pet, segreti dei legami | DECISIONI, D354 (solo il contratto: da progettare) |
| Famigli, passo 2: pet in combattimento, stalle, comandi, legame (D348, D351–D353, D365) | DECISIONI, D351–D353, D365 |
| Colonne JSON che restano con id dentro: `segreto_legame.rivelato_a` e `visibile_a` (si convertono con D354), `party`, `expByPc` e `assignments[].char_id` degli incontri | DECISIONI, D354; DA_RIVEDERE riga ~662. **Non so dire se ce ne sono altre**: models.py ha circa 34 colonne JSON e non le ho censite una per una |
| Le sezioni «Non deciso» di 10 file REGOLE/ (abilità, fonti, import/export, miracoli, modificatori, oggetti, richieste, scambio di progresso, status, talenti, tempo) | REGOLE/*.md. Sono contratti e pezzi futuri, non bug |
| Proposte TRIZ da approvare: un file per lavoro nei documenti; valori congelati nei test per la memoria del catalogo (D367) | DA_RIVEDERE, TRIZ giro 6, punti 7 e 10 |
| Test storici instabili negli alberi di lavoro degli agenti, mai riprodotti sul ramo | DA_RIVEDERE, TRIZ giro 6, punto 11 |
| Il dio che concede «Cura» (domanda del passo 7a) | DOMANDE_IN_SOSPESO, riga 377. D61 dice «Cura è un miracolo di Luxor», quindi probabilmente è chiusa; da verificare |
| Le condizioni «è del tipo» e «è della taglia» sono testo | DECISIONI, 4660 (diventano id se tipo e taglia diventano voci del catalogo) |

## 5. Rischi del merge e checklist

**Rischi:**

- **Dimensione**: 308 commit, 656 file, +147.594 e −9.592 righe. Una revisione completa del diff non è realistica: la garanzia vera sono i test e le prove al tavolo.
- **DB vero**: il server gira già dal ramo, quindi il merge in sé non tocca il DB. Il rischio sta nel prossimo riavvio, da 0071 alla testa. Le revisioni hanno il downgrade, ma il ritorno sicuro è il backup del file.
- **D59, dati azzerati quando l'app sarà ospitata**: i dati dei PG non si convertono. Il catalogo inserito in sviluppo si porta sul server con l'export/import JSON (D355). Va deciso se l'hosting parte da un DB nuovo con il seed più l'import del catalogo; credo di sì, ma non è scritto come procedura.
- **Rollback del merge**: con un `--no-ff`, il merge si annulla con un `git revert -m 1` (finché non si è pushato, anche un reset).

**Checklist:**

1. Unire D368, poi test completi, la 0078 sulla copia del DB vero e la prova al tavolo.
2. Sistemare i documenti (punto 4 della sezione 3).
3. Ultimo giro: backend `-n 2` e `-m storico`, frontend `tsc -b`, `npm test`, `npm run build`.
4. Fermare il server, fare un backup manuale di `backend/statisfy.db`, riavviare (migra alla testa), aprire le schermate principali.
5. `git checkout main && git merge --no-ff migrazione/entita` (in locale).
6. Ripetere test e avvio da main.
7. Push di main, solo con il tuo ok.
8. Dopo il merge: aprire i lavori del punto 4 (D354 visione, famigli passo 2, colonne JSON) da main.
