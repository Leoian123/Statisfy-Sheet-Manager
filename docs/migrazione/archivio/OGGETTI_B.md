# Oggetti, pacchetto B — Comportamenti

Scelte tecniche del pacchetto B del [piano degli oggetti](../PIANO_OGGETTI.md) (D163–D166, D170, D140; D10, D30, D80,
D86, D113, D127, D135, D136), numeri **3100–3199**. Chi unisce le porta in [DECISIONI.md](../DECISIONI.md), «Scelte
tecniche». Costruito sopra il pacchetto A ([OGGETTI_A.md](OGGETTI_A.md)) e unito con il pacchetto C ([OGGETTI_C.md](OGGETTI_C.md)).

## Che cosa c'è

- **Indossare e togliere** (D163, D6): un'istanza si indossa in una delle alternative di slot della sua definizione e
  le occupa tutte; ogni altra copia che occupava uno di quegli slot torna nella borsa. Due mani è un'alternativa con
  due slot, nessun caso a parte. Il proprietario del PG o il Master, dalla scheda (Inventario) o dalle rotte.
- **I requisiti** (D10, D30): calcolati sul totale della scheda e mostrati su ogni copia (`requisiti_mancanti`); non
  vietano nulla, nemmeno indossare.
- **L'oggetto come fonte** (D113, D164, D135, D136): «Statistiche che dà» e «Che cosa concede», con lo stesso
  meccanismo di titoli, classi e dei; ogni riga dice quando vale, **mentre indossato** (proposto) o **mentre
  posseduto** (con l'avviso «vale anche dalla borsa»). Vincolata o no come ogni concessione. La stessa abilità da più
  oggetti è una sola istanza.
- **Difesa, Difesa magica, Blocco** senza il termine «equip» (scelta 3140): un'armatura o uno scudo dà il suo valore con
  una passiva concessa che porta un `somma` sulla derivata.
- **La Fede degli oggetti** (D140): una riga «FED +30» di un oggetto indossato entra nel totale della Fede (e nella
  colonna «Oggetti»), quindi nella potenza dei miracoli. Il test di D140 tolto dal pacchetto A torna
  (`test_oggetti_b.py::test_an_item_with_faith_raises_the_miracle_power`).
- **L'uso** (D165, D166): l'abilità attiva del catalogo che la definizione indica, con i suoi costi, la sua ricarica e i
  suoi bersagli, eseguita dalla stessa strada di «Usa abilità» (dalla scheda) e del motore di scontro (fra le azioni
  del PG). «Consuma 1» toglie una copia, e a zero l'istanza sparisce. L'arma è un oggetto il cui uso è un attacco: due
  armi impugnate, due attacchi; senza, l'attacco base.
- **Una fonte concede oggetti** (D170): una concessione non vincolata il cui oggetto è una definizione, con la quantità,
  consegnata quando si riceve la fonte. L'equipaggiamento iniziale delle classi diventa così (revisione `0050`), e la
  creazione del personaggio lo consegna con la classe.

**Cosa cambia al tavolo.** Un PG nuovo nasce con l'equipaggiamento della sua classe nella borsa (da indossare). Difesa e
Blocco non hanno più la parte dell'armatura e dello scudo nella formula: la dà l'abilità che l'oggetto concede, senza la
scala con VIT/100 (Difesa) e senza STR/40 (Blocco) (vedi «Da rivedere»). Gli oggetti di partenza delle classi non hanno
ancora né difesa né attacco: il Master scrive le abilità e le concede dall'oggetto.

## Revisione

| Revisione | Che cosa |
|---|---|
| `0050_oggetti_comportamenti` | `concessione.vale_se`, `fonte_statistica.vale_se`; `oggetto.uso_id` (FK `abilita`), `uso_consuma`, `uso_vale_se`; converte `classe.equip_iniziale` in definizioni e concessioni di oggetti e toglie la colonna |

Idempotente (colonne solo se mancano, definizioni e concessioni solo se mancano). Indietro: `equip_iniziale` torna con gli
oggetti che ogni classe concede (i dati di prima per gli oggetti del seed), le concessioni di o da oggetti e le statistiche
degli oggetti si tolgono con il registro (il programma di prima non le conosce; le consegne si tolgono, le istanze di
abilità concesse da un oggetto restano al personaggio come sue), le definizioni restano.

## Sui dati veri (copia in sola lettura, alla 0046)

Migrata la copia dalla `0046` alla `0050`, `verifica`: «Tutto a posto». Poi `0050` → `0049` → `0050`, di nuovo pulita.
- L'equipaggiamento iniziale di 4 classi diventa 12 definizioni nuove (sotto Armi a una mano, Armi a due mani, Armature,
  Scudi, Accessori, Libri, Strumenti) e 12 concessioni non vincolate. Il registro dice quali oggetti perdono bonus e
  danno base (9 su 12). Al ritorno, 0 definizioni nuove (ci sono già) e 12 concessioni di nuovo.

