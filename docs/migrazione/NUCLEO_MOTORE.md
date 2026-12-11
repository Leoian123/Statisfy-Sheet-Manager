# Nucleo del motore: un portatore dentro e fuori dal motore (analisi)

Stato: **fatto** (30/11/2026, ramo `migrazione/entita`): vedi «Che cosa è stato fatto» in fondo. L'analisi qui sotto è quella di partenza (commit `bb815b7`): i numeri di riga sono di allora.
Direzione approvata dall'autore: **un solo nucleo senza interfaccia** che carica tutto ciò che un portatore (PG, PNG,
esemplare di creatura) porta in un combattente del motore e riscrive ciò che è cambiato. Il motore resta puro.
Lo scontro strutturato diventa uno strato **facoltativo** sopra il nucleo (ordine dei turni, più combattenti,
storia, annulla). Plancia e tempo chiamano il nucleo direttamente. Niente casi per tipo di portatore o per nome
(D112, D119).

Abbreviazioni: **A** = scontro strutturato (`app/routers/scontri.py`); **B** = «Usa abilità» e uso di un oggetto dalla
plancia (`app/routers/ability_use.py`, `app/routers/oggetti_pg.py`); **C** = Danno / Cura / Spendi / Fine turno /
Nuovo scontro / Morte della plancia (`app/routers/combat.py`); **D** = fuori dagli scontri (`app/status_istanze.py`,
chiamato da `app/tempo.py`, `app/routers/tempo.py`, `routers/status.py`, le concessioni). I numeri di riga sono quelli
del commit indicato.

## 1. Le quattro strade oggi

### 1.1 Chi costruisce il combattente

- A e B usano lo stesso costruttore, `scontri.pg_combatant` (scontri.py:181-206), più `pull` / `push` in A
  (scontri.py:345-416). Per le creature A usa `creature_combatants` con un esemplare salvato (scontri.py:236-264).
- D ha un secondo costruttore, `status_istanze._stato_di` (status_istanze.py:933-965), con campi diversi.
- C non costruisce nulla: non usa il motore, lavora direttamente su tabelle e JSON.
- (Il simulatore, `routers/simulatore.py:58-129`, usa `pg_combatant` senza salvare: resta fuori dal nucleo.)

### 1.2 Pezzo per pezzo: cosa entra (carica) e cosa torna (salva)

