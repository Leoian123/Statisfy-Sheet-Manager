# Passo 9 — Titoli e concessioni

> **Cambiato dopo D61–D82.** «Tratto» e «dotazione» sono ora un solo campo, «vincolata»; titoli, talenti, classi e razze non hanno più modificatori diretti (un bonus è una passiva concessa); per le classi le concessioni vincolate valgono solo per la classe attuale; un talento non si possiede sotto la rarità della sua definizione. Vedi [D80_D82.md](D80_D82.md).

Applica [DECISIONI.md](../DECISIONI.md) D6, D9, D17, D18, D21, D25, D59 e [SCHEMA.md](../SCHEMA.md) §3.7, §3.7b, §3.8, §4.5, §10. Le scelte di costruzione sono le righe 700–723 di «Scelte tecniche». È costruito sopra il passo 8 (revisione `0017`).

## Cosa è stato migrato

Revisione `0018` (precedente: `0017`). Nessun valore salvato dei personaggi cambia.

- **Quattro tabelle nuove**, com'è in SCHEMA:
  - `titolo`: la voce più `rarita` (una chiave, o vuota) e `unico`;
  - `concessione`: chi concede (`fonte_id`), che cosa (`oggetto_id`), come (`tratto` o `dotazione`), con i `parametri` validati; `rarita` resta vuota (contratto);
  - `pg_titolo`: i titoli di un PG, con `unico_blocco`: **il database rifiuta un secondo possessore** di un titolo unico;
  - `roll_titolo`: il titolo allegato a un tiro, per id.
