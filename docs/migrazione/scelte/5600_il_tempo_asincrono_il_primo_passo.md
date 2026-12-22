# Scelte tecniche: Il tempo asincrono, il primo passo: D468–D474 (5600–5649)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Il tempo asincrono, il primo passo: D468–D474 (5600–5649)

5600. **Il presente di un PG è la sua riga di `tempo_vissuto`** (`pg_id`, una per PG; revisione 0108): la stessa marca
  del tempo pigro (D388), estesa. Il vincolo `ck_tempo_vissuto_portatore` accetta il terzo portatore. Le funzioni sono
  in `app/presenti.py`; nessun'altra le scrive.
5601. **Il presente nasce all'ora dell'orologio**: con il PG (`tempo._nasce`, se la campagna c'è già), nella revisione
  per i PG che ci sono, e in lettura per un PG che non l'ha ancora (`presenti.riga`). Prima che l'orologio si muova
  ogni PG ha la sua riga (`presenti.assicura_tutti` in `tempo._sposta`): così chi non vive quel tempo resta dov'era.
5602. **Il gruppo non ha una riga sua**: il suo presente è quello comune dei suoi PG (vuoto se divergono), perché ogni
  operazione di gruppo muove i presenti dei suoi PG insieme. Così non ci sono due verità (il gruppo e i suoi membri) e
  non serve decidere che cosa succede a chi entra o esce da un gruppo a un presente diverso (domanda 8: «dipende dal
  caso», del Master). Il quadro del Master mostra il presente del gruppo quando coincide.
5603. **Chi legge un PNG o un esemplare** (D468): `tempo.leggi_al(db, ora)` mette il presente del lettore nella
  transazione; `tempo.vivi` vive fino a `tempo.adesso_di` (quel presente, o l'orologio). Oggi lo mette il gesto di un
  PG (`gesto.prepara`): i bersagli vivono fino al presente di chi agisce. Il Master legge all'orologio.
5604. `avanza_tempo` fa vivere ai PNG del gruppo, come prima, il tempo fino all'orologio del Master (`max(marca,
  orologio) + secondi`): nessuna istantanea in questo passo.
5605. **Il seme**: il seed chiama `presenti.assicura_seed` (lo status e la regola) e `presenti.assicura_tutti` per
  ultimi. Su un DB nuovo le revisioni seminano già parte del catalogo, e la 0108 crea lì lo status (id 294 nel file del
  seme): le voci create dopo dal seed scalano di uno nel file rigenerato (`python -m scripts.seme_json`).
5606. Le risposte dell'API dicono le ore in secondi dell'orologio e la data letta dal calendario principale.
5607. **Chi muove i presenti** (D469): `tempo.avanza_tempo` (il Master, «Il tempo passa»; il riposo del gruppo; il turno
  di un incontro) muove di `secondi` il presente dei PG fra i portatori: `presente + secondi`, non dall'orologio (un PG
  rimasto indietro resta indietro della stessa misura). I round di uno scontro: `tempo.ha_vissuto(portatori,
  secondi)`, chiamata da `scontri._salva`, solo per i PG combattenti.
5608. **L'orologio si muove come prima** con «Il tempo passa», il riposo, i turni dell'incontro e i round dello scontro
  (il tempo del tavolo, D261): resta l'ora del mondo e la scadenza delle missioni la legge ancora da lì (vedi i passi
  dopo). Chi non vive quel tempo resta indietro rispetto all'orologio.
5609. **Il turno sulla plancia di un PG** (`/combat/end-turn`) non muove il presente (`muove_presente=False`): sta nel
  round che l'orologio del tavolo conta, come prima non muoveva l'orologio.
5610. **«Annulla»** (D270): la voce della storia dello scontro ricorda i PG il cui presente si è mosso (`presenti`);
  annullata, tornano indietro di altrettanto (`presenti.indietro`), con l'orologio. Gli altri no.
5611. **Il Master che regola l'orologio** (`PUT /api/tempo/orologio`, D269: una correzione dell'ora, non tempo
  vissuto) porta con sé i presenti che erano all'ora del mondo (`imposta_orologio(segue=True)`,
  `presenti.segui_orologio`); chi era avanti o indietro resta dov'era. Così, finché nessuno diverge, niente cambia.
  «Annulla» non usa `segue`.
5612. `POST /api/tempo/avanza` risponde anche `fermi`: i PG scelti che non hanno vissuto il tempo perché fermi.
5613. **La frontiera** (`presenti.frontiera`) è il minimo dei presenti dei PG che contano: `in_conta` (la colonna nuova
  di `tempo_vissuto`, vera di partenza) e non esclusi da un evento (D474). Nessuno conta: nessuna frontiera.
5614. `PUT /api/presenti/{pg}/conta` toglie e rimette un PG; la risposta è il quadro.
5615. **Il quadro** (`GET /api/presenti`, solo il Master): orologio, frontiera, scarto massimo, i presenti (con lo
  scarto dalla frontiera, la conta, il fermo, l'evento che li esclude, il gruppo), i gruppi con il presente comune, gli
  eventi con partecipanti, i loro avvisi e i contatti da decidere.
5616. **La plancia del Master** (`components/presenti/Presenti.tsx`): l'orologio e la frontiera in una riga, l'asse
  con i cursori solo quando qualcuno diverge, una riga per PG con lo scarto, «conta» e «Ferma/Sblocca», gli avvisi
  degli eventi (con «Ferma» per chi è avanti) e i contatti con le tre decisioni. Il dettaglio al passaggio.
5617. **«Fermo nel tempo»** è uno status del catalogo con i flag `fermo_nel_tempo` (nuovo, fra i flag interni e fra
  quelli «di base»: lo status che il programma concede da solo si trova dal flag, mai dal nome) e `non_dissolvibile`
  (un «dissolvi» di un giocatore non sblocca il tempo); neutro, perenne. Revisione 0108; un nome già preso diventa
  «Fermo nel tempo (presenti)».
5618. **Chi è fermo non vive tempo**: `avanza_tempo` lo toglie dai portatori (niente rigenerazione, durate, ricariche)
  e il suo presente resta; nello scontro il suo presente non avanza con i round (resta nello stato del motore).
5619. **Lo scarto massimo** è la regola `tempo_scarto_massimo_giorni` (D26), in giorni di gioco; **seme 0 = lo ferma
  solo il Master**, così niente cambia al tavolo finché il Master non la scrive. Dopo ogni movimento dei presenti
  (`presenti.controlla_scarto`), chi è avanti alla frontiera più dello scarto riceve lo status (veicolo «sistema»).
5620. `PUT /api/presenti/{pg}/fermo` con `fermo` vero concede lo status (una volta); falso toglie ogni status che ferma.
5621. Il fermo non tocca diario, forum e routine: non passano dal tempo vissuto.
5622. **Gli inneschi di un PG** (`pg_id`) leggono il suo presente: `inneschi.adesso_di` in `scattato`, `api` (il conto
  alla rovescia, `secondi_rimasti`) e `registra`. Gli altri leggono l'orologio, come prima. Le routine sono inneschi
  del PG: il loro blocco legge già il presente (R-2 può ripartire da qui).
5623. **Il calendario** (`calendario.leggi`): l'adesso della finestra è quello di chi guarda
  (`adesso_del_lettore`): un PG, o il Master che guarda come un PG, al presente del PG; il Master all'orologio. Le
  porzioni passano dalla stessa lettura.
5624. **Il diario**: una pagina di un PG senza data prende il presente del PG; senza PG, l'orologio.
5625. Le scadenze dei finali delle missioni restano sull'orologio (`missioni` reagisce all'orologio): passo dopo.
5626. **Il tocco** (`tocco_tempo`, revisione 0108): una riga per PG ed entità condivisa, con il presente più avanti a
  cui il PG l'ha toccata. L'entità per id, una colonna per tipo (`su_pg_id`, `su_npc_id`, `su_creatura_id`,
  `su_oggetto_id`, `su_regno_id`; esattamente una piena), con le foreign key.
5627. **Il contatto** (`presenti.tocca`): prima di segnare il tocco, ogni riga di un altro PG sulla stessa entità più
  avanti del presente di chi agisce è un contatto; un PG bersaglio con il presente più avanti è un contatto anche lui.
  Nessun margine (non c'è la mappa).
5628. **Chi tocca oggi**: il gesto di un PG (`gesto.applica`: i bersagli e la copia dell'oggetto usato) e l'azione di
  un PG nello scontro strutturato (`scontri._tocca`). Regni, luoghi e scambi di oggetti non passano ancora da qui
  (passo dopo); `presenti.tocca` è pronta per loro.
5629. **L'avviso** (`contatto_tempo`): chi ha agito e il suo presente, l'altro e il suo, l'entità, la sessione, l'ora
  reale. Lo stesso contatto non ancora deciso (stessa coppia, stessa entità) si aggiorna invece di ripetersi.
5630. **Il giocatore non vede l'avviso**: la risposta del gesto porta `contatti` solo al Master. L'azione è già
  avvenuta e non si annulla.
5631. **La decisione** (`POST /api/presenti/contatti/{id}/decisione`): `canone`, `paradosso` (solo registrati, nessun
  effetto in questo passo) o `backlash` con la `fascia` (una chiave delle fasce, D391): lo status della fascia (trovato
  dal flag, `backlash.regole_di`) addosso a chi ha agito, per la sua durata suggerita, veicolo «sistema», come fa il
  motore al lancio. Una fascia senza status registra la decisione senza status. Un contatto deciso non si decide di
  nuovo (422).
5632. Il backlash è «di Tempus» per la decisione del Master: lo status è quello della fascia, comune a ogni sfera (le
  fasce non hanno una sfera). Il paradosso come fattore del backlash (D391) è un passo dopo.
5633. `GET /api/presenti/contatti?tutti=` elenca gli avvisi da decidere (o tutti).
5634. Indietro (revisione 0108): tocchi e avvisi si perdono.
5635. **I partecipanti di un evento** (`evento_partecipante`, revisione 0108): un PG per riga, per un innesco con
  l'azione «evento». `PUT /api/presenti/eventi/{id}/partecipanti` li scrive al posto di quelli di prima (422 se
  l'innesco non è un evento). Un evento senza partecipanti non cambia niente.
5636. **La soglia** è l'inizio dell'evento (`prossima_ora`; per un evento che ricorre, la prossima volta). L'avviso
  (`presenti.avvisi_eventi`, calcolato in lettura) c'è quando almeno un partecipante ha il presente all'inizio o oltre
  e un altro è prima; tace quando sono tutti da una parte.
5637. **Chi non conta durante l'evento**: un PG che non partecipa e il cui presente sta nel periodo dell'evento
  ([inizio, inizio + durata)). Chi è prima dell'evento conta (quel tempo non è ancora fissato); un evento senza durata
  non esclude nessuno.
5638. La plancia offre «Ferma» per chi è avanti; mettere in pari chi è indietro è «Il tempo passa» per lui (il
  recupero a forfait scelto dal giocatore è un passo dopo).
5639. Ogni evento con partecipanti vale: lo dice il Master dichiarando i partecipanti (il calendario non ha un genere
  «mondo reale» a parte, D380: i due calendari leggono lo stesso orologio).
5640. I test sono in `backend/tests/test_presenti.py` (e `frontend/tests/presenti.test.ts`); i test di tempo,
  calendario, sessioni e scontri di prima passano senza cambiamenti.

