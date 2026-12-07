# Resoconti di Alfred — Prima serata

**Ordine n. 1**: generare un link d'invito per il nuovo giocatore.

**Fatto**: l'Invito #1 esiste nel programma, in Campagna > Amministrazione > sezione «Inviti». Creato il 07/12/2026 alle 12:28:46 dal Master del tavolo, scade il 14/12/2026 alle 12:28:46, vale per un solo account.

Link per intero, da passare al giocatore:

http://localhost:5188/invito/<token oscurato>

Avvertenza sull'indirizzo: il programma ha scritto la porta 5188, che è quella del frontend del Master. Steve sta sulla 5187. Se il link va aperto nella scheda di Steve, la porta va cambiata in 5187 (guasto del banco, non del prodotto). Il segreto si vede una sola volta: l'ho copiato dallo schermo e non ho cliccato «Fatto», quindi è ancora visibile.

**Dati**
| campo | valore | fonte |
|---|---|---|
| Nome mostrato suggerito | vuoto | supposto: l'ordine non lo dà, il campo è facoltativo |
| Scade dopo (giorni) | 7 | già nel programma (valore predefinito) |

**Percorso**: 7 passi, 0 errori.
1. Tab Campagna, dalla plancia.
2. Scheda «Amministrazione».
3. Pulsante «Invita un giocatore».
4. Lasciati i campi com'erano.
5. «Crea il link».
6. Lettura del link a schermo.
Prima di questi ho cercato «invit» due volte con la funzione di ricerca nella pagina e una volta nel manuale. La ricerca nella plancia e nella pagina Campagna non ha trovato nulla.

**Attriti**: la funzione non si trova dalla plancia né dalla pagina Campagna. È sotto Campagna > Amministrazione, in una scheda tagliata a destra («Amministrazione» è in parte fuori schermo su telefono). Sono arrivato solo perché ho provato le schede una per una. Il link mostra la porta del frontend da cui il Master l'ha creato, il che al tavolo ha creato la confusione di cui sopra.

**Mancava**: niente. Sarebbe utile un modo per scegliere o correggere l'indirizzo base del link.

**Domande al Master**: nessuna.

**Fatica**: 2, perché la creazione è immediata, ma la funzione è nascosta.

**Ordine n. 2**: rendere non visibili tutti i regni tranne Valeria, Mysteria, Frostland, Qadesh e Valheim.

**Fatto**: sì. Sette regni sono ora «Nascosto»: Abyssos, Accademia di Traysimos, Boudicca, Eldermoor, Impero Celeste, Libertaria, Raijin. Valeria, Mysteria, Frostland, Qadesh e Valheim sono rimasti «Aperto» e non li ho toccati. Verificato in Campagna > Regni > scheda «Alla creazione», che ora dice «5 scegliibili». Il programma spiega che un regno nascosto compare come un posto «????» e non si può scegliere. Quindi Steve non vedrà più i nomi dei sette, ma vedrà ancora sette caselle «????». Quanto alla scheda di Steve (tab-2), non l'ho aperta e non so se si aggiorni da sola: potrebbe servire ricaricare il riepilogo.

**Dati**
| campo | valore | fonte |
|---|---|---|
| Accesso dei 7 regni | Nascosto | narrato: «rendere non visibili» |
| Accesso dei 5 regni | Aperto (invariato) | narrato: «tutto tranne…» |
| Motivo | vuoto | già nel programma: serve solo per i regni chiusi |
| Carta del regno (stile, icona, colore, frase, «adatto a») | non toccata | supposto: l'ordine non la riguarda |

**Percorso**: circa 55 passi, 0 errori. Per ognuno dei sette regni: apertura dall'elenco, scelta di «Nascosto» nel campo Accesso, scorrimento fino al Salva, clic su «Salva». Poi un controllo finale.

**Attriti**
- Non esiste un modo per cambiare l'accesso a più regni insieme, quindi sono sette salvataggi uno per uno.
- Il pulsante «Salva» si trova solo dopo aver scorso la scheda, sotto i campi della carta.
- Su finestra stretta l'elenco dei regni e la scheda stanno uno sopra l'altra, e a ogni regno scelto bisogna riscorrere.
- Se «non visibili» voleva dire «spariti del tutto», non era la stessa cosa: «Nascosto» lascia comunque la casella «????».

**Mancava**: niente di bloccante. Un interruttore «invisibile del tutto» (senza casella «????») sarebbe stato più vicino alla frase del Master, ma è un'interpretazione mia.

**Domande al Master**: le caselle «????» vanno bene, o volevi che sparissero del tutto? Se vanno bene, fine. Altrimenti il programma oggi non lo permette.

