# Studio — D354, la visione: chi vede cosa, con che grado, perché

Stato: passi 1–5 fatti, D354 chiuso (03–04/12/2026; D372, D373, D374, scelte tecniche 4920–4964). Riferimenti: D354, D53, D231, D243, D245, D247, D250, D252, D267,
D274, D279, D285, D308, D328, D336, D353, D370. Le scelte da approvare sono in fondo (§8).
**Riaperto il 18/12/2026 per un punto solo**: «ho incontrato qualcuno» (§9), non deciso.

Già deciso dall'autore il 03/12:
- **Si fa D354 intero**, non solo un filtro sulle perdite.
- Della **vita** di un PNG o di una creatura, senza visione, il giocatore vede uno **stato a parole** (Illeso, Ferito,
  Gravemente ferito, A terra), mai il numero.
- Nel pannello **«Come è calcolato»** il giocatore vede **i passi suoi**; quelli che nominano valori del bersaglio
  diventano generici, senza numeri.
- Nel registro **il danno o la cura che ha fatto resta** (è un dato suo); sparisce la vita del bersaglio.
- **D370** (già fatto, revisione 0080): un legame è di chi lo prova; il Master lo rivela a PG scelti, mai a tutti.

---

## 1. Che cosa c'è oggi (dal codice)

La segretezza esiste in **otto forme diverse**, ognuna col suo meccanismo:

| Caso | Dove | Chi guarda | Forma oggi |
|---|---|---|---|
| Status nascosti (D53) | `status_istanza.visibile_al_giocatore`, `Ctx.log(per=)`, `engine.per_chi` | tutti i giocatori insieme | un bit per istanza |
| Avversario (D231, D243) | `gesto._vista_da_giocatore`, `rules.fascia_di_livello` | utente non Master | regola nel codice, solo nella lista dei bersagli |
| Missioni (D245, D247, D250, D267, D274) | `missione_conoscenza`, `segreto`, `rivelato_at`, `_Lettore` | PG, ma il giocatore vede l'**unione** dei suoi PG | righe sì/no, anche negative; copie nei dati condivisi |
| Report (D279, D285) | `MissioneReport.obiettivi` | PG | **valore riferito e congelato** |
| Altro regno (D308) | `RegnoRelazione.pubblica`, `regni.pubblico` | qualunque utente | flag «pubblica» + un sottoinsieme fisso |
| Domini, reputazione, organizzazioni (D328, D336) | `regni.del_pg`, `reputazione`, `organizzazioni` | proprietario del PG | regola nel codice («esserne parte») |
| Legami (D370) | `legami.visibile_a`, `segreti_legami.rivelato_a` | PG | liste JSON di id |
| Ciò che sa un PNG | `Npc.knows`, `secret` | solo Master | testo libero |

**Le perdite ancora aperte** (lato scontro), tutte dello stesso tipo: il server manda il dato intero e si fida del
client, o lo scrive già formattato in una riga di testo.
- `engine.public` (scontri.py `out()`): dei nemici passano vita, risorse, statistiche, resistenze, ricariche,
  iniziativa; si tolgono solo gli status nascosti e le abilità.
- Il registro: circa 20 formati scrivono vita, risorse, immunità, scudi del bersaglio (engine.py 1418, 1478, 1495,
  2143…); la riga va **così com'è** nel registro della plancia del giocatore, per sempre.
- I passi: una ventina di `ctx.step` nominano difesa, resistenza, blocco del bersaglio; non hanno mai un `per`.
- `gesto.entita`: dei **PG degli altri giocatori** manda livello, classe e vita esatti, mentre la scheda di un altro
  PG è un 404 (`accesso.vede`). È un'incoerenza: la stessa informazione chiusa da una porta e aperta da un'altra.
- `gesto.stima`: la soglia per colpire nelle richieste rivela l'evasione del bersaglio.

Diario privato e tiri segreti **non sono visione**: sono privacy fra account (chi ha scritto cosa), non conoscenza
dentro il mondo. Restano all'utente.

---

## 2. Il pezzo: una visione

Una visione dice: **chi** guarda, **che cosa**, **con che grado**, **perché**.

- **Chi** (l'osservatore): un portatore (PG, PNG, esemplare). Un'**organizzazione** può esserlo: i suoi membri ne
  ereditano le visioni (oggi la conoscenza delle missioni lo usa già, `missione_conoscenza.regno_id`).
- **Che cosa** (il dato): un'entità per id, e facoltativamente un suo **campo** (la vita, una risorsa per id, una
  statistica per id, il livello, gli status, le abilità, le difese, la scheda intera). Entità: PG, PNG, esemplare,
  legame, segreto di un legame, missione, obiettivo, finale, regno, relazione fra regni, possedimento…
