# Editor del catalogo

Gli editor che mancavano dopo i passi 3–7a: statistiche, risorse e contesti, sfere e dei, status, bestiario. Applica [DECISIONI.md](DECISIONI.md) D4, D6, D9, D15, D19, D26, D28, D34, D37, D41, D43, D47, D50–D53, D56. Le scelte di costruzione sono le righe 300–320 di «Scelte tecniche».

Nessuna revisione nuova: le tabelle c'erano già. Nessun valore dei personaggi cambia.

## Cosa fa ora il programma

**Mondo → Catalogo**, solo per il Master, accanto ad «Abilità». Cinque sezioni, ognuna con il suo indirizzo (`/master/catalogo/statistiche`, `…/risorse`, `…/magia`, `…/status`, `…/bestiario`).

Valgono per tutte:
- **Elenco a sinistra, scheda a destra**, come in Mondo → Abilità: righe compatte, dettaglio passando sopra, ricerca per nome e altri nomi, casella «archiviate».
- **Crea, modifica, archivia, riporta nel catalogo.** Nulla si cancella. Una voce archiviata non si propone più; chi la usa la conserva.
- **Ogni riferimento è un id.** Dove serve un'altra voce (la statistica di una formula, il dominio di un dio, lo status in cui uno si trasforma) la si sceglie da un elenco: non c'è un campo in cui scriverne il nome, e il server rifiuta un nome al posto di un id.
- **Nomi unici dentro il tipo**, altri nomi compresi (D34).
- I valori sono quelli di partenza di prima: il Master li cambia da qui (D26).

### Statistiche
- Elenca le quattro di sistema e le emergenti, con quante schede le hanno.
- Di un'emergente si cambiano nome, descrizione, altri nomi e i flag **Fede** e **Fortuna**. Il codice si sceglie quando nasce e poi non cambia (corretto dopo l'audit: [AUDIT_7.md](archivio/AUDIT_7.md), A5).
- Un flag è di una statistica sola: le formule cercano «la statistica con quel flag».
- Le quattro di sistema si rinominano soltanto: codice, flag e archivio no.
- Una statistica archiviata resta sulle schede che la hanno, con il suo flag; non si propone più nella Forgia.

### Risorse e contesti
- **Risorsa**: nome, codice (solo alla creazione), colore, aspetto (barra o tacche, D43), descrizione, altri nomi.
- **Formula del massimo** come dato (D9, D28): una base più tanti termini. Ogni termine è una statistica oppure il massimo di un'altra risorsa, scelti dall'elenco, con moltiplicatore e divisore. Senza termini è un numero fisso. Mentre la scrivi leggi la formula: «100 + VIT×15».
  - Rifiutati con un messaggio chiaro: un massimo che dipende da se stesso, un giro fra risorse, un divisore zero.
- **Rigenerazione per contesto** (D15): una regola per contesto, «formula ogni tot». Senza regola, lì non si rigenera. Una formula negativa la fa disperdere (D43).
  - «Mostra sulla scheda»: la regola compare fra i valori derivati, con il nome e l'unità che scegli.
- **«La possiede chi ha la statistica della formula»** (D37, come il KI), oppure **la assegni tu**: sotto la scheda c'è l'elenco dei PG, un clic per dare o togliere.
- **Contesti**: aggiungi, rinomina, archivia. Due pulsanti per riga dicono quale è il contesto del **turno di scontro** e quale quello del **Riposo del gruppo** (con la durata proposta in ore, D56). Ce n'è uno solo per ruolo: darlo a un contesto lo toglie all'altro.
- Le tre risorse di sistema non si archiviano.

### Magia
- **Sfere**: codice (solo alla creazione), nome, elemento, cosa governa, sfera pura, metamagia, note sui gradi, altri nomi.
  - **Compatibilità**: il giudizio «con tutte le altre» più una casella per ogni sfera (Forte, Neutra, Debole, Pericolosa, oppure «come le altre»).
  - Una sfera nuova è subito un tipo di danno (D41), compare nella Forgia e riceve la sua skill di conoscenza in Mondo → Abilità (D3).
- **Dei**: nome, dominio (scelto fra i domini), epiteto, su cosa regna, tono, nature di miracolo affini, voti, «originario», altri nomi.
- **Domini divini**: aggiungi, rinomina, altri nomi, archivia. Un dominio è il tipo di danno dei miracoli dei suoi dei.
- Rinominando un dio o un dominio, il nome di prima resta fra gli altri nomi: ciò che è già salvato lo ritrova.

### Status
- **Crea uno status**: nome, polarità, categoria, descrizione, durata suggerita (D47), stack massimi, soglia e «alla soglia diventa», tipo di danno, «si può dissolvere», altri nomi.
- **Flag**, in due gruppi: cosa fa a chi lo porta (salta il turno, assorbe danni…) e quando finisce (`termina_con_scontro`, `persiste_alla_morte`, `rimosso_dal_riposo`…). Il testo è quello che il motore applica.
- **Crea un derivato** dalla scheda di uno status: eredita i flag e i campi lasciati vuoti (D4). I flag ereditati si vedono, spuntati e non modificabili; i campi vuoti mostrano il valore del genitore.
- **Tipo di danno**: un tipo che esiste (di sistema, una sfera, un dominio, un altro status) oppure «è lui stesso un tipo di danno», come Veleno.
- **Combinazioni** (D12): «Primo status + Secondo status → Diventano», tre scelte dall'elenco. Si tolgono con ✕.
- La scheda dice quando uno status è quello che il motore applica da solo per un flag (scudo, salvavita, legame…).