**Fatica**: 3, perché il lavoro è stato ripetitivo.

**Risposta del Master (13:33):** «va bene il ???? non ti preoccupare». Ordine chiuso.

**Ordine n. 3**: creare Albachiara sotto Valeria se non esiste, con piazza, fabbro Alborn, locandiera Marta, carraio Benjamin, 4 famiglie di pastori, consiglio (Conan, Elena, Riddic, Lorgar) e la torre del mago Albert. In più, una proposta sui rapporti.

## Fatto

**Il villaggio esisteva già.** «Alba Chiara», Villaggio, titolare Valeria, in Campagna > Regni > Possedimenti. Non l'ho ricreato: ho solo riscritto la sua descrizione (sostituisce «Un villaggio di Valeria.»).

**Creato nel programma** (tutto verificato dopo il salvataggio):

- **PNG** in Mondo > PNG > Archivio, tutti umani, luogo Alba Chiara. Sono 11 nuovi:

| Nome | Ruolo | Livello | Stato |
|---|---|---|---|
| Alborn | Fabbro | 34 | scheda completa |
| Benjamin | cittadino, carraio | 20 | scheda completa |
| Conan | Guardia, ufficiale della Guardia di Valeria | 55 | scheda completa |
| Elena | cittadina anziana, saggia | 35 | scheda completa |
| Riddic | cittadino, amministratore del raccolto | 28 | scheda completa |
| Lorgar | cittadino, amministratore delle infrastrutture | 26 | scheda completa |
| Albert | mago, mezzelfo (vedi Mancava) | 85 | scheda completa |
| Torben, Mara, Gareth, Odo | capifamiglia dei pastori (contadini) | 18 / 15 / 14 / 12 | solo scheda |

  Per i 7 completi ho scritto Origine, Relazioni, Obiettivo a lungo termine e Segreti (solo Master). Per Alborn anche i Ganci per le quest. Per Benjamin solo Relazioni e Obiettivo. Sono i campi che il programma lascia vuoti da riscrivere sulla persona; gli altri campi sono quelli pescati dai preset.
- **Marta la Locandiera esisteva già** (Lv 12, umana, «Alba Chiara, Il Gallo Storto», segreto sul contrabbando). L'ho riusata e non l'ho toccata.
- **Organizzazioni** (Campagna > Organizzazioni):
  - «Consiglio di Alba Chiara» (tipo Associazione), con 4 ranghi e 4 membri: Conan presidente, Elena saggia del villaggio, Riddic amministratore del raccolto, Lorgar amministratore delle infrastrutture.
  - 4 Casati (tipo che esisteva già, vuoto): «Casato Brannoch (pastori)», «Casato Ostri (pastori)», «Casato Tolliver (pastori)», «Casato Fenn (pastori)». Ognuno ha come membro il capofamiglia (Torben, Mara, Gareth, Odo). La composizione di ogni famiglia sta nella descrizione del casato.
- **Possedimenti** (tipo Zona di interesse, dentro Alba Chiara; il titolare è la persona):
  - «Piazza centrale di Alba Chiara», titolare Valeria.
  - «Il Gallo Storto (locanda)», titolare Marta.
  - «Fucina di Alborn», titolare Alborn.
  - «Bottega del carraio», titolare Benjamin.
  - «Torre di Albert», tipo Torre, titolare Albert.

## Dati

| campo | valore | fonte |
|---|---|---|
| Nomi, ruoli, razza umana, mezzelfo per Albert, struttura del consiglio | come sopra | narrato |
| Livelli | 12–85, vedi tabella | supposto: Conan e Albert più alti, i contadini bassi; Marta è Lv 12 |
| Età, tratti, voce | pescati dai preset | già nel programma (non scelti da me, es. Alborn «burbero, rigido», 43 anni; Benjamin 22 anni) |
| Composizione delle 4 famiglie | Brannoch 7 persone, Ostri 5, Tolliver 7, Fenn 8 circa (nomi e attività nelle descrizioni) | supposto |
| Segreti (Riddic tiene parte del grano, Lorgar lavori fatti firmare e mai fatti, Albert da decidere, Conan sa di Marta) | nei campi Segreti dei PNG | supposto, da confermare |
| Origine di Albert (padre umano, madre elfa), Elena sa perché Albert si è ritirato | nei campi dei PNG | supposto |
| Ranghi del consiglio tutti a «Ordine 0» | non ordinati per importanza | supposto, vedi Domande |
| Tipo dei luoghi «Zona di interesse» | per piazza, locanda, fucina, bottega | supposto |
| Abitanti di Alba Chiara | 2000 (già scritto, non toccato) | già nel programma |