| Pezzo | A scontro | B plancia «Usa abilità» / oggetto | C plancia danno, cura, fine turno… | D fuori dagli scontri |
|---|---|---|---|---|
| Risorse attuali (HP, MP, SP, altre) | carica `pg_combatant` :184,191-195; ogni azione `pull` :363-368; esemplare solo HP/MP/SP (`CAMPI_SISTEMA`) :377-381. Salva PG tutte :405; esemplare HP/MP/SP :395-399 | carica `pg_combatant` (chi usa, PG bersaglio); creatura dell'incontro da `live.hp` del JSON della Forgia ability_use.py:99-104. Salva chi usa tutte :300; **PG bersaglio solo HP** :308; creatura in `live.hp` :309-321 | niente motore: `resources_of` / `risorse.scrivi` combat.py:30-39 | tutte, `_stato_di` :947-953. Salva **solo le cambiate** `_scrivi_risorse` :986-994, e `tempo._con_scatti` tempo.py:126-128 |
| Massimi e rigenerazione | all'ingresso; ogni azione `_aggiorna_valori` :209-233. Massimo dell'esemplare scritto :398-399 (D125) | al momento, `pg_combatant` | `maxes_of` combat.py:66 | `rules.resource_maxes` :948 |
| Statistiche, calcolo, tetti | :188,196-198; ogni azione :214-219; con le passive condizionate `uso_azione` :166-178 | come A (`pg_combatant`, `uso_azione` ability_use.py:153); bersaglio «a voce» con statistiche fittizie :107-111 | — | PG e PNG :949,954-957; esemplare nessuna (D205) |
| Status (righe) | `SI.carica` all'avvio :655 e in `pull` :382; salva `SI.salva` in `push` :389 | `SI.carica` :140; `SI.salva` :281 | `SI.assorbi` cambia le righe a mano status_istanze.py:1445-1469; `alla_morte` :1472 | `_stato_di` :958; `sincronizza` in `_esito` :1048 e `Scorrere.salva` :1379; `passa_tempo` senza motore :1124-1137 |
| Status come tratto | `carica_su` :722, **senza `scatto_s`**; mai scritti (3630) | come A | `assorbi` legge solo le righe: **uno scudo tratto non assorbe** | con `scatto_s` da `tratto_scatto` :959-960; salvati `Scorrere.salva` :1392 |
| Ricariche a turni | **non entrano** (`pg_combatant` :199-205 porta solo le lunghe); vivono nello stato, mai scritte (scelte 1136, 1517, 1911) | entrano `_ricariche` ability_use.py:121-122; salva **solo l'abilità usata** `ricariche.usa` :289 | «Nuovo scontro» e morte `azzera_turni` combat.py:177,248; fine turno con `tempo.avanza_tempo` :129 | entrano `_ricariche_su` :878-879; salva `_usi_delle_passive` :929 |
| Ricariche lunghe e usi fatti | solo all'ingresso :201-205 (non rilette: 1136); salva `ricariche.dallo_scontro` :409-412 (solo le chiavi che lo stato conosce, ricariche.py:222) | entrano :123-124 | — | entrano :880-881 |
| Scudo speso delle passive (`passiva_spesa`) | `spese_su` all'avvio :657, in `aggiungi` :868, in `pull` :372; salva `scrivi_spese_da` :416 (D219) | **non entra e non torna** (scelta 3601) | `assorbi` **non lo vede** | entra `_ricariche_su` :883; salva `_usi_delle_passive` :920 |
| Usi contati dal motore (`contatori`: scudo esaurito, salvavita) | restano nello stato; arrivano alle tabelle solo se fanno partire una ricarica **lunga** | **ignorati**, tranne l'abilità usata | — | `_usi_delle_passive` → `ricariche.usa` :921-930 |
| Abilità | attive, passive, usi degli oggetti `abilities_of` :142-148, rilette in `pull` :360 | come A | — | **solo le passive** `passive_di` :858-867 (scelta 3500) |
| Usi e cariche degli oggetti | in `abilities_of`; prima `_cariche` :561-568, dopo `_consuma` :553-558; a fine turno 6 s `_cariche_a_fine_turno` :583-590 | prima `puo_usare` oggetti_pg.py:135, dopo `oggetti.consuma` :158 | — (fine turno: `tempo._ricariche` tempo.py:61) | `oggetti.passa_cariche` tempo.py:61 |
| Posizione | letta da `characters.combat.position` :194, poi vive nello stato; **mai riscritta** | letta; il motore la può cambiare (engine.py:2075-2079); **non riscritta** | si scrive solo a mano: `PATCH` characters.py:262-267 | non entra (vale «Mischia») |
| «vivo» | falso a 0 HP (engine.py:2950); `pull` rialza chi è curato fuori :369-370 | come A: un PG bersaglio a 0 HP non riceve cure (engine.py:1446) | — | sempre vero (:957, scelta 3620); `Scorrere` lo tiene a `hp > 0` per ogni scatto :1321,1336,1340 |
| Portatori ammessi | PG ed esemplari; **nessun PNG** (`start` / `aggiungi` accettano solo `pg_ids` e creature) | chi usa: PG; bersaglio: PG, creatura dell'incontro (**non un esemplare**), «a voce» | solo PG | PG, PNG, esemplari |
| Tabelle del catalogo nello stato | `pull` :351-352 ogni azione | `stato_temporaneo` :138 | — | :962-963 |

Insight, progresso, rami: nessuna delle quattro strade li porta al motore, e il motore non li legge. Restano fuori dal nucleo.

### 1.3 Che cosa dimentica ogni strada rispetto alle altre

- **A** non vede le ricariche a turni nate fuori; non rilegge le ricariche lunghe dopo l'ingresso (il tempo fatto
  passare fuori a scontro aperto viene sovrascritto da `dallo_scontro`, e una ricarica finita fuori rinasce); non porta
  `scatto_s` dei tratti; non ammette PNG. «Annulla» (:881-900) riscrive lo stato di prima ma **non toglie una ricarica
  lunga partita nell'azione annullata** (`dallo_scontro` tocca solo le chiavi note) e **non restituisce copie e
  cariche di oggetti** consumate da `_consuma` o passate in `_cariche_a_fine_turno`.
