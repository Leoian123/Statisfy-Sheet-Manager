# Proposta 1 — Creare in blocco ciò che si racconta insieme

Dalla prima serata del tavolo simulato (07/12), ordine 3 ad Alfred: Alba Chiara con il suo villaggio. Una proposta da
discutere: niente è deciso né scritto nel programma.

## Il problema

Il Master racconta un villaggio in un paragrafo: undici persone, quattro famiglie, un consiglio, una torre. Alfred ha
impiegato **~400 azioni e 18 minuti** a portarlo nel programma, con fatica 4. Il tempo è andato quasi tutto in due cose:

- **undici PNG creati uno alla volta**, con almeno 10 passi ciascuno (preset, ritocchi, nome, livello, salva, promuovi,
  campi da riscrivere);
- **ciò che non aveva un posto** finito nel testo libero: le famiglie, il mezzelfo, chi governa il villaggio, le
  inimicizie fra famiglie.

## Che cosa c'è già (verificato nel codice e nell'interfaccia)

Alfred ha dato per mancanti tre pezzi che il **backend** ha già. Rifatta la prova dall'interfaccia (verifica n. 1, 07/12,
in `alfred.md`), il quadro è questo:

| Pezzo | Backend | Interfaccia | Che cosa manca |
|---|---|---|---|
| Un organo che governa un luogo | **Sì.** Un'organizzazione (anche un'associazione) ha seggi; un possedimento può avere come amministratore un seggio (`Possedimento.amm_seggio_id`, `Seggio.regno_id`). | **A metà.** Il seggio «Presidente del consiglio» si crea in fondo alla scheda del Consiglio e si lega al rango «Presidente». Ma il menu «Amministratore» di Alba Chiara offre **solo i seggi dei regni** (`tuttiSeggi` in `components/regni/Comuni.tsx` legge `d.regni`): il seggio del Consiglio non c'è. | Il menu dell'amministratore con i seggi di **ogni** organizzazione. Poi: un riscontro quando nasce un seggio (Alfred ne ha creati due uguali), l'elenco dei seggi di un'organizzazione con chi li occupa, e un modo di toglierli (la rotta `DELETE /api/regni/seggi/{id}` c'è, il pulsante no). |
| Molti PNG insieme | **Sì.** Le comparse: fino a 30 PNG con **ruoli** scelti (`ComparseIn.ruoli`). | **Senza ruoli né nomi.** La scheda «Comparse» ha solo zona, regno, insediamento e quante. | Il campo dei ruoli nella scheda (il backend li accetta già) e quello dei nomi (pezzo B). |
| Inimicizia fra due casati | Le relazioni fra organizzazioni esistono per i regni (`app/regni.py`). | **No.** I Legami offrono solo PG e PNG; la scheda di un'organizzazione ha membri, ranghi e requisiti, nessuna relazione. | Pezzo E. |

Quindi i rilievi «nascosto» sono due **difetti di accessibilità** (fascia 1), con poco lavoro ciascuno: i seggi delle
organizzazioni nel menu dell'amministratore e i ruoli nella scheda delle comparse.

**Corretti il 07/12** (commit `cd44875`):
- `GET /api/regni/seggi` dà i seggi di ogni organizzazione; i menu dei regni (`tuttiSeggi`) li leggono da lì. Provato
  sul tavolo: Alba Chiara ha come amministratore «Presidente del consiglio (Consiglio di Alba Chiara)». Test:
  `backend/tests/test_tavolo_seggi_organizzazioni.py`.
- La scheda «Comparse» ha il campo **Ruoli**: le comparse pescano il ruolo fra quelli scelti (vuoto = i soliti).
  Provato: con contadino e guardia escono solo contadini e guardie.
- Anche gli altri attriti del seggio sono corretti (con il pezzo D della proposta 2): quando nasce lo dice, e la
  scheda dell'organizzazione elenca i seggi con chi siede, il rango che li dà e «✕» per toglierli.
- Restano i nomi già decisi nelle comparse (pezzo B).

## I pezzi che mancano davvero

Ogni pezzo vale per tutti i casi in cui serve, non solo per Alba Chiara.

### A. Membri senza nome in un'organizzazione
Una famiglia di 7 persone di cui il Master conosce solo il capofamiglia. Oggi un membro è un PG, un PNG o una creatura:
chi non ha nome non entra.
- **Il pezzo:** in un rango, un **numero di membri senza scheda** («+3 figli», «+2 garzoni»), accanto ai membri veri.
  Quando uno di loro serve in scena, si **promuove** a PNG e prende il suo posto nel rango.
- **Vale anche per:** un consiglio con assessori senza nome, una banda di briganti, l'equipaggio di una nave, la
  guarnigione di una torre.

### B. Molti PNG da un elenco con i nomi dati
Le comparse inventano i nomi; il Master li ha già detti.
- **Il pezzo:** le comparse accettano un **elenco di righe** (nome · ruolo · razza · livello, ogni colonna
  facoltativa): ciò che è scritto vale, il resto lo pesca il generatore come oggi. Un salvataggio per tutto l'elenco.
- **Correzioni che il tavolo ha mostrato:**
  - il **livello proposto** segue il ruolo e il luogo (oggi un fabbro di villaggio usciva a Lv 34 e un carraio a Lv 4);
  - **«Nuovo» parte pulito**, invece di ricordare ruolo, razza ed età del PNG precedente.

### C. Il luogo del PNG come entità
`Npc.place` è un testo: «Alba Chiara, Il Gallo Storto». Il villaggio però è un possedimento con il suo id.
- **Il pezzo:** il PNG sta in un **possedimento** (per id), come tutto il resto. Allora «chi vive ad Alba Chiara» è una
  domanda che il programma sa rispondere, e la locanda sa chi è la sua locandiera.
- È la regola «entità, non stringhe» applicata a un campo rimasto indietro.

### D. Una razza fatta di più origini
Albert è mezzelfo; oggi è «Elfo» più una nota di testo (`Npc.razza_id` è una sola).
- **Il pezzo:** una razza può **comporsi di altre razze**, e prende da loro ciò che concedono. Il Master crea
  «Mezzelfo» una volta, da Umano ed Elfo, invece di scriverne i numeri a mano.
- Alternativa: un PNG con **più razze**. È più libera, ma sposta la scelta su ogni scheda.

### E. Legami fra organizzazioni e luoghi
I nodi di un legame oggi sono PG, PNG e persone scritte a mano (`legami.da/a`: `pg:`, `png:`, `per:`). Le frecce
che Alfred ha proposto per far vivere il villaggio legano anche **casati** («Tolliver ↔ Ostri, ostile») e
**luoghi** («la torre fuori dai registri del Barone»).
- **Il pezzo:** fra i nodi di un legame anche le **organizzazioni** e i **possedimenti**. Se la voce «relazioni fra
  organizzazioni» (tabella sopra) basta per i casati, resta solo il luogo.

## Come sarebbe stato l'ordine 3

Stima, non misura:

| Passo | Oggi | Con A–E |
|---|---|---|
| 11 PNG con nomi dati | 11 × ~10 passi + correzioni | un elenco di 11 righe, un salvataggio |
| 4 famiglie | 4 casati + 4 capifamiglia; la famiglia scritta nel testo | 4 casati, ognuno con il capofamiglia e «+N» per rango |
| Consiglio che governa | testo nella descrizione | organizzazione con seggi; il villaggio amministrato dal seggio (backend pronto, manca il seggio nel menu) |
| Albert mezzelfo | «Elfo» + nota | razza «Mezzelfo» composta |
| Rapporti del villaggio | proposti a parole | legami anche fra casati e luoghi |

Ordine di grandezza: da ~400 azioni a meno di 100.

## Le risposte (D496, 07/12)

1. **Membri senza nome:** decide il Master. Con i legami in mente, un segnaposto come nodo del legame, convertito in
   PNG prima di presentarlo; con un nome e un'idea della parentela, il nome come segnaposto.
2. **Razza mista:** una razza a sé, senza ereditarietà per ora (il pezzo D non si costruisce).
3. **Luogo del PNG:** possedimento per id, facoltativo.
4. **Elenco di PNG:** il paragrafo raccontato, con un passaggio intermedio: niente LLM nel programma per ora, ma
   strumenti strutturati che l'assistente (subagent) usa adesso e un LLM userà domani.
5. **Parentele:** un tipo di legame.

## Fatto il 07/12 (non ancora committato)

- **C, il luogo come entità.** Un PNG sta in un possedimento per id, se il Master vuole (revisione 0115). Nella scheda
  dell'archivio c'è «Vive a»; in blocco si sceglie «vive a» per più PNG; la scheda del possedimento elenca «Ci
  vivono». Provato sul tavolo: Alborn nella Fucina di Alborn, poi di nuovo senza possedimento.
- **E, legami con organizzazioni e possedimenti.** La mappa ha due nodi nuovi, organizzazione (regni compresi) e
  possedimento: «Tolliver ↔ Ostri, ostile» e «la torre fuori dai registri del Barone» ora si scrivono. Il giocatore li
  vede solo se il Master gli mostra un legame; un regno nascosto che non conosce resta «????».
- **A, membri senza nome.** Come hai risposto, il segnaposto: una persona scritta dal Master nella mappa, che diventa
  PNG quando serve. C'era già; ora può anche essere creata in blocco.
- **B, molti PNG.** PNG › «In blocco»: si incolla una richiesta con PNG (nome, ruolo, età, razza, luogo, livello,
  possedimento), segnaposto, legami e membri; «Prova» controlla tutto senza salvare, «Crea» salva tutto o niente. Il
  «Vocabolario» dice i valori ammessi e le chiavi di chi c'è già. La richiesta la scrive l'assistente dal paragrafo
  raccontato; domani la scriverà un modello nel programma, con la stessa forma.
- **Correzioni di B.** «Nuovo» ora parte pulito (resta solo il luogo). Il livello proposto **non** l'ho cambiato: segue
  già ruolo e luogo, ma dai preset, che dicono fabbro di villaggio 30–65 (Bram Ferraguto, Lv 61). È un dato di gioco:
  se lo vuoi più basso si riscrive la fascia nel preset. Il «carraio» non è un ruolo e usciva come cittadino.
- **D, razza mista:** non costruita, come hai deciso.

## Domande per te (risposte sopra)

Sono scelte di modello: le decidi tu.

1. **Membri senza nome (A):** un numero per rango («+3 figli»), oppure PNG «segnaposto» con solo il ruolo, che
   esistono come schede vuote?
2. **Razza composta (D):** una razza fatta di altre razze, oppure più razze sul PNG? E un mezzelfo prende tutto da
   entrambe, o metà di ciascuna, o lo decide chi scrive la razza?
3. **Luogo del PNG (C):** ogni PNG deve stare in un possedimento, o il luogo resta facoltativo (un viandante)?
4. **Elenco di PNG (B):** basta l'elenco a righe con le colonne, o vuoi scrivere il paragrafo come lo racconti e far
   estrarre i nomi? La seconda strada vuole un LLM, e lo abbiamo rimandato a quando dici tu.
5. **Parentele:** «figlio di», «moglie di». Sono un rango del casato, un tipo di legame, o un pezzo a sé?

## Fuori da questa proposta

Alfred ha segnato anche: la posizione strutturata («sulla collina»), bestiame e risorse come numeri, il mercato, la
decima e la corvée come eventi ricorrenti. Esistono pezzi vicini (le misure dei possedimenti, la posizione su un
piano, gli eventi con partecipanti di D474) da verificare prima di proporre qualcosa: vanno in un'altra scheda.

## Cautele

- Una sola serata, e Alfred è un modello: ha scritto un indirizzo a mano contro la sua regola, e la lentezza degli
  schermi può essere il pannello del browser in secondo piano.
- Il rapporto del Supervisor non è ancora stato fatto: separerà «nascosto» da «manca» su tutta la partita.
