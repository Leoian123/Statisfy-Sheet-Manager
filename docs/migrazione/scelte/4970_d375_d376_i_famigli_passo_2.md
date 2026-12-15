# Scelte tecniche: D375, D376: i famigli, passo 2 — il pet in campo e la morte (4970–4979)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D375, D376: i famigli, passo 2 — il pet in campo e la morte (4970–4979)

4970. **Un pet in campo è un combattente `f<id dell'esemplare>`**, caricato dal nucleo (`portatore_motore.carica`, come un PG o un PNG) con `padrone` (l'id del padrone nello stato) e `creatura_id`. Non riceve `scontro_id`: un esemplare legato esisteva prima dello scontro e non è un «estraneo» che «Annulla» cancella (`creature.togli_estranei`).
4971. **Il motore** (`engine.chiama_pet`, `engine.ritira_pet`): chiamare spende l'azione bonus del padrone, mette il pet dalla sua parte, subito dopo di lui nell'ordine (come un'evocazione), senza cambiare chi ha il turno; chi entra riceve le passive «sempre» sue e degli altri (`_passive_di_chi_entra`, lo stesso blocco di `add_combatants`). Ritirare spende l'azione bonus e fa `esce`: il pet resta nello stato `uscito` e si richiama senza ricaricarlo (riceve solo le passive degli altri).
4972. **«Pet in campo» è una derivata del codice** (`rules.DERIVED`, `pet_in_campo`, `base` 1), come il controllo: nessuna revisione. Contano i pet vivi in campo; uno morto in campo non occupa posto.
4973. **Il Master «può sempre»** (D375): fuori dal turno del padrone chiama e ritira senza costo; nel turno del padrone paga l'azione bonus se c'è, altrimenti niente; oltre il limite con `oltre`. Il giocatore: solo i PG suoi, nel loro turno, con l'azione bonus.
4974. **Il giocatore comanda i pet dei suoi PG** (`_mine`), e chi guarda con il padrone li vede interi (`_propri`, D354): sono suoi come le evocazioni. Lo scontro elenca i pet chiamabili (`pet` nella risposta, `pet_dei_pg`).
4975. **La morte**: a 0 HP il pet è a terra come ogni combattente e, salvato, l'esemplare è morto (`viva` falso, come ogni creatura): resta legato (lo status di legame persiste alla morte, D344). Fuori dallo scontro il Master lo riporta in vita con la rettifica (`viva`), con 1 HP se ne aveva 0; il resto lo rettifica lui. *Rivista da D441 per il pet: a 0 HP è a terra, non morto; una cura lo rialza.*
4976. **Nel campo di battaglia** un pet ritirato non ha il segnalino: si richiama dal comando «Pet» del padrone.
4977. **I test** sono in `backend/tests/test_famigli_campo.py`.