## Proposta dei rapporti (solo proposta, non scritta nel programma)

Il villaggio ha tre livelli di dipendenza, e ognuno vale una freccia o un'istituzione.

1. **Potere**: l'ufficiale Conan (Valeria, quindi il re) e i due amministratori (Barone assente). Riddic e Lorgar si spiano a vicenda perché ognuno vuole le braccia per il proprio compito (campi contro strade e mulino). Conan è il contrappeso: è l'unico che risponde al re e non al Barone.
2. **Voce del villaggio**: Elena. È il tribunale informale: porta le liti dei pastori prima che arrivino a Conan, e ha il potere di dire a Riddic e Lorgar che le corvée in pieno raccolto affamano l'inverno.
3. **Il ciclo del lavoro**, che rende il villaggio credibile perché ha bisogno di fuori:
   - I pastori producono lana, latte, formaggio, muli.
   - Benjamin carica sul carro e porta a Lumengarde, e riporta ferro, sale e stoffe.
   - Alborn ha bisogno di quel ferro per attrezzi, ferri e armi della guardia, e fa credito ai pastori fino alla tosatura. Se il carro non arriva, la fucina si ferma e salta tutto.
   - Marta ospita i carrettieri, compra formaggio dagli Ostri, rivende, sa tutto e paga i contrabbandieri (già scritto): il suo segreto la lega a Conan, che finge di non vedere.
   - Riddic prende la decima in grano e lana. Lorgar chiede ai Fenn i muli e ai Tolliver le braccia per la corvée. I Tolliver sono in debito con Alborn e si offrono a Riddic e Lorgar.
4. **Tensioni con cui far giocare**:
   - Ostri contro Tolliver per un pascolo.
   - Il debito dei Tolliver col fabbro.
   - Riddic e Lorgar che falsificano i registri per il Barone.
   - La torre di Albert fuori dai registri del Barone: nessuno sa se paga decima, e Conan non osa disturbare.
   - Elena sa perché Albert è lì e tace.
   - Il carro in ritardo, quindi niente ferro e niente voci da fuori.

**Come scriverlo nel programma.** Nel menu Mondo c'è «Legami» (frecce tipate Positivo/Neutro/Teso/Ostile con una nota, nascondibili ai giocatori, con segreto). Li metterei lì: Alborn↔Benjamin positivo con nota, Riddic↔Lorgar teso, Tolliver↔Ostri ostile, Elena↔Albert segreto, Marta↔Conan segreto, Gareth→Alborn debito. Non li ho creati perché l'ordine era solo di proporre. Se vuoi che li scriva, dimmelo.

## Percorso

Circa 400 azioni, 2 errori:
- Ho scritto a mano un indirizzo per sbaglio (`/master/mondo`): «PAGINA NON TROVATA / Questa sezione non esiste.» Poi ho usato la barra in basso.
- Un clic su un riquadro era finito sul possedimento vicino e ho dovuto riaprire la scheda giusta.

In breve:
1. Esplorazione di Mondo, Catalogo, Campagna, Regni, Possedimenti (cercando se Alba Chiara esisteva).
2. 11 PNG, uno alla volta, nel formato «strati del preset → ritocchi → nome/livello/genere → Salva → Promuovi a scheda completa → riscrivi i campi».
3. 1 Consiglio con 4 ranghi e 4 membri.
4. 4 Casati con membro.
5. 5 possedimenti.
6. Riscrittura della descrizione di Alba Chiara.

## Attriti

- **PNG da creare uno a uno**, con almeno 10 passi ciascuno. Per 4 famiglie serve un modo di fare «famiglia con N membri». Per 11 persone ho impiegato la maggior parte del lavoro.
- **Gli schermi si aggiornano in ritardo** (decine di secondi dopo l'azione): più volte lo screenshot mostrava una pagina vecchia. Ho dovuto verificare tutto a testo.
- **«Nuovo» ricorda lo stato dell'ultimo PNG** (ruolo, razza ed età dell'ultimo restano scelti). Mi ha fatto quasi creare un Contadino elfo; l'ho corretto.
- **Il ritocco «mezzelfo»** è solo testo libero: l'unica razza vicina è «Elfo».
- **Il livello pescato non è sensato**: Benjamin usciva a Lv 4–5, Alborn a Lv 34; ho fissato io i livelli con «livello N».
- **Due archivi PNG distinti**: Marta, Orsino e Teodoro compaiono in Campagna > «Archivio PNG» (3) ma non in Mondo > PNG > Archivio, che mostra solo i miei 11. Non so se Marta e i miei PNG siano la stessa tabella; nel selettore dei membri compaiono tutti insieme (npc:1…14), quindi sì per i legami. Nel nuovo wizard, però, non esiste un modo di trovare Marta.
- **Il Consiglio aveva tipo «Associazione»**: non esiste «Consiglio» (Eldermoor, Mysteria e Valheim hanno il governo «Consiglio» come forma di governo del regno, ma qui non è riusabile).

