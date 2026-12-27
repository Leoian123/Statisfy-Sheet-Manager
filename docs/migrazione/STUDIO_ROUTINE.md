# Studio — le routine: abitudini che occupano il tempo e lo fanno contare (04/12)

Richiesta dell'autore (04/12): nei giochi di ruolo con un narratore (Voyage, AI Dungeon, Claude con un regolamento
codificato) la cosa che pesa di più sull'esperienza, soprattutto in un **MMIRPG** (Massive Multiplayer Immersive
Roleplay Game), è la **routine**: le azioni che diventano abitudini e che al tavolo non servono. «Ogni mattina mi alzo
e per un'ora studio il manuale di Vis», e il manuale a un certo punto finisce. «Ogni giorno passo 4 ore a farmare quel
mob, quel dungeon, quell'azione»: a ogni routine completata vanno quantificati il bottino, l'esperienza al momento in
cui il mob è sconfitto, le risorse spese (HP, MP, KI…). Più una routine è stabile, più i giocatori la sfrutteranno a
danno del resto, e questo deve avere un peso nel gioco, se no è una fabbrica di esperienza e bottino senza senso. La
routine ha una **durata** e un **ciclo di azioni**, sta sul **calendario**, e il giocatore la imposta nei tempi morti,
come azione una tantum (una macro) o ricorrente.

Si appoggia allo studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md), D379, D380). Nessun codice ancora.

## 1. Che cosa c'è già (dal codice e dalle decisioni)

| Pezzo | Dove | Che cosa dà alla routine |
|---|---|---|
| **Il gesto unico** (D224) | `app/gesto.py` | *chi* usa *quale abilità* su *quali bersagli*, stima o applica, senza interfaccia: il passo del ciclo |
| **I contesti** (D15, D26) | `risorse.contesti` | che cosa fa il portatore in quel tempo (studio, caccia, meditazione); decidono la rigenerazione |
| **Il tempo che passa** (D15) | `tempo.avanza_tempo` | rigenerazione, status, ricariche per la durata della routine, nel suo contesto |
| **L'innesco ricorrente** (D358) | `app/inneschi.py` | «ogni giorno alle 7»: la ricorrenza |
| **L'orologio e le sue reazioni** (D261) | `tempo.registra_orologio` | quando l'orologio passa sopra una routine, la routine si risolve |
| **Il tempo pigro** (D379) | studio del calendario, C7 | chi non è al tavolo vive il tempo quando lo si legge di nuovo |
| **L'esperienza al momento** | `rules.exp_gain(livello del PG, livello della creatura)`, `exp_for`, `exp_share` | l'esperienza contestualizzata al mob sconfitto, a quel livello |
| **Il bottino** | `rules.make_drop_profile`, `rules.roll_drop` | il bottino tirato (oggi un profilo; gli oggetti veri sono contratto, D168) |
| **Le specie e gli esemplari** (D344, D345) | `app/creature.py`, `app/famigli.py` | il mob è un esemplare vero, con la scheda della sua specie al suo livello |
| **Il progresso delle abilità** (D66, D89) | `scambio_di_progresso.md` | usare un'abilità ne **conta** le volte; **il progresso lo dà solo il Master** |
| **Le fonti e le concessioni** (D112, D113, D264) | `fonti_e_concessioni.md` | un manuale, un'abitudine: fonti che concedono |
| **Le richieste di decisione** (D13) | `app/decisioni.py` | proposta e decisione: il programma propone, il Master decide |
| **I dadi del server** (D369) | regola `dadi_del_tavolo` | nessuno si sceglie il tiro, neanche un client automatico |
| **La visione** (D354) | `app/visione.py` | chi sa che cosa: anche di una routine altrui |

## 2. TRIZ

### Risultato finale ideale

> **La routine gioca da sola le parti che al tavolo non servono, con le stesse regole del tavolo, e restituisce solo
> ciò che conta: un resoconto vero e le decisioni che spettano al Master.** Nessun motore nuovo: è il gesto unico
> ripetuto dentro un blocco di tempo del calendario. Il suo costo nel gioco non è una regola anti-farm scritta apposta:
> viene dal fatto che il tempo, il mondo e l'attenzione degli altri sono finiti.

