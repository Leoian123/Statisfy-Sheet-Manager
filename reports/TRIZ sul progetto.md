# TRIZ sul progetto: ottimizzare ciò che c'è

*4 dicembre 2026. Analisi in sola lettura di `main` (HEAD `38d0db0`, D391, revisione 0095) più il lavoro non ancora
committato (revisione `0096_apoteosi.py`, D392–D394). Nessuna funzione nuova: solo contraddizioni dentro ciò che esiste
e come scioglierle con risorse già nel sistema. Dove scrivo «inferenza» non l'ho verificato riga per riga.*

## 1. La fotografia

- **Backend**: ~51 000 righe in `backend/app` (i più grandi: `engine.py` 3450, `models.py` 3077, `missioni.py` 2672,
  `rules.py` 1977), 48 router, 433 rotte, 125 tabelle, 97 revisioni Alembic, 136 file di test (1688 test).
- **Frontend**: 26 pagine, 37 moduli in `src/api`, 315 test di logica pura.
- **Documenti**: `DECISIONI.md` 5713 righe, `DA_RIVEDERE.md` 2476, `API.md` 2646 (scritto a mano),
  `DOMANDE_IN_SOSPESO.md` 981, `SCHEMA.md` 1393; 3278 citazioni «Dnnn» nei docstring di `backend/app`.
- **Ritmo**: 391 commit; 77 il 2 dicembre, 20 oggi. Dal 3 dicembre le righe aggiunte sono: backend 5307,
  test 4799, migrazioni 2130, frontend 2865, documenti 1597. **Una riga su otto va nelle migrazioni**, cioè in dati
  che D59 azzererà all'hosting.
- Ci sono già stati **sei giri TRIZ** (DA_RIVEDERE, giri 2–6). Erano quasi tutti locali: prestazioni, memoria del
  catalogo, un innesco solo, l'abbozzo. Questo giro guarda le contraddizioni **strutturali** che quei giri hanno
  lasciato aperte. Alcune sono già nominate là, per esempio i sette dizionari dei tipi (giro 3, punto 3) e i documenti
  che litigano (giro 6, punto 10).

## 2. Il Risultato Finale Ideale

> Il programma è un **telaio deterministico che non conosce il mondo**: sa eseguire pochi verbi (calcola una formula,
> applica un modificatore, concede, fa scattare un innesco, mostra secondo la visione) e nient'altro. **Tutto ciò che è
> del gioco è un dato con un id**: numeri, formule, fasce, vocaboli, semi, limiti. Il Master, umano o LLM, cambia il
> gioco solo scrivendo voci, concessioni e regole. Una funzione nuova del tavolo costa una voce di catalogo, non una
> revisione, un modulo e quattro documenti. Il codice e i documenti dicono la stessa cosa perché i secondi nascono
> dal primo.

| Parte | Vicinanza all'IFR | Perché |
|---|---|---|
| Modificatori, concessioni, status come fonti (`calcolo.py`, `concessioni.py`) | **Alta** | Una funzione sola (D17/D113); «Apoteosi» è solo un dato (0096) |
| Risorse e loro massimi | **Alta** | Sono formule-dato (`rules.formula_value`, riga 689) |
| Backlash (D391) | **Alta** | Pesi, soglie e fasce stanno in `regola` e negli status; restano chiusi i *tipi* di fattore |
| Inneschi, visione, calendario | **Medio-alta** | Un motore solo (`inneschi.AZIONI`), gradi di partenza come regole |
| Derivate (precisione, evasione, difesa…) | **Bassa** | 18 lambda Python con tre testi a mano ciascuna (`rules.py` 400–530) |
| Costi e tempi della magia, morte, creazione, rarità | **Bassa** | Costanti in `rules.py` (D26 non applicata) |
| Seme del catalogo | **Bassa** | Sparso in 28 revisioni, riletto con `importlib` da 6 moduli |
| Documenti | **Media** | `SCHEMA_TABELLE` si genera; `API.md` e lo stato del prodotto no, e già divergono |

## 3. Le contraddizioni

### C1. Le derivate sono codice, le risorse sono dati

