# Studio: inserire i dati del mondo (02/12)

Richiesta dell'autore: «inizia anche a curare la parte di insert dei dati ottimizzando i processi di creazione». Studio del codice in sola lettura, poi il piano.

## Com'è oggi

- **Due ingressi per il catalogo.** *Mondo → Catalogo* chiede quasi sempre il solo nome (D6): 4–5 clic per una voce minima. *Mondo → Forgia* obbliga molti campi (classe: focus, tipo, statistica chiave, abilità iniziale con costo e ricarica, equipaggiamento; razza: origine, descrizione ≥10 caratteri, talento, lingue, vita; titolo: «come si ottiene» e «azione scatenante») che poi `classi.da_forgia`, `razze.da_forgia`, `titoli.da_forgia` scrivono come **testo**: è più lenta e dà dati meno strutturati del Catalogo.
- **Al volo** si creano solo classe, razza (dalla scheda, dall'archivio PNG) e specie (incontri, scontro al volo, evocazioni), come abbozzi. Tutto il resto si sceglie da `<select>` senza ricerca.
- **In blocco**: solo le comparse PNG e i preset YAML dei PNG. Nessun import/export del catalogo (l'Excel delle schede è stato tolto, D7).
- **Duplica**: solo «Crea una simile» (abilità) e «Crea un derivato» (status).
- **Bozze**: la Forgia in `sessionStorage` (una per wizard); gli editor del catalogo non hanno bozza né avviso sulle modifiche non salvate.

## Attriti

1. Menu lunghi senza ricerca (`ConcessioniEditor`: abilità, status e oggetti in un solo menu; titoli, talenti, devozioni, committenti, allegati).
2. Dipendenze da creare prima, in un'altra pagina: status prima dell'abilità (D4, `mech.py:802`), abilità prima dell'uso di un oggetto, tipo prima dell'organizzazione, pezzo prima del possedimento, PNG prima del committente, dio prima del miracolo.
3. Validazioni della Forgia che bloccano su campi che diventano testo.
4. Dopo «Crea» la voce resta aperta: niente «Salva e nuova» né «Duplica».
5. Righe una per volta (obiettivi, finali, ranghi, seggi, compatibilità fra sfere).
6. Nessuna vista degli abbozzi da completare (D6 la prevede).
7. L'oggetto in due salvataggi (dati, poi comportamento).
8. Bozze fragili.

**Rischio**: il catalogo inserito ora vive solo nel DB di sviluppo; DEPLOY.md dice di non copiare un DB di sviluppo in produzione e D59 azzera i dati al rilascio. Oggi non c'è un modo per portare sul server i dati inseriti adesso.

## Piano

Si fa subito (solo processi, nessuna regola nuova; dopo le maledizioni, per non toccare gli stessi file):

- **A. Menu con ricerca e «crea al volo»** dove il server crea già con il solo nome (concessioni, titoli, talenti, devozioni, committente PNG di una missione, tipo di un'organizzazione, pezzo di un possedimento).
- **B. «Salva e nuova» e «Duplica»** in tutti gli editor del catalogo.
- **C. Vista «Da completare»**: filtro degli abbozzi in ogni elenco e un contatore (D6). Lega con la domanda 3 del giro TRIZ 4.
- **D. Righe in blocco**: obiettivi (e ranghi) «uno per riga».
- **E. Bozze durature** e avviso sulle modifiche non salvate.

Domande per l'autore (cambiano una decisione):

1. **Import ed export JSON del catalogo** (con prova a secco, nomi risolti in id, creazione degli abbozzi): è l'occasione più grande, permette l'inserimento in blocco anche con un agente e risolve il passaggio dei dati dallo sviluppo al server. D7 aveva tolto l'Excel delle **schede**, non parlava del catalogo: lo facciamo?
2. **Uno status creato al volo dall'editor delle meccaniche** (nome e polarità, poi si completa nel catalogo): D4 oggi chiede di crearlo prima nel catalogo. Lo permettiamo, come per classi, razze e specie?
3. **La Forgia**: i wizard Classe, Razza e Titolo chiedono solo il nome (D6) e l'abilità iniziale diventa una concessione vera; oppure la Forgia resta per l'ispirazione e i dati si inseriscono dal Catalogo?

## Fatto (02/12)

Scelte tecniche 4400–4408 in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md); punti aperti in [DA_RIVEDERE_2026-12-11.md](archivio/DA_RIVEDERE_2026-12-11.md) («Inserimento dei dati»). Le tre domande sopra restano aperte: non ho fatto import/export, status al volo né la Forgia.

- **A.** Menu con ricerca (`SceltaRicerca`) in: concessioni (abilità, status e oggetti in gruppi; «+ Crea» per abilità passive/attive e oggetti, l'oggetto nasce abbozzo), titoli e classi dei PNG, titoli e talenti della scheda, devozioni, committente di una missione (crea il PNG), tipo di un'organizzazione nuova, tipo di un possedimento nuovo. Titoli, talenti e oggetti creati al volo nascono abbozzi.
- **B.** «Salva e nuova» in tutti gli editor del catalogo con un modulo; «Duplica» in titoli, talenti, classi, razze, oggetti, status, sfere, dei, risorse (non statistiche, gruppi, bestiario).
- **C.** Contatore e filtro «N da completare» in ogni elenco del catalogo.
- **D.** «Più righe» per gli obiettivi di una missione e per i ranghi di un'organizzazione.
- **E.** Bozze nel browser e avviso sulle modifiche non salvate negli editor del catalogo.

## Fatto (03/12): la Forgia e «Da completare»

La domanda 3 ha avuto risposta in D357, la vista unica in D360. Scelte tecniche 4700–4708 in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md); ipotesi in [DA_RIVEDERE_2026-12-11.md](archivio/DA_RIVEDERE_2026-12-11.md) («D357, D360: la Forgia e Da completare»).

- **La Forgia chiede solo il nome** nei wizard Classe, Razza e Titolo. L'abilità iniziale di una classe, il suo equipaggiamento, i talenti razziali e le lingue di una razza, l'abilità di un titolo si scelgono dal catalogo con la ricerca e «+ Crea» al volo, e diventano concessioni vere. Il resto va nella descrizione.
- **Da completare** (Mondo → Catalogo → Da completare): un elenco solo con gli abbozzi di ogni tipo, le maledizioni con bonus e malus ancora testo e gli esemplari con le passive ancora testo; ogni riga apre la voce nel suo editor. Si aggiunge al contatore di ogni elenco (C).
- **B completato**: il Bestiario ha «Duplica» e «Salva e nuova». Restano senza «Duplica» statistiche e gruppi.
- **A completato**: «+ Lega pet» sceglie la specie con la ricerca.