## Mancava

1. **Razza «Mezzelfo»**: l'elenco razze del PNG non ha mezzelfi (né il genere di razza mista). Serve una razza «Mezzelfo» o un modo di dichiarare due razze/origini. Albert è ora «Elfo» più un ritocco testuale.
2. **Famiglia come entità**: il Casato esiste ma è solo un'organizzazione. Mancano membri senza nome (il «+3 figli»), vincoli di parentela (marito, figlio) e un ruolo con la sua attività (pastore di capre). Ho scritto la composizione nel testo e creato solo il capofamiglia.
3. **Chi governa un luogo**: «Amministratore» di un possedimento è una sola persona, ma Alba Chiara è governata da un organo (il consiglio) e non ha un posto per collegarlo. Il consiglio non è collegabile a un possedimento. Ho scritto il legame solo nel testo.
4. **Posizione sulla mappa**: nessun luogo ha coordinate/area su Alba Chiara (solo «piano» e x,y). Non ho messo la torre «sulla collina» in modo strutturato, né le strade.
5. **Bestiame e risorse**: pecore, capre, muli, grano, ferro non hanno dove stare come numeri (c'è «Numeri» ma generico). L'ecosistema economico (il ciclo ferro-lana-formaggio-grano) è tutto testo.
6. **Il giorno di mercato, le decime e le corvée**: nessun posto per scrivere eventi ricorrenti del villaggio con i partecipanti.

## Domande al Master

1. I segreti che ho inventato (Riddic che trattiene grano, Lorgar che firma lavori mai fatti, Conan che sa di Marta, Elena che sa il motivo di Albert) vanno bene, o li riscrivi? Ho lasciato quello di Albert aperto: «da decidere».
2. L'ordine dei ranghi del consiglio: Presidente sopra, gli altri alla pari? Oggi sono tutti a «ordine 0», cioè senza gerarchia.
3. Il numero di abitanti di Alba Chiara (2000, scritto prima) è giusto per un villaggio di contadini, o lo vuoi di meno? Con 4 famiglie di pastori + il resto sembra grande.
4. Vuoi che io scriva i legami proposti in Mondo > Legami?

## Fatica

4. Tanto per la mole (11 PNG a mano, schermi lenti), poco per la difficoltà di ogni singolo passo. I pezzi mancanti sono chiari: famiglia, razza mista, consiglio che governa un luogo.

## Verifica n. 1 (fuori partita, 07/12, chiesta dal Master; Alfred in una sessione nuova)

**Punto 1 – Il consiglio e l'amministratore di Alba Chiara: raggiunto solo a metà (seggio sì, amministratore no).** Il seggio «Presidente del consiglio» esiste ed è legato al rango «Presidente» (Conan lo occupa tramite il rango). Il seggio non compare fra gli amministratori di «Alba Chiara» (14 PNG, 6 PG, 24 seggi dei regni). Creato un seggio doppio per sbaglio (id 31 e 32; il 32 è orfano, non c'è modo di cancellarlo). ~40 passi. Attriti: niente «Apri in Regni» sul Consiglio; nessun riscontro alla creazione del seggio; l'occupante del seggio non si vede; nessuna cancellazione; indirizzo scritto a mano due volte per ricaricare. Mancava: elenco dei seggi dell'organizzazione con occupanti e cancellazione; seggi di ogni organizzazione nel menu «Amministratore».

**Punto 2 – Inimicizia Tolliver/Ostri: non raggiunto.** Mondo > Legami offre solo 6 PG e 14 PNG; la scheda dell'organizzazione ha solo membri, ranghi e requisiti; la vista «Reputazione» non si è caricata. ~8 passi. Mancava: un legame tipato fra organizzazioni.

**Punto 3 – Comparse: raggiunto, ma senza nomi né ruoli.** Campi: Zona, Regno, Insediamento, Quante; tasto «Genera». ~5 passi. Mancava: ruoli e nomi già decisi.

**Fatica**: 4. **Domanda al Master**: eliminare il seggio doppio (id 32)?

**Seggio doppio (07/12):** il Master ha chiesto di toglierlo; eliminato il seggio 32 con `DELETE /api/regni/seggi/32` (dal regista, non dall'interfaccia, che non ha il pulsante). Resta il 31, legato al rango «Presidente» e amministratore di Alba Chiara.