- **B** dimentica lo scudo speso e gli usi delle passive (3601: il salvavita dalla plancia non è un uso), le risorse del
  PG bersaglio diverse dagli HP, la posizione cambiata dal motore, gli status messi su una creatura dell'incontro
  (non è un portatore: `SI.salva` li scarta, status_istanze.py:845-848). Conta due volte la stessa regola: il motore
  fa partire la ricarica nello stato (engine.py:2385-2395) e la rotta la rifà a parte con `ricariche.usa` e un
  `per_ricarica` calcolato prima dell'azione (ability_use.py:268,289).
- **C** non passa dal motore: il danno a mano non vede scudi delle passive (D219), scudi tratto (D217),
  invulnerabilità, salvavita, inneschi «quando vieni colpito» (D214); la cura non vede l'anti-cura.
- **D** non carica le abilità attive (voluto, 3500) né la posizione; per il resto è oggi la strada più completa.

### 1.4 `characters.combat` (JSON della plancia) e le tabelle vere

| Chiave | Chi la usa | Sovrapposizione |
|---|---|---|
| `log` | registro del PG, scritto da molte rotte (combat.py, ability_use.py:298, tempo, forge.py:635-650, status_istanze.py:1617,1681) | nessuna: è della plancia |
| `turn` | contatore della plancia (`rules.end_turn` rules.py:1893; reset combat.py:176; riposo forge.py:491) | nessuna; non è il turno di uno scontro |
| `position` | `pg_combatant` :194, `PATCH` characters.py:262 | è anche nello stato di A; non torna mai indietro |
| `cooldowns` | promemoria scritti a mano prima del catalogo; scalano `tempo._ricariche` tempo.py:62-65, `rules.passa_ricariche` rules.py:1828; svuotati da reset e morte | **doppione** delle righe `ricarica` (D86); non bloccano nulla |
| `effects` | «Effetti di prima», solo rimovibili combat.py:147-167 (scelta 164) | **doppione** di `status_istanza` (D52); inerti |

## 2. Differenze che sono regole e differenze che sono incidenti

**Volute (restano, come parametro del contesto, mai come caso per tipo di portatore):**
1. Fuori dagli scontri lo stato porta solo le passive (D202, scelta 3500).
2. Le ricariche a turni della scheda non entrano nello scontro, e quelle dello scontro restano lì; «Nuovo scontro» e
   la morte le svuotano (scelte 1136, 1137, 1517, 1911). Sono scelte, non decisioni dell'autore: vedi domanda 2.
3. Le ricariche lunghe che lo scontro conosce valgono dallo stato (1136).
4. Fuori dagli scontri «a terra» è solo 0 HP: il combattente resta vivo (3620, scelta 153).
5. Gli usi per scontro della meccanica (`usi`) non si contano fuori (3501, ultima frase); gli inneschi d'inizio e fine
   turno solo in scontro (D221).
6. I tratti non diventano mai righe (3630, D217); lo status dato a chi lo ha come tratto vive a parte (D223).
7. Lo scudo delle passive è uno solo (D219, 3600): A e D sono allineate.

**Incidenti (nessuna decisione li vuole):**
1. B non legge né salva lo scudo speso e gli usi delle passive (3601, REGOLE/tempo_e_durate.md «Da fare»).
2. B salva solo gli HP del PG bersaglio (ability_use.py:308).
3. B tratta la creatura dell'incontro come numeri nel JSON (`live.hp`): terza custodia degli HP di una creatura,
   accanto a `pg_risorsa` degli esemplari; gli status che riceve si perdono.
4. B perde la posizione cambiata dal motore; B ricalcola la ricarica fuori dal motore (due conti della stessa regola).
5. C aggira il motore per danno e cura (scudi delle passive e dei tratti, inneschi): D52 è nata prima delle passive
   fuori dagli scontri (D202, D214, D219). Da confermare: domanda 1.