### Bestiario
- Le specie delle creature (D19): nome, livello di base, rarità, descrizione, altri nomi.
- Una creatura scritta in un incontro e mai vista prima compare qui come **abbozzo**; modificandola diventa una voce definita.
- Archiviare una specie non tocca i suoi esemplari.
- **Il Bestiario propone all'incontro (D68).** Quando aggiungi una creatura a un incontro (scontro al volo, scontro in corso, incontro della Forgia) scrivi il nome o scegli la specie dall'elenco: il livello di base e la rarità della specie arrivano già scritti nella riga. Li puoi cambiare: valgono per quegli esemplari, la specie resta com'è. Una specie senza livello o senza rarità non propone nulla per quel campo. Una specie archiviata non si propone.

### Niente status liberi negli editor (D4)
- Nell'editor delle meccaniche lo status **si sceglie da un elenco**: il campo di testo e la riga «Status nuovo: positivo/negativo» non ci sono più.
- Il server rifiuta uno status che non è nel catalogo quando una meccanica arriva da un editor: catalogo delle abilità, wizard della Forgia, richieste di incantesimo.
- I 74 modelli della Forgia e le meccaniche di partenza delle classi usano solo status del catalogo: lo verifica un test.
- Le abilità già scritte sulle schede non si toccano (D59): un'etichetta scritta lì funziona come prima.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](SCHEMA.md) §12, punti 300–308. In breve:

1. **C'è una scheda nuova, Mondo → Catalogo.**
2. **Nell'editor delle meccaniche lo status si sceglie.** Per uno nuovo: Mondo → Catalogo → Status, poi lo scegli.
3. **Puoi creare risorse, sfere, dei, status e creature** e cambiare formule e rigenerazioni. Ciò che cambi vale subito.
4. **Finché non tocchi nulla, tutto è come prima**: i valori di partenza sono gli stessi.

## Verifica sui dati reali (25/11/2026)

Su una copia di `backend/statisfy.db`, aperto in sola lettura. Il database vero non è stato toccato.

- La copia arriva all'ultima revisione e ogni editor si apre: 11 statistiche, 4 risorse, 4 contesti, 10 sfere, 2 domini, 8 dei, 38 status, nessuna creatura.
- Un giocatore riceve «Operazione riservata al Master» da ogni sezione.
- Corax è l'unico che possiede una risorsa del catalogo (il KI).
- **Nessuna meccanica salvata nomina uno status che non è nel catalogo** (schede, libreria della Forgia, richieste): togliere il testo libero non ferma nulla di ciò che esiste.

## Prova nel browser

Su un database di prova, come Master.

| Sezione | Fatto | Visto |
|---|---|---|
| Statistiche | creata «Devozione» (DEV, Fede); codice cambiato in DVZ; archiviata | riga nell'elenco con l'etichetta; sparisce dall'elenco, pulsante «Riporta nel catalogo» |
| Risorse | creata «Furia» (FUR, tacche, massimo 5); regola «−1 ogni minuto» fuori combattimento; data a Kelvin; archiviata | formula «= 5»; riga «-1 ogni 1 minuto»; «1 su 6»; avviso che archiviata non si assegna |
| Contesti | aggiunto «Viaggio»; archiviato | riga nuova con i due pulsanti; riga barrata |
| Sfere | creata «Lux»; giudizio su Ignis portato a Forte; archiviata | 11 sfere, poi 10 attive |
| Dei e domini | dominio «Caos»; dio «Entropia» nel dominio Caos; epiteto cambiato; archiviati | il dominio conta 1 dio; righe barrate |
| Status | «Veleno forte» derivato da Veleno, stack 5; aggiunto un flag; archiviato; combinazione Gelo + Bagnato → Congelato | riga «deriva da Veleno · 3 turni · max 5», il flag di Veleno segnato «ereditato» |
| Bestiario | creata «Lupo delle nevi» (livello 3, Raro); descrizione; archiviata | dettaglio con livello e rarità |
| Editor delle meccaniche | modello «Condizionale» in Mondo → Abilità | lo status è un elenco con «Bagnato» scelto; nessuna riga «Status nuovo» |

A 375 punti di larghezza nessuna delle cinque sezioni ha scroll orizzontale, nemmeno con una scheda aperta.

Guardate solo attraverso il contenuto della pagina e non in immagine, perché il pannello del browser non rispondeva: le schermate di Status dopo ogni salvataggio e quella del Bestiario. Non provati nel browser: il selettore del colore «un altro…», l'unità «giorni» delle durate, la modifica sul posto del nome di un contesto e della durata del riposo. Sono coperti dai test del server, tranne il selettore del colore.

## Test

- Backend: 733 test (712 di prima, quattro aggiornati, più 21 in `tests/test_editor_catalogo.py`).
- Frontend: controllo dei tipi senza errori, 84 test (75 di prima più 9 in `tests/catalogo.test.ts`).

## Rimane da fare

- **Una domanda sulle regole** in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md), sezione «Editor del catalogo»: livello e rarità della specie negli incontri.
- **Gli effetti numerici di uno status** (`status.mech`) restano vuoti: arrivano con i modificatori (passo 8).
- **Titoli** (passo 9) e **talenti** (passo 10) hanno il loro editor in Mondo → Catalogo. **Classi e razze** non hanno ancora le loro tabelle: i loro editor arrivano con il passo 11.
- I punti da rivedere sono in [DA_RIVEDERE_2026-12-11.md](archivio/DA_RIVEDERE_2026-12-11.md), sezione «Editor del catalogo».
