# Da rivedere

Solo ciò che è ancora aperto dopo il giro dell'11/12/2026. Il file di prima è in
[archivio/DA_RIVEDERE_2026-12-11.md](archivio/DA_RIVEDERE_2026-12-11.md); l'esito di ogni sua voce, con la prova, in
[archivio/DA_RIVEDERE_2026-12-11_esiti.md](archivio/DA_RIVEDERE_2026-12-11_esiti.md). Fra parentesi, sezione e numero
della voce di prima. Chiusa una voce, si toglie da qui.

## Domande all'autore

- **Q1 — Che cosa fa da solo il giocatore dalla sua plancia** (5.9, 6.8, 8.4). Oggi può premere «Fine turno» anche con
  uno scontro aperto: i suoi status e le sue ricariche perdono un turno in più, oltre a quello che passa nello scontro.
  E può segnare da solo la propria morte, con tutto ciò che ne segue (livello, status della morte). Resta così, o uno dei
  due diventa solo del Master, o la «Fine turno» si spegne mentre c'è uno scontro? *Senza risposta: resta così.*
- **Q2 — «Le mie organizzazioni»** (73.b1). Oggi il giocatore le trova nella pagina dei regni. Vanno bene lì o vogliono
  una pagina loro nel menu? *Senza risposta: restano lì.*

## Da correggere nel programma

| | Che cosa | Dove | Voci |
|---|---|---|---|
| P1 | L'import del catalogo accetta due voci genitori l'una dell'altra (provato con due status: nessun errore) e non ripete gli altri controlli degli editor | `backend/app/catalogo_json.py` | 78.9 |
| P2 | Curare chi ha già la vita piena scrive «recupera 0 HP» e stima «cura 0–0» (provato): è solo il testo | `backend/app/engine.py:1631` | 61.9, 62.11 |
| P3 | La richiesta di combinazione di status mostra al Master il dato grezzo con gli id | `frontend/src/components/DecisioneBox.tsx:172` | 13.14 |
| P4 | Mancano le schermate per: dare uno status (anche nascosto) a una creatura o a un PNG fuori dagli scontri; «smetti di mantenere» fuori dagli scontri; far indossare un oggetto a un PNG o a una creatura. Le rotte ci sono | `frontend/src/api/gruppi.ts:32`, `components/oggetti/` | 7.9, 35.14, 38.·2 |
| P5 | Il giocatore non vede lo storico d'uso delle sue abilità | `frontend/src/components/AbilitaPersonaggio.tsx` | 11.18 |
| P6 | Dando un nome proprio a una creatura nelle schermate si perde il legame con la specie; la riga della Forgia rifiuta una specie di livello 0 o oltre 999 | `frontend/src/forge/wizardsWorld.tsx` | 19.3, 19.4 |
| P7 | **151 regole numeriche su 188 non hanno una schermata**: «Regole del tavolo» mostra solo le sì/no, quelle a scala e il gruppo «bilanciamento» (`turno_secondi`, `rapporto_gradi`, la morte, la creazione, la magia, i PNG si cambiano solo dalla rotta) | `frontend/src/pages/Master.tsx:148`, `backend/app/regole.py:723` | 23.3 |
| P8 | I punti di un insight si correggono solo dalla rotta; l'editor lascia scrivere il limite di consegne su una concessione vincolata, dove non fa nulla; i genitori in più di un'abilità (D99) non si scrivono da nessuna schermata | `frontend/src/api/pgAbilita.ts`, `components/ConcessioniEditor.tsx:134`, `pages/Abilita.tsx` | 23.15, 27.9, 26.14 |
| P9 | Gli inneschi di reputazione di un'organizzazione si fermano ma non si modificano (quelli dei regni sì); quattro schermate chiedono ancora un testo con la finestra del browser | `components/organizzazioni/Reputazione.tsx:67,162`, `components/regni/Avvisi.tsx:35`, `components/regni/Inneschi.tsx:27`, `components/ClassiRazzaPersonaggio.tsx:73` | 74.5, 56.3 |
| P10 | Inserimento: il tipo di un'organizzazione o di un possedimento che esiste già si sceglie senza ricerca; nelle concessioni «+ Crea» copre solo le abilità del gruppo e gli oggetti; finali, seggi e compatibilità non si inseriscono in blocco | `components/organizzazioni/Organizzazione.tsx:147`, `components/ConcessioniEditor.tsx:57` | 76.·11–·13 |

## Da guardare a schermo

Su una copia del database. Ogni voce: pagina, passi, che cosa ci si aspetta.