### Contraddizioni e come si sciolgono

**R1. La routine deve girare senza il Master, ma al tavolo è il Master che dà il progresso (D66) e decide gli esiti
(D13).**
*Principi: azione preliminare (10), intermediario (24).*
Si separa **il modello** dall'**esito**:
- Il giocatore scrive un **modello di routine** («studio il manuale di Vis, un'ora, ogni mattina»). La prima volta è una
  richiesta: il Master la approva (o la cambia) **una volta sola**. Da lì le ripetizioni non chiedono più.
- Ogni ripetizione produce un **esito**. Ciò che il programma sa calcolare da sé con le regole (il tempo che passa, le
  risorse spese, i colpi, le volte che un'abilità è usata, il bottino tirato) si applica. Ciò che al tavolo spetta al
  Master (il progresso di un'abilità, D66) diventa una **proposta** nell'esito, che il Master accetta in blocco.
- Domani lo stesso posto lo prende una regola del Master («le routine approvate danno il progresso da sole») o un
  LLM: è il cambio di decisore previsto da D13, senza riscrivere nulla.

**R2. Ogni mob sconfitto va quantificato al momento (esperienza, bottino, risorse), ma simulare quattro ore di
combattimenti a turni costa e non lo guarda nessuno.**
*Principi: segmentazione (1), «fare un po' meno» (16).*
**Un giro del ciclo è un quanto**, risolto dal gesto unico in modo «applica» su uno stato di lavoro, con i dadi del
server:
- il mob è un **esemplare vero** della specie scelta, al livello del luogo o della routine (D345): esperienza con
  `exp_gain` al livello del PG *in quel momento* (se sale di livello a metà routine, i giri dopo rendono meno), bottino
  con `roll_drop`;
- un giro di combattimento si risolve **a scambi** fra il PG e il mob (attacco, risposta) finché uno dei due cade o
  scatta una condizione di stop: lo strato dello scontro a turni non serve (D224: è facoltativo);
- le risorse spese restano spese: il giro dopo parte da lì, rigenerando solo il tempo che passa nel contesto.

Il resoconto non è un riassunto: è la somma dei quanti, ciascuno verificabile nel registro.

**R3. I giocatori vogliono routine stabili e redditizie, ma una routine stabile e redditizia distrugge il gioco.**
*Principi: «trasformare il danno in vantaggio» (22), qualità locale (3), retroazione (23).*
La stabilità diventa **a doppio taglio**, con pezzi che esistono già:
1. **L'abitudine.** Ogni ripetizione dello stesso modello fa crescere uno status «Abitudine» (D113) sul PG, con un
   grado. Dà **efficienza** (i giri durano meno, costano meno: diventi bravo a farlo) e toglie **apprendimento** (il
   progresso e l'esperienza proposti calano: ciò che fai sempre ti insegna sempre meno). Le curve sono regole del
   Master. Interrompere la routine fa calare l'abitudine.
2. **La finitezza.** Un **manuale** è una fonte (D264) che concede progresso **fino a un tetto** (un grado): arrivato
   lì, il manuale è finito e la routine si ferma da sola («ho finito il manuale di Vis»). Una zona ha una
   **popolazione** di una specie e un ritmo con cui si ripopola: chi la svuota trova sempre meno mob (e in un MMO gli
   altri giocatori competono per la stessa zona).
3. **Il costo del tempo.** La routine **occupa l'agenda** del PG sul calendario: mentre farmi le scadenze corrono,
   gli eventi passano, il gruppo va avanti senza di te.
4. **La prevedibilità.** Una routine fissa è un fatto del PG che altri possono sapere (la visione, D354): un agguato
   sul sentiero di ogni mattina, un ladro che sa quando la casa è vuota, un PNG che ti aspetta. Più è stabile, più è
   leggibile.
5. **Il rischio.** Ogni quanto può andare male, con i dadi veri. Le condizioni di stop fermano la routine prima della
   morte e mandano un avviso; non la rendono sicura.

**R4. La routine deve risolversi anche quando il giocatore non c'è, ma il tempo non passa da solo (D15).**
*Principio: azione preliminare (10).*
La routine si risolve quando **l'orologio della campagna passa sopra il suo blocco** (una reazione all'orologio,
come le scadenze) o, se il PG non era fra quelli per cui il tempo è passato, **quando qualcuno lo legge di nuovo**
(il tempo pigro di D379, che per un PG in routine vive il tempo nel contesto della routine, non in quello del riposo).
Il tempo non scorre da sé: lo fa scorrere il tavolo, come oggi.

**R5. Il PG in routine è «via», ma il gruppo può averne bisogno adesso.**
*Principio: separazione nel tempo.*
Un PG in routine è **occupato** sul calendario. Il Master lo può chiamare in scena: la routine si **interrompe**, si
risolve fino all'ultimo giro completo (i giri sono quanti: nessun mezzo giro) e il resto del blocco si libera.

**R6. Il giocatore deve poter scrivere qualunque abitudine, ma il programma non deve decidere i casi (D119).**
*Principio: universalità (6).*
Un passo del ciclo è sempre la stessa cosa: **un gesto** (abilità, bersaglio) dentro un **contesto**, più una
**durata**. «Studiare» è usare la skill di conoscenza di Vis con il manuale come fonte, nel contesto «studio»;
«farmare» è usare le proprie abilità su un esemplare di una specie, nel contesto «caccia»; «meditare» è il tempo che
passa nel contesto «meditazione». Un'attività che i pezzi non descrivono è un pezzo che manca, non un caso da scrivere:
la si porta all'autore (D119).

**R7. Il mondo deve essere finito (popolazione delle zone), ma la mappa non c'è ancora.**
*Principio: azione preliminare (10).*
Finché non ci sono i luoghi, la finitezza è **per fonte**: il rendimento decrescente si conta su quella specie, quel
manuale. Quando la mappa avrà i luoghi, la popolazione diventa un dato del luogo e la fonte si sposta lì. Il modello
della routine non cambia.

### La soluzione in pezzi

| Pezzo | Che cos'è | Nuovo o riusato |
|---|---|---|
| **Il modello di routine** | di un PG: nome, contesto, ciclo (gesti: abilità, bersaglio, fonte), durata di un giro, condizioni di stop | nuovo |
| **L'approvazione** | la prima volta il modello è una richiesta di decisione (D13) | riusato |
| **L'occorrenza** | un blocco sull'agenda del PG (da, a), una tantum o generata da un innesco ricorrente | nuovo, piccolo; la ricorrenza è riusata |
| **Il risolutore dei quanti** | ripete il gesto unico su uno stato di lavoro fino alla fine del blocco o a uno stop | nuovo, sopra pezzi riusati |
| **L'esito** | i giri, le risorse spese, gli usi contati, l'esperienza, il bottino, il progresso proposto | nuovo; una voce del calendario |
| **L'abitudine** | uno status con un grado, efficienza e apprendimento come modificatori | riusato (status, modificatori) |
| **La fonte con un tetto** | un manuale concede progresso fino a un grado, poi è finito | piccolo pezzo nuovo sulle concessioni |
| **La popolazione** | quanti esemplari di una specie, e il ritmo con cui tornano: per fonte, poi per luogo | contratto con la mappa |

### Due esempi

**«Ogni mattina studio il manuale di Vis per un'ora.»** Modello: contesto «studio», un giro = 1 ora, gesto = la
conoscenza di Vis con il manuale come fonte; ricorrente ogni giorno alle 7; stop «manuale finito». L'orologio passa la
mattina: un giro, un uso contato, un progresso **proposto** (ridotto dall'abitudine). Il Master accetta l'esito nella
plancia insieme agli altri. Quando la conoscenza arriva al tetto del manuale, la routine si ferma e lo dice.

**«Ogni giorno passo 4 ore a farmare lupi.»** Modello: contesto «caccia», un giro = un lupo (la durata la dà lo
scambio di colpi), stop «vita sotto il 40%», «MP finiti», «inventario pieno». Ogni giro: un esemplare di lupo al suo
livello, scambi di colpi con i dadi del server, esperienza al livello del PG di quel momento, bottino tirato, risorse
che restano spese. Dopo 4 ore: «11 lupi, 3 pelli, −420 HP, 1 avviso: fermato al nono giro del secondo giorno per vita
bassa». La zona ha sempre meno lupi; l'abitudine rende i giri più rapidi e meno istruttivi; chi sa che Kelvin caccia
lì ogni mattina può aspettarlo.

## 3. Sforzo

Stime in giorni come in [STIMA_REGNI.md](STIMA_REGNI.md), test compresi. **Dipende dal calendario**: passi 1 (le
date), 2 (la routine è una fonte del calendario), 3 (gli inneschi ricorrenti come eventi), 7 (il tempo pigro) e
8 (le sessioni, per il resoconto «dall'ultima sessione») dello [studio del calendario](STUDIO_CALENDARIO.md).

| Passo | Contenuto | Sforzo | Rischio |
|---|---|---|---|
| R-1 | Modello di routine, approvazione, occorrenze sull'agenda (revisione) | 1–1,5 g | basso |
| R-2 | Il risolutore dei quanti senza combattimento (studio, meditazione, lavoro): tempo, usi, progresso proposto, stop | 1,5–2 g | medio |
| R-3 | L'esito: voce del calendario, accettazione in blocco del Master, avvisi | 1–1,5 g | basso |
| R-4 | Il risolutore con combattimento: esemplari veri, scambi di colpi, esperienza e bottino al momento | 2–3 g | alto: è il motore senza scontro, va provato bene |
| R-5 | L'abitudine e la fonte con un tetto (il manuale che finisce) | 1,5–2 g | medio |
| R-6 | Interfaccia: impostare una routine nei tempi morti, l'agenda, il resoconto | 2–3 g | medio |
| (R-7) | La popolazione per luogo | 1–2 g | dipende dalla mappa |

**Senza combattimento (R-1, R-2, R-3, R-5, R-6): 7–10 giorni. Con il combattimento: 9–13. Con la popolazione: 10–15.**

## 4. Guadagno

- **Per il tavolo**: tolte le abitudini, la sessione resta per ciò che conta. Il Master non calcola più a mano «quattro
  ore di farm»: accetta un esito.
- **Per l'MMIRPG**: le routine sono ciò che fa vivere il mondo quando il giocatore non c'è; la finitezza e la
  prevedibilità creano conflitto fra giocatori (zone contese, agguati) senza regole scritte apposta.
- **Per l'LLM**: il resoconto è un insieme di fatti verificabili (giri, dadi, esperienza, bottino) da raccontare, non
  da inventare; le decisioni restano del Master finché lui non le cede. Una routine è anche il modo più naturale per
  un LLM di «giocare» per un giocatore assente: con i suoi modelli approvati e gli stessi limiti.
- **Per il codice**: il risolutore dei quanti è il gesto unico ripetuto, cioè la prova che il motore funziona senza
  schermata (headless core). Servirà anche ai PNG che vivono il loro tempo (D205) e alla simulazione del mondo.

## 5. Domande (risposte in §6)

1. **L'approvazione**: il Master approva un modello di routine la prima volta e poi si ripete da solo, o approva
   ogni esito, o le routine sono libere?
2. **Progresso ed esperienza dalle routine**: l'esperienza (che il programma sa calcolare) si applica da sola e il
   progresso delle abilità resta una proposta al Master (D66), o anche l'esperienza è una proposta?
3. **Il rendimento decrescente**: si conta sulla routine (lo stesso modello), sulla fonte (quel manuale, quella
   specie) o sull'attività (il contesto: tutto lo studio)?
4. **Il combattimento nelle routine**: si risolve a quanti in automatico (R-4), o per ora le routine sono solo
   attività senza scontro?
5. **La prevedibilità**: una routine è un fatto del PG che altri possono scoprire con la visione (D354), o resta
   privata?

## 6. Risposte dell'autore (04/12) — D381

1. **Il modello si approva una volta**; tempo, risorse, usi, esperienza e bottino si applicano da soli; il progresso
   delle abilità è una proposta che il Master accetta in blocco.
2. **Il rendimento decrescente si conta sulla fonte** (quel manuale, quella specie; poi quel luogo).
3. **Il combattimento si risolve a quanti** (R-4 entra nel piano).
4. **Una routine si può scoprire** con la visione (partenza nulla). Fatto: D717 (revisione 0179), incontrando chi la fa o con uno status che la mostra.

Il piano è quello del §3, con il combattimento: 9–13 giorni, dopo il nucleo del calendario.

## 7. Fatto

- **R-1 (04/12, D390, revisione 0094)**: il modello, l'approvazione (torna in approvazione solo ciò che rende), quando si
  fa (un innesco «routine»), i blocchi che si sovrappongono con la scelta di chi prevale, l'agenda. Regole in
  [REGOLE/routine.md](REGOLE/routine.md), scelte 5100–5105. Prossimo: R-2, il risolutore dei quanti senza combattimento.
- **R-2 (13/12, D541, revisione 0137)**: il risolutore dei quanti senza combattimento, dentro il recupero di chi è
  indietro. Un blocco si vive solo nel salto a forfait; i passi in ciclo con il gesto unico, il tempo nel contesto
  della routine, gli stop; il passo con una preda salta con un avviso; il resto del tempo è riposo; il progresso è una
  richiesta in cui il Master scrive i punti. Regole in [REGOLE/routine.md](REGOLE/routine.md), scelte 5823–5829.
  Prossimo: R-3 (l'esito) o R-4 (le prede).
- **R-6 (26/12)**: le schermate. La linguetta «Routine» del personaggio (elenco, modulo, quando si fa, chi prevale, i
  prossimi sette giorni) e la proposta letta e ritoccata dal Master. Scelte 6013–6018. Restano R-3, R-4 e R-5.
- **R-3 (27/12, D695, revisione 0165)**: l'esito di ogni blocco vissuto, nel calendario, letto per quanto si sa della routine. Scelte 6023–6025.
- **R-5, prima metà (27/12, D699, revisione 0167)**: il manuale che finisce. Scelte 6030–6032.
- **R-5, seconda metà (27/12, D702, revisione 0169)**: quanto si capisce di un libro e i punti proposti; il rendimento cala con ciò che il libro ha ancora da insegnare.
  Scelte 6039–6041.
- **Fatto (27/12, revisione 0170): le trappole nei libri e chi cade** (D703, D703-T). Un oggetto può fare qualcosa a chi lo studia, secondo
  il suo grado; chi cade resta a terra a quell'ora, il salto si ferma e il Master riceve un avviso. Scelte 6042–6048. Restano le trappole messe
  su una copia sola (D661) e R-4.
- **R-4 (27/12, revisione 0172): le prede** (D706, D707). I terreni di caccia, lo scontro a turni dentro il salto, la preda che fugge, quella migliore, e lo
  scontro che passa al tavolo com'era. Scelte 6053–6060. Restano i branchi e chi caccia insieme al PG.
- **R-4, seconda parte (27/12, revisione 0174): i branchi, i pet e i compagni** (D710, D711). Scelte 6066–6072. Restano l'ecosistema fra i terreni e il viaggio, con
  la mappa (D709, D710), e le trappole su una copia sola (D661).
- **Fatto (27/12, revisione 0176): le trappole su una copia sola** (D714, D714-T). Uno status sulla copia, un'abilità che agisce su un oggetto, chi se ne accorge, la copia
  nel passo. Scelte 6073–6078. Precisate da D715 (revisione 0177): su un oggetto uno status segue le regole di ogni status, anche in uno scontro. Restano le due cose che aspettano la mappa.

## 8. Le prede (R-4): domande per l'autore (27/12) — risposte in D706 e D707

Già deciso, e non si richiede: una preda alla volta, esemplare vero della sua specie al livello scritto nella routine, dadi del server,
EXP e bottino quando è sconfitta, risorse che restano spese (D381, D390); la preda usa le abilità della sua specie (D400, D546) e lascia ciò
che la specie concede (D170, D458); chi fugge non dà EXP (D506); chi cade resta a terra e il salto si ferma (D703).
I numeri qui sotto sono valori di partenza che il Master cambia (D26).

1. **Quanto passa fra una preda e l'altra?** Senza un tempo di ricerca, in quattro ore si farebbero centinaia di combattimenti.
   *Proposta:* lo scrive il passo («un lupo ogni 30 minuti») e il Master lo approva con la routine. Con la mappa lo dirà il luogo.
   *Pezzo:* la durata del passo, che c'è già, diventa obbligatoria anche con una preda.
2. **Che cosa fa la preda nel suo turno?** *Proposta:* fra le abilità pronte che può pagare usa quella che ferirebbe di più secondo la stima;
   se non ne ha, l'attacco base. *Alternativa:* a caso fra quelle pronte. *Pezzo:* nessuno nuovo.
3. **Che cosa fa il PG quando l'abilità del passo non è pronta o non può pagarla?** *Proposta:* l'attacco base. *Alternativa:* si ferma.
   *Pezzo:* nessuno nuovo.
4. **Una preda può fuggire?** Oggi «fugge al 30% della vita» è solo nella descrizione del Lupo di prateria. *Proposta:* la specie dice sotto
   quanta vita fugge; al suo turno se ne va, senza EXP né bottino. Vuoto = combatte fino alla fine. *Pezzo:* un campo nuovo sulla specie.
5. **«Fermati se…» a metà di un combattimento: il PG riesce ad andarsene?** *Proposta:* sì, sempre: la preda resta viva e non dà niente. Il
   rischio è il colpo che porta a zero prima che la condizione si guardi. *Alternativa:* la preda ha un ultimo colpo.
6. **Che cosa cala cacciando sempre la stessa specie, e quando torna?** D381 dice che si conta sulla specie e che cambiare preda ripristina.
   *Proposta:* cala l'EXP, non il bottino: ogni preda vinta in routine negli ultimi 30 giorni di gioco toglie il 10%, fino a un minimo del 10%. Una
   specie diversa parte piena; la prima torna piena solo con il tempo. Precisa D381, perché altrimenti basterebbe alternare due specie. Le
   prede vinte al tavolo danno EXP piena e non contano.

Fuori da R-4: i branchi, e il famiglio o i compagni che cacciano insieme al PG.

## 9. Le prede: tre punti da precisare (27/12) — chiusi da D707

L'autore ha approvato le tre proposte, con una correzione: il terreno di caccia non è un luogo, è il punto da cui nascono i mostri della zona.

1. **Il terreno di caccia.** *Proposta:* è un luogo del mondo, come quelli che ci sono già, con l'elenco di ciò che ci vive: la specie, da che livello a che
   livello, ogni quanto se ne trova una. La routine sceglie il luogo e la specie; livello e tempo vengono da lì (completa D390, che faceva
   scrivere il livello alla routine finché non c'era un luogo). *Pezzo:* un elenco nuovo sul luogo, e il luogo sul passo.
2. **«Si riprende dallo scontro a metà».** *Letta così:* il salto si ferma a quell'ora e lo scontro si apre al tavolo com'era, con la vita, gli status e
   le ricariche di tutti e due. *Altra lettura:* il PG riposa, e nel blocco dopo ritrova la stessa preda ferita.
3. **La preda migliore.** *Proposta:* stessa specie e stesso livello, una rarità in più, quindi statistiche ed EXP più alte. La probabilità cresce a ogni preda
   vinta di quella specie in quel terreno, e riparte da zero quando compare. Il salto si ferma e lo scontro si gioca al tavolo. *Alternativa:* la
   routine la combatte da sola come le altre. *Pezzo:* la rarità scritta sull'esemplare, oggi solo sulla specie.

## 10. I branchi e chi caccia insieme (27/12) — risposte in D710 e D711

Già deciso, e non si richiede: il terreno dice che cosa nasce e a che livello (D707); ogni preda ha le sue mosse e la sua soglia di fuga (D706); i pet in campo
sono quanti ne ammette la scheda, di partenza uno, e chiamarne uno costa l'azione bonus (D375); un pet a zero punti vita muore e resta legato (D375); chi non è un PG non ha
una frontiera (D470); ogni PG ha il suo presente (D468). I numeri sono valori di partenza che il Master cambia (D26).

1. **Quante prede insieme?** *Proposta:* lo dice il terreno, per ogni specie: da quante a quante («lupi, da 2 a 5»); vuoto = una. Ognuna ha il suo livello, le sue
   mosse, la sua fuga, la sua EXP e il suo bottino. *Alternativa:* anche branchi misti, come «quattro goblin e uno sciamano». *Pezzo:* due numeri sulla riga
   del terreno; per i misti serve un'entità nuova, il branco, con la sua composizione.
2. **Come combatte un pet nella routine?** *Proposta:* il giocatore lo sceglie nel passo di caccia; il PG lo chiama al primo turno con l'azione bonus, e il pet usa le mosse
   con le priorità della sua specie. *Pezzo:* i pet scelti sul passo.
3. **Che cosa succede se un pet o un compagno cade?** *Proposta:* chi resta finisce lo scontro, poi la routine si ferma e il Master riceve un avviso. Il pet è morto (D375).
   *Alternativa:* la caccia continua senza di lui.
4. **Chi può essere un compagno?** Un PNG del gruppo non ha problemi di tempo. Un altro PG ha il suo presente e il suo giocatore. *Proposta:* tutti e due. Per un altro PG
   serve il sì del suo giocatore; la caccia insieme si vive solo se i due sono alla stessa ora, e fa passare il tempo a tutti e due; altrimenti
   quel blocco il PG lo caccia da solo. *Alternativa:* per ora solo i PNG. *Pezzo:* i partecipanti di una routine, con la risposta di ciascuno.
5. **Come si divide ciò che si vince?** Al tavolo il Master sceglie fra EXP intera a ciascuno ed EXP divisa (D408); i pet non ne prendono da soli (D347). *Proposta:* in
   una routine l'EXP si divide fra i PG che combattono, se no cacciare in tanti rende sempre di più; il pet conta come il suo padrone; il bottino va a chi ha la routine.
   *Alternativa:* EXP intera a ciascuno. *Pezzo:* una regola del Master, «intera» o «divisa».

## 11. Le trappole su una copia sola (27/12) — chiuse da D714

Già deciso, e non si richiede: la trappola messa da qualcuno è uno status su quella copia, e la segue se passa di mano (D661, D703); uno status può concedere (D81);
una concessione può valere mentre si studia e guardare il grado di chi legge (D703); chi se ne accorge lo dice la visione (D354, D703); chi cade resta a terra e
decide il Master (D703). Quanto dura una trappola e se si consuma lo dice il suo status: non serve una regola.

1. **Come arriva dal libro a chi lo legge?** *Proposta:* lo status sta sul libro e non fa male al libro; ciò che **concede** va a chi studia, indossa o ha quella copia. Una
   sola regola, che vale anche per una spada maledetta. *Pezzi:* una copia può portare uno status; la concessione di uno status può dire «mentre lo si studia»,
   «indossato», «posseduto», come quella di un oggetto. L'usura (D661) resta fuori: si appoggerà allo stesso pezzo.
2. **Chi la mette?** *Proposta:* il Master a mano, e un personaggio con un'abilità che ha per bersaglio un oggetto che ha con sé. *Pezzo:* un bersaglio nuovo delle abilità,
   «un oggetto», nell'elenco chiuso di chi si può colpire. *Alternativa:* per ora solo il Master, e il giocatore lo racconta.
3. **Chi se ne accorge?** D372 dice che nessuna percezione scopre uno status nascosto: con quella regola una trappola nascosta la vedrebbe solo il Master.
   *Proposta:* per gli status sugli oggetti si confrontano la Lettura di chi ha in mano il libro e la Furtività di chi l'ha messa, com'era in quel momento: se la
   Lettura è pari o più alta, la vede prima di aprirlo. Se l'ha messa il Master a mano, scrive lui il numero, o niente per «non si vede». Precisa D372, che
   resta com'è per gli status sulle persone. *Alternativa:* si vede solo con un'abilità apposta. *Pezzo:* un numero sullo status, «quanto è nascosto».
4. **Quale copia si studia?** Oggi la routine dice «questo libro», non «questa copia». *Proposta:* il passo indica una copia che il personaggio ha; se la perde, la routine
   si ferma e dice perché. Un libro che non ha (una biblioteca, un prestito) si studia ancora come oggi, senza trappole di qualcuno. *Pezzo:* la copia sul passo.

