# Proposta 2 — Modificare più cose insieme

Dalla prima serata del tavolo simulato (07/12), soprattutto l'ordine 2 ad Alfred. Le risposte del Master sono in
**D495**; B, C e A sono fatti: sezione «Fatto il 07/12».

## Il problema

Il Master chiede una cosa sola, in una frase: «rendi non visibili tutti i regni tranne cinque». Il programma la fa
fare come sette cose separate.

- **Ordine 2:** ~55 passi, 0 errori, fatica 3 («ripetitivo»). Per ognuno dei sette regni: aprirlo dall'elenco,
  scegliere «Nascosto», scorrere fino al «Salva», salvare. In finestra stretta l'elenco e la scheda stanno uno sopra
  l'altra, e a ogni regno bisogna riscorrere.
- **Ordine 3:** lo stesso schema su undici PNG e cinque luoghi. Alfred segnala che «Salva» si trova solo scorrendo
  sotto i campi della carta.
- **Verifica 1:** creando un seggio non è comparso nessun segno, e Alfred ne ha creati due uguali.

Al tavolo il costo pesa doppio: mentre il Master clicca, i giocatori aspettano.

## Che cosa c'è già (verificato nel codice)

| Pezzo | Dove | Limite |
|---|---|---|
| Barra di salvataggio sempre visibile | `.png-barra` in `styles/png.css` (scheda «Nuovo» dei PNG): fissa in fondo, anche su telefono | Solo lì. Le schede dei regni hanno un «Salva» per sezione, in fondo ai campi. |
| Righe in blocco | `components/RigheInBlocco.tsx`: un campo «una per riga» che aggiunge le righe una alla volta, e si ferma alla prima che il server rifiuta | Usato solo per obiettivi delle missioni e ranghi. Crea, non modifica. |
| Import JSON del catalogo | `app/catalogo_json.py` (D355): prova a secco, poi tutto in una transazione | Per le voci del catalogo, non per l'accesso dei regni. È uno strumento da sviluppatore, non da tavolo. |
| Elenco dei regni con il loro accesso | Campagna > Regni > «Alla creazione» (`components/regni/AvvisiCombinazione.tsx`) | Mostra l'accesso di ogni regno, ma la nota dice «si cambia nella scheda del regno». Era il posto naturale per l'ordine 2. |
| Scelta di più elementi | La plancia sceglie più PG per il riposo del gruppo (`pages/Plancia.tsx`) | Solo lì. Nessun elenco del Master ha caselle per scegliere più righe. |

## I pezzi che mancano

Ogni pezzo vale per tutti gli elenchi del Master, non solo per i regni.

### A. Scegliere più righe e cambiare un campo per tutte
- **Il pezzo:** negli elenchi del Master, una casella per riga e «seleziona tutti». Con almeno una riga scelta compare
  una barra: «Cambia [campo] in [valore] per N righe».
- **I campi:** quelli che hanno un valore fra pochi (l'accesso di un regno, lo stato archiviato, il luogo di un PNG, il
  tipo di un possedimento, la rarità di un oggetto). Non i testi lunghi.
- **Vale per:** regni, possedimenti, PNG dell'archivio, voci del catalogo, membri di un'organizzazione.

### B. Il campo che si cambia spesso, direttamente nell'elenco
- **Il pezzo:** quando un elenco mostra un campo con pochi valori, quel campo si cambia nella riga, senza aprire la
  scheda.
- **Esempio dal tavolo:** in «Alla creazione» l'accesso di ogni regno diventa un menu nella sua riga. L'ordine 2 sarebbe
  stato sette scelte nella stessa pagina.
- È più semplice di A e copre il caso più frequente: pochi cambi, guardando l'elenco.

### C. Il «Salva» sempre visibile
- **Il pezzo:** la barra di `.png-barra` diventa un componente comune per ogni scheda lunga: fissa in fondo, con
  «modifiche non salvate» quando c'è qualcosa da salvare.
- Toglie lo scorrimento a ogni modifica e il rischio di uscire senza salvare.

### D. Un segno per ogni cosa creata o cambiata
- **Il pezzo:** ogni creazione e ogni modifica dice che cosa è successo («Seggio "Presidente del consiglio" creato») e
  mostra subito la riga nuova nell'elenco.
- Molte schede lo fanno già con un messaggio; il seggio della verifica 1 no. Va controllato schermata per schermata.

## Come sarebbe stato l'ordine 2

Stima, non misura:

| | Oggi | Con B | Con A |
|---|---|---|---|
| 7 regni nascosti | ~55 passi | ~8 passi (aprire «Alla creazione», 7 scelte) | ~10 passi (7 caselle, «Nascosto», conferma) |

Con C, ogni scheda lunga dell'ordine 3 risparmia lo scorrimento fino al «Salva»: Alfred lo ha fatto per 16 entità.

## Domande per te

Sono scelte di comportamento: le decidi tu.