**Contraddizione fisica.** Una formula deve essere un **dato semplice**, perché il Master la cambi. Deve però anche
essere **espressiva**: il controllo dei pet usa un arrotondamento per difetto, il blocco vale solo se c'è uno scudo,
critico e blocco hanno un tetto, l'evasione ha un termine sulla Fortuna se il flag c'è. Oggi il problema è risolto
dividendo il sistema in due. Le risorse sono formule-dato (`{base, termini:[{stat_id, molt, div}]}`, `rules.py` 686).
Le 18 derivate (`DERIVED`, `rules.py` ~400–530) sono invece lambda, e ognuna porta a mano `calc`, `formula`,
`formula_for` ed `explain`. Lo dice il commento a riga 534: «aggiungere una derivata o un parametro è una modifica
[…] del codice».

**Principi**: universalità (un solo formato di formula), annidamento (le opzioni stanno dentro il termine),
azione preliminare (i parametri `base` e `divisore` delle derivate esistono già, D26).

**Risorse già presenti**: `formula_value` e `formula_text_of` producono già valore, testo e spiegazione da un dato
solo. Il «contributo» per flag esiste già (`Contributi`, `_has_flag`). I parametri delle derivate sono già bersagli dei
modificatori.

**Proposta**: aggiungere al termine della formula-dato tre opzioni, `arrotonda` (giù), `solo_se` (un parametro > 0)
e il riferimento **per flag** oltre che per id. Il tetto resta il parametro `tetto` che esiste già. Poi riscrivere le
18 derivate come dati che vengono dal seme. I tre testi a mano spariscono, perché li genera `formula_text_of`.
**Beneficio**: il Master cambia «Precisione = 70 + DEX/10» senza codice, e muore un'intera classe di disallineamenti
fra calcolo e testo. **Sforzo**: 8–12 h. **Rischio**: medio, perché il motore legge `derived_combat` e ci sono le
spiegazioni registrate negli scontri chiusi. Le prove vanno fatte a risposte identiche, come nei giri 2–5.
**Domanda all'autore**: le derivate diventano voci del catalogo (con id, come le risorse) o restano una tabella di
regole?

### C2. Le costanti di regola ancora nel codice (D26)

**Contraddizione tecnica.** La tabella `regola` funziona (`regole.py`: gradi, crescita, dadi, visione, backlash, vita a
parole), ma molti numeri di gioco sono ancora scritti nel codice:
- la magia: `spell_cost` = 10·L·(L+1) (`rules.py` 1550), `spell_cd`, `miracle_cost` = 12,5·L·(L+1) (1770),
  `magic_divisor` = max(10, 100 − 10·(nucleo + talenti)) (257), `LIVELLO_LANCIO_MAX = 10` (`abilita.py` 965);
- la morte: `death_penalty` −1,5 o −3 livelli, protetta fino al 2 (1032);
- la creazione e il level-up: `CREATION`, `LEVEL`, `TALENT_LEVELS` (34–35, 1154);
- le tabelle di gioco: `RARITA_REGOLE` (danno base delle armi, moltiplicatore delle creature), `DIFFICULTY_BANDS`,
  `LEVEL_RARITY`, `SIZES`, `POWER_RANKS`.

Anche il frontend ripete queste formule come testo d'aiuto (`wizardsMagic.tsx`: «Tempo di lancio ⌈L/3⌉ turni»).
Quando la regola diventa un dato, quel testo resta vecchio.

**Principi**: estrazione (togliere il numero dal codice), azione preliminare (il seme lo scrive una volta),
dinamicità.

**Risorse**: `regola` ha già tre forme (numero, sì/no, a scala); l'import/export JSON porta già `regole`; la pagina
delle regole del Master esiste già.

**Proposta**: un censimento in un'ora, poi spostare in `regola` i numeri puri (pochi minuti l'uno, sul modello del
backlash). Le formule polinomiali, come il costo in mana, diventano formule-dato se C1 è fatta. Il testo d'aiuto lo
genera il server. Nota a margine: il vincolo `valore >= 0` di `regola` (`models.py` 1820) vieterà un giorno una regola
negativa. È un limite di sistema, non una regola del gioco.
**Sforzo**: 4–6 h per i numeri puri. **Rischio**: basso.

### C3. Tre copie delle formule: mockup, backend, mock del frontend