## Scelte tecniche

### L'oggetto come fonte (3100–3119)

**3100 — Gli stati di una fonte, un pezzo del registro delle fonti.** `concessioni.registra_fonte` accetta `stati` (gli
stati in cui una fonte si detiene) e `detentori_in`; ogni fonte detenuta porta `stati`, quelli di adesso. Ogni concessione e
ogni riga di statistica ha `vale_se` (vuoto per le fonti senza stati) e vale solo se il portatore detiene la fonte in quello
stato (`vale_nello_stato`). Così «mentre indossato / posseduto» non è un caso degli oggetti dentro le concessioni: è un dato
della riga, e il motore non chiede da dove viene (D164). Oggi solo l'oggetto dichiara stati.

**3101 — `vale_se` vuoto = il primo stato dichiarato, «indossato»** (D164: l'editor propone «indossato»). Su una fonte
senza stati `vale_se` → 422.

**3102 — Posseduto = una copia qualsiasi; indossato = una copia indossata.** Più copie della stessa definizione sono una
fonte sola (la più vecchia dà la data); l'esemplare di una creatura porta oggetti ma non riceve nulla da loro (come per
ogni concessione: solo PG e PNG).

**3103 — Ogni gesto che cambia lo stato lo dice alle concessioni** (`oggetti._cambio`): dare, spostare (per chi la lascia
e per chi la riceve), togliere, consumare, indossare (anche le copie rimesse nella borsa), togliere di dosso, cambiare gli
slot della definizione. Uno stato che comincia chiama `concessioni.acquisita(..., stato=...)`, che consegna le sole righe
non vincolate di quello stato; uno che finisce chiama `concessioni.persa`. Le note tornano nelle risposte.

**3104 — Una non vincolata si consegna ogni volta che lo stato comincia** (indossare di nuovo, ricevere di nuovo), come uno
status riapplicato (D90): un'abilità che il PG ha già dà un insight. Il limite di consegne della concessione lo ferma
(vedi «Da rivedere»).

**3105 — Ciò che un oggetto dà si scrive con una rotta a parte** (`PATCH /api/catalogo/oggetti/{id}/comportamenti`:
statistiche, concessioni, bonus, uso), con le stesse forme degli editor delle altre fonti (`concessioni.RigaIn`,
`statistiche_fonte.RigaIn`, `concessioni.BonusIn` con `vale_se`). Il resto della scheda resta com'era nel pacchetto A.

**3106 — L'oggetto entra fra le fonti senza modificatori** (`modificatori.SENZA_MODIFICATORI`) e fra quelle che hanno
«Statistiche che dà» (`statistiche_fonte.TIPI_FONTE`).

**3107 — La colonna «Oggetti» si calcola in lettura come la colonna «Titoli»** (`rules.oggetti_di`: i `somma` con
`origine.fonte_tipo = "oggetto"`), non è più un addendo della riga e, inviata nel PATCH della scheda, si ignora come
`titoli` (prima → 422).

### Difesa, Difesa magica, Blocco (3140–3149)