- **Due colonne nuove**, con la loro foreign key: `pg_abilita.concessione_id` (l'istanza esiste perché un titolo la concede) e `forge_entries.titolo_id`.
- **La rarità delle specie** del bestiario passa dal nome alla chiave, con un vincolo. Nei dati reali non ci sono specie.
- **«Re dei Giochi»** nasce nel catalogo (D9), fatto solo di cose che esistono per tutti:
  - lo status «All In»: 10 turni (60 secondi), un solo stack, flag «avvisa alla scadenza», `imposta divisore = 1` sul Bonus Fortuna;
  - la passiva «Re dei Giochi»: `imposta divisore = 50`;
  - l'attiva «All In»: applica a sé lo status per 10 turni;
  - il titolo unico «Re dei Giochi», che concede le due abilità come tratti.
  Non lo ha nessuno: lo dai tu (D59).
- **Non si converte nulla delle schede** (D21, D59): i titoli scritti (`characters.titles`) e la colonna `titoli` delle statistiche restano come sono, da leggere.

## Cosa fa ora il programma

- **La rarità** è una scala chiusa di otto livelli con chiave stabile (`comune` … `divino`) e nome mostrato («Non comune»). Danno base delle armi e moltiplicatore delle creature sono dati di regole per chiave. Un nome scritto prima si riconosce in un punto solo.
- **Il catalogo dei titoli**: Mondo → Catalogo → Titoli. Nome, descrizione, altri nomi, rarità, «unico», «Cosa cambia ai numeri» (lo stesso editor degli status) e «Che cosa concede» (abilità e status del catalogo, per id, con il grado di partenza o stack e intensità). Si vede chi lo possiede.
- **Sulla scheda**, sezione Titoli: dai e togli un titolo del catalogo. I suoi bonus entrano subito nella funzione unica, come passivi, con la spiegazione sul numero.
- **Le concessioni**, un solo meccanismo (`app/concessioni.py`) per titoli oggi e talenti, classi e razze poi:
  - un'abilità concessa come **tratto** compare fra quelle del PG con «da <titolo>», si usa come le altre, non si toglie a mano; togliendo il titolo sparisce;
  - uno status concesso come tratto compare addosso, perenne, e porta i suoi modificatori; sparisce con il titolo;
  - una **dotazione** arriva una volta, quando il titolo viene dato, e resta;
  - cambiare ciò che un titolo concede vale subito per chi lo possiede (D6).
- **La colonna «Titoli»** delle statistiche è calcolata: la somma dei bonus fissi dei titoli posseduti. Non si scrive più a mano. Il numero salvato prima resta visibile in grigio («Titoli (prima)») e non conta nel totale (D21).
- **Le passive del catalogo** portano modificatori: Mondo → Abilità, «Cosa cambia ai numeri», solo per le passive.
- **«All In» batte «Re dei Giochi»**: un `imposta` attivo prevale su uno passivo (D17). La spiegazione dice che la passiva è scartata.
- **Alla scadenza di «All In»** (o di ogni status con il flag «avvisa alla scadenza») il Master riceve un avviso fra le richieste, fuori dagli scontri e a fine turno nello scontro.
- **La Forgia**: un titolo creato con il wizard nasce nel catalogo dei titoli; assegnarlo è dare quel titolo; l'evoluzione toglie il precedente.
- **I tiri** allegano un titolo del catalogo che il PG possiede, per id.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 700–711. In breve:

1. **I titoli scritti oggi sulle schede non contano più.** Restano leggibili, come dato di prima. I totali scendono finché non ricrei i titoli nel catalogo e li dai.
2. **I titoli sono un catalogo** e si danno dalla scheda; i loro bonus si calcolano da soli.
3. **Ciò che un titolo concede va e viene con lui.**
4. **Un titolo unico ha un solo possessore.**
5. **«Re dei Giochi»: Fortuna / 50; con «All In», per 10 turni, Fortuna / 1; alla fine un avviso.**

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura, alla revisione 0011.

- **Migrazione**, due copie: dalla 0011 e dal database com'era prima di ogni revisione. In tutti e due i casi fino alla `0018`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Confronto delle risposte** (`p8_dump.py`, lo stesso copione del passo 8: schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore, la morte). Prima = programma del passo 8 alla `0017`; dopo = programma nuovo alla `0018`.
  - **689.305 valori confrontati, 6.439 numeri diversi.** Vengono tutti dai PG che hanno titoli scritti sulla scheda (Kelvin, Eric, Corax, Connor): la colonna «Titoli» non conta più (D21, D59), e con le statistiche cambiano massimi, derivate, rigenerazione, statistiche di combattimento, danni negli scontri del motore.
  - **Prova che è l'unica causa**: sulla stessa copia ho ricreato nel catalogo i 39 titoli scritti sulle schede, con gli stessi bonus, e li ho dati. Il confronto con il programma di prima ha **zero numeri diversi** su 695.587. Restano due testi: l'aiuto della colonna «Titoli» e l'elenco dei titoli noti della Forgia, che ora viene dal catalogo.
  - Campi presenti da una parte sola: `titoli`, `titoli_vecchi`, `concessione_id`, `concessa_da`, la spiegazione `modificatori` delle statistiche toccate da un titolo, la rarità con la chiave, lo status «All In» nei dati della Forgia, gli status scaduti nello stato interno del motore.

## Prova nel browser

Su un database di prova (dati di esempio), come Master.

- **Mondo → Catalogo → Titoli**: l'elenco con rarità, possessori e numero di bonus; «Re dei Giochi» con «rarità da definire · nessuno lo ha», «unico». Aperto: rarità, «unico», «Cosa cambia ai numeri», «Che cosa concede» con le due abilità «finché lo possiede».
- **Scheda di Dante → Titoli → «+ Dai titolo» → «Re dei Giochi»**: il Bonus Fortuna passa da 13,33 a 26,66 (LCK 1333 / 50), in viola, con la spiegazione «Re dei Giochi: divisore = 50». Fra le abilità compaiono «All In» e «Re dei Giochi» con «da Re dei Giochi», senza «Togli».
- **Con lo status «All In» addosso**: Bonus Fortuna 1333. Nel dettaglio «All In: divisore = 1» e, barrato, «Re dei Giochi: divisore = 50 — scartato: un effetto attivo prevale su uno passivo».
- **Passati 61 secondi**: Bonus Fortuna di nuovo 26,66, e in Richieste «Da leggere: «All In» è terminato su Dante».
- **Tolto il titolo**: le due abilità spariscono, Bonus Fortuna 13,33.
- **Mondo → Abilità → «Re dei Giochi»**: la sezione «Cosa cambia ai numeri» con la riga del divisore.
- A 375 punti di larghezza l'editor dei titoli non fa scorrere la pagina.

Applicare lo status e far passare il tempo li ho fatti con le chiamate che usano le schermate, non con i pulsanti. Non provati nel browser: creare un titolo dall'editor, una dotazione, l'avviso dentro uno scontro, la Forgia, i tiri. Sono coperti dai test.

## Test

- Backend: 858 test, tutti verdi. I nuovi sono in `tests/test_passo9.py` (20): la scala delle rarità, il catalogo dei titoli, il possessore unico rifiutato dal servizio **e dal database**, i bonus nella colonna calcolata, tratti e dotazioni, il riallineamento quando cambiano le concessioni, i numeri di D17 con il titolo vero «Re dei Giochi» (15 → 30 → 1500 con la passiva scartata → 30) e l'avviso alla scadenza, la Forgia, i tiri, la revisione 0018 avanti e indietro e su un database vuoto, i valori di partenza della revisione uguali a quelli del seed.
- Test di prima aggiornati (20 file), per tre motivi: la colonna «Titoli» non si scrive più e la modifica di `titles` è rifiutata (D21, D59); il catalogo ha in più «Re dei Giochi» e «All In»; nei test di andata e ritorno fra revisioni i titoli posseduti si tolgono prima di fotografare i numeri, perché il programma di prima non li conosce.
- Frontend: controllo dei tipi senza errori (`tsconfig.app.json`, `tsconfig.node.json`), 117 test. I nuovi sono in `tests/titoli.test.ts`.

## Rimane da fare

- **Due domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 9»: costo e ricarica di «All In», e se si può dissolvere.
- **Ricreare i titoli delle schede nel catalogo** e darli: lo fai tu (D59). Finché non lo fai, i numeri di chi aveva titoli sono più bassi.
- **Talenti, classi, razze** (passi 10–11) useranno le stesse concessioni (`concessioni.registra_fonte`) e lo stesso aggancio ai modificatori.
- **Un titolo che concede un titolo** e la rarità di una concessione sono nel contratto, non fatti.
- **Contrazione** (D5): `characters.titles` e la colonna `pg_statistica.titoli` si possono togliere alla fine.
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 9».