`API.md` (riga 4) dice che le regole vivono «solo nel backend». Eppure `frontend/src/api/mock.ts` (788 righe) dice di
sé: «qui (e solo qui) le regole sono replicate» ed è una «copia di mockup/rules.js». La copia **è già divergente**:
l'evasione usa `LCK` per codice invece del flag `fortuna`, e la vita e la sua rigenerazione sono derivate fisse invece
di risorse-dato. Copre circa 15 delle 433 rotte e per molte sezioni risponde 503 («Avvia il backend»). L'ultimo commit
che la tocca è del 2 dicembre.

**Contraddizione tecnica**: sviluppare senza backend contro avere una sola verità. **Principi**: estrazione e copia a
basso costo. Il backend vero è già economico (SQLite, `app.seed --reset`) e diventa lui stesso la copia.

**Proposta**: togliere `mock.ts` e lo script `dev:mock`, e dichiarare `mockup/rules.js` un archivio di riferimento
visivo. **Sforzo**: 1 h. **Rischio**: basso. **Domanda all'autore**: usa ancora `dev:mock`?

### C4. Il seme vive nelle migrazioni

28 revisioni contengono un seme. Sei moduli dell'app le ricaricano con `importlib.util.spec_from_file_location` per
seminare un DB nuovo: `backlash.py` 35–49 (0095, 0096), `famigli.py` 63–95 (0074, 0084, 0085), `calendari.py` 379,
`maledizioni.py` 32, `oggetti.py` 1360. Ogni passo nuovo aggiunge così una revisione che semina e un aggancio
all'importlib.

**Contraddizione tecnica**: il seme deve stare nella revisione, per i DB esistenti, e fuori dalla revisione, per i DB
nuovi e per il Master che vuole leggerlo. **Principi**: universalità, intermediario, copia.

**Risorsa decisiva**: l'import JSON del catalogo (D355, `catalogo_json.py`) esiste già. Risolve per nome e per alias,
fa la prova a secco e crea gli abbozzi.

**Proposta**: un file `seed/catalogo.json`, prodotto una volta con l'export dal DB seminato di oggi. `seed.py` lo
importa. Un seme nuovo è una modifica a quel file, e la revisione torna a essere solo schema. Funziona anche come
documentazione leggibile del «mondo di partenza» e come banco per un futuro LLM.
**Sforzo**: 6–10 h. **Rischio**: medio, perché alcuni test potrebbero contare sugli id del seme.

### C5. Migrazioni curate contro dati che verranno azzerati (D59)

Il 13% delle righe nuove sono migrazioni. Ognuna è «provata avanti e indietro» (`STATO_PRODOTTO.md`). Inoltre
`ULTIMA_REVISIONE_STORICA = 71` (`tests/conftest.py` 654), mentre il DB vero è alla **0094** (verificato in sola lettura il 4 dicembre; `STATO_PRODOTTO.md` diceva 0088).
Così le prove delle revisioni 0072–0094 girano ancora nella serie normale. `TEST.md` stesso le descrive come «metà del
tempo della serie», e dice che «non proteggono niente di nuovo».

**Principi**: scartare e recuperare, azione preliminare.

**Proposta (a)**: alzare la soglia a 94. È una riga, rischio nullo, ed è la regola che `TEST.md` già prescrive.
**Proposta (b)**: all'hosting comprimere 0001–0096 in una revisione base unica, che D59 rende possibile.
**Domanda all'autore**: quando? Prima dell'hosting conviene anche smettere di scrivere i `downgrade` dei semi.

### C6. Il portatore polimorfo pagato tabella per tabella

41 vincoli «esattamente uno fra pg_id, npc_id, …» in `models.py`, 27 tabelle con `npc_id`, 15 con `creatura_id`.
Il passaggio «tipo → modello» è scritto in almeno 12 dizionari: `gesto.ENTITA` (37), `oggetti.TIPI_PORTATORE` (64),
`pg_abilita.TIPI` (117, solo pg/npc), `status_istanze.TIPI` (104), quattro in `missioni.py` (240, 525, 714, 1047),
`regni.TITOLARI/AMMINISTRATORI/OCCUPANTI` (68–70), `reputazione.TIPI` (35), `visione.py` 161. Il vocabolario non è
nemmeno uniforme: `visione` usa la chiave «png», gli altri «npc». Dare a un tipo nuovo una capacità costa una
revisione: D282, titoli e classi ai PNG, ha richiesto la 0066. È proprio il contrario di «se gli do la passiva Volo,
vola».

**Principi**: intermediario, unione.

