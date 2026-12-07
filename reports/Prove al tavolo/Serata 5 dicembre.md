# Prova al tavolo: due serate (5 dicembre)

Data: 5 dicembre 2026. Ramo `Post_Migrazione_1` a `820a243` (revisione 0101).
Tutto è passato dall'API vera, con un server uvicorn su `127.0.0.1:8762`, su un DB nuovo nella cartella di prova
(`…/scratchpad/prova2_tavolo/tavolo.db`, creato con `python -m app.seed --reset` e `STATISFY_DB_URL` impostata).
Il DB vero e i file del repository non sono stati toccati. Le chiamate sono 560, registrate una per una in
`…/scratchpad/prova2_tavolo/log.txt` (con il corpo e la risposta); i conteggi per azione sono in `conteggio.json`.

**Il tavolo.** Il Master è `master`. Quattro giocatori creano un PG ciascuno, uno per classe, tutti di Valeria:
- Brann, guerriero, di giocatore1 (id 7);
- Lyra, maga, di giocatore2 (id 8);
- Aldo, chierico, di giocatore3 (id 9);
- Vespa, ladra, di giocatore4 (id 10).

I sei PG del seme (Kelvin, Eric…) sono «assenti» per tutta la prova.

---

## 1. Le due serate in breve

### Serata 1 (sessione 16): Brann, Lyra, Aldo. Vespa assente.
1. Il Master apre la sessione con i presenti `[7, 8, 9]`. I quattro PG nascono già con l'abilità della classe (D407).
2. Ognuno indossa l'equipaggiamento della classe (arriva nella borsa, non addosso).
3. Due ore di cammino verso il Sentiero delle Rovine (`tempo/avanza`).
4. Il gruppo chiede a Marta dei lupi (interazione del PNG, solo testo).
5. Una trappola: il Master porta Brann a 230 HP (rettifica). Aldo lo cura con Cura Minore (+42). Brann prova
   Attacco Possente su una porta marcia e la manca; Lyra la colpisce con il Dardo arcano.
6. Lo scontro: tre Lupi di prateria e il Lupo capobranco del bestiario della Valle. Vita e danno tornano con il
   canone (lupo 100 HP, capobranco 210, colpi da 21 a 45). I lupi scappano al 30% della vita, come dice la scheda
   di zona. Il capobranco cade al round 8.
7. Chiusura: EXP e bottino. Il riposo del gruppo fa riposare solo i tre presenti. Due pagine di diario.
8. Il racconto della sessione letto dal Master e da ogni giocatore.

### Fra le serate: Vespa gioca da sola
Vespa si allena su un fantoccio, prova a cercare i lupi fuggiti, colpisce di nascosto il Capitano Orsino, scrive il
diario del suo giorno dopo, si segna un evento e propone una routine. Il Master le fa vivere un giorno senza muovere
l'orologio. Il dettaglio è nella sezione 4.

