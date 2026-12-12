# Resoconto: che cosa è cambiato dopo il tavolo del 7 dicembre

Per riprendere le redini. Copre tutto ciò che sta sul ramo `dopo-tavolo` e non è ancora in `Post_Migrazione_1`: le
decisioni da **D498 a D515**.

## 1. Dove sta il lavoro

| | |
|---|---|
| Ramo | `dopo-tavolo`, nel worktree `.claude/worktrees/statisfy-notte`. Contiene tutti gli altri rami della giornata |
| Base | `Post_Migrazione_1` (ultima decisione D497, revisione 0116) |
| Dimensione | 25 commit, 308 file, circa 35.500 righe aggiunte e 2.200 tolte |
| Revisioni del DB | da **0117 a 0127** (11 migrazioni) |
| Test | backend 2118 verdi; frontend `tsc` pulito e 382 verdi |
| Stato | **non unito** in `Post_Migrazione_1`, **niente pushato**. Il DB vero e quello del tavolo non sono stati toccati |

Quando unisci, il DB del tavolo migra da solo all'avvio del server, dalla 0116 alla 0127, con un backup prima.

## 2. Che cosa cambia per il giocatore

**Scheda e oggetti**
- **La scheda dell'oggetto si apre toccandone il nome.** Mostra rarità, categorie, dove sta, che cosa dà, l'uso, i requisiti mancanti, slot, peso, valore e durabilità. «Leggi» apre la descrizione su una pergamena (D498).
- **Il testo di un oggetto può avere parti nascoste.** Si leggono con un'abilità al grado giusto, oppure quando il Master le rivela. Una parte può sostituire il testo o aggiungersi; serve per i messaggi cifrati e per le analisi successive di un oggetto (D507).
- **«Butta» parte da 1.** La Borsa mostra prima gli oggetti più nuovi (D504).

**Tiri**
- **Il tiro mostra il suo calcolo,** per esempio: «d100 68 + Kit da Scasso 2 = 70 → soglia 45: riuscito di 25». Se il Master lo rettifica, la rettifica resta visibile sul tiro (D499).

**Scambi e missioni**
- **Offerte:** un PG offre oggetti e monete a un PG o a un PNG che conosce e chiede qualcosa in cambio. Il destinatario accetta e passa tutto insieme, oppure rifiuta (D500).
- **Missioni:** un PNG offre una missione e il giocatore la accetta o la rifiuta. L'EXP del finale arriva alla chiusura, a ogni partecipante per intero. «Chi la fa?» prende il posto della casella ambigua (D509).

**Scontro**
- **Prima di confermare un'azione** si vede la probabilità di colpire, per esempio «95% di colpire» (D506).
- **«Per stordire»,** con armi e incantesimi, lascia il nemico «Privo di sensi» invece di ucciderlo (D506).
- **Il comando «Oggetti»** non costa Mana e si può usare su un alleato (D506).
- **La Vita dei nemici** si vede a fasce, per esempio «Gravemente ferito», non a numeri (D506).
- **Chi esce dallo scontro sparisce dalla plancia.** «Passa» scrive nel registro (D503).

**Nomi e novità**
- **Ogni PNG si vede con il nome che il giocatore conosce,** in scontro, gesto, diario, novità e regni. Se gli è stato rivelato un alias, compare come «Merrow (Merren)» (D508, D511).
- **Le Novità si chiudono e dicono di più:**
  - da dove viene l'EXP;
  - quali obiettivi sono cambiati;
  - di quali organizzazioni il PG fa parte;
  - per uno status finito, che cosa non fa più, per esempio «non più: DEX −5» (D504, D511).

**Ore**
- Il Registro mostra l'ora del mondo; l'ora vera compare al passaggio del mouse (D511).

**Accesso**
- **La sessione non scade più a metà serata.** Dura 7 giorni senza uso e si rinnova mentre si gioca, con un avviso 10 minuti prima della scadenza.
- **Chi ha perso la password** riceve dal Master un link di rientro: vale 24 ore e una volta sola (D505).

**Usabilità**
- **La pagina non salta più sotto il dito** (D501).
- **Le conferme non usano più la finestra del browser.** Sono domande dentro la pagina, con il fuoco su «No»; Esc annulla (D503, D513).

## 3. Che cosa cambia per il Master

**Al tavolo**
- **Dal segnalino si mette uno status a un combattente.** «Dai EXP» ha l'anteprima e fa salire di livello. «Il tempo passa» e la reputazione sono nella Plancia (D502).
- **«Il tempo passa» parte dai presenti.** Per far passare il tempo ci sono le attività Veglia e Viaggio. Il calendario ha la luna. Le distanze fra possedimenti sono in ore, per ogni mezzo di viaggio (D510).
- **Alla chiusura dello scontro** ogni nemico ha un esito: catturato, arreso o fuggito, con «Catturato» già scelto per chi è privo di sensi. Gli obiettivi aperti di una missione si decidono alla chiusura: non fatto, fatto o in una missione nuova (D506, D509).

**Incontri (Forgia)**
- **Un incontro della libreria si riapre e si modifica.** La stima del pericolo pesa la probabilità di colpire (D502).
- **Nel wizard si scelgono PNG dell'archivio come combattenti,** e la difficoltà li conta (D512).

**Persone**
- **«In custodia», «In arresto» e «Fuggito»** sono status, con «Si trova a» (D508).
- **Gli alias** si rivelano con «Rivela a…» (D508).
- **Un PNG dell'archivio combatte con la sua scheda,** e un esemplare dello scontro può diventare PNG (D508).
- **Un'organizzazione ha una sede,** al più un regno e più ranghi di guida (D508).