**Proposta minima**: un registro solo, `entita.py`, con tipo → (modello, colonna, nome mostrato). Ogni sistema dichiara
quali tipi ammette. **Sforzo**: 3–4 h. **Rischio**: basso.
**Proposta grande (domanda all'autore)**: una tabella `portatore`, con un id per ogni PG, PNG, esemplare, regno o
organizzazione, che le tabelle di possesso referenziano. Con D59 è molto più economica **prima** dell'hosting che dopo.
Il tempo asincrono la tocca: un portatore con il suo «presente» sarebbe il punto naturale dove appenderlo
(inferenza; non lo risolvo qui).

### C7. I documenti scritti a mano divergono dal codice

- `STATO_PRODOTTO.md`, scritto oggi alle 17:49, dice «D1–D390, revisione 0094». Ma HEAD è D391/0095 e `DECISIONI.md`
  arriva già a D394.
- `TEST.md` dice `ULTIMA_REVISIONE_STORICA` «oggi 0071», e i tempi della serie sono misurati su 1328 test.
- `API.md` (2646 righe) è scritto a mano, mentre FastAPI genera già lo schema OpenAPI (`main.py` 55, spento solo in
  produzione).
- Il giro 6, punto 10, è ancora in attesa: ogni lavoro in parallelo va in conflitto in fondo a DECISIONI,
  DA_RIVEDERE e API.

**Principi**: self-service (il documento si genera da sé), segmentazione.

**Risorse**: `scripts/schema_md.py` genera già `SCHEMA_TABELLE.md`; l'OpenAPI esiste.

**Proposta**: generare dall'OpenAPI lo scheletro di `API.md` (rotte, parametri, ruoli) e lasciare a mano solo le
regole trasversali. Generare la testata di `STATO_PRODOTTO.md` (ultima D, ultima revisione, numero di test). Accettare
la segmentazione del giro 6 (un file per lavoro, unito alla fine).
**Sforzo**: 3–5 h. **Rischio**: basso.

### C8. Rinfrescare spesso contro rileggere tutto

La Plancia del Master e quella del giocatore interrogano il server ogni 5 s, lo Scontro ogni 3 s
(`usePolling`, `Plancia.tsx` 71, `Scontro.tsx` 67). Il punto 1 del giro 2 (dividere `board`) non è fatto. Con 6
giocatori non è un problema; con l'hosting o con un LLM che interroga lo diventa (inferenza).

**Principi**: retroazione, «al contrario» (il server dice se c'è qualcosa di nuovo).

**Risorsa**: `memo.py` tiene già una generazione delle scritture e `PRAGMA data_version` (283–334), e `DEPLOY.md` 46
garantisce un worker solo.

**Proposta**: un `ETag` dalla generazione e il 304 sulle rotte interrogate. **Sforzo**: 3–4 h. **Rischio**:
basso-medio. Il tempo asincrono lo vincola: con un presente per giocatore la «novità» potrebbe diventare per PG.

### C9. Vocabolari chiusi: i verbi del telaio e i nomi del mondo mescolati

`_TIPI_VOCE` (`models.py` 10), gli eventi, le azioni e i tipi di `mech.py` (31–132) sono **verbi del telaio**: il codice
deve saperli eseguire. Che siano chiusi è giusto, ed è lo «scaffold deterministico». Accanto a loro stanno però **nomi
del mondo** chiusi nel codice:
- `RARITA` (8 livelli, `rules.py` 46), con `crescita_<rarità>` che moltiplica le chiavi di `regola`;
- `RELATIONS`, `TRUST_LEVELS`, `RACES_KNOWN`, `RACE_TEMPLATES`, `TITLE_EX`, `SKILL_TYPES`, `ENVIRONMENTS`
  (1110–1213), molti ereditati dal mockup.

Ce n'è anche uno per nome nel motore: l'etichetta «Arma» dell'attacco base (`engine.py` 2463), che nessun seme crea
(D368, ipotesi 1).

**Principio**: separazione per livello. I verbi restano nel codice, i nomi diventano voci.

**Proposta**: un censimento con `grep` per trovare quali di questi elenchi sono morti (inferenza: `TRUST_LEVELS` e
`RACE_TEMPLATES` sembrano letti solo da `rules.py`) e toglierli. Poi seminare l'etichetta «Arma» per id.
**Sforzo**: 2–3 h. **Rischio**: basso. **Domanda all'autore**: la scala delle rarità diventa un catalogo (ordinato,
con i suoi numeri), oppure otto livelli sono parte del telaio?

### C10. Limiti di sistema nascosti nell'interfaccia

Oggi il limite di tre sfere per incantesimo è caduto. La 0096 dice che stava «solo nel programma (la Forgia, la
richiesta), mai nel database» (diff di `wizardsMagic.tsx`: `sel.length >= 3`). È il sintomo di un'altra
contraddizione: l'interfaccia serve a guidare, ma non deve legiferare.

**Principio**: azione preliminare.

**Proposta**: una ricerca nel frontend dei `disabled`/`length <`/`>= N` che rappresentano regole di gioco. I tetti
tecnici, come 5000 caratteri o i limiti di `config.py`, restano. Ogni regola trovata si legge da `/rules`.
**Sforzo**: 2 h. **Rischio**: basso.

## 4. La classifica

| # | Ottimizzazione | Beneficio | Sforzo (h) | Rischio | Beneficio/sforzo |
|---|---|---|---|---|---|
| 1 | C5a, soglia storica a 94 | Serie più rapida, subito | 0,1 | nullo | ★★★★★ |
| 2 | C3, togliere `mock.ts` e `dev:mock` | Una copia delle regole in meno, 788 righe | 1 | basso | ★★★★★ |
| 3 | C2, costanti numeriche in `regola` | D26 vero per magia, morte, creazione, rarità | 4–6 | basso | ★★★★ |
| 4 | C6, registro unico dei tipi di entità | 12 dizionari → 1; «png»/«npc» uniformi | 3–4 | basso | ★★★★ |
| 5 | C7, documenti generati (API, stato) | Fine della deriva e dei conflitti | 3–5 | basso | ★★★★ |
| 6 | C9, censimento dei vocabolari morti, «Arma» per id | Meno codice ereditato dal mockup | 2–3 | basso | ★★★ |
| 7 | C10, limiti di gioco tolti dall'interfaccia | Libertà promessa (D392) anche altrove | 2 | basso | ★★★ |
| 8 | C4, seme come `catalogo.json` | Ogni passo futuro senza revisione di seme | 6–10 | medio | ★★★ |
| 9 | C1, derivate come formule-dato | Il cuore dell'IFR: le formule del Master | 8–12 | medio | ★★★ (valore più alto in assoluto) |
| 10 | C8, `ETag` sulle rotte interrogate | Carico ridotto all'hosting e per un LLM | 3–4 | basso-medio | ★★ |
| 11 | C5b, revisione base unica all'hosting | 97 revisioni → 1 | 2–3 | medio | ★★ (al momento giusto) |
| 12 | C6 grande, tabella `portatore` | Capacità nuove senza revisione | 15–25 | alto | ★ (ma conviene prima di D59) |

## 5. Da che cosa partirei

1. **C5a e C3 insieme**: meno di due ore, rischio quasi nullo. Accorciano la serie dei test che ogni passo paga e
   tolgono l'unica copia delle regole che contraddice `API.md`.
2. **C2, le costanti in `regola`**: è il passo più corto verso l'IFR, perché la strada l'ha appena tracciata il
   backlash (D391) con lo stesso schema. Prepara anche C1: una volta censite le formule, si vede quali opzioni deve
   avere la formula-dato.
3. **C4, il seme come catalogo JSON**: riusa uno strumento finito (D355) e taglia la parte più ripetitiva del costo
   di ogni passo (revisione di seme, `importlib`, `downgrade`). Fatto prima di C1, permette di seminare le derivate
   come dati senza una revisione apposta.

## 6. Domande per l'autore

1. Le derivate (precisione, evasione…) diventano voci del catalogo come le risorse? (C1)
2. La scala delle rarità è un catalogo o fa parte del telaio? (C9)
3. `dev:mock` serve ancora? (C3)
4. Quando comprimere le revisioni in una base unica: all'hosting o prima? E i `downgrade` dei semi si possono smettere
   di scrivere? (C5)
5. Una tabella `portatore` unica prima dell'hosting, sapendo che sarebbe anche il punto dove appendere il presente di
   ciascun giocatore? (C6)
6. I documenti per lavoro, uniti alla fine (giro 6, punto 10), e `API.md` generato? (C7)