6. A: «Annulla» non toglie la ricarica lunga nata nell'azione annullata e non restituisce oggetti e cariche.
7. A non ammette PNG; B e C solo PG. Nessuna decisione lo dice: è il costruttore che manca (domanda 5).
8. Due costruttori (`pg_combatant`, `_stato_di`) con campi diversi: `portatore`, `tetti`, ricariche a turni,
   `passive_spese` e `vivo` in uno; `arma`, attacco base, `posizione`, `rif` nell'altro.
9. `cooldowns` ed `effects` nel JSON della plancia: dati di prima, inerti (D52, D59).
10. `scatto_s` dei tratti non entra in A e B: oggi innocuo (in scontro scattano a inizio turno), da allineare.

## 3. Il nucleo proposto

Modulo nuovo `app/portatore_motore.py`. Non scrive mai una tabella da sé: passa dagli scrittori che esistono.

```python
@dataclass(frozen=True)
class Pezzi:
    """Cosa entra, deciso dal contesto (regole sopra), mai dal tipo di portatore."""
    abilita: Literal["passive", "tutte"] = "tutte"   # 3500: fuori dagli scontri "passive"
    ricariche_a_turni: bool = True                   # 1136: lo scontro strutturato oggi False (domanda 2)
    vivo_a_zero: bool = False                        # 3620: fuori dagli scontri True

@dataclass
class Caricato:
    portatore: Portatore            # Character | Npc | CreaturaIstanza
    cid: str                        # id del combattente nello stato
    foto: dict                      # ciò che si è letto: risorse, massimi, contatori, ricariche, spese, scatti dei tratti

def carica(db, p: Portatore, *, cid: str, lato: str = "alleati", pezzi: Pezzi = Pezzi(),
           tab: dict | None = None) -> tuple[dict, Caricato]:
    """Il combattente nella forma del motore, con tutto ciò che il portatore porta."""

def stato(db, combattenti: list[dict]) -> dict:
    """E.new_state con codici delle risorse e catalogo degli status: uno o molti combattenti."""

def rileggi(db, state: dict, c: Caricato) -> None:
    """Le tabelle sono la verità: aggiorna nello stato ciò che è cambiato fuori (oggi `pull`)."""

def salva(db, state: dict, caricati: list[Caricato], *, utente: int | None, veicolo: str) -> list[dict]:
    """Riscrive solo ciò che differisce dalla foto. Non fa commit. Ritorna per ognuno {registro, richieste, …}."""

def prima_dell_uso(db, chiave: str) -> None    # cariche di un oggetto (oggi `_cariche`, `puo_usare`)
def dopo_l_uso(db, chiave: str, note: list[str]) -> bool   # `oggetti.consuma`
```

**Cosa possiede.** La costruzione del combattente (un solo costruttore al posto dei due), la foto di ciò che ha letto
e il confronto alla fine. Le regole restano dove sono: nel motore e negli scrittori.

**Da chi scrive.**

| Pezzo | Lettura | Scrittura (scrittore unico che esiste già) |
|---|---|---|
| risorse e massimi | `serialize.bearer_input`, `risorse.per_scontro` | `risorse.scrivi` (accetta già PG, PNG ed esemplari, risorse.py:669); il massimo dell'esemplare con `risorse.scrivi_esemplare` (D125) |
| status, tratti | `SI.carica_su` (con `scatto_s`, come `_stato_di`) | `SI.sincronizza`, poi `togli_per_immunita`, `status.proponi_combinazioni`, `avvisa_scadenze`; `_scrivi_scatti_dei_tratti` |
| ricariche e usi | `ricariche.per_motore` | `ricariche.usa` per ogni uso contato in più rispetto alla foto (la strada di `_usi_delle_passive`); `ricariche.dallo_scontro` / `imposta` solo per le chiavi lunghe cambiate rispetto alla foto |
| scudo speso | `ricariche.spese` (`SI.spese_su`) | `ricariche.scrivi_spese` (`SI.scrivi_spese_da`) |
| abilità | `uso.per_motore` + `oggetti.usi_per_motore` (o solo passive) | — |
| oggetti | `oggetti.cariche_di` | `oggetti.consuma`, `oggetti.passa_cariche` |

Scrivere **solo le differenze dalla foto** risolve anche le sovrascritture: ciò che è cambiato fuori mentre lo stato
era aperto non si tocca, se lo stato non lo ha cambiato.

