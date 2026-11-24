# Da rivedere al ritorno

Punti emersi mentre la migrazione procedeva senza l'autore (24/11/2026). Nessuno cambia ciò che succede al tavolo
rispetto a prima, salvo dove è scritto. Le domande sulle regole del gioco, se ce ne sono, stanno in
[DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md).

## Passo 3 — Statistiche

1. **Flag di nascita (scelta tecnica 33).** Una statistica nuova con codice LCK nasce con il flag `fortuna`; con
   codice FED/FEDE o nome "Fede" nasce con il flag `fede`. Dopo la nascita conta solo il flag.
   - Perché: oggi non esiste un modo, né nelle API né nelle schermate, per mettere o togliere un flag. Senza questa
     regola, aggiungere la Fede a un PG smetterebbe di far funzionare i miracoli.
   - Attenzione: INVENTARI riga 16 chiede "nessun riconoscimento per codice o nome". Qui il riconoscimento avviene
     una volta sola, alla nascita. Va tolto quando esisterà l'editor dei flag del catalogo.
2. **Il nome di una statistica è del catalogo (scelta tecnica 34).** Rinominare una statistica dalla scheda di un PG
   la rinomina per tutti. Prima il nome era della singola scheda. È la conseguenza del modello a entità (D1).
3. **Manca l'editor del catalogo delle statistiche**: cambiare codice, nome o flag di una statistica emergente.
   È lavoro di interfaccia, non incluso nello schema approvato.