### Serata 2 (sessione 17): Lyra, Aldo, Vespa. Brann assente.
1. Il Master apre la sessione con i presenti `[8, 9, 10]`. Vespa rientra.
2. Lyra sale di livello. (Prima l'ha fatto da sola, senza il Master: vedi B1.)
3. Un'ora di cammino. Scontro: un Cinghiale e due Goblin esploratori.
4. Lyra **improvvisa** «Ventaglio arcano» (Vis, livello 2): il giocatore vede la stima, il Master lo lancia (D401).
5. A metà scontro il Master porta `creatura_danno_per_livello` da 6 a 30 (D410) e fa entrare un «Cinghiale
   furioso». Il cinghiale di prima colpisce ancora per 32–48, quello nuovo per 128–192. Il nuovo abbatte Vespa
   (145 danni). Il Master rimette la regola a 6.
6. Aldo rialza Vespa con Cura Minore: «Vespa si rialza. Gravemente ferito.» (D399).
7. Un goblin cade, gli altri tre nemici fuggono. Prima delle ricompense il Master porta `exp_pari_livello` da 2 a 3:
   la stima dell'EXP cambia subito.
8. EXP e bottino, riposo dei presenti, diario, racconto della sessione 17.

---

## 2. Le correzioni della serata del 4 dicembre (D406–D409 e il resto)

| Punto della prova di ieri | Oggi | Prova |
|---|---|---|
| Il gruppo non segue il tavolo | **Risolto** (D406) | `tempo/contesti` propone `[7, 8, 9]`; il riposo del gruppo ha toccato solo i presenti (Kelvin a 1000 HP e Vespa a 200 HP restano così); `scontri` con `tutti` fa entrare i presenti; `candidati` ha `presente` |
| Le classi non danno l'abilità | **Risolto** (D407) | Attacco Possente, Dardo arcano, Cura Minore, Colpo Furtivo alla creazione |
| Il bestiario è vuoto, la scala non regge il livello 1 | **Risolto** (D407) | sei specie della Valle con livello, taglia e ciò che lasciano; vita e danno come il canone |
| Lo scontro non dà l'EXP; il bottino è testo | **Risolto** (D408) | capobranco lv 5 contro lv 1: 6% (2 + 4); lupo lv 3: 4%; «divisa» 2%; bottino dalla borsa dell'esemplare e dal catalogo |
| Il racconto della sessione non racconta | **Quasi** (D409) | gesti, scontri con esito, fuggiti, diario, ricompense, filtrati per giocatore; mancano l'attacco base e gli oggetti (B2) |
| B1 la cura su chi è a terra | **Risolto** (D399) | «Vespa si rialza» |
| B2 la ricarica fuori dallo scontro | **Regola chiarita** (D230) | la ricarica del gesto entra nello scontro, come dice D230 |
| B3 le abilità della specie | **Non verificabile** | il bestiario della Valle non concede abilità (vedi A12) |
| B5 la riga del bersaglio senza esito | **Ancora aperto** | B4 sotto |
| B6 la documentazione dei bersagli PNG | **Ancora aperto** | DOC1 sotto |
| «Annulla» non dice che cosa annulla | Ancora aperto | «Master: ultima azione annullata.» |
| La scheda non riceve le righe dello scontro | Ancora aperto | la scheda di Vespa non dice che è caduta |
| La plancia della Forgia mostra tutti come gruppo | Ancora aperto | `forge/board.party` = 10 PG |
| La sessione non si chiude | Ancora aperto | la 16 finisce quando nasce la 17 |
| HP con i decimali | Ancora aperto | Lyra 165,4 e 277,2; un lupo 22,285 |

---

## 3. Che cosa ho trovato

Gravità: **alta** (il tavolo sbaglia senza accorgersene), **media** (il tavolo se ne accorge ma perde qualcosa),
**bassa** (fastidio).

| id | tipo | gravità | cosa | prova | proposta |
|---|---|---|---|---|---|
| B1 | BUG | alta | Il giocatore fa salire di livello il proprio PG, senza EXP e senza il Master. | giocatore2 `POST /characters/8/level-up` → 200, Lyra 1 → 2. Il `PATCH` del campo `level` invece è solo del Master. | `level-up` solo del Master; il giocatore sale quando l'EXP arriva a 100% (D408). |
| B2 | BUG | media | Il racconto e lo storico non vedono l'attacco base e l'uso di un oggetto fuori dagli scontri. | Vespa, assente, `POST /gesto` Attacco su Capitano Orsino → 200, Orsino −25 HP. Il racconto della sessione 16 ha solo il suo Colpo Furtivo sul fantoccio. Il Master non ha nessuna traccia del colpo. | Il gesto registra un uso anche senza istanza (come l'improvvisato, con il nome «Attacco» o l'oggetto). |
| B3 | BUG | media | Un combattente a terra può «uscire dallo scontro»; poi le ricompense non lo contano sconfitto: niente EXP e niente bottino. | Goblin B a 0 HP → `…/combattenti/n3/esce` → 200; `ricompense`: `sconfitto: false, uscito: true`. | `esce` rifiuta chi non è vivo (422), oppure le ricompense contano sconfitto chi è a terra anche se uscito. |
| B4 | BUG | bassa | La riga sulla scheda del bersaglio non dice l'esito (B5 di ieri). | Scheda di Brann: «Aldo usa Cura Minore su Brann.»; la riga «Brann recupera 42 HP» sta solo da Aldo. | Il bersaglio riceve anche le righe che lo riguardano. |
| DOC1 | DOC | bassa | API.md: il giocatore ha fra i bersagli «PG ed esemplari (non i PNG)». Reale: vede e colpisce i PNG (B6 di ieri). | `gesto/entita` di giocatore1 elenca Marta, Orsino, Teodoro; Vespa colpisce Orsino. | Allineare il documento, o decidere (T3). |
| DOC2 | DOC | bassa | Due 422 non in italiano o senza senso per chi legge. | `tempo/avanza` senza portatori: «Dati non validi — richiesta: valore non valido.»; meccanica: «Input should be 'singolo', 'area', 'catena', 'casuale' or 'tutti'». | Messaggi in italiano che dicano che cosa manca. |
| T1 | TENSIONE | media | Una regola cambiata a metà scontro vale per chi entra dopo, non per chi è già dentro: due cinghiali della stessa specie, due danni. | `creatura_danno_per_livello` 6 → 30: Cinghiale `arma [32, 48]`, Cinghiale furioso `[128, 192]`; rimessa a 6, il furioso resta a 128–192. | Vedi sezione 5. |
| T2 | TENSIONE | media | La presenza vale per il bottino ma non per l'EXP né per chi entra nello scontro. | `pg_ids:[7,8,9,10]` dà +18% a Vespa assente; il bottino a Vespa → 422. Brann assente entra nello scontro con `pg_ids`, prende EXP, ma non è fra i `destinatari` del bottino. | Vedi sezione 5. |
| T3 | TENSIONE | alta | Un giocatore assente agisce sul mondo quando vuole, all'orologio di tutti, e il gesto finisce nella sessione a cui non era. | Vespa colpisce Orsino fra le serate; il suo allenamento è nel racconto della sessione 16. Nessun avviso al Master. | Vedi sezione 5 e sezione 4. |
| T4 | TENSIONE | bassa | Il racconto del giocatore mostra solo ciò che tocca i suoi PG: Lyra, al tavolo, non legge la cura di Aldo su Brann. | Racconto 16 di giocatore2: un gesto solo (il suo). | Vedi sezione 5. |
| T5 | TENSIONE | media | I lupi del canone fuggono al 30%: con le regole di partenza la serata dà quasi zero EXP e zero bottino. | Serata 1: tre lupi fuggiti, `contato: false`; solo il capobranco conta (6%). Passati a mano, i fuggiti valgono 4% l'uno. | Vedi sezione 5. |
| A1 | ATTRITO | media | Ogni turno costa due chiamate (azione e fine turno), e ogni risposta porta lo stato intero (oltre 20 KB). | Scontro 1: 8 round, 85 scritture (40 azioni, 6 rifiutate per ricarica, 39 fine turno, 4 fughe, 2 annulla). | `fine_turno: true` nell'azione; una risposta corta con le sole righe nuove e la versione. |
| A2 | ATTRITO | media | «Esce» sul combattente di turno passa da solo il turno; con l'abitudine «azione, poi fine turno» il successivo perde il turno. | È successo due volte: il Lupo C e Brann hanno perso il turno senza agire. | La risposta dice «ora tocca a…»; oppure `esce` non passa il turno. |
| A3 | ATTRITO | media | `tempo/avanza` non prende i presenti da solo. | Senza `char_ids` → 422. | Senza portatori = i presenti (D406), come il riposo. |
| A4 | ATTRITO | media | Il racconto non dice le cose che al tavolo contano: chi è caduto e si è rialzato, l'incantesimo improvvisato, la regola cambiata, il viaggio, il riposo, il dialogo con Marta. | Racconto 17: Vespa `a_terra: false`; nessuna riga del cambio di regola; l'interazione con Marta è solo sul PNG. | DOMANDA Q3. |
| A5 | ATTRITO | bassa | L'equipaggiamento della classe arriva nella borsa: 4 chiamate per PG per indossarlo. Gli oggetti non concedono nulla. | Brann indossa armatura e scudo: `difesa` resta 1,6; «Difesa magica 5» è solo testo. | Consegnarlo indossato; DOMANDA Q5. |
| A6 | ATTRITO | bassa | I «visti» si ripetono a ogni lancio. | Aldo ha 11 visti, 10 del Dardo arcano. | Un visto per abilità e per chi lancia, con un contatore. |
| A7 | ATTRITO | bassa | `PUT /regole/{chiave}` risponde con tutte le 97 regole (26 KB). | Il cambio di `creatura_danno_per_livello`. | Rispondere con la regola cambiata. |
| A8 | ATTRITO | bassa | Una stessa abilità ha tre id: `ist:8` (la chiave del gesto, id della `pg_abilita`), `abilita_id` 269, `voce:269` (la chiave d'uso). | Cura Minore di Aldo. | Documentare quale serve dove, in una tabella sola. |
| A9 | ATTRITO | bassa | Un esemplare fuggito non si rimette in campo dalla plancia: `POST /scontri` crea esemplari nuovi della specie; lo stesso individuo torna solo da un incontro della Forgia. | Il capobranco fuggito non può tornare «ferito» la sera dopo. | `creature: [{esemplare_id}]`, come le righe di un incontro. |
| A10 | ATTRITO | bassa | «Annulla», il registro della scheda, la plancia della Forgia, la sessione che non si chiude, gli HP con decimali: come ieri. | Vedi sezione 2. | Come ieri. |
| A11 | ATTRITO | bassa | Il diario va nella sessione in cui lo si scrive, non in quella della sua data di gioco. | «Il giorno di Vespa», datato un giorno dopo, sta nel racconto della 16. | DOMANDA Q3. |
| A12 | ATTRITO | media | Il bestiario della Valle non concede abilità: tutti i nemici hanno solo «Attacco». Il canone le descrive. | Lupi «mordono e fuggono», cinghiale «carica, poi si Sbilancia», goblin «arciere, resta a distanza». D400 non si vede al tavolo. | Aggiungere le abilità al seme (`catalogo.json`). |
| Q1 | DOMANDA | — | Una salita di livello decisa dal Master azzera l'EXP accumulata? | `level_up` mette `exp_pct = 0`: Lyra perde il suo 18%. | — |
| Q2 | DOMANDA | — | Un nemico fuggito dà EXP? E quanto? | T5. | — |
| Q3 | DOMANDA | — | Che cosa entra nel racconto: cadute e rialzi, improvvisati, regole cambiate, interazioni coi PNG, riposi, viaggi? E il diario sta nella sessione in cui si scrive o in quella della sua data? | A4, A11. | — |
| Q4 | DOMANDA | — | Una regola cambiata vale anche per chi è già nello scontro? | T1. | — |
| Q5 | DOMANDA | — | L'equipaggiamento di partenza deve dare qualcosa (difesa, danno) o resta descrittivo? | A5. | — |
| Q6 | DOMANDA | — | Salire di livello riempie le risorse? Oggi no: Lyra 280/340 HP. | Livello 3. | — |

---

## 4. Il tempo asincrono: Vespa fra le serate

Vespa era assente alla sessione 16. La sua giocatrice vuole giocare «nel frattempo».

| passo | chiamata | che cosa succede | domanda dello studio |
|---|---|---|---|
| 1 | `POST /gesto` Colpo Furtivo su un fantoccio (voce) | 200. L'uso entra nel racconto della **sessione 16**, a cui Vespa non era. | Q1 (che cos'è l'orologio), Q15 |
| 2 | `POST /gesto` Attacco su un Lupo fuggito (esemplare 2) | 404 «non è al tavolo». Gli esemplari restano del Master. | Q2 (chi ha un presente) |
| 3 | `POST /gesto` Attacco sul Capitano Orsino (PNG) | 200, Orsino −25 HP all'orologio comune. Nessun avviso al Master, nessuna riga nel racconto (B2). | Q3 (che cosa si fissa), Q4 (il contatto), Q5 (il default) |
| 4 | `POST /journal` con `ora_gioco` + 1 giorno | 201. Datato «12 Quarto mese»; compare nel racconto della 16, letto da tutti. | Q12 (annunci), Q16 |
| 5 | `POST /calendario/eventi` fra 12 ore | 201: un evento personale. Non scatterà nel giorno di Vespa. | Q6 |
| 6 | `POST /tempo/avanza` (giocatore) | 403: il tempo è del Master. | Q9 (chi sceglie il recupero), Q10 (il fermo) |
| 7 | `POST /routine` «Viaggio a Lumengarde», 1 giorno | 201, `proposta`, con una richiesta per il Master. Resta lì: R-2 è in pausa. | Q17 |
| 8 | Master: `tempo/avanza [10] 86400, muove_orologio:false` | Vespa rigenera (+110 HP). `inneschi: []`. Il calendario di Vespa dice ancora «11 Quarto mese · 10:00». | Q1, Q6 |
| 9 | Sessione 17: Vespa rientra | L'app non sa che Vespa ha vissuto un giorno in più degli altri. | Q8, Q9, Q11 |

**Che cosa permette l'app.** A un giocatore solo: gesti sui suoi PG, sui PG degli altri e sui PNG; il diario con una
data qualunque; gli eventi personali; proporre routine. Al Master: far vivere il tempo a un PG solo.

**Dove si rompe.**
1. Un PG assente tocca il mondo condiviso (Orsino) quando vuole, senza che il Master lo sappia (B2, T3).
2. Ciò che fa finisce nella sessione corrente, anche se non era al tavolo.
3. Il suo presente non esiste: calendario, inneschi e visione leggono l'adesso comune.
4. La sera dopo nessuno sa che Vespa è avanti di un giorno.

Rispetto a ieri c'è un fatto nuovo: con le presenze (D406) l'app **sa** che Vespa non era al tavolo, ma il gesto non
lo usa. È il pezzo più vicino al «contatto come avviso» del primo passo dello studio (§5, punto 5).

---

## 5. Le tensioni, come contraddizioni TRIZ

**T1. La regola cambiata a metà scontro.**
- *Migliora:* lo scontro resta stabile (stime, «Annulla», i numeri non cambiano sotto le mani).
- *Peggiora:* «i dati cambiano le regole» (D410) non vale per chi è già in campo; due esemplari della stessa specie
  colpiscono in modo diverso, e il Master non lo vede.
- *Risoluzione 1 (principio 15, Dinamicità; dati):* una regola porta, come dato, da quando vale: «subito» (anche per
  chi è in campo, ricalcolato all'azione dopo) o «dallo scontro dopo». Il default lo sceglie l'autore.
- *Risoluzione 2 (principio 23, Retroazione):* lo scontro segna «regole cambiate dall'apertura» e offre «ricalcola i
  combattenti» come un'azione del Master, annullabile.

**T2. Chi riceve che cosa.**
- *Migliora:* il bottino non finisce per errore a un assente.
- *Peggiora:* è un limite di sistema; l'EXP invece passa a un assente, e chi ha combattuto da assente non riceve il
  bottino.
- *Risoluzione 1 (principio 25, Self-service):* chi entra nello scontro diventa presente nella sessione: la presenza
  si scrive da sola, ed EXP e bottino seguono la stessa lista.
- *Risoluzione 2 (niente limiti, solo default):* il default è «i presenti e chi ha combattuto»; il Master lo
  contraddice con una scelta esplicita (`anche_assenti`), per EXP e bottino nello stesso modo.

**T3. Il giocatore che gioca da solo.**
- *Migliora:* la libertà di chi gioca quando può (la radice del tempo asincrono).
- *Peggiora:* la coerenza del mondo condiviso e la storia della sessione.
- *Risoluzione 1 (principio 24, Intermediario; dati):* un gesto di un PG non presente su un'entità condivisa (PNG,
  esemplare, PG di un altro) nasce come proposta (una richiesta, D13) che il Master accetta; su di sé e sulle voci
  resta libero. Quanto è libero è una regola (`gesti_fuori_sessione`), non codice.
- *Risoluzione 2 (principio 1, Segmentazione):* il gesto riceve la marca del presente del PG (lo studio, §5 punto 1)
  e un avviso di contatto quando tocca un'entità condivisa (§5 punto 5); il racconto lo mette nella storia di quel PG,
  non nella sessione.

**T4. Il racconto del giocatore.**
- *Migliora:* la riservatezza e la visione (D354).
- *Peggiora:* la storia comune: al tavolo tutti hanno visto la cura.
- *Risoluzione (principio 17, Un'altra dimensione; «lo status agisce e concede», D113):* essere presenti alla
  sessione è una fonte di lettura: chi era al tavolo vede i gesti degli altri presenti, «qualcuno» resta chi non
  conosce. Un PG furtivo lo contraddice con la sua furtività, come ogni dato della visione.

**T5. I nemici che fuggono.**
- *Migliora:* la fedeltà al canone (i lupi fuggono al 30%).
- *Peggiora:* la ricompensa: senza nemici caduti la serata non dà niente.
- *Risoluzione (principio 35, Cambiare i parametri; dati):* una regola `exp_fuggiti_fattore`, come
  `exp_inermi_fattore`; il bottino di chi fugge resta nella sua borsa. Il valore lo dice l'autore (Q2).

---

## 6. Quanto costa ogni azione

| Azione | Chiamate | Che cosa il Master deve sapere per id |
|---|---|---|
| Creare un PG (giocatore) | 3 (classi, regni, creazione) + 4 per indossare | `classe_id`, `regno_id` |
| Aprire la sessione con le presenze | 1 (+1 per leggere gli id dei PG) | gli id dei PG |
| Viaggio (tempo che passa) | 1 (+1 per il contesto) | `contesto_id` (6 Fuori combattimento, 71 Riposo), `char_ids` |
| Parlare con un PNG | 1 | `npc_id`; il testo è libero (i PG coinvolti sono solo parole) |
| Trappola | 1 | `risorsa_id` (8 = HP) |
| Gesto fuori scontro | 1–2 (stima, applica) + 1 per le chiavi | la chiave `ist:<id>` |
| Aprire uno scontro | 1 (+1 candidati) | `creatura_id` delle specie (276, 277, 278, 279) |
| Un turno di scontro | 2 (azione, fine turno) | `cid` (`n1`, `p8`), chiave dell'abilità, `version` |
| Scontro 1 intero (8 round, 7 combattenti) | 85 scritture | — |
| Scontro 2 intero (5 round, 7 combattenti) | 47 scritture | — |
| Fuga di un nemico | 1 | `cid` |
| Chiusura con EXP e bottino | 3 (chiudi, leggi, assegna) | `istanza_id` di ogni oggetto nella borsa |
| Riposo del gruppo | 1 | niente (i presenti) |
| Improvvisare | 3 (bozza, stima del giocatore, lancio del Master) + la meccanica scritta a mano | `sfere` (19 = Vis), la meccanica con circa 40 campi e il vocabolario delle forme |
| Cambiare una regola | 1 | la chiave (testo, non un id); risposta di 26 KB |
| Leggere il racconto | 1 per vista | il numero della sessione |

**Per un Master LLM che agisce solo scrivendo dati.**
- Le chiamate sono poche per tutto tranne lo scontro: lì ogni turno sono due scritture e due stati interi.
  Lo scontro 1 ha prodotto circa 85 risposte da oltre 20 KB.
- Gli id da ricordare sono molti e di tipi diversi: PG, specie, esemplari, `cid`, chiavi `ist:`, istanze di oggetti,
  contesti, risorse, sfere. Una stessa abilità ha tre identificatori (A8).
- Niente lascia traccia di un cambio di regola: né il racconto né il calendario dicono «alle 10:00 il Master ha
  cambiato il danno delle creature» (A4). Un Master che agisce scrivendo dati non può rileggere che cosa ha scritto.
- L'improvvisato chiede una meccanica intera; la bozza da un incantesimo conosciuto aiuta (una chiamata), ma i
  vocabolari (forme, basi, tipi) si scoprono solo dagli errori 422, uno in inglese.

---

## 7. Raccomandazioni, dalla più utile per la prossima serata

1. **B1**: il livello lo alza il Master o l'EXP, non il giocatore.
2. **T3 e B2**: ogni gesto lascia un uso, anche l'attacco base; un gesto di un PG assente su un'entità condivisa
   avvisa il Master (il primo pezzo del contatto, senza decidere ancora il tempo asincrono).
3. **T2 e T5**: EXP e bottino seguono la stessa lista (presenti e chi ha combattuto); la fuga ha una regola di EXP.
4. **A1–A3**: un turno con una scrittura sola e una risposta corta; `tempo/avanza` sui presenti; «esce» che non fa
   perdere il turno al successivo.
5. **T1**: decidere se una regola vale anche per chi è già in campo (Q4).
6. **A12**: le abilità della Valle nel seme, così D400 si vede al tavolo.