**Uno o molti.** Un combattente che non è un portatore salvato (evocazione, bersaglio «a voce») sta nello stato ma
non ha un `Caricato`: il nucleo non lo legge e non lo scrive, come oggi `SI.salva`. Con molti portatori lo stesso
`salva` gira su tutti, poi l'immunità (D203) e le combinazioni sull'intero stato.

**Le quattro strade diventano chiamanti sottili.**
- **D**: `_stato_di` = `carica(p, pezzi=Pezzi(abilita="passive", vivo_a_zero=True))` + `stato`; `_esito` e
  `Scorrere.salva` = `salva`. `passa_tempo` senza scatti resta com'è (non serve il motore).
- **B**: `stato_temporaneo` = `carica` di chi usa e del PG bersaglio + `stato`; `esegui` = `E.act` + `salva` + la riga
  del registro della plancia. Sparisce la chiamata a parte a `ricariche.usa`. Scudo speso e usi delle passive tornano
  da soli (chiude 3601).
- **C**: reset e morte restano operazioni sulle tabelle (`azzera_turni`, `alla_morte`); fine turno già passa da
  `tempo.avanza_tempo`. Danno e cura passano dal nucleo solo se l'autore lo conferma (domanda 1).
- **A**: `pg_combatant` e l'ingresso degli esemplari = `carica`; `pull` = `rileggi` per ogni combattente; `push` =
  `salva`.

**Resta solo nello strato dello scontro:** ordine e turni, finestre di reazione, storia e «Annulla», versione e blocco
ottimistico, `uso_abilita` con `scontro_id`, `fine_scontro` (D51, D126), uscita, la regola 1136 (come `Pezzi`), le
cariche che passano a fine turno del portatore. «Annulla» non può usare le differenze: riscrive lo stato di prima per
intero, e deve salvare nella storia anche ciò che il nucleo non tiene nello stato (copie e cariche degli oggetti,
ricariche lunghe nate dopo).

**`characters.combat`.** Restano `log` e `turn` (della plancia). `position`: dipende dalla domanda 3. `cooldowns` ed
`effects` si tolgono con il codice che li legge (`tempo._ricariche` :62-65, `rules.passa_ricariche`, la rotta
`DELETE /combat/effects`, «Effetti di prima» nel frontend). Per D59 non si convertono: basta una revisione Alembic
(0058) che toglie le due chiavi e scrive nel registro quante ne toglie, oppure nessuna revisione e le chiavi
ignorate.

## 4. Rischi e ordine dei passi

Ogni passo lascia verdi i test. Si lanciano solo i file toccati (`pytest -q tests/test_<file>.py`), e la serie
intera (`-n auto`, ~3,5 min, docs/TEST.md) solo alla fine di un passo grande.

1. **Test di caratterizzazione** (nessun codice): per ogni strada, ciò che oggi carica e salva, pezzo per pezzo,
   nella tabella del §1.2. Fanno da rete.
2. **Nucleo da D**: spostare `_stato_di`, `_ricariche_su`, `_scrivi_risorse`, `_usi_delle_passive` in
   `portatore_motore` senza cambiarli; D li chiama. File: `test_status_istanze`, `test_pacchetto_d/e/f`.
3. **Foto e differenze**: `salva` scrive solo ciò che differisce. Test nuovi sul nucleo (sotto).
4. **B sul nucleo**: chiude gli incidenti 1, 2, 4. Test: scudo speso letto e salvato dalla plancia, salvavita che
   conta un uso, MP del PG bersaglio salvati. Aggiornare REGOLE/tempo_e_durate.md («Da fare») e DECISIONI (nuove
   scelte che superano 3601).
5. **A sul nucleo** con `Pezzi(ricariche_a_turni=False)`: `pg_combatant` e `pull`/`push` diventano chiamate al
   nucleo. File: `test_scontri`, `test_oggetti_b/c/d`. Rischio: il blocco ottimistico; `salva` resta dentro `_salva`,
   nella stessa transazione.