1. **Un cambio in blocco che fallisce a metà (A):** tutto o niente (se una riga è rifiutata non cambia nessuna), oppure
   una alla volta fermandosi al primo errore, come fanno oggi le righe in blocco?
2. **La modifica nella riga (B):** si salva subito, o chiede conferma? Per l'accesso di un regno sbagliare costa poco;
   per altri campi forse no.
3. **La storia:** un cambio su sette regni lascia **un** evento («7 regni nascosti») o sette, uno per regno?
4. **Da dove cominciare:** B e C sono piccoli e si fanno subito; A è un componente nuovo per tutti gli elenchi. Partiamo
   da B e C e lasciamo A per dopo?

## Le risposte (D495)

1. Tutto o niente. 2. La modifica nella riga si salva subito. 3. Un evento solo nella storia. 4. Prima B e C, A dopo.

## Fatto il 07/12 (non ancora committato)

- **B.** In Campagna > Regni > «Alla creazione» l'accesso di ogni regno è un menu nella sua riga: si salva alla scelta
  e lo dice («Frostland: Consigliato»). Provato sul tavolo, poi riportato ad «Aperto».
- **C.** `components/BarraSalva.tsx` (stile `.barra-salva` in `styles/base.css`): la riga dei pulsanti resta fissa in
  fondo mentre si scorre la scheda, e dice «Modifiche non salvate» (bordo dorato) quando i campi differiscono da ciò che
  è salvato. Usata nella scheda del regno (Identità e «Alla creazione»), del possedimento e dell'organizzazione.
  Provato su Frostland. La barra dei PNG («Nuovo») resta la sua, uguale nell'aspetto.
- **A.** `components/SceltaMultipla.tsx`: una casella per riga, «tutti» in testa, e con almeno una riga scelta la
  barra «N righe scelte · Cambia [campo] in [valore] · Applica a N». Negli elenchi dei regni («Alla creazione»:
  accesso, archivio) e dei possedimenti (tipo, dentro). Il server cambia tutto o niente e lascia un evento solo
  (`PATCH /api/regni/in-blocco`, `/api/regni/possedimenti/in-blocco`; test `backend/tests/test_in_blocco.py`).
  Provato: Mysteria e Qadesh «Consigliato» e poi di nuovo «Aperto»; nella Storia due righe, «2 regni: accesso …».
  L'ordine 2 ora sono ~10 passi.
- **A negli altri elenchi** (`backend/app/in_blocco.py`, stessi test): le voci del catalogo si archiviano o si
  riportano (ogni pagina del catalogo, tranne calendari e gruppi); i PNG dell'archivio cambiano luogo (scritto, con i
  luoghi già usati come suggerimenti) o fiducia; i membri di un'organizzazione cambiano rango. Provato sul tavolo:
  Alborn e Benjamin «Buono» e di nuovo «Neutrale»; Forza e KI insieme rifiutate («la statistica di sistema STR non si
  archivia»), KI da sola archiviata e riportata. Sui membri del Consiglio ho visto la barra ma non ho applicato.
- **D.** Nella scheda di un'organizzazione «+ Seggio» non diceva niente e il seggio non compariva da nessuna parte
  (per questo Alfred ne aveva creati due): ora c'è il messaggio, e la sezione «Seggi» li elenca con chi siede, il
  rango che li dà e «✕» per toglierli. Anche ranghi (creato, salvato, eliminato) e membri (rango, uscita) ora lo dicono.
  Poi il controllo schermata per schermata: senza segno erano le rinomine nella riga di domini divini, contesti,
  categorie delle skill e tipi di legame, la rettifica della reputazione e le scale, le fasce del backlash, «Correggi»
  e «Dai EXP» dei famigli, e gli spostamenti di oggetti (il messaggio usciva solo con eventi o note). Tutti ora dicono
  che cosa è successo. Provato: seggio creato e tolto nel Consiglio; contesto rinominato e riportato com'era.
  Restano lievi: «+ Crea» da un menu non dice che la voce nasce da completare (lo fa già Devozioni), e un'aggiunta in
  un elenco che scorre può finire fuori vista.
- **Correzione ad A:** archiviare un'organizzazione dal catalogo in blocco passa ora dalla sua regola (riallinea
  l'esclusiva dei membri e gli status mantenuti), come archiviarla da sola. Test in `test_in_blocco.py`.
- **Anche dalla scheda del regno** (Campagna > Regni, «Archivia»; `regni.modifica`): l'archivio passa dalle regole
  dell'organizzazione. Prima un party archiviato da lì non si scioglieva (i membri restavano legati all'esclusiva).
  Test con controprova: con il codice di prima fallisce.

## Cautele

- La misura viene da una sola serata e da un assistente che è un modello: Alfred è più lento di un Master umano a
  scorrere, ma non sbaglia per stanchezza.
- Nell'ordine 2 la finestra del pannello era stretta: lo scorrimento pesa meno su uno schermo largo, ma il problema
  dei sette salvataggi resta.
- Il rapporto del Supervisor non è ancora stato fatto.
