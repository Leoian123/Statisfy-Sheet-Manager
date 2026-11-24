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

## Passo 4 — Risorse e tempo

1. **Il KI segue ancora la statistica KI (scelta tecnica 49).** Chi ha la statistica ha la barra del KI, senza che il
   Master debba assegnarla.
   - Perché: è ciò che succede oggi, e non esiste ancora una schermata per assegnare una risorsa a un personaggio.
   - Attenzione: INVENTARI §3.1 dice che una risorsa del catalogo «si possiede solo se è stata assegnata». La
     domanda è in DOMANDE_IN_SOSPESO (n. 1). Per passare all'assegnazione a mano basta togliere l'etichetta interna.
2. **Quattro campi in più rispetto allo schema approvato (scelta tecnica 52)**, tutti di sola presentazione:
   `formula.fonte`, e su `risorsa_rigenerazione` `chiave`, `etichetta`, `unita`. Senza, la scheda non sarebbe
   rimasta identica («Regen KI in combattimento», «VIT / 10 HP/min», «Regole (confermata il 19/11/2026)»).
   In più `pg_risorsa.attuale` può essere vuoto, che significa «al massimo» (scelta tecnica 48).
3. **Arrotondamento e secondi avanzati (scelta tecnica 53).** Ogni scatto è arrotondato all'intero e il resto dei
   secondi si perde. Conseguenza: con VIT 4 la rigenerazione degli HP è 0,4 al minuto, cioè 0 per sempre. È lo
   stesso arrotondamento di oggi a fine turno, ma fuori dagli scontri è nuovo: domanda n. 2.
4. **Il KI negli scontri ora sale di un intero (scelta tecnica 54)**: +17 invece di +16,83 a turno per Corax. È
   l'unica differenza di numeri di questo passo.
5. **Gli HP si rigenerano davvero** quando il Master fa passare il tempo fuori combattimento (SCHEMA §12, punto 2),
   con il valore «Regen HP» mostrato sulla scheda, bonus degli oggetti compresi.
6. **Mancano gli editor**: creare una risorsa o un contesto, cambiare una formula o una rigenerazione, assegnare una
   risorsa a un personaggio. Il programma sa già farlo (e i test lo provano), ma non c'è ancora né una rotta né una
   schermata: sono previsti con gli editor del catalogo. Fino ad allora valgono i valori di partenza.
7. **Far passare il tempo non tocca effetti e ricariche della scheda**, che oggi contano i turni: scalano solo a fine
   turno, come prima. La durata degli status in secondi arriva al passo 6 (D15). Domanda n. 3.
8. **La rigenerazione nello scontro è calcolata all'inizio dello scontro** (scelta tecnica 55), come già i massimi:
   se una statistica cambia a scontro in corso, vale dal prossimo scontro.
9. **Gli scontri vanno chiusi prima di applicare la revisione** (D4): nello stato di uno scontro aperto il KI stava
   in campi che non esistono più. Nel DB reale non ci sono scontri aperti.
10. **La modalità dimostrativa del frontend** (senza server) tiene una sua copia delle formule e un elenco di prova
    delle risorse; il pannello «Il tempo passa» lì non è disponibile, come già la mappa dei legami e i PNG.
11. **Sezione PNG, modello «personaggio»**: è un'opzione dei preset oggi non usata. Se un giorno si attiva, vita, mana
    e stamina vengono dalle formule del catalogo solo nella rotta del combattimento del PNG; il testo «100 + VIT × 15»
    mostrato lì è ancora scritto a mano.
12. **Nello scontro il Master corregge a mano solo Vita, Mana e Stamina** di un combattente, come oggi; per il KI
    passa dalla plancia del personaggio.

## Passo 5 — Sfere e dei

1. **Campi in più rispetto allo schema approvato (scelta tecnica 69)** e una tabella in più, `sfera_compatibilita`
   (scelta tecnica 70). SCHEMA.md §3.3 elenca solo tipo di danno, analoga, opposta e note sui gradi per la sfera, e
   dominio, epiteto, tono e voti per il dio.
   - Perché: compatibilità, metamagie di sfera, «sfera pura», «originario» e nature affini stavano negli elenchi del
     programma e la Forgia li mostra. Senza un posto nel catalogo sarebbero rimasti nel codice.
   - Attenzione: SCHEMA.md non è stato modificato. Se approvi, va aggiornato lì.
2. **Analoga, opposta e note sui gradi sono vuote (scelta tecnica 72).** Nessuna regola le legge ancora. Domanda n. 1.
3. **I tipi di danno delle meccaniche non vengono ancora dalle sfere (scelta tecnica 73).** D3 dice che la sfera è
   l'unica fonte. Oggi la sfera ha il suo tipo di danno, ma tre elenchi restano nel programma: quello delle meccaniche
   (`mech.py`) e quelli delle resistenze nell'uso di un'abilità e nel simulatore.
   - Perché: la meccanica si controlla in molti punti senza database; cambiarla è lavoro del passo 7, con le abilità.
   - Conseguenza: una sfera nuova non ha ancora un tipo di danno utilizzabile nelle meccaniche.
   - In quegli elenchi ci sono anche Luce, Ombra e Veleno, che non sono sfere. Domanda n. 2.
4. **Riferimenti per nome che restano fino al passo 7**, tutti dentro dati non ancora migrati:
   - il grado in una sfera si cerca ancora come skill di tipo «Knowledge» con il nome della sfera (D3: Eric resta a
     grado 0 fino al passo 7);
   - `spheres: ["Vis"]` sulle abilità e le sfere delle bozze: codice della sfera, tradotto in un punto solo;
   - `god` sui miracoli salvati e il favore nella reputazione: nome del dio. La potenza del miracolo nello scontro
     confronta ancora i due nomi fra loro, senza passare dal catalogo;
   - le zone magiche («Vulcano: Ignis +2, Aqua −2») sono un elenco del programma che indica le sfere per codice;
   - i modelli di meccanica e gli status di partenza («Bruciatura» di tipo Ignis) nominano le sfere.
5. **Rinominare una sfera non cambia il suo codice.** Il nome è della voce; il codice è ciò che i dati salvati
   scrivono e ciò che la Forgia mostra oggi sui pulsanti. Finché non c'è un editor non si può cambiare nessuno dei due.
6. **Mancano gli editor**: creare o modificare una sfera, i giudizi di compatibilità, un dio. Il programma sa già
   farlo (i test creano una sfera «Gravitas» e un dio «Aurora» e i wizard li usano), ma non c'è né una rotta né una
   schermata.
7. **Il testo «sfera pura» dentro il campo di Spatium e Tempus** («… · sfera pura») è parte della descrizione, come
   prima: se togli l'etichetta a una sfera, quel testo va corretto a mano.
8. **«Umbris» è un alias di Umbranis (scelta tecnica 75)**: vale per la ricerca. Una reputazione scritta verso
   «Umbris» non è ancora riconosciuta come favore di Umbranis: lo sarà quando il favore punterà al dio per id.
9. **La modalità dimostrativa del frontend** (senza server) non ha la Forgia: non c'è nessun elenco di sfere o dei da
   tenere allineato.