**3140 — Nessun parametro, quindi un `somma` sulla derivata.** Le formule di Difesa («VIT/10 + Difesa equip × (1 +
VIT/100)»), Difesa magica e Blocco («Blocco scudo + STR/40, solo con scudo») non dichiarano un parametro che un
modificatore possa indicare (`rules.DERIVATE`: hanno parametri solo evasione, bonus EXP, resistenze, bonus Fortuna e il
tetto). Come chiesto, nessuna regola nuova: il termine «equip» si toglie (Difesa = VIT/10, Difesa magica = INT/10, Blocco
= 0 entro il tetto) e un'armatura dà la difesa con una passiva concessa che porta un `somma` sul valore della derivata.
Tolte anche le letture morte di `item_bonus` (derivate, massimi delle risorse, rigenerazioni) e la funzione `equip`.
`EQUIP_FORMULA_KEYS` resta: chiavi riservate per i codici delle risorse. Il campo `bonus` delle derivate vale sempre 0.

### L'uso (3150–3169)

**3150 — L'uso è un'abilità attiva del catalogo indicata dalla definizione** (`oggetto.uso_id`), non una meccanica
copiata sulla definizione. Così l'uso ha tutto ciò che un'abilità ha (meccanica `mech.Mech`, costi, ricarica, bersagli,
tipo di danno obbligatorio D127 controllato da chi la salva) e l'editor delle meccaniche che esiste, ed è la stessa via di
D112 (ogni variazione rimanda a un'abilità del catalogo). La definizione dice in più `uso_consuma` (D166: «consuma 1» o
niente) e `uso_vale_se` (si usa mentre è indossato o mentre è posseduto; vuoto = indossato se l'oggetto si indossa,
altrimenti posseduto). Solo un'abilità di tipo `attiva` (vedi «Da rivedere»).

**3151 — Nel motore l'uso di un'istanza è una voce fra le abilità del PG** (`oggetti.usi_per_motore`): `id` =
`ogg:<istanza>`, `oggetto_istanza_id`, `abilita_id`, grado ed efficacia 1. `engine.chiave_uso` dà la chiave dell'abilità
anche a lui: ricarica e usi sono dell'abilità (D86), come per le sue istanze. Nessun paradigma.

**3152 — Dalla scheda, la stessa strada di «Usa abilità»**: `ability_use.py` separa lo stato temporaneo
(`stato_temporaneo`), la stima (`anteprima_di`) e l'esecuzione con il ritorno sulle schede (`esegui`: status D52,
ricarica, risorse, vita del bersaglio); la rotta dell'abilità aggiunge lo storico d'uso, quella dell'oggetto il consumo.

**3153 — Si consuma dopo l'azione riuscita** (`oggetti.consuma`), in scontro anche quando l'azione apre una finestra di
reazione (è già pagata). Lo scontro rilegge le azioni a ogni azione: un'istanza finita non c'è più.