6. **«Annulla»** completo (incidente 6), con la storia che porta anche oggetti e ricariche.
7. **C**: danno e cura dal nucleo, se la risposta alla domanda 1 è sì.
8. **Creatura dell'incontro come esemplare** (domanda 4) e **PNG** (domanda 5).
9. **Pulizia di `characters.combat`** (revisione 0058 se si sceglie di toglierle dai dati).

Nessun dato deve spostarsi per i passi 2-7: le tabelle (`ricarica`, `passiva_spesa`, `tratto_scatto`,
`status_istanza`, `pg_risorsa`) ci sono già. Una revisione serve solo al passo 9 e, se la posizione diventasse una
colonna, alla domanda 3.

**Test del nucleo da solo** (`tests/test_portatore_motore.py`, senza HTTP):
- `carica` e poi `salva` senza toccare lo stato: nessuna scrittura (sessione senza oggetti sporchi);
- per PG, PNG ed esemplare: le stesse chiavi nel combattente, tranne ciò che il portatore non ha (statistiche
  dell'esemplare, D205); nessun ramo per tipo nel nucleo;
- risorse: solo quelle cambiate; massimo dell'esemplare scritto;
- status: applica, rimuovi, modifica; un tratto non diventa riga; `scatto_s` del tratto letto e riscritto;
- scudo speso: letto, ridotto, riscritto; esaurito = un uso che fa partire la ricarica e toglie la riga;
- usi contati → `ricariche.usa` una volta per uso; una ricarica cambiata fuori dopo `carica` non viene sovrascritta;
- `Pezzi(abilita="passive")` non porta le attive; `vivo_a_zero` rispettato;
- due portatori nello stesso stato, uno che mantiene uno status sull'altro (D124): `salva` scrive l'origine;
  un'immunità arrivata con l'azione toglie lo status già addosso (D203);
- un combattente senza portatore (evocazione) è ignorato.

## 5. Domande per l'autore

1. **Danno e cura dati a mano dalla plancia passano dal motore?** Oggi il danno consuma solo gli status Scudo (D52) e
   la cura è un numero. Al tavolo cambierebbe: assorbono anche lo scudo delle passive e gli scudi dei tratti,
   valgono invulnerabilità e salvavita, scattano «quando vieni colpito» e la soglia di vita; la cura sente
   l'anti-cura. **Proposta:** sì, come danno senza autore (D220), di tipo puro finché non si sceglie un tipo.
   Senza risposta: resta com'è.
2. **Le ricariche sono una sola, come lo scudo (D219)?** Oggi una ricarica a turni partita dalla plancia non vale
   nello scontro e viceversa, e il tempo fatto passare fuori a scontro aperto non accorcia una ricarica lunga che lo
   scontro conosce. **Proposta:** sì, le tabelle sono la verità e lo scontro le rilegge prima di ogni azione;
   «Nuovo scontro» e la morte svuotano ancora quelle a turni (1137). Senza risposta: resta la scelta 1136.
3. **La posizione è della plancia del PG o solo dello scontro?** Oggi un'abilità che sposta, usata dalla plancia o in
   scontro, non cambia la posizione scritta sulla plancia. **Proposta:** resta un dato della plancia; ciò che il
   motore cambia torna lì (per ogni portatore che ha una plancia). Senza risposta: si legge e non si riscrive, come
   oggi.
4. **Una creatura dell'incontro avviato è un esemplare salvato anche quando la colpisce un'abilità dalla plancia?**
   Oggi è un numero nel JSON dell'incontro e gli status che riceve si perdono. **Proposta:** sì, «Avvia» crea gli
   esemplari come uno scontro, e `live.hp` sparisce.
5. **I PNG entrano negli scontri e sono bersagli dalla plancia?** Oggi no, senza una decisione che lo dica. Con il
   nucleo costa poco. **Proposta:** sì (D112: nessuna differenza per tipo di portatore).
6. **«Annulla» restituisce anche oggetti consumati e cariche spese?** Oggi no. **Proposta:** sì, l'azione annullata
   non è mai avvenuta.
7. (Scelta tecnica a rischio, da confermare) **Dopo il motore le ricariche si scrivono dagli usi contati**
   (`ricariche.usa`, una regola sola) e non copiando lo stato finale del motore, che per le ricariche a turni conta un
   turno in più (engine.py:2389). **Proposta:** dagli usi contati, più le sole ricariche lunghe cambiate.

## Risposte dell'autore (30/11)

- Domanda 1: il numero scritto a mano è il risultato deciso al tavolo e diventa una **rettifica** del Master (D225); un colpo passa dall'operazione unica «chi usa quale abilità su quali bersagli» (D224). Spariscono «Danno», «Cura» e «Spendi» della plancia e la strada 3 (`routers/combat.py`) con lo stato `characters.combat` che non serva più (posizione e registro restano finché servono).
- Domande 4 e 5: assorbite da D224 — PG, PNG, esemplari e bersagli «a voce» sono voci di un'unica lista di entità.
- Domanda 2: una sola ricarica (D226). Domanda 3: la posizione torna sulla plancia (D227). Domanda 6: «Annulla» riporta tutto (D228).
- Domanda 7 (tecnica): le ricariche si scrivono dagli usi contati più le sole ricariche lunghe cambiate, come fuori dagli scontri.
- Il Simulatore (`routers/simulatore.py`) è una quinta strada verso il motore: diventa la **stima** dell'operazione unica.

## Che cosa è stato fatto (30/11)

Scelte tecniche 3650–3669 in DECISIONI_TECNICHE; domande e cose non fatte in [DA_RIVEDERE_2026-12-11.md](archivio/DA_RIVEDERE_2026-12-11.md) «Nucleo del motore».

1. **Il nucleo**: `app/portatore_motore.py` (`carica`, `stato`, `rileggi`, `salva`, `foto_tabelle`, `fotografa_tabelle` e
   `ripristina_tabelle` per «Annulla»), con `Pezzi` per il contesto (`FUORI`: solo le passive, vivo a zero). La
   foto delle risorse è quella delle tabelle; le ricariche si scrivono dagli usi contati più il tempo che lo stato ha
   fatto passare (`ricariche.scala`). Test da solo: `tests/test_portatore_motore.py`.
2. **D (fuori dagli scontri)**: `status_istanze._stato_di` è `carica(FUORI)`; `_esito` e `Scorrere.salva` sono `salva`.
   Spariti `_ricariche_su`, `_scrivi_risorse`, `_usi_delle_passive`.
3. **Il gesto unico** (D224): `app/gesto.py` e `POST /api/gesto` (stima / applica, uno o più bersagli, la lista unica
   delle entità `GET /api/gesto/entita`). «Usa abilità» della plancia e l'uso di un oggetto (B) sono forme di
   richiesta sopra il gesto; la creatura bersaglio è un esemplare (sparito `live.hp` come bersaglio).
4. **Il Simulatore** è la stima del gesto per ogni abilità (`stima_tutte`); `routers/simulatore.py` non c'è più.
5. **Lo scontro (A)** sopra il nucleo: `pull` = `rileggi` per ogni portatore, `push` = `salva`; i PNG entrano
   (`png`); D226 (le ricariche si rileggono, anche a turni; uno scontro nuovo comincia senza quelle a turni), D227 (la
   posizione torna sulla plancia), D228 (la storia porta la foto delle tabelle).
6. **C (la plancia)**: via `combat/action` (danno, cura, spendi, ripristina) e `combat/effects`, con
   `status_istanze.assorbi`; la rettifica del Master è `POST /api/rettifiche` (D225); `PATCH` delle risorse solo
   Master. Restano fine turno, «Nuovo scontro», morte e posizione.
7. **`characters.combat`**: la revisione 0058 toglie `cooldowns` ed `effects` (nessuno li legge più); restano
   `position`, `turn`, `log`, `log_at`.
8. **Interfaccia**: un componente per il gesto (`components/combat/Gesto.tsx`) nella plancia del PG e in quella del
   Master (lì con la scelta di chi agisce); il Simulatore sulla stessa operazione; la rettifica (`components/Rettifica.tsx`)
   per il Master nell'HUD della plancia e sulle schede del gruppo. Via i −/+ delle risorse, «Danno», «Cura», «Spendi» e
   «Effetti di prima».

Non fatto: creare gli esemplari all'«Avvia» dell'incontro della Forgia (domanda 4); l'interfaccia per far entrare i
PNG in uno scontro.