| | Pagina | Passi | Atteso |
|---|---|---|---|
| V1 | Mondo → Catalogo e Mondo → Abilità | Aprire Statistiche, Risorse e Status; in uno status scrivere «Alla scadenza applica» e un secondo genitore; in una passiva scrivere «Vale usando» e un comportamento senza il suo dato; cambiare a mano il colore di una risorsa; in Mondo → PNG aprire un PNG con abilità | Si salva e, riaperto, è come scritto; il dato che manca viene chiesto, l'avviso non blocca; il colore si vede sulla plancia |
| V2 | Catalogo → Titoli, Talenti, Classi, Razze; scheda di un PG | Aggiungere una concessione vincolata e una no; dare e togliere il titolo, il talento e la classe sulla scheda | Con la fonte arrivano entrambe; togliendola sparisce solo la vincolata, e il testo dice da dove viene |
| V3 | Scheda → Abilità | Cambiare grado e %; portare due abilità con lo stesso nodo a X; aprire un insight («Tieni separate», «Riapprendi»); «Torna ai fondamentali»; una abilità in prestito e una bloccata da uno status nascosto, come giocatore | Il nodo fuso è una riga; l'insight dice i punti; il blocco nascosto non mostra né barra né nome dello status |
| V4 | Scheda di un PG maledetto, come giocatore e come Master | Dare uno status nascosto e una maledizione; aprire il riepilogo della meccanica di un'abilità con etichette | Il giocatore non vede ciò che è nascosto; non compare mai `voce:<id>` |
| V5 | Plancia e Simulatore | «Usa abilità» con: un nodo scelto, overcast, usi che restano, più bersagli, attacco base, un oggetto con uso | Anteprima e risultato combaciano; gli usi calano; il giocatore non ha i pulsanti ± delle risorse, il Master ha la rettifica |
| V6 | Richieste | Decidere una specializzazione («scegli o crea l'abilità»), una variante e una combinazione | Si accetta, si modifica, si rifiuta; la finestra si chiude con «Chiudi» |
| V7 | Scontro | Avviare con una specie del Bestiario (scritta nel campo del nome) e un PNG; «Aggiungi nemici»; far uscire un combattente che mantiene uno status; chiudere | L'elenco delle specie si apre e si sceglie; lo status mantenuto finisce; i valori tornano sulla scheda |
| V8 | Plancia del Master e Forgia | «Il tempo passa» e «Riposo del gruppo» con e senza «muove anche l'orologio»; creare una specie in un'altra scheda e tornare al Bestiario della Forgia | L'orologio si muove solo con la casella; compaiono le righe degli inneschi; la specie c'è dopo aver ricaricato |
| V9 | Plancia del Master e Campagna → Missioni | «+ Nuova»; spuntare, contare, rivelare obiettivi; cliccare l'orologio e «Anteprima»; chiudere da un finale cambiando le ricompense; una proposta del giocatore nelle Richieste | Il promemoria segue; l'anteprima dice le scadenze; la chiusura dice che cosa è arrivato a chi; la proposta si legge senza JSON |
| V10 | Scheda → Missioni, come giocatore | Guardare Offerte, Aperte, Chiuse; condividere, accettare, ritirare; proporre; «Annota nel diario» | Ogni gruppo con il suo numero anche a zero; la pagina del diario ha la missione allegata |
| V11 | Campagna → Regni | Le cinque viste; proporre una successione e insediare; registrare un innesco; la finestra «Regni» della plancia | Ogni scelta è da un menu; gli errori arrivano come messaggio |
| V12 | Mondo → Forgia | Classe (solo nome; poi con abilità iniziale ed equipaggiamento creati al volo), Razza (talenti e lingue), Titolo, PG con «Origine o regno» | Nel Catalogo le voci hanno le loro concessioni; i regni proposti sono quelli del catalogo |
| V13 | Diario → Regni; scheda (Reputazione, finestra di stato); Campagna → Organizzazioni; Catalogo → Gruppi | Come giocatore guardare cittadinanza, organizzazioni, reputazione; come Master aggiungere un membro, la reputazione di un finale, il capogruppo | Il giocatore legge soltanto; la barra della reputazione ha fascia e numero; il capogruppo compare nell'elenco |
| V14 | Scheda → Pet e Inventario; Catalogo → Bestiario | Legare un pet oltre il controllo, dargli EXP, scioglierlo; «Duplica» una specie con statistiche; indossare e usare un oggetto | «Lega» è spento finché non si sceglie la specie; la copia ha statistiche e concessioni, non gli altri nomi; l'uso consuma |
| V15 | Diario | Allegare un tiro e un talento a una pagina | Il dettaglio del tiro somma abilità, titoli e talenti |
| V16 | Mondo → Catalogo | Scaricare il catalogo, cambiarlo a mano, ricaricarlo; «Da completare» (filtro, clic); «Salva e nuova», «Duplica», bozza dopo un ricaricamento; «+ Crea» nei menu; «Più righe» per ranghi e obiettivi; tutto anche a 375 px | Il confronto dice che cosa cambia prima di applicare; salvato un abbozzo, sparisce dall'elenco; nessuno scorrimento orizzontale |
