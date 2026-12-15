# Scelte tecniche: D107: contrazione dei dati scritti prima del catalogo (2200–2249)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D107: contrazione dei dati scritti prima del catalogo (2200–2249)

Riassunto in [D107.md](../archivio/D107.md).

**La revisione 0031**

2200. **Una revisione sola, solo contrazione**: `0031_contrazione_dati_vecchi.py`, dopo `0030`. Toglie `characters.classe`, `stats`, `resources`, `titles`, `skills`, `active_skills`, `talents`, `npcs.race`, e la chiave `razza` da `characters.profile`. Nessuna tabella nuova.
2201. **Le colonne si tolgono ricostruendo la tabella** (batch di Alembic, tabella riflessa), come le revisioni `0020` e `0026`. Indici, foreign key e il blocco ottimistico (`version`) restano.
2202. **Idempotente per presenza**: toglie solo le colonne che ci sono, e la chiave `razza` solo dai profili che la hanno. Rieseguita non fa nulla.
2203. **Tornando indietro le colonne tornano vuote, con i vincoli di prima**: NOT NULL e nessun valore predefinito nel database. Il predefinito (`[]`, `{}`, testo vuoto) serve solo a riempire le righe esistenti e si toglie subito dopo. `profile.razza` non torna.
2204. **La revisione scrive nel registro quante righe avevano un valore** in ogni colonna tolta, e quanti profili avevano una razza scritta. Nessun dato viene copiato altrove: la copia è quella automatica del database (`…-pre-0031.db`).
2205. **`pg_statistica.titoli` resta.** È il numero che la colonna «Titoli» aveva prima del passo 9 (`titoli_vecchi` nel programma). D107 non la nomina: non è stata toccata. Vedi DA_RIVEDERE. *Superata dalla scelta 2225: tolta con la revisione 0035.*

**Le API**

2206. **Un `PATCH` con un campo tolto riceve 422 con un messaggio suo**, non il generico «campo non ammesso»: «Il campo «titles» non esiste più: i titoli si danno e si tolgono dal catalogo (Titoli, sulla scheda)». Vale per `titles`, `talents`, `skills`, `active_skills`, `classe`, anche dentro `rimossi`, e per `profile.razza`. L'elenco è `schemas.CAMPI_TOLTI`.
2207. **Il 422 vale per chiunque.** Prima un giocatore riceveva 403 («solo il Master») per questi campi. Ora il campo non esiste per nessuno: il controllo viene prima di quello sui campi del Master.
2208. **`profile.razza` è rifiutata anche vuota.** Prima era accettata se uguale a quella salvata, perché la scheda rimandava il profilo intero. Ora il profilo non ha quella chiave.
2209. **Le risposte non hanno più** `titles`, `skills`, `active_skills`, `talents`, `classe_vecchia` (scheda e riepilogo), `profile.razza`, `race_vecchia` (PNG). `classe` e `race` restano: sono i nomi letti dal catalogo, vuoti finché il Master non assegna.
2210. **`stats` e `resources` restano nelle API** come prima: erano già lette da `pg_statistica` e `pg_risorsa`. Sono sparite solo le colonne.
2211. **Tolto dal `PATCH` il controllo delle meccaniche sul catalogo** (codici delle risorse, tipi di danno, nomi di status liberi). Guardava solo `active_skills`, `skills`, `talents`, `titles`. Per le abilità del catalogo lo fanno già le loro rotte.
2212. **Tolti da `rules.sheet_errors`** i controlli su Gradi e cicli delle skill e sulla rarità dei talenti scritti. Restano quelli su oggetti, skill dei famigli, quest e reputazione.

**Il diario**

2213. **Il tipo dell'allegato di un'abilità resta `skill`**, per non cambiare gli allegati salvati. A schermo si chiama «Abilità».
2214. **Un'abilità si allega con l'id della sua istanza** (`pg_abilita`): è la voce che il personaggio vede nella tab «Abilità». Il dettaglio è «tipo · Grado a cui la usa (`grado_abilita`) · descrizione». Un titolo si allega con l'id del titolo, come un talento con l'id del talento.
2215. **Si propongono tutte le abilità che il personaggio conosce**, anche quelle concesse da una fonte: comprese le passive dei bonus dei titoli (D82), che hanno il nome del titolo. Nessun filtro per tipo: sarebbe stata una regola in più.
2216. **Un allegato già salvato resta com'era quando la pagina si modifica** (`journal._attachments`, `gia`). Se un titolo, un'abilità o un talento rimandato con lo stesso tipo e riferimento non si trova più fra ciò che il personaggio possiede, si tiene la fotografia salvata. Vale per gli allegati scritti per nome prima di D107 e per ciò che il personaggio ha perso. Aggiungerne uno nuovo che non si possiede resta 422. Prima, modificare una pagina con un talento tolto dava 422.

