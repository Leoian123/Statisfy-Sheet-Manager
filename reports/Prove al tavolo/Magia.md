# Prova al tavolo: una sessione di magia

Data: 4 dicembre 2026. Prova fatta sull'API vera (`fastapi.testclient.TestClient(app.main.app)`) con un DB nuovo nella
cartella di lavoro (`seed.reset()`), come Master (`master`) e come giocatore (`giocatore1`). Il DB reale e i file del
repository non sono stati toccati. Gli script della prova sono in
`C:\Users\giuse\AppData\Local\Temp\claude\s\637024191879\scratchpad\prova_magia\` (`p0_reset.py` … `p27.py`).

Il PG della prova: **Selene**, maga creata dal giocatore (`POST /api/characters`, classe Mago, INT 25, Accademia di
Traysimos). Il Master le dà la conoscenza di **Vis I** e **Ignis I**; Spatium non studiata (grado 0), poi Spatium I
per rifare l'esempio del canone. Nemici: due «Golem di pietra» (abbozzi creati dallo scontro) e il PNG **Fra' Teodoro**
con un incantesimo del Master, «Lancia di vapore» (Ignis + Aqua, livello 3).

Nota sull'ambiente: `STATISFY_SECRET=prova` fa fallire l'avvio (`RuntimeError: STATISFY_SECRET non sicura: serve una
chiave casuale di almeno 32 caratteri`). Ho usato una chiave di 50 caratteri.

---

## 1. Che cosa ha funzionato

- **I numeri di D391 tornano, al decimale.** L'esempio del canone (Vis, Spatium, Ignis al Grado I, livello 7) nella
  stima della richiesta del giocatore: `punti 8, probabilita 80, gravita 22, Backlash grave`, con i fattori
  `Scarto 6 (Vis: grado 1, richiesto 7)` e `Sfera pura (Spatium)`. Con Spatium a 0: `9 punti, 90%, gravità 23`.
  La stima della Forgia e il lancio vero danno gli stessi numeri (una funzione sola).
- **Il d100 del backlash si può dare a mano** anche dal giocatore (`tiri: {"backlash:ist:6": 10}`, regola
  `dadi_del_tavolo`), il registro lo dice («Tiri dati a mano: Backlash (60%) 10.»). Con probabilità 0 non si tira
  (Dardo arcano: `tiro: null`).
- **Lo status della fascia arriva su chi lancia** con l'incantesimo come origine: «Backlash maggiore», 604.800 s
  (7 giorni), `veicolo: abilita`, `origine_abilita: Tempesta primordiale`; il giocatore lo legge sulla scheda con la
  descrizione della tabella del canone.
- **Il registro dell'uso** porta tutto: fattori con etichetta, punti, probabilità, gravità, base, fascia, tiro, avvenuto,
  calcolato. Il Master corregge `overcast` e `backlash_avvenuto` (il giocatore riceve 403).
- **Status e passive situazionali** contano come dice D391: Dardo arcano (livello 1, nessuno scarto) con «Fatica
  magica» + «Concentrazione spezzata» + passiva «Protezione dal backlash» = `3 punti, 30%, gravità 5`.
- **Incantesimo a cinque sfere** (Vis, Ignis, Aqua, Terra, Ventus, livello 5): proposto dal giocatore, accettato e
  lanciato; le dieci coppie si leggono tutte, la peggiore è «Coppia debole Ignis + Aqua»: `6 punti, 60%, gravità 16`.
- **Variante dal giocatore**: «il mio Dardo incendia» (`POST /api/richieste-abilita/variante`) accettata; al lancio
  successivo «Dardo arcano: variante di Selene: effetto aggiunto … Golem di pietra A: Bruciatura (2 turni)».
- **Le abilità nuove entrano nello scontro aperto** all'azione successiva, senza riaprirlo.
- **Il canone di D1 come imitazione**: il giocatore propone «Lancia di vapore» con lo stesso nome dell'incantesimo di
  Teodoro; il Master vede «Nel catalogo c'è già «Lancia di vapore»: accettando vale quella definizione», e Selene
  impara proprio la definizione 381.

---

## 2. Bug (riproduzione esatta)

### B1. Accettare «con modifiche» cambiando il livello lascia costo, ricarica e stima del livello proposto
(Già trovato nella prova «Crescita»: qui lo confermo con la bomba.)

1. Giocatore: `POST /api/tickets/incanti` con la bomba a `level: 1` («Non so che livello sia: decidi tu»).
   La richiesta porta `forgia: {livello: 1, costo: 30, ricarica: 1, backlash: {punti: 3, probabilita: 30, gravita: 5}}`.
2. Master: `POST /api/tickets/1/decisione {"esito": "accettata_modificata", "contenuto": {…, "livello_lancio": 7, "efficacia": 7}}` → 200.
3. Scheda: `livello_lancio: 7`, ma `mech_testo: "30 MP · CD 1 turno…"`; la voce della libreria:
   `"Lv 7 · Vis+Spatium+Ignis · 30 MP · Danno · backlash 30%, gravità 5"`.

Atteso: 840 MP (10 × 7 × 8 × 1,5), ricarica 4, backlash 90% e gravità 23 (con Spatium 0), o almeno un avviso.
Reale: i numeri del livello 1. Il Master deve fare da sé l'anteprima della Forgia al livello 7 e poi correggere la
meccanica nel catalogo (`PATCH /api/abilita/375` con `costi[0].valore = 840`, `cooldown.valore = 4`).

### B2. Le righe «Paradigma» del registro rivelano incantesimo, sfere e gradi del nemico anche con visione 0
1. Teodoro (PNG, Ignis IV e Aqua IV) lancia «Lancia di vapore» su Selene (`POST /api/scontri/1/azione`, attore `g3`).
2. Giocatore: `GET /api/scontri/attivo?come=p7` → di Teodoro `vista.abilita: 0`, `abilita: []`, ma nel registro:
   ```
   Fra' Teodoro usa Lancia di vapore su Selene.
   Paradigma: Ignis (grado 4).
   Paradigma: Aqua (grado 4).
   ```
Atteso: con `abilita` a «nulla» il giocatore vede al più il nome dell'incantesimo (o neanche quello) e non i gradi del
nemico; la riga dovrebbe seguire la visione come già fanno la vita e le soglie (D354 passo 2).
Reale: con la visione a 0 il giocatore sa già tutto ciò che serve per imitarlo. Per il duello magico è anche utile,
ma deve deciderlo la visione, non una riga del registro.

### B3. «Improvvisato» non vale nella richiesta del giocatore: l'incantesimo diventa comunque una skill
1. Giocatore: `POST /api/tickets/incanti/preview` con `origin: "improvvisato"` → `computed.can_skill: false`.
2. `POST /api/tickets/incanti` → 201; Master `decisione accettata` → 200.
3. Scheda: «Dardi di tempesta», incantesimo, `Grado 1 · 1%`.

Atteso (canone «Un incantesimo improvvisato si compone sul momento e non diventa una skill»; la Forgia lo rifiuta
in `assign-preview`: «Un incantesimo improvvisato non diventa una skill»): un uso singolo, senza istanza.
Reale: l'origine è ignorata e il PG impara l'incantesimo per sempre.

### B4. Imitando per nome si impara la definizione dell'altro, ma la proposta del giocatore viene buttata senza dirlo
Selene propone «Lancia di vapore» con «180 MP · ricarica 2 turni» e solo il danno; accettata, impara la definizione
381 di Teodoro: niente costo (`costi: []`, creata da `POST /api/abilita` che non calcola il Mana) e un effetto in più
(Bruciatura) che il giocatore non ha descritto. Il giocatore non lo sa: la sua anteprima dice `name_taken: false` e la
risposta della decisione non gli spiega che la sua bozza è stata sostituita. Il Master lo vede solo in una riga del
contesto.

---

## 3. Attriti al tavolo

1. **Il Mana ferma il canone prima del backlash.** La bomba costa 840 MP; Selene ne ha 300. `anteprima` e `azione`
   rispondono `422 «MP insufficienti per Bomba termobarica: servono 840.»`, anche al Master (`forza` non vale
   sull'anteprima: «forza: campo non ammesso»; sull'azione non scavalca il costo). Il giocatore **non vede nemmeno la
   probabilità di backlash** finché non ha il Mana. Per giocare ho alzato INT di 200 (MP 2.300).
2. **Il giocatore deve scrivere un livello che non conosce.** Il canone dice che il livello lo valuta il narratore, ma
   la bozza vuole `level` 1–10 e tutti i numeri (costo, stima del backlash) partono da lì: con B1 restano sbagliati.
3. **Il contesto della richiesta non mostra la stima del backlash né lo scarto per sfera** (`righe`: incantesimo, sfere,
   livello, costo, PG). Per decidere il livello il Master deve rifare l'anteprima nella Forgia.
4. **Prima del lancio il giocatore vede la probabilità ma non la gravità.** `anteprima` → `richieste: [{"label":
   "Backlash (90%)", "soglia": 90}]`; la fascia (Grave) e la gravità (23) solo dopo, e solo il Master (`GET
   /api/abilita/istanze/4/usi` → 403 per il giocatore).
5. **Un backlash evitato non lascia traccia nel registro del tavolo.** Con 95 su 90% gli eventi dicono solo «Tiri dati a
   mano: Backlash (90%) 95.»: nessuna riga «backlash evitato».
6. **Sei righe di avviso per un lancio.** La Tempesta a cinque sfere scrive dieci righe «Paradigma…» e «Overcast…»
   prima del danno; il registro della sessione si riempie.
7. **Durate in turni illeggibili**: «Selene: Backlash maggiore (100800 turni).» (7 giorni); «… in ricarica (1 turni)».
8. **Correggere l'uso non tocca lo status**, e il registro diventa incoerente con la scheda:
   - Tempesta, tiro 10 su 60% → «Backlash maggiore» addosso. Master `PATCH /api/abilita/usi/3 {"overcast": false}` →
     `punti 1, probabilita 10, gravita 11, fascia "Backlash moderato", avvenuto true`; poi `{"backlash_avvenuto": false}`.
     Selene porta ancora «Backlash maggiore» (604.800 s).
   - Bomba (uso 10), tiro 50 su 70%: tolto l'overcast → `probabilita 10, tiro 50, avvenuto true, calcolato true`.
     Con lo stesso tiro il backlash non sarebbe avvenuto, ma il registro dice ancora di sì e «Backlash grave»
     (senza scadenza) resta addosso.
   - Bomba (uso 1), tiro 95: `{"backlash_avvenuto": true}` → nessuno status applicato.
   È ciò che dice la scelta 5115 («corregge il registro, non mette né toglie lo status»), ma al tavolo sono tre
   chiamate (uso, poi `DELETE /api/status/istanze/{id}`, poi `POST /api/status/portatori/pg/7` con la fascia giusta)
   per un'unica decisione del Master.
9. **Le fasce non fanno nulla.** «Backlash maggiore» dice «Ferita seria al mago» ma gli HP di Selene restano 280/280:
   il seme non ha modificatori. Al tavolo il Master deve ricordarsi di applicare l'effetto a mano.
10. **Fasce e Apoteosi si accumulano**: alla fine Selene porta «Backlash maggiore», «Backlash minore», «Backlash
    grave» insieme.
11. **Il Mago appena creato non ha il Grimorio Basilare né il Dardo arcano.** La classe dice «Abilità iniziale: Dardo
    Magico (20 MP, ricarica 1 turno)», ma concede solo la passiva «Incantatore» e l'equipaggiamento; nel catalogo non c'è
    nessun incantesimo. Il Master deve crearlo dalla Forgia (l'ho fatto: «Dardo arcano», Vis, livello 1).
12. **Nessuna creatura nel Bestiario del seme** (`candidati.bestiario: []`): lo scontro crea un abbozzo dal nome.
13. **Il wizard del giocatore mette `tiro_colpire: true` di base**: la bomba «manca» il Manichino; il Master deve
    ricordarsi di toglierlo per un'area.
14. **Il registro dell'uso mostra una fascia anche a 0%**: Dardo arcano → `probabilita 0, gravita 2, fascia_nome
    "Backlash minore"`; la libreria dice «backlash 0%, gravità 2».

---

## 4. Canone e programma non coincidono

| Canone (Magic.txt, D391–D394) | Che cosa fa il programma | Prova |
|---|---|---|
| «Se c'è scarto, l'effetto si ferma al grado del mago (è irrisorio rispetto a ciò che voleva)» | L'efficacia è quella del livello richiesto: Selene (Grado I) fa danni da livello 7 | anteprima `paradigma.efficacia: 7`, `danno 105–210 × 3,25`; «Golem di pietra subisce 562 danni Ignis. A terra.» |
| «Quasi sempre il risultato è un backlash per un danno inutile»; fascia moderata: «l'incantesimo rimbalza o produce un effetto casuale» | Il backlash avviene **e** l'incantesimo colpisce per intero | Tempesta: «Backlash! … gravità 16» poi «Golem A subisce 270 danni», «Golem B subisce 351 danni» |
| «Nessuno glielo impedisce» (la bomba del Grado I) | Il costo in Mana blocca il lancio e anche l'anteprima | `422 MP insufficienti … servono 840` |
| Apoteosi: «il backlash non lo tocca» | `imposta 0`, poi le `somma` (D17): Apoteosi + Fatica + Concentrazione + Protezione = 3 punti, 30%; **con un d100 di 1 il backlash avviene** e arriva «Backlash minore» | uso 5: `fattori: [Apoteosi (imposta 0) 0, Protezione −1, Fatica +1, Concentrazione +3]`, `probabilita 30, tiro 1, avvenuto true` (il punto aperto di D394, ora visto al tavolo) |
| Il tiro: il giocatore dichiara «sopra» o «sotto»; le abilità spostano la soglia | Un solo verso: backlash se tiro ≤ probabilità; nessuna dichiarazione, nessun modificatore della soglia (il tiro del tavolo `/api/table` ha `call`, il backlash no) | `richieste: [{"key": "backlash:ist:4", "soglia": 90}]` |
| «Togliere l'overcast rifà il conto … lo stesso tiro» (D391) | Rifà probabilità e fascia ma non «avvenuto» | uso 10: `probabilita 10, tiro 50, avvenuto true` |
| Improvvisato: non diventa una skill | Diventa una skill (B3) | «Dardi di tempesta» Grado 1 · 1% |

---

## 5. Le tre improvvisazioni del tavolo: che cosa manca (pezzi, non casi)

**A. In combattimento, in fretta: fondere due incantesimi o scegliere comportamenti visti.**
Che cosa ho fatto: una richiesta `origin: "improvvisato"` con `mech.fusione: ["Dardo arcano", "Tempesta primordiale"]`,
più una variante del Dardo con la Bruciatura vista sul Golem. Funziona, ma è il giro lungo delle richieste fra le
sessioni (anteprima, richiesta, contesto, decisione: 4 chiamate e il Master fuori dallo scontro), e il risultato è
permanente. Il gesto (`/api/gesto`) e l'azione di scontro vogliono un'abilità conosciuta; l'uso a mano vuole
un'istanza; resta solo la rettifica degli HP.
Pezzi che mancano:
1. **Un uso senza definizione**: un'azione (scontro o gesto) che porta in linea sfere, livello richiesto e meccanica,
   passa dal motore con backlash, overcast e registro dell'uso, e non crea istanza né voce del catalogo.
2. **Una composizione che parte da ciò che il PG conosce**: oggi `fusione` controlla solo che i due incantesimi siano
   conosciuti; sfere, effetti e livello vanno riscritti a mano. Manca il pezzo «eredita sfere ed effetti dalle fonti»
   (e magari dal registro di ciò che il PG ha visto).
3. **Il passaggio improvvisato → consolidato** (grimorio o pratica) come una richiesta su un uso già fatto.

**B. Fuori dal combattimento, studiando con il Master.**
È la strada che esiste e funziona (richiesta, decisione, Grado I · 1%), con gli attriti di B1 e §3.2–3.3.
Pezzi che mancano:
1. **Il livello deciso dal Master come passo della richiesta**, con il ricalcolo di costo, ricarica e stima (B1).
2. **La stima del backlash per il PG e per sfera nel contesto della decisione**.
3. **Il tempo dello studio**: la routine (D381) esiste, ma non c'è il legame fra una routine di studio e la richiesta
   dell'incantesimo (o la teoria di D392).

**C. Imitare un incantesimo visto da un nemico in un duello magico.**
Che cosa sa il giocatore: con la visione `abilita` a 0, dal registro nome, sfere e gradi del nemico (B2); con
`abilita` rivelata «intero» (`PUT /api/visione`), l'abilità con `etichette: ["Ignis", "Aqua"]`, `livello_lancio: 3`,
descrizione della meccanica e paradigma. L'imitazione passa per D1: stesso nome, stessa definizione (B4).
Pezzi che mancano:
1. **La visione decide anche le righe «Paradigma» del registro** (B2), così il duello comincia da ciò che il PG vede.
2. **Un «visto»**: il fatto che un PG ha visto un incantesimo (chi, quando, con che grado di visione) come dato, da
   citare nella richiesta («imito l'incantesimo 381 visto nello scontro 1»). Oggi l'unico legame è il nome.
3. **Imitare non è copiare**: una richiesta che parte dalla definizione vista e la adatta al PG (le sue sfere, il suo
   livello, il suo costo) invece di dargli la definizione dell'altro con i suoi costi (qui nessuno).
4. **Il duello magico come contrapposizione** (contro-incantesimo, Vis che dissolve) non l'ho trovato come pezzo:
   è una reazione con una meccanica, ma nessuna regola dice che vedere un incantesimo aiuta a contrastarlo.

---

## 6. Le cinque raccomandazioni, in ordine

1. **L'effetto in overcast si ferma al grado** (efficacia = il grado del paradigma quando c'è scarto, regola con la
   scala come la base della gravità), e decidere che cosa fa l'incantesimo quando il backlash avviene (niente effetto,
   effetto ridotto o la fascia che lo decide). Oggi un Grado I fa danni da livello 7: è il buco più grosso del canone.
2. **Il livello lo decide il Master nella decisione, e tutto si ricalcola** (costo, ricarica, stima): risolve B1 e §3.2,
   e il contesto mostra la stima del backlash per sfera.
3. **Un uso improvvisato senza definizione** nello scontro e nel gesto, con backlash e registro, e l'origine
   «improvvisato» rispettata nelle richieste (B3). È il pezzo che manca a tutte e tre le scene del §5.
4. **Correggere un uso è una decisione sola**: togliere l'overcast o dire «non avvenuto» propone (o fa) anche il
   cambio dello status della fascia, e «avvenuto» si rilegge dallo stesso tiro; e le fasce del seme con un effetto
   minimo (per esempio danno o drenaggio), così «Ferita seria» non resta solo testo.
5. **La visione governa il registro magico e il «visto» diventa un dato** (B2, §5C): base per imitare e per i duelli.

Da decidere all'autore (punti aperti, non bug): Apoteosi con le `somma` (oggi 30%: il backlash è avvenuto in
Apoteosi); la dichiarazione «sopra/sotto» e i modificatori della soglia nel tiro del backlash; se il Mana deve fermare
un incantesimo che il canone dice «nessuno glielo impedisce».