**Regole**
- **Nuova scheda «Bilanciamento».** L'esponente della rarità dei mostri (grado³) si cambia lì (D506).
- **Le fasce della Vita sono dati** (D506).

**Preset dei PNG (D515), il cambio più grande**
- **I preset sono voci del catalogo,** con un editor in Mondo › Catalogo › Preset. Prima erano file YAML. Il preset dice che cosa porta a chi ne nasce, per id: abilità con la fascia di grado, oggetti, status, spunti. Dice anche dove vale: razza, tipo di luogo, regno, possedimento.
- **Gli spunti sostituiscono il testo libero:** tratti, motivazioni ed elenchi di Taratura sono voci raggiungibili per id.
- **Il Fabbro ora sa davvero forgiare:** riceve la skill «Forgia» (Craft) a un grado fra VI e IX.
- **Abilità di contesto:** organizzazione, rango, possedimento, tipo di possedimento e attività concedono abilità, come già fanno razza e classe. Chi entra nella Gilda riceve «Trattare». Quelle di luogo e organizzazione restano; quelle di rango e attività durano finché si sta lì.
- **«Proponi un ramo»** crea un abbozzo di abilità derivata, per esempio «Forgia: Tempra nel gelo». C'è anche lo stesso contratto per un LLM futuro. La proposta arriva in Richieste e la accetti tu.

## 4. Sotto il cofano

- **11 migrazioni** aggiungono le tabelle per tiri, offerte, rientro, parti degli oggetti, missioni, luna e distanze, persone, preset e fonti.
- **Il seme è rigenerato.** Alcune voci hanno cambiato id: per esempio lo status «Privo di sensi» ha l'id 298.
- **Le concessioni hanno una fonte generica,** tipo + id. Una fonte nuova non chiede codice.
- **Il generatore dei PNG legge dal DB.** I file `backend/png/**` sono stati tolti. Su 18.312 composizioni il risultato è identico a quello di prima.

## 5. Che cosa devi decidere tu, in ordine di peso

Le altre scelte prese da solo, con la scala TRIZ, sono in `notte-8-dicembre.md` e nelle sezioni di DECISIONI.

1. **Veglia e Viaggio** usano per ora gli stessi moltiplicatori di «Fuori combattimento». Sono numeri di regola e non li ho inventati (D510).
2. **Gli oggetti già esistenti non pagano più il Mana** quando li usi. Quelli che devono pagarlo vanno spuntati a mano (D506).
3. **Cambiare l'esponente della rarità** riscrive i moltiplicatori che hai scritto a mano (D506).
4. **Preset: una fascia di livello vale anche per chi eredita.** Il «Cittadino» in metropoli (25–120) ora vale anche per contadino e guardia. È l'unico cambio di comportamento del generatore (D515).
5. **I PG non hanno «Vive a» né «Si trova a»,** quindi le abilità di luogo valgono solo per i PNG. Le vuoi anche per i PG? (D515)
6. **L'EXP stimata di un incontro non conta i PNG nemici,** e nemmeno la chiusura dello scontro (D512).
7. **Le due ore, Plancia e Tavolo,** sono il presente del PG e l'orologio del mondo. Si vedono entrambe quando differiscono; l'alternativa è mostrare solo l'orologio del mondo (D504).
8. **Solo «Forgia» è diventata una skill.** Gli altri mestieri restano testo finché non li crei (D515).
9. **La conferma è una barra comune in basso,** non sta al posto del bottone (D513).
10. **Una rivelazione di testo va al PG, non alla copia dell'oggetto.** Chi riceve l'oggetto dopo non legge la parte (D507).

## 6. Rischi da tenere d'occhio

- **Migrazione del DB del tavolo.** Undici revisioni in un colpo, dalla 0117 alla 0127. C'è il backup automatico, ma conviene unire a partita ferma.
- **Il seme ha cambiato alcuni id.** Riguarda i DB seminati da zero, non quelli esistenti.
- **Ramo grande.** Unirlo in `Post_Migrazione_1` è un solo merge, ma tocca 308 file. Conviene farlo prima che nascano altri rami da `Post_Migrazione_1`.

## 7. Che cosa resta aperto

- **Unire `dopo-tavolo` in `Post_Migrazione_1`.** Aspetta il tuo via e la fine della partita del tavolo.
- **I nomi già scritti non cambiano:** le righe che lo scontro scrive nella plancia e i testi già salvati tengono il nome di allora.
- **Un difetto piccolo:** l'errore «scegli il regno» del generatore elenca chiavi tecniche, per esempio «frostland», invece dei nomi.

## 8. Come provarlo in mezz'ora

Su un server di prova, cioè un DB scratch seminato, giocando una volta da Master e una da giocatore:

1. **Da giocatore:** apri un oggetto dall'inventario, chiedi e fai un tiro con soglia, fai un'offerta a un PNG, apri le Novità.
2. **Da Master:** crea in Forgia un incontro con un PNG dell'archivio e avvialo. Stordisci un nemico e chiudi lo scontro con «Catturato».
3. **Da Master:** in Catalogo › Preset apri «Fabbro», poi genera un PNG fabbro e guarda che abbia «Forgia».
4. **Da Master:** in un'organizzazione aggiungi una concessione, metti un PNG fra i membri e guarda l'avviso a comparsa di chi riceve l'abilità.