**3154 — L'arma** (D165) è un oggetto il cui uso, pronto adesso, ha una meccanica di tipo `attacco`: lo dice la
meccanica, mai la categoria (`oggetti.armato`). Chi ne ha uno non riceve l'attacco base (`engine.combatant(...,
attacco_base=False)`; lo scontro lo toglie o lo rimette quando rilegge le azioni). Due copie impugnate: due voci, con il
nome «(1ª copia)», «(2ª copia)».

**3155 — Cariche = quantità.** Una bacchetta da 5 cariche è una pila da 5 con «consuma 1», oppure un oggetto il cui uso
ha una ricarica (quella dell'abilità). Una carica propria dell'istanza che si ricarica non c'è (vedi «Non fatto»).

**3156 — Una pila indossata si indossa tutta** (le frecce nella faretra); tornando nella borsa non si unisce a un'altra
pila (come nel pacchetto A, 3022).

### Oggetti concessi (3170–3179)

**3170 — Un oggetto si concede con una riga di `concessione`** (`concessioni.OGGETTI` + `oggetto`), `parametri.quantita`
(vuota = 1), mai vincolata (422): consegnato con `oggetti.dai`, una volta, quando si riceve la fonte; ogni consegna si
conta come le altre (D90). Tutti gli editor delle fonti lo offrono (`per_editor` → `oggetti`).

**3171 — La conversione dell'equipaggiamento iniziale è generica**: ogni classe con `equip_iniziale`, ogni oggetto per
nome (una definizione con lo stesso nome si usa com'è). Gli slot dal tipo di equipaggiamento di prima (`EQUIP_TYPES` del
programma di prima: `dueMani` = un'alternativa con due slot), la categoria dal tipo (solo per classificare), requisiti per
codice → id, peso; la descrizione è il testo che si mostrava. Bonus e danno base non diventano nulla (sono abilità da
scrivere): il registro li elenca. Le stesse definizioni le crea il seed di sviluppo (`oggetti.da_equip_di_prima`); la
revisione ha la sua copia delle tabelle, un test le confronta.

**3172 — Il seed degli oggetti prima delle classi** (`seed.py`): le classi concedono oggetti delle categorie del seed.

**3173 — `GET /api/classi/creazione` → `equip` = i nomi degli oggetti che la classe concede.**

### Interfaccia (3180–3189)

**3180 — Inventario** (`Inventory.tsx`): il manichino (gli slot del vocabolario nelle tre colonne) e la borsa; per ogni
copia «Indossa» (una scelta se ha più alternative, con ciò che toglierebbe), «Togli», «Usa» (su di sé, su un PG, a voce,
con la stima), il chip dei requisiti non raggiunti, nel dettaglio ciò che dà e l'uso. Il Master ha su ogni riga anche
«Sposta» e «Togli» del pacchetto C; nell'intestazione della scheda resta «Dai oggetto» (il bottone «Sposta / togli» del
pacchetto C non serve più lì).

**3181 — L'editor di ciò che un oggetto fa** sta nel pannello «Ciò che dà e l'uso» del pacchetto C
(`components/oggetti/ComportamentoOggetto.tsx`), con gli editor delle altre fonti (`StatisticheFonte`, `ConcessioniEditor`
con la prop `stati`: «quando vale» per riga e l'avviso per «posseduto») e la scelta dell'uso. La scheda della definizione
gli passa la sezione (`dati`, `fai`): una riga in `Oggetti.tsx`.

**3182 — `ConcessioniEditor` offre gli oggetti** (gruppo «Oggetti», con la quantità al posto di «vincolata») per ogni
fonte (D170).

## Test

`backend/tests/test_oggetti_b.py`: indossare l'alternativa intera e rimettere nella borsa, due mani, togliere, permessi;
requisiti mostrati e non bloccanti; concessione vincolata mentre indossato, mentre posseduto con l'avviso, una sola istanza
da due oggetti, non vincolata consegnata e che resta, `vale_se` solo per gli oggetti; statistiche e difesa dell'armatura con
i pezzi che esistono, colonna «Oggetti»; Fede degli oggetti nella potenza (D140); uso che consuma fino a far sparire
l'istanza, uso solo da abilità attiva; arma: due armi due attacchi, senza armi l'attacco base, chiave d'uso
dell'abilità; una fonte concede oggetti una volta con la quantità, mai vincolati, e restano; la creazione consegna
l'equipaggiamento della classe; revisione 0050 avanti, indietro, rieseguita. `frontend/tests/oggetti_b.test.ts`.

Test adattati perché la regola è cambiata: `test_api.py` (creazione con l'equipaggiamento della classe, Difesa = VIT/10),
`test_oggetti_a.py` (creazione, scheda, conti delle revisioni), `test_passo11.py` (le classi concedono gli oggetti, niente
`equip_iniziale`), `test_d83.py`, `test_d80_d82.py`, `test_passo9.py`, `test_passo10.py` (gli oggetti fra i concedibili e
fra le concessioni delle classi), `test_d88_d90.py`, `test_d91_d95.py` (il conto delle consegne senza quelle degli oggetti:
`conftest.consegne_senza_oggetti`), `test_d113_b.py`, `test_rules.py` (Difesa senza il termine equip), `test_risorse.py`,
`test_passo8.py`, `test_statistiche.py`, `test_master_edit.py` (la colonna «Oggetti» calcolata in lettura),
`test_d113_c.py` (le fonti con statistiche). `conftest.senza_id_risorse` non confronta più le copie degli oggetti (un DB
riportato a prima della 0049 le perde, D59).

## Da rivedere

1. **La scala dell'armatura e dello scudo.** Difesa era «VIT/10 + Difesa equip × (1 + VIT/100)», Difesa magica lo stesso
   con INT, Blocco «Blocco scudo + STR/40, solo con scudo». Le formule non hanno un parametro che un modificatore possa
   indicare, e inventarne uno è una regola: ora un'armatura dà un `somma` fisso sul valore (scelta 3140) e **la scala
   con VIT/100 (INT/100) della parte dell'armatura si perde**, come **il termine STR/40 del blocco**. All'autore: la
   formula va tenuta così, o la «difesa dell'armatura» diventa un parametro della derivata (`difesa(armatura=0)`) su cui
   l'abilità dell'armatura fa `somma`, conservando la scala?
2. **Vincolata o no, per un oggetto.** Il predefinito resta «non vincolata» per ogni fonte (D80): un anello che concede
   un'abilità non vincolata la insegna per sempre al primo indosso. Probabilmente per gli oggetti l'editor dovrebbe
   proporre «vincolata»: è una regola per il Master che scrive l'oggetto, da confermare.
3. **Consegna ripetuta** (3104): togliere e rimettere un oggetto con una concessione non vincolata la riconsegna (insight
   se già posseduta), come uno status riapplicato. Alternativa: consegnarla una sola volta per personaggio (limite 1 di
   predefinito per le fonti con stati).
4. **L'uso solo da un'abilità attiva** (3150). Una pergamena che lancia un incantesimo del catalogo (con grado, sfere,
   overcast) non è ammessa: oggi si scrive un'attiva con la stessa meccanica. Allargare è un controllo in meno.
5. **L'attacco base sparisce con un'arma pronta** (3154, D165 «senza armi resta l'attacco base»): se l'autore vuole che
   resti anche con un'arma (per esempio un pugno), basta non toglierlo.
6. **La ricarica dell'uso è dell'abilità** (D86): due pozioni diverse che usano la stessa abilità condividono la
   ricarica. D166 parla anche di «una carica sull'istanza»: non c'è (vedi «Non fatto»).
7. **La seconda mano** (D165): due armi danno due attacchi pieni; quanto vale la seconda lo dirà un'abilità («Doppia
   impugnatura»), nessuna regola qui.
8. **I requisiti contano anche il bonus dell'oggetto stesso** (il totale della scheda, con l'oggetto indossato).
9. **Gli oggetti di partenza senza difesa né attacco**: la Spada di Ferro non attacca e l'Armatura di Cuoio non dà
   difesa finché il Master non scrive le abilità (D78 per le abilità iniziali delle classi). I valori di prima sono nella
   descrizione dell'oggetto.

## Non fatto

- La carica propria dell'istanza che si ricarica (D166, «oppure una carica sull'istanza»): oggi cariche = quantità, o la
  ricarica dell'abilità.
- Lo storico d'uso (`uso_abilita`) degli usi degli oggetti: è legato a un'istanza di `pg_abilita`; l'uso dell'oggetto
  va nel registro della scheda e dello scontro.
- I modificatori «usi per ricarica» delle passive sull'abilità di un uso (D86) non arrivano al motore per l'oggetto
  (quelli degli status sì, dal vivo).
- Il pannello «Usa» dell'inventario non ha come bersaglio le creature dell'incontro né i dadi del tavolo (sì nel
  pannello delle abilità); il Master non ha un'interfaccia per indossare per un PNG o una creatura (le rotte ci sono).
- La modalità dimostrativa (`mock.ts`) non indossa e non usa.
- Nessuna verifica nel browser: compilazione e test del frontend sì.
- `DECISIONI.md`, `REGOLE/` (nascerà `REGOLE/oggetti.md`) e `OGGETTI_PREMESSE.md` non toccati, come chiesto.
