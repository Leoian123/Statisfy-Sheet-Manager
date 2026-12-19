# Scelte tecniche: Il seme delle istantanee (D561, 14/12) (5840–5846)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Il seme delle istantanee (D561, 14/12) (5840–5846)

5840. **D561-T: il seme nasce dove si legge, non in un ascoltatore del salvataggio** (studio §9.2, tensioni 3 e 5):
  ogni regola legge un PNG prima di cambiarlo (`serialize.bearer_input`, `status_istanze._righe` chiamano
  `tempo.vivi`), quindi la copia presa lì vede ogni cambio, anche quelli scritti fuori dalla sessione; e non si somma
  agli ascoltatori che ci sono. Si prende anche quando la marca salta senza vivere (un morto, chi è nello scontro
  aperto): lo stato non cambia, ma l'intervallo resta senza buchi. Restano buchi dove la marca si sposta fuori dal
  tempo pigro (`tempo.ha_vissuto` dopo uno scontro): la lettura lo dice («buco»).
5841. **La frontiera del seme** (`istantanee.frontiera`) è il presente più indietro fra i PG in conta, letto con una
  sola istruzione e senza scrivere: si chiede dentro il tempo pigro a ogni lettura, quindi niente memoria da tenere
  in pari. Non toglie chi è fuori conta durante un evento (D474): al più una copia in più, mai una in meno.
5842. **La lettura a un'ora** rimette la copia sulle righe vere dentro un punto di salvataggio e lo annulla (come
  l'import del catalogo, `catalogo_json.py`): il tempo pigro resta uno solo e va solo avanti. Dentro la lettura non
  nascono semi. Senza una copia che copra l'ora, «buco»: l'entità vera senza tempo pigro.
5843. **La copia tratta le righe come dati, a livello di schema**: le tabelle per nome (`Base.metadata`), come
  `persone._ripunta`, senza importare i modelli che hanno un modulo padrone (ricariche, status_istanze); le regole
  di ogni tabella restano al suo modulo. Le copie hanno la colonna verso `portatore`: la promozione di un esemplare a
  PNG le ripunta con le altre.
5844. **Da confermare: le copie sotto la frontiera non si buttano** finché la seconda metà della domanda 16 è aperta
  (la scelta più economica da disfare: buttarle dopo è una riga, ricrearle impossibile). Alternativa: buttare le
  copie con `a` sotto la frontiera quando la frontiera si muove; costo: una funzione e un test.
5845. **Fuori dall'MVP, con il loro passo** (studio §9.3, artefatto A005): le letture del giocatore passano dalla
  copia (passo 2); «Annulla» toglie le copie del round annullato, e la marca di PNG ed esemplari che oggi non torna
  indietro è un difetto da correggere a parte (passo 3); la rotta del Master «il mondo a un'ora» (passo 4); regni e
  luoghi, che hanno già pezzi datati, si chiedono prima (passo 5).
5846. **Gli scenari** (`python -m scripts.istantanee_scenari gioca --cartella …`, fuori da `backend/`): ogni scenario
  si gioca in ordine di gioco e in ordine di tempo su due copie dello stesso DB seminato; il secondo è il
  riferimento. Il rapporto conta i campi diversi per tre letture: oggi (senza seme), seme subito, seme alla fine.
  Restano nella cartella un DB per scenario e i comandi `leggi` e `linea` per leggerli avanti e indietro. Al
  14/12: 82 campi, 29 diversi oggi, 2 col seme, entrambi voluti (contatto, correzione del Master).

---
