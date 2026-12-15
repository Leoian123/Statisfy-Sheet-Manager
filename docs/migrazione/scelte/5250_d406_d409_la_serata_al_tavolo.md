# Scelte tecniche: D406–D409: la serata al tavolo — presenti, contenuto di partenza, chiusura dello scontro, racconto (5250–5279)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D406–D409: la serata al tavolo — presenti, contenuto di partenza, chiusura dello scontro, racconto (5250–5279)

5250. **I presenti** sono una tabella, `sessione_presenza` (sessione, PG; UNIQUE; CASCADE). Nessuna riga = la sessione non lo dice, e tutto va come prima (tutti i PG, i membri del gruppo). `PUT /api/calendario/sessioni/{n}/presenti` li scrive (lista vuota: si toglie la dichiarazione).
5251. **La sessione nuova parte con i presenti di quella di prima**; `POST /api/campaign/session` con `presenti` li dice lei.
5252. **Il gruppo proposto** (`gruppi.proposti_portatori`, il riposo): i PG presenti più i membri non PG del gruppo, senza i pet di un PG assente. Lo scontro «di tutti» mette in campo i PG presenti; i candidati dello scontro, il tabellone della Forgia e le entità del gesto dicono `presente`.
5253. **Il frontend**: nella finestra della campagna del Master i PG al tavolo si accendono e si spengono con un clic; «Nuova sessione» tiene quelli di prima.
5254. **Le abilità di partenza** (revisione 0100, `semina`, riusata da `classi.assicura_partenza`): una voce del catalogo per nome (riusata se c'è già, dello stesso tipo), meccanica normalizzata: «Attacco Possente» +50% di danno fisico in mischia (scaling per grado); «Colpo Furtivo» con il critico certo se chi colpisce ha lo status Invisibile (trovato dal flag `invisibilita` o dal nome); «Cura Minore» 40–60 HP, miracolo di Luxor. Costi in SP per le skill e in MP per il miracolo, come il canone; ricariche 3, 2, 1 turni.
5255. **La concessione** è non vincolata al grado I, come il Mago (D397). La salita consegna l'abilità a chi ha già la classe (un'istanza al grado I, se non la conosce, e la consegna contata). Nel DB nuovo i PG di esempio con Guerriero o Ladro la ricevono come in un DB migrato.
5256. **La taglia proposta** è una colonna della specie, `creatura.taglia` (Fragile, Normale, Robusta: CHECK `taglia`, vuota = nessuna). La riga d'incontro la prende dalla specie se il Master non la scrive; vuota resta «Normale».
5257. **Il bestiario della Valle**: Topo gigante (1, Fragile), Lupo di prateria (3), Lupo capobranco (5, Robusta), Cinghiale (5, Robusta), Goblin esploratore (4, Fragile), Custode d'ossa (10); tutte Comuni. Ciò che lasciano (pelli, carne, zanna, mappa) sono oggetti del catalogo (impilabili) concessi dalla specie, una copia: l'esemplare nasce con la borsa (D80, `concessioni.acquisita`). Una specie che c'è già non si tocca.
5258. **I test esistenti** contano a parte le abilità di partenza e il bestiario (`ABILITA_PARTENZA`, `BESTIARIO_SEED` in `conftest`).
5259. **Le regole dell'EXP** sono nove righe di `regola` (`exp_pari_livello`, `exp_per_livello`, `exp_minimo`, `exp_massimo`, `exp_inermi_fattore`, `exp_scalino1_livello`/`_fattore`, `exp_scalino2_livello`/`_fattore`); `rules.exp_gain` e `exp_for` le leggono, con i valori del canone come partenza. La Forgia (anteprima, chiusura) le passa.
5260. **Le ricompense date** sono una tabella, `ricompensa`: una riga per l'EXP o per un oggetto dato a un PG (CHECK: o l'una o l'altro), con scontro o incontro, l'esemplare da cui viene, la sessione, l'ora di gioco, chi l'ha data. La Forgia chiusa scrive le sue righe di EXP.
5261. **Chiudere lo scontro con le ricompense**: `GET /api/scontri/{id}/ricompense` (anteprima) e `POST` (dà), solo il Master, a scontro chiuso, una volta (409). Senza scelta contano i nemici caduti (a terra, non usciti); il Master indica i nemici e gli inermi. L'EXP va ai PG che hanno combattuto (o a `pg_ids`), intera o divisa, con il level up come la Forgia.
5262. **Livello e rarità di un nemico** vengono dall'esemplare, dal PNG o dal combattente; la rarità entra nello stato del combattente (`rarita`).
5263. **Lo scontro nato da un incontro della Forgia**: se l'incontro è già chiuso l'EXP non si dà una seconda volta; se è aperto si chiude con lo stesso esito.
5264. **Il bottino**: un oggetto della borsa di un esemplare caduto (`istanza_id`, si sposta) o uno del catalogo (`oggetto_id`, si crea); il PG deve essere al tavolo se la sessione lo dice (422).
5265. **Il frontend**: chiudendo lo scontro il Master trova la finestra «Fine dello scontro» (modo dell'EXP, nemici contati e inermi, il bottino a chi). Gli oggetti del catalogo si danno dall'API; nell'interfaccia solo il bottino delle borse.
5266. **Lo scontro e l'uso sanno la sessione**: `scontri.sessione`, `ora_inizio`, `ora_fine`; `uso_abilita.sessione`, `ora_gioco`. Il racconto legge per sessione, non per finestra di tempo.
5267. **Il racconto** (`app/racconto.py`, `GET /api/calendario/sessioni/{n}/racconto?pg_id=`): presenti, tempo passato (dall'inizio alla sessione dopo), i gesti fuori dagli scontri, gli scontri con l'esito (vittoria: nessun nemico in piedi; sconfitta: nessun alleato in piedi; chiuso; in corso) e chi è caduto o fuggito, il diario, le ricompense.
5268. **Per il giocatore**: i gesti e gli scontri in cui c'è un suo PG, le ricompense dei suoi PG, le pagine del diario sue e del gruppo; un nome che il PG con cui guarda non conosce (grado della visione sotto «esiste») è «qualcuno». Il Master con `pg_id` guarda come quel PG.
5269. **Il frontend**: «Racconto della sessione» nell'area Master e nel diario del giocatore, con la scelta della sessione.
5270. **La discesa** della 0100 toglie `ricompensa` (con un avviso nel log: l'EXP e gli oggetti restano sulle schede) e `sessione_presenza`, le colonne nuove e le regole dell'EXP. Le abilità e le specie seminate restano.
5271. **I test** sono in `backend/tests/test_d406_d409.py`.