- **Il grado**, una scala ordinata unica:
  `nulla` < `esiste` (nome) < `minimo` (fascia di livello, stato a parole) < `esatto` (il valore) < `intero` (la
  scheda). Un dato sì/no (un segreto, un obiettivo) usa solo `nulla` ed `esatto`.
- **Perché** (la fonte), quattro, tutte uguali per il programma:
  1. **il Master rivela**: una riga scritta, che resta finché non la toglie (anche negativa: «tutti tranne lui»);
  2. **un'abilità o uno status percepisce**: un comportamento passivo che dà un grado su un tipo di dato;
  3. **esserne parte**: il proprio PG, la propria partecipazione, il proprio regno, il proprio famiglio;
  4. **saperlo da un altro**: una condivisione, un report, un PNG che racconta (una riga scritta con la sua fonte).

Le fonti 1 e 4 sono **righe**; le fonti 2 e 3 si **calcolano** in lettura (come le concessioni vincolate). Il grado
che vale è il più alto fra tutte le fonti; una riga negativa del Master vince su tutto il resto (come oggi
`missione_conoscenza`).

**Una sola funzione legge**: `visione.grado(osservatore, dato, campo)` e, sopra di essa, `visione.vista(osservatore,
entità)` che restituisce l'entità già ridotta al grado. Ogni uscita del server passa da lì: lista del gesto, plancia
dello scontro, stima, registro, schede, legami, missioni, regni. Il programma non decide casi (D112, D119): guarda le
visioni.

## 3. Lettura e furtività

D354: ogni entità ha **gradi di lettura** (quanto vede degli altri) e **gradi di furtività** (quanto si nasconde),
e la visione di un dato emerge dal confronto, con le formule e i modificatori di sempre.

Proposta, sui pezzi che esistono già:
- **Lettura** e **furtività** sono due **derivate** di ogni portatore (`rules.DERIVED`, con parametri come
  `controllo`), quindi le alzano statistiche, modificatori di abilità e status, e valgono per PG, PNG ed esemplari.
- **Percepire** è un **comportamento passivo** (`voce_flag` + `abilita_dato`, come «immunità» e «portata»): «questa
  abilità dà il grado *G* sul dato *D* di un bersaglio di tipo *T*» (Analisi: la vita esatta degli avversari).
- **Celare** è il comportamento opposto, per singolo dato: «nasconde il mio livello / questo status / il mio legame».
- **Il confronto** (regola da approvare, §8 domanda 1): la percezione dà il suo grado se la lettura di chi guarda
  supera la furtività di chi è guardato sul quel dato; altrimenti un grado sotto (o niente).

Le meccaniche di scontro (`rivela`) restano com'erano: un'operazione che fa un effetto. Una nuova operazione
«percepisce» sarebbe sbagliata: gli effetti passivi del motore girano solo dentro uno scontro, la visione serve
ovunque.

## 4. Registro e passi

Oggi una riga del registro è testo già scritto. Per filtrarla per osservatore deve dire **di chi** parla e **quale
dato** mostra.
- `Ctx.log` riceve il soggetto (id del combattente) e i dati che nomina (vita, risorsa, difese); la riga si scrive
  **al momento della lettura** con il grado di chi legge: «Lupo: HP 312 / 900» per chi ha `esatto`, «il Lupo è
  gravemente ferito» per chi ha `minimo`.
- I passi (`ctx.step`) prendono lo stesso campo: un passo che nomina un valore del bersaglio, a chi non ha visione,
  diventa «la difesa del bersaglio riduce il danno».
- Il registro della plancia salva **le righe strutturate**, non il testo: così una visione guadagnata dopo (il Master
  rivela) mostra anche le righe vecchie, e una persa le nasconde.
- `per` di D53 diventa un caso: uno status nascosto è un dato con furtività.

È il lavoro più grande del pezzo (circa 106 righe di registro e 20 passi nel motore), ma è meccanico.

## 5. Che cosa diventa ogni caso

| Caso | Diventa |
|---|---|
| D53 status nascosti | `visibile_al_giocatore` → furtività dello status; il Master che lo mostra → riga «rivela» |
| D243 avversario | grado `minimo` di partenza su PNG ed esemplari: nome, fascia, stato a parole |
| PG di altri giocatori | stesso grado di partenza (oggi è `esatto` nel gesto e `nulla` nella scheda: si sceglie, §8) |
| Missioni | `missione_conoscenza` → righe di visione (Master rivela, anche negative); titolare, committente, membri → «esserne parte»; `segreto` → furtività dell'obiettivo; condivisione e offerta → «saperlo da un altro» invece delle copie |
| Report | resta un contenuto a sé: è un **valore riferito**, non una visione del valore vero |
| Regni (D308, D328) | `pubblica` → riga «rivela» a un pubblico; il sottoinsieme fisso → grado `minimo` di partenza |
| Legami (D370) | `visibile_a` e `rivelato_a` → righe «Master rivela»; l'autore → «esserne parte» |
| Reputazione, domini, organizzazioni | «esserne parte», invariati nei fatti |
| Pet (D353) | «esserne parte» del padrone; Empatia animale → percezione sul legame |
| Ciò che sa un PNG | righe di visione con osservatore il PNG (fonte «saperlo da un altro»); il testo libero resta note del Master |