**La Forgia, i dati di esempio, le schermate**

2217. **`skills` e `active_skills` tolti dal contesto dei wizard senza sostituirli**: nessun wizard li leggeva. `PG_FIELDS` della rotta ora è `stats` e `inventory`: `titles` era la colonna vecchia e nessun `apply` la scriveva più.
2218. **I dati di esempio non hanno più skill, skill attive e talenti scritti.** Non sono stati ricreati nel catalogo: il catalogo delle abilità e dei talenti lo costruisce l'autore (D59). I titoli dell'esempio nascono nel catalogo come prima; la chiave `titles` del seed è solo l'elenco da cui nascono.
2219. **I promemoria di ricarica scritti a mano nell'esempio di Kelvin restano** («Comando: Battaglia», «Comando: Sottomissione»): sono testo in `combat.cooldowns`, non riferimenti a un'abilità.
2220. **`SheetLists.tsx` è stato eliminato**: serviva solo alle tab vecchie e agli elenchi «scritti prima». Con lui i tipi `Title`, `Skill`, `ActiveSkill`, `Talent`, il campo «Meccanica» dell'editor delle liste e la modifica di una parte di lista (`ListSubset`).
2221. **Senza classe la scheda dice «Senza classe»**; senza razza non mostra nulla. Nell'elenco del Master: «senza classe». Per un PNG senza razza: «—».
2222. **La modalità dimostrativa del frontend tiene la classe come testo**, come prima: non ha il catalogo delle classi. Ha perso titoli, skill e talenti scritti.

**I test**

2223. **I test delle revisioni vecchie che rileggevano le colonne tolte** ora guardano solo le tabelle nuove: dopo `0031` «la colonna vecchia è rimasta com'era» non si può più provare, perché la colonna non c'è.
2224. **Un test prova che nessun modulo dell'app nomina più i dati di prima** (`test_d107.py`, per testo): `stats_vecchie`, `classe_vecchia`, `race_vecchia`, `c.skills`…

**Aggiunta: il numero «Titoli» scritto a mano (revisione 0035)**

2225. **`pg_statistica.titoli` è tolta.** Era il numero che la colonna «Titoli» aveva prima del passo 9 (`titoli_vecchi` nel programma). Il programma la leggeva soltanto, per mostrarla in grigio; nessun calcolo la sommava e nessuno la scriveva. È un dato scritto prima del catalogo: per D107 si butta. Sostituisce le scelte 711 e 2205.
2226. **Revisione `0035_contrazione_titoli_scritti.py`, dopo `0034`.** Solo contrazione, come la `0031`: ricostruisce la tabella (batch di Alembic, tabella riflessa), è idempotente per presenza, non importa l'app, non ha SQL testuale. Scrive nel registro quante righe avevano un numero diverso da zero. Tornando indietro la colonna torna a 0 su ogni riga, NOT NULL con predefinito 0 come prima: i numeri non tornano.
2227. **`titoli_vecchi` è sparito da ogni punto**: modello, `statistiche.righe`, le righe della scheda nelle risposte, `StatRowEdit`, `IGNORATE` del `PATCH`; nel frontend il tipo, la riga grigia nella spiegazione di una statistica e «Titoli (prima)» nell'editor. Una riga di statistica inviata con `titoli_vecchi` riceve 422 (il campo non esiste), come gli altri campi tolti da D107. La scheda non lo manda: lo toglieva già prima di salvare.
2228. **Sulla copia dei dati veri la colonna non era vuota**: 21 righe su 41, di 4 personaggi su 8, avevano un numero (somma 3223). Non contavano nel totale dal passo 9. Restano leggibili solo nella copia del database fatta prima della migrazione. Vedi DA_RIVEDERE, «D112».