## 6. Chi guarda: un PG, non un utente

D354 dice «chi = PG, PNG, creatura». Oggi molte rotte guardano l'**utente**: il giocatore con due PG vede l'unione di
ciò che sanno (missioni) oppure tutto ciò che è «suo» (reputazione). Con la visione ogni lettura dice **con quale PG
si guarda**: la plancia, la scheda e la mappa lo sanno già; la lista del gesto lo prende da «chi agisce». Il Master
guarda come il Master (tutto), oppure «come» un PG (anteprima, già fatta per i legami).

## 7. Piano a passi

1. **Il pezzo**: tabella `visione` (osservatore, dato con FK alternative + campo, grado, fonte, da quando, conosce),
   modulo `app/visione.py` con `grado` e `vista`, grado di partenza come regola del Master. Revisione 0081.
2. **Scontro e gesto** (chiude le perdite): `engine.public`, `gesto.entita` e `stima`, registro e passi strutturati,
   registro della plancia, stato a parole. Nessuna fonte ancora oltre «esserne parte» e il Master.
3. **Lettura, furtività, percepire, celare**: le due derivate, i due comportamenti, il confronto; D53 convertito.
4. **Narrativo**: legami (`visibile_a`, `rivelato_a`), missioni (`missione_conoscenza`, copie della condivisione),
   regni pubblici. Le colonne JSON di D354 spariscono.
5. **Interfaccia del Master**: «rivela a…» in un punto solo, «guarda come…» ovunque.

Ogni passo ha i suoi test, la revisione provata sulla copia dei dati veri e la prova al tavolo.

## 8. Risposte dell'autore (03/12) — D371

1. **Il confronto lettura/furtività è una soglia fissa.** Lettura e furtività sono due derivate di ogni portatore; se
   la lettura di chi guarda è almeno la furtività di chi è guardato (su quel dato), la percezione dà il suo grado
   pieno, altrimenti un grado sotto. Niente dadi.
2. **I compagni.** Dei compagni del proprio gruppo (party, D125) un PG vede le **risorse esatte** (vita, mana, le
   altre), non statistiche né scheda. Degli altri PG il **minimo**: nome, fascia di livello, stato a parole.
3. **Gli alleati non PG.** Un PNG o un esemplare **nel gruppo** vale come un compagno; fuori dal gruppo, come
   chiunque altro (minimo). Il proprio famiglio si vede sempre per intero («esserne parte»).
4. **Più PG.** La visione è sempre del PG con cui si guarda (D354: chi guarda è un PG): niente unione.
5. **Le organizzazioni sono osservatori.** Una visione data a un'organizzazione vale per ogni membro finché ne fa
   parte; chi esce la perde, chi entra la trova.

## 9. Punto aperto: «l'ho incontrato» (18/12)

L'autore (18/12) ha messo nel perimetro di questo studio la domanda 16 di
[DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md), nata dalla seconda metà della 13 (D556). **Non è deciso**: qui c'è solo
che cosa va risolto.

- **Già deciso (17/12):** un PNG visto entra nei Legami di chi lo vede.
- **Che cosa manca:** nessuna delle quattro fonti (§2) dice «l'ho incontrato», e il programma non registra chi ha visto
  chi. Il grado non basta a ricavarlo: di partenza ogni PG conosce il nome di ogni PNG (regola
  `visione_partenza_entita`, D371), quindi la visione da sola metterebbe nella mappa di ognuno tutti i PNG del mondo.
- **Da decidere:**
  1. Che cosa conta come incontro. Proposte, anche insieme: (a) essere nello stesso scontro; (b) averlo come bersaglio
     di un gesto, o esserlo di un suo gesto; (c) un «Presenta» del Master.
  2. Se l'incontro è una fonte di visione in più, con un suo grado, o un fatto a parte che i Legami leggono accanto
     alla visione. Il «Presenta» potrebbe essere la fonte 1 che c'è già («il Master rivela»).
  3. Che cosa succede con chi si nasconde: un PNG con la furtività più alta della lettura di chi guarda (§3, §8 punto 1)
     è stato incontrato?
- **Intanto:** i Legami restano come oggi: un PNG compare solo se c'è un legame che lo nomina e che il PG vede.
