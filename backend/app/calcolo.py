"""La funzione unica di calcolo dei modificatori (passo 8, docs/migrazione/SCHEMA.md §3.8; D17 come la riscrive D113,
D25, D27, D33).

Qui non c'è il database: solo numeri e dict. Ogni valore che un modificatore può cambiare (il totale di una
statistica, una derivata o un suo parametro, il massimo di una risorsa, la potenza di un miracolo, gli usi per
ricarica di un'abilità) passa da
`calcola`, e da nessun'altra parte:

1. la **base** viene dalla formula;
2. **`imposta`**: se ce n'è almeno uno, il suo valore sostituisce la base. Un **effetto in corso** (uno status)
   prevale su un **effetto permanente** (un'abilità passiva, D113 §2); fra due dello stesso tipo vince l'ultimo
   attivato;
3. **`+`** la somma di tutti i bonus fissi `somma` (D25);
4. **`×`** (1 + la somma di tutte le percentuali `aumenta`), applicata una volta sola;
5. **`tetto`** (D395): per ultimo, dopo ogni altra operazione, il valore non supera il numero del tetto. Con più
   tetti vale il più basso (tutti sono rispettati). Vale per ogni bersaglio: «Apoteosi» porta il rischio di backlash
   a 0 qualunque altro fattore ci sia.

**Un modificatore che tace (D112)** non entra nel calcolo e finisce fra gli scartati, con il motivo: è la riga di
un'abilità passiva con una **condizione d'uso**, fuori da un'azione compiuta con l'abilità indicata o con un suo
discendente. Chi raccoglie i modificatori dice che cosa è in uso (`nel_contesto`); qui si legge solo `tace`.

Il tetto di critico e blocco resta un parametro di quelle due derivate, che app/rules.py calcola con questa stessa
funzione e applica per ultimo (D69); il tipo `tetto` (D395) è un'altra cosa: un modificatore come gli altri. L'esito elenca i modificatori applicati e quelli scartati, con il
motivo (`explain`).

Un **modificatore raccolto** è un dict (lo preparano app/modificatori.py dalle tabelle e il motore dallo stato di uno
scontro, con le stesse funzioni di questo modulo):
    {id (della riga di `modificatore`, None se non viene da una riga), tipo, effetto (`permanente` o `in_corso`:
     lo decide chi porta la riga, D113 §2), valore (già quello che vale:
     percentuale per `aumenta`, numero per `somma` e `imposta`), bersaglio_tipo, statistica_id, risorsa_id, derivata,
     parametro, abilita_id, istanza_id (vuoto per le righe di un'abilità del catalogo),
     ordine ([momento di attivazione, progressivo]: decide quale `imposta` vince),
     origine {tipo: status | istanza_status | abilita | voce | scheda, id, nome},
     status_id (lo status di cui cambia l'intensità: solo per il bersaglio `intensita_status`),
     condizione ({abilita_id, nome} oppure None: la **condizione d'uso** dell'abilità passiva che porta la riga,
     D112: «usando quell'abilità o un suo discendente»; None = nessuna condizione d'uso),
     tace (il motivo per cui adesso non vale: lo scrive `nel_contesto`)}

**La condizione d'uso (D112)** è dell'abilità passiva, non di chi la concede: vale per ogni sua riga. Una riga con
`condizione` vale solo mentre chi possiede l'abilità compie un'azione con quell'abilità o con un suo discendente;
altrimenti tace, con il motivo. Lo decide `nel_contesto`, e nessun altro.

**Tre valori si leggono solo durante un'azione (D112, D391)**: il **costo** dell'azione in corso (`per_costo`,
`costo`), l'**intensità di uno status** nel momento in cui l'azione lo applica (`per_intensita_status`) e i **punti di
rischio di backlash** di chi lancia (`per_rischio_backlash`).
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Mapping

# Vocabolari chiusi (SCHEMA §11): il calcolo fa una cosa diversa per ciascun valore. Gli stessi dei vincoli del DB.
from .models import _BERSAGLI_MODIFICATORE, _TIPI_MODIFICATORE  # noqa: E402  (i vincoli del DB, D524)

TIPI = _TIPI_MODIFICATORE  # D395: `tetto`, per ultimo
# D113 §2: un modificatore è un **effetto permanente** (un'abilità passiva, la lista di una fonte, gli oggetti) o un
# **effetto in corso** (uno status). Non è scritto sulla riga: lo decide chi la porta.
PERMANENTE, IN_CORSO = "permanente", "in_corso"
EFFETTI = (PERMANENTE, IN_CORSO)
USI_RICARICA = "usi_ricarica"
COSTO = "costo"                          # D112: il costo dell'azione in corso
INTENSITA_STATUS = "intensita_status"    # D112: l'intensità di uno status nel momento in cui un'azione lo applica
CONTRIBUTO = "contributo"              # D113 §5: il contributo di una statistica in ogni formula che la legge
PARAMETRI_CONTRIBUTO = ("fattore", "divisore")  # fattore: parte da 1; divisore: parte da quello della formula
# D391: i punti di rischio di backlash di chi lancia (rules.backlash_esito), in punti, anche negativi. Nessuna colonna
# di bersaglio: la riga vale per ogni lancio di chi la porta (con la condizione d'uso della passiva, se ne ha una)
RISCHIO_BACKLASH = "rischio_backlash"
# D433: il tempo di lancio di un incantesimo, in turni, di chi lancia (la base è la regola, `rules.cast_turns`). Nessuna
# colonna di bersaglio: «lancio istantaneo» è una passiva con `imposta 1`
TEMPO_LANCIO = "tempo_lancio"
# D476: la rigenerazione di una risorsa (`risorsa_id`), a ogni scatto della sua regola: quanto rende per turno o per
# minuto, come la regola di quel contesto (`rules.regen_per_tick`). «+3 Regen Mana» = `somma 3`
RIGENERAZIONE = "rigenerazione"
BERSAGLI = _BERSAGLI_MODIFICATORE  # gli stessi nomi delle costanti qui sopra (D524: una fonte, il vincolo del DB)
NOMI_TIPI = {"imposta": "imposta", "somma": "somma", "aumenta": "aumenta di una percentuale",
             "tetto": "al massimo (tetto)"}
NOMI_BERSAGLI = {"statistica": "Statistica", "derivata": "Valore derivato", "risorsa_max": "Massimo di una risorsa",
                 "potenza": "Potenza dei miracoli", USI_RICARICA: "Usi per ricarica di un'abilità",
                 COSTO: "Costo dell'azione", INTENSITA_STATUS: "Intensità di uno status applicato",
                 CONTRIBUTO: "Contributo di una statistica", RISCHIO_BACKLASH: "Rischio di backlash",
                 TEMPO_LANCIO: "Tempo di lancio (turni)", RIGENERAZIONE: "Rigenerazione di una risorsa"}
# Le origini che nascono da uno status addosso al portatore: in uno scontro il motore le ricalcola dallo stato
ORIGINI_STATUS = ("status", "istanza_status")

# I valori derivati che il motore legge per chi compie un'azione: colpire, critico, i due moltiplicatori del danno
# (`engine.stat(src, …)` con i valori dell'azione) e, da D117, il Bonus Fortuna, che entra nei tiri di chi agisce.
# È un'informazione, non una regola: nulla è rifiutato (D112).
DERIVATE_DI_AZIONE = ("precisione", "critico", "moltFis", "moltMag", "bonusFortuna")
# D704: quelle che il lavoro dell'artigiano legge usando l'abilità del pezzo (app/lavoro_mezzi.py)
DERIVATE_DEL_LAVORO = ("velocita_lavoro", "tenuta_lavoro", "malus_stanchezza", "rischio_difetto", "sovrappiu_lavoro")

# D112: **i valori che un'azione legge per chi agisce**, come informazione (nulla è rifiutato). Le derivate sono
# `DERIVATE_DI_AZIONE`; le statistiche entrano nelle formule di quelle derivate; potenza, usi, costo e intensità di
# uno status applicato si leggono usando un'abilità; il contributo di una statistica entra nelle formule di quelle
# derivate (D113 §5). Il massimo di una risorsa e le altre derivate (difese, blocco, evasione, iniziativa…) nessuna
# azione li legge: su un'abilità passiva con una condizione d'uso un modificatore così non avrebbe mai effetto, e
# l'editor avvisa.
BERSAGLI_LETTI_IN_AZIONE = ("statistica", "potenza", USI_RICARICA, COSTO, INTENSITA_STATUS, CONTRIBUTO, RISCHIO_BACKLASH,
                            TEMPO_LANCIO)

# D649: la derivata che dice quanto conta un requisito degli oggetti, in percentuale (0 = esente). È qui perché le sue
# righe «contro un'etichetta» (D477) guardano le etichette dell'oggetto da indossare, e il motivo si legge così
QUOTA_REQUISITI = "requisiti"

MOTIVO_IN_CORSO = "un effetto in corso prevale su uno permanente"
MOTIVO_ULTIMO = "vince l'ultimo attivato"
MOTIVO_TETTO = "vale il tetto più basso"


def _num(v: Any) -> float:
    try:
        n = float(v)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return n if math.isfinite(n) else 0.0


def _ordine(m: Mapping) -> tuple:
    o = m.get("ordine") or ["", 0]
    return (str(o[0] or ""), _num(o[1]) if len(o) > 1 else 0.0)


def calcola(base: Any, mods: Iterable[Mapping] | None = None) -> dict:
    """**L'unico calcolo** (D17, D25): base → `imposta` → `+ Σ somma` → `× (1 + Σ aumenta / 100)` → `tetto` (D395:
    il valore non supera il tetto più basso).
    Ritorna {base, valore, imposta (il modificatore che ha sostituito la base, o None), somma, aumenta (le due
    somme), tetto (il modificatore `tetto` che vale, o None), prima_del_tetto (il valore prima del tetto),
    applicati [modificatori, nell'ordine in cui agiscono], scartati [modificatori con `motivo`]}.
    Senza modificatori il valore è la base, intatta. Un modificatore con `tace` (D112) non agisce: è fra gli
    scartati, con quel motivo."""
    base = _num(base)
    mods = [m for m in mods or [] if m.get("tipo") in TIPI]
    esito = {"base": base, "valore": base, "imposta": None, "somma": 0.0, "aumenta": 0.0, "tetto": None,
             "prima_del_tetto": base, "applicati": [], "scartati": []}
    # D112: una riga la cui condizione d'uso non è vera tace: non entra nel calcolo, e la spiegazione dice perché
    esito["scartati"] += [{**m, "motivo": str(m["tace"])} for m in mods if m.get("tace")]
    mods = [m for m in mods if not m.get("tace")]
    if not mods:
        return esito
    imposta = [m for m in mods if m["tipo"] == "imposta"]
    v = base
    if imposta:
        # in corso prima di permanente; fra due dello stesso tipo l'ultimo attivato (D17, D113 §2)
        vince = max(imposta, key=lambda m: (in_corso(m), _ordine(m)))
        for m in imposta:
            if m is vince:
                continue
            motivo = MOTIVO_IN_CORSO if in_corso(vince) and not in_corso(m) else MOTIVO_ULTIMO
            esito["scartati"].append({**m, "motivo": f"{motivo}: {nome_di(vince)}"})
        v = _num(vince.get("valore"))
        esito["imposta"] = vince
        esito["applicati"].append(vince)
    somme = [m for m in mods if m["tipo"] == "somma"]
    aumenti = [m for m in mods if m["tipo"] == "aumenta"]
    esito["somma"] = sum(_num(m.get("valore")) for m in somme)
    esito["aumenta"] = sum(_num(m.get("valore")) for m in aumenti)
    esito["applicati"] += somme + aumenti
    esito["valore"] = esito["prima_del_tetto"] = (v + esito["somma"]) * (1 + esito["aumenta"] / 100)
    tetti = [m for m in mods if m["tipo"] == "tetto"]
    if tetti:  # D395: per ultimo, il più basso; gli altri sono rispettati anche loro
        vince = min(tetti, key=lambda m: _num(m.get("valore")))
        for m in tetti:
            if m is not vince:
                esito["scartati"].append({**m, "motivo": f"{MOTIVO_TETTO}: {nome_di(vince)}"})
        esito["tetto"] = vince
        esito["applicati"].append(vince)
        esito["valore"] = min(esito["valore"], _num(vince.get("valore")))
    return esito


def in_corso(m: Mapping) -> bool:
    """Quel modificatore è un effetto in corso (D113 §2)? Ogni modificatore raccolto porta `effetto`; uno che non lo
    dice è permanente."""
    return m.get("effetto") == IN_CORSO


def nome_di(m: Mapping) -> str:
    return str((m.get("origine") or {}).get("nome") or "modificatore")


# ---------------------------------------------------------------- la condizione d'uso (D112)

def letto_in_azione(m: Mapping) -> bool:
    """Quel modificatore cambia un valore che un'azione legge per chi agisce (D112)? Serve solo all'avviso
    dell'editor: una riga che non lo è, su un'abilità passiva con una condizione d'uso, non avrebbe mai effetto."""
    b = m.get("bersaglio_tipo")
    return b in BERSAGLI_LETTI_IN_AZIONE or (b == "derivata" and m.get("derivata") in (*DERIVATE_DI_AZIONE, *DERIVATE_DEL_LAVORO))


def motivo_condizione(nome: Any) -> str:
    """Perché una riga con una condizione d'uso adesso non vale (D112)."""
    return f"vale solo usando «{nome}» o un suo discendente"


def condizione_vera(condizione: Mapping | None, in_uso: Iterable[int] | None) -> bool:
    """**La condizione d'uso di un'abilità passiva è vera adesso (D112)?** `condizione` = {abilita_id, nome} oppure
    None; `in_uso` = le definizioni delle abilità in uso nell'azione, con tutti i loro antenati. Senza condizione è
    sempre vera. Con una condizione è vera solo se quell'abilità è fra quelle in uso: «usando Spada o un suo
    discendente» vale usando Iaido (Spada è un suo antenato) e non vale usando un'altra abilità, né fuori da
    un'azione (la scheda, il turno di un altro, l'attacco base)."""
    return condizione is None or condizione.get("abilita_id") in set(in_uso or ())


def motivo_contro(nome: Any, derivata: str | None = None) -> str:
    """Perché una riga che vale contro un'etichetta adesso non vale (D477); per i requisiti (D649) il bersaglio è
    l'oggetto da indossare."""
    if derivata == QUOTA_REQUISITI:
        return f"vale solo per gli oggetti «{nome}»"
    return f"vale solo contro un bersaglio «{nome}»"


def contro_vera(contro: Mapping | None, etichette_bersaglio: Iterable[int] | None) -> bool:
    """**La riga vale contro questo bersaglio (D477)?** `contro` = {etichetta_id, nome} oppure None; senza, sempre.
    Con un'etichetta, solo se il bersaglio la porta (`etichette_bersaglio`: None = nessun bersaglio, la scheda)."""
    return contro is None or (etichette_bersaglio is not None and contro.get("etichetta_id") in set(etichette_bersaglio))


def nel_contesto(mods: Iterable[Mapping] | None, in_uso: Iterable[int] | None = None,
                 etichette_bersaglio: Iterable[int] | None = None) -> list[dict]:
    """I modificatori di un portatore **per ciò che sta facendo** (D112). `in_uso` = le definizioni delle abilità in
    uso con tutti i loro antenati (l'abilità usata, i nodi scelti e le loro catene: `uso.paradigma`, `attivi`); vuoto
    = nessuna azione (la scheda). **È l'unico punto che decide se una riga vale.** Una riga la cui `condizione` d'uso
    non è vera **tace**: resta nell'elenco con il motivo in `tace`, così il calcolo non la applica e la spiegazione
    la mostra. Una riga senza condizione resta com'è. Si può richiamare su un elenco già passato di qui, con un
    altro contesto: ogni riga si rilegge da capo."""
    attivi = set(in_uso or ())
    bersaglio = set(etichette_bersaglio) if etichette_bersaglio is not None else None
    out = []
    for m in mods or []:
        condizione, contro = m.get("condizione"), m.get("contro")
        if condizione is not None and not condizione_vera(condizione, attivi):
            out.append({**m, "tace": motivo_condizione(condizione.get("nome"))})
        elif contro is not None and not contro_vera(contro, bersaglio):
            # D477: contro un'etichetta vale solo davanti a chi la porta; sulla scheda, dove non c'è un bersaglio, tace
            out.append({**m, "tace": motivo_contro(contro.get("nome"), m.get("derivata"))})
        elif condizione is not None or contro is not None:
            out.append({k: v for k, v in m.items() if k != "tace"})
        else:
            out.append(dict(m))
    return out


# ---------------------------------------------------------------- quali modificatori toccano un valore

def per_statistica(mods: Iterable[Mapping] | None, stat_id: int | None) -> list[dict]:
    if stat_id is None:
        return []
    return [m for m in mods or [] if m.get("bersaglio_tipo") == "statistica" and m.get("statistica_id") == stat_id]


def per_derivata(mods: Iterable[Mapping] | None, chiave: str, parametro: str | None = None) -> list[dict]:
    """I modificatori di una derivata: del suo valore finale (`parametro` None) o di un parametro della formula."""
    return [m for m in mods or [] if m.get("bersaglio_tipo") == "derivata" and m.get("derivata") == chiave
            and (m.get("parametro") or None) == parametro]


def per_contributo(mods: Iterable[Mapping] | None, stat_id: int | None, parametro: str) -> list[dict]:
    """I modificatori del **contributo di una statistica** (D113 §5) su un parametro, `fattore` o `divisore`. Valgono
    in ogni formula che legge quella statistica: le formule li chiedono per id, termine per termine (app/rules.py,
    `Contributi`)."""
    if stat_id is None:
        return []
    return [m for m in mods or [] if m.get("bersaglio_tipo") == CONTRIBUTO and m.get("statistica_id") == stat_id
            and m.get("parametro") == parametro]


def per_rigenerazione(mods: Iterable[Mapping] | None, risorsa_id: int | None) -> list[dict]:
    """I modificatori della rigenerazione di quella risorsa (D476), a ogni scatto della sua regola."""
    return [m for m in mods or [] if m.get("bersaglio_tipo") == RIGENERAZIONE and m.get("risorsa_id") == risorsa_id]


def per_risorsa(mods: Iterable[Mapping] | None, risorsa_id: int | None) -> list[dict]:
    if risorsa_id is None:
        return []
    return [m for m in mods or [] if m.get("bersaglio_tipo") == "risorsa_max" and m.get("risorsa_id") == risorsa_id]


def per_potenza(mods: Iterable[Mapping] | None, abilita_id: int | None, istanza_id: int | None = None) -> list[dict]:
    """I modificatori della potenza di un miracolo: quelli senza un miracolo indicato valgono per tutti i miracoli
    del portatore; quelli che ne indicano uno, solo per lui."""
    out = []
    for m in mods or []:
        if m.get("bersaglio_tipo") != "potenza":
            continue
        if m.get("istanza_id") is not None:
            if istanza_id is not None and m["istanza_id"] == istanza_id:
                out.append(m)
        elif m.get("abilita_id") is None or m["abilita_id"] == abilita_id:
            out.append(m)
    return out


def per_usi_ricarica(mods: Iterable[Mapping] | None, abilita_id: int | None) -> list[dict]:
    """I modificatori degli usi disponibili per ricarica di quell'abilità (D86). Ognuno indica la sua abilità, per id."""
    if abilita_id is None:
        return []
    return [m for m in mods or [] if m.get("bersaglio_tipo") == USI_RICARICA and m.get("abilita_id") == abilita_id]


def per_costo(mods: Iterable[Mapping] | None, risorsa_id: int | None = None) -> list[dict]:
    """I modificatori del **costo dell'azione in corso** (D112) per il costo pagato in quella risorsa: quelli che
    indicano quella risorsa e quelli che non ne indicano nessuna (valgono per ogni costo dell'azione). Con
    `risorsa_id` None (un costo che non è in una risorsa del catalogo) restano solo quelli senza risorsa.
    Su quali azioni valgono lo dice la condizione d'uso dell'abilità che li porta: `mods` è già passato da
    `nel_contesto`, e una riga che tace finisce fra gli scartati del calcolo."""
    return [m for m in mods or [] if m.get("bersaglio_tipo") == COSTO
            and (m.get("risorsa_id") is None or m.get("risorsa_id") == risorsa_id)]


def costo(base: Any, mods: Iterable[Mapping] | None = None) -> dict:
    """**Quanto costa** (D112): la base è il costo scritto nell'abilità, e la cambiano i modificatori di `per_costo`
    con il calcolo di sempre (D17). Ritorna l'esito di `calcola` con `valore` **mai sotto zero**: un costo di 5 con
    «−10» è 0, non un guadagno."""
    esito = calcola(base, mods)
    return {**esito, "valore": max(0.0, esito["valore"])}


def per_intensita_status(mods: Iterable[Mapping] | None, status_id: int | None,
                         antenati: Iterable[int] | None = None) -> list[dict]:
    """I modificatori dell'**intensità di uno status nel momento in cui un'azione lo applica** (D112). `status_id` =
    lo status applicato; `antenati` = gli status da cui deriva: una riga scritta per «Veleno» vale anche per i suoi
    derivati. `mods` sono quelli di chi compie l'azione, già passati da `nel_contesto`. Il numero che ne esce resta
    scritto sull'istanza dello status: non si ricalcola dopo."""
    if status_id is None:
        return []
    validi = {status_id, *(antenati or ())}
    return [m for m in mods or [] if m.get("bersaglio_tipo") == INTENSITA_STATUS and m.get("status_id") in validi]


def per_rischio_backlash(mods: Iterable[Mapping] | None) -> list[dict]:
    """I modificatori dei **punti di rischio di backlash** di chi lancia (D391): si leggono solo durante un'azione,
    come il costo. `mods` sono quelli di chi agisce, già passati da `nel_contesto`; i punti li calcola
    `rules.backlash_esito`, con questa stessa funzione di calcolo."""
    return [m for m in mods or [] if m.get("bersaglio_tipo") == RISCHIO_BACKLASH]


def tempo_di_lancio(base: Any, mods: Iterable[Mapping] | None) -> dict:
    """**Il tempo di lancio di un incantesimo** (D433), in turni: la base delle regole (`rules.cast_turns`) con i
    modificatori `tempo_lancio` di chi lancia (`mods` già passati da `nel_contesto`: una passiva «lancio istantaneo»
    fa `imposta 1`), con il calcolo di sempre (D17). Ritorna l'esito di `calcola` più `turni`: per eccesso, mai sotto
    0. Si legge solo durante un'azione, come il costo."""
    esito = calcola(_num(base), [m for m in mods or [] if m.get("bersaglio_tipo") == TEMPO_LANCIO])
    return {**esito, "turni": max(0, int(math.ceil(_num(esito["valore"]) - 1e-9)))}


def usi_per_ricarica(mods: Iterable[Mapping] | None = None) -> dict:
    """**Quante volte un'abilità si usa per ricarica** (D86): la base è la regola `abilita_usi_per_ricarica` (1 nel seme, D461) per ogni abilità, e la cambia
    solo un modificatore che la dichiara (`mods` = quelli di `per_usi_ricarica`), con il calcolo di sempre (D17).
    Nessun caso speciale: senza modificatori vale 1. Ritorna l'esito di `calcola` più `usi`: il valore intero, per
    difetto, mai meno di 1 (un'abilità che esiste si usa almeno una volta per ricarica)."""
    base = usi_per_ricarica_base()
    esito = calcola(base, mods)
    return {**esito, "usi": max(base, int(math.floor(esito["valore"] + 1e-9)))}


def usi_per_ricarica_base() -> int:
    """Gli usi per ricarica di ogni abilità finché un modificatore non li cambia (D86): la regola
    `abilita_usi_per_ricarica` (D461; 1 nel seme)."""
    from .quadro import regola  # import locale: il calcolo resta puro, legge solo il quadro
    return max(1, int(regola("abilita_usi_per_ricarica")))


def usi_spesi(fatti: Any, per_ricarica: Any, in_ricarica: bool) -> int:
    """Gli usi già fatti di un'abilità **nella ricarica che sta scorrendo** (D96). Senza una ricarica in corso sono
    0: gli usi sono tutti disponibili, qualunque conto sia rimasto scritto. Una ricarica in corso senza un conto è
    stata scritta prima di D96, quando partiva a usi finiti: vale come tutti gli usi spesi."""
    if not in_ricarica:
        return 0
    fatti = max(0, int(_num(fatti)))
    return fatti if fatti > 0 else max(1, int(_num(per_ricarica) or 1))


def usi_disponibili(fatti: Any, per_ricarica: Any, in_ricarica: bool) -> int:
    """Quanti usi restano adesso (D96): tutti se la ricarica non scorre, altrimenti quelli non ancora spesi. Mai meno
    di zero: gli usi per ricarica possono scendere mentre la ricarica scorre (uno status che finisce)."""
    return max(0, max(1, int(_num(per_ricarica) or 1)) - usi_spesi(fatti, per_ricarica, in_ricarica))


def conta_uso(fatti: Any, per_ricarica: Any, in_ricarica: bool) -> tuple[int, bool]:
    """Un uso in più di un'abilità che ha una ricarica (D96): **la ricarica parte al primo uso fatto quando gli usi
    sono tutti disponibili**, cioè quando non sta già scorrendo; gli altri usi restano disponibili mentre scorre e non
    la toccano. `fatti` = gli usi già fatti nella ricarica in corso, `per_ricarica` = quanti ne ha a disposizione.
    Ritorna (usi fatti dopo questo, la ricarica parte adesso). Quando la ricarica finisce il conto sparisce con lei:
    gli usi tornano tutti. Con un solo uso per ricarica è la regola di sempre."""
    return usi_spesi(fatti, per_ricarica, in_ricarica) + 1, not in_ricarica


def senza_vivi(mods: Iterable[Mapping] | None) -> list[dict]:
    """I modificatori che lo scontro non ricalcola da solo. Il motore applica **dal vivo**, leggendo gli status nello
    stato, quelli che uno status dà al valore finale di una derivata, alla potenza e agli usi per ricarica: qui si
    tolgono, per non contarli due volte. Tutti gli altri (passivi; status su statistiche, parametri e massimi) arrivano già calcolati."""
    return [m for m in mods or [] if not vivo(m)]


def vivo(m: Mapping) -> bool:
    return ((m.get("origine") or {}).get("tipo") in ORIGINI_STATUS
            and (m.get("bersaglio_tipo") in ("potenza", USI_RICARICA)
                 or (m.get("bersaglio_tipo") == "derivata" and not m.get("parametro"))))


# ---------------------------------------------------------------- da uno status addosso a un portatore

def da_status(righe: Iterable[Mapping], *, nome: str, status_id: int | None, stack: Any = 1, valore: Any = 0,
              ordine: list | None = None, istanza: int | None = None) -> list[dict]:
    """I modificatori che un'istanza di status porta, dalle righe di `modificatore` della sua definizione (proprie ed
    ereditate). È l'unico punto che decide quanto vale una riga su un'istanza, per le tabelle e per il motore:
    - `valore` vuoto sulla riga = **l'intensità dell'istanza** (ciò che ha deciso chi ha applicato lo status), per il
      `fattore_intensita` della riga (D395: vuoto = 1; −1 = «toglie l'intensità»: `per_intensita`);
    - `valore` scritto sulla riga: un `somma` o un `aumenta` vale **per ogni stack** (D57: due morti, −20%); un
      `imposta` o un `tetto` non si moltiplica mai.
    È sempre un **effetto in corso** (D113 §2) e il momento di attivazione è quello dell'istanza (D17)."""
    n = max(1, int(_num(stack) or 1))
    out = []
    for r in righe or []:
        if r.get("valore") is None:
            v, etichetta = per_intensita(r, valore), nome
        elif r.get("tipo") in ("imposta", "tetto") or n == 1:
            v, etichetta = _num(r["valore"]), nome
        else:
            v, etichetta = _num(r["valore"]) * n, f"{nome} ×{n}"
        out.append({"id": r.get("id"), "tipo": r.get("tipo"), "effetto": IN_CORSO, "valore": v,
                    "bersaglio_tipo": r.get("bersaglio_tipo"), "statistica_id": r.get("statistica_id"),
                    "risorsa_id": r.get("risorsa_id"), "derivata": r.get("derivata"),
                    "parametro": r.get("parametro") or None, "abilita_id": r.get("abilita_id"), "istanza_id": None,
                    "ordine": list(ordine or ["", 0]),
                    "origine": {"tipo": "status", "id": status_id, "nome": etichetta, "istanza": istanza},
                    **({"contro": dict(r["contro"])} if r.get("contro") else {})})  # D477
    return out


def fattore_intensita(r: Mapping) -> float:
    """**Il fattore dell'intensità di una riga senza valore** (D395): vuoto = 1. «Protezione dal backlash» ha −1:
    toglie l'intensità con cui è concessa invece di aggiungerla. Non c'è un caso a parte: ogni riga senza valore
    vale intensità × fattore, su uno status e su un'abilità passiva."""
    f = r.get("fattore_intensita")
    return 1.0 if f is None else _num(f)


def per_intensita(r: Mapping, intensita: Any) -> float:
    """Quanto vale una riga senza valore con quell'intensità (D112, D395): intensità × `fattore_intensita`."""
    return _num(intensita) * fattore_intensita(r)


def da_modifica(*, nome: str, status_id: int | None, valore: Any, statistica_id: int | None = None,
                derivata: str | None = None, ordine: list | None = None, istanza: int | None = None) -> list[dict]:
    """Il modificatore di uno status «Modifica» (flag `stat_mod`): è l'istanza a dire **che cosa** modifica (una
    statistica del catalogo, per id, oppure una derivata, per chiave) e **di quanto** (il suo valore, in percentuale).
    È un `aumenta`, effetto in corso. Non viene da una riga di `modificatore`: bersaglio e valore li sceglie chi lo
    applica."""
    if statistica_id is None and not derivata:
        return []
    return [{"id": None, "tipo": "aumenta", "effetto": IN_CORSO, "valore": _num(valore),
             "bersaglio_tipo": "statistica" if statistica_id is not None else "derivata",
             "statistica_id": statistica_id, "risorsa_id": None, "derivata": derivata if statistica_id is None else None,
             "parametro": None, "abilita_id": None, "istanza_id": None, "ordine": list(ordine or ["", 0]),
             "origine": {"tipo": "istanza_status", "id": status_id, "nome": nome, "istanza": istanza}}]


def implicito(nome: str, valore: Any) -> list[dict]:
    """Un bonus fisso che la scheda porta già di suo (la colonna «Oggetti», la colonna «Titoli», il bonus di un
    oggetto su una derivata): entra nel calcolo come un `somma` permanente (D25), così un `imposta` non lo cancella.
    Diventerà una riga vera quando titoli (passo 9) e oggetti saranno entità."""
    v = _num(valore)
    if not v:
        return []
    return [{"id": None, "tipo": "somma", "effetto": PERMANENTE, "valore": v, "bersaglio_tipo": None, "statistica_id": None,
             "risorsa_id": None, "derivata": None, "parametro": None, "abilita_id": None, "istanza_id": None,
             "ordine": ["", 0], "origine": {"tipo": "scheda", "id": None, "nome": nome}}]


# ---------------------------------------------------------------- explain

def _n(x: float) -> str:
    x = round(_num(x), 4)
    s = f"{x:.4f}".rstrip("0").rstrip(".") if not float(x).is_integer() else str(int(x))
    return s.replace(".", ",").replace("-", "−")


def _segno(x: float) -> str:
    return ("+" if _num(x) >= 0 else "−") + _n(abs(_num(x)))


def testo_effetto(m: Mapping) -> str:
    """Che cosa fa un modificatore, in breve: «= 50», «+5», «−10%»."""
    if m.get("tipo") == "imposta":
        return f"= {_n(m.get('valore'))}"
    if m.get("tipo") == "tetto":
        return f"≤ {_n(m.get('valore'))}"
    if m.get("tipo") == "somma":
        return _segno(m.get("valore"))
    return f"{_segno(m.get('valore'))}%"


def spiega(*esiti: Mapping, valore: Any = None, impliciti: bool = False) -> dict | None:
    """`explain` (D17) nella forma delle risposte: {base, valore, applicati [{nome, tipo, effetto_tipo (`permanente` o
    `in_corso`, D113 §2), valore, effetto (il testo: «= 50», «+5»),
    origine, parametro?, condizione? ({abilita_id, nome}: la condizione d'uso, D112), concessa_da?, concessa_da_id?, concessa_da_tipo?, vincolata? (la fonte che concede la
    passiva, D82: nome, id, tipo di voce)}], scartati [{…, motivo}]}. Più esiti si uniscono: prima quelli dei parametri di una formula,
    per ultimo quello del valore finale, che dà `base` e `valore` (`valore` indicato = dopo l'eventuale tetto).
    None se nessun modificatore vero ha toccato il valore: i bonus che la scheda porta di suo (oggetti, titoli) da
    soli non fanno una spiegazione, salvo `impliciti`."""
    def voce(m: Mapping) -> dict:
        o = m.get("origine") or {}
        return {"nome": nome_di(m), "tipo": m.get("tipo"), "effetto_tipo": m.get("effetto") or PERMANENTE,
                "valore": _pulito(m.get("valore")),
                "effetto": testo_effetto(m), "origine": o.get("tipo"), "origine_id": o.get("id"),
                # la fonte che dà la passiva (D82): il bonus si legge con il suo nome, sotto chi lo concede
                **({"concessa_da": o["fonte_nome"], "concessa_da_id": o.get("fonte_id"),
                    "concessa_da_tipo": o.get("fonte_tipo"), "vincolata": bool(o.get("vincolata"))}
                   if o.get("fonte_nome") else {}),
                **({"parametro": m["parametro"]} if m.get("parametro") else {}),
                # D112: la condizione d'uso dell'abilità passiva che porta la riga ({abilita_id, nome})
                **({"condizione": dict(m["condizione"])} if m.get("condizione") else {}),
                **({"nascosto": True} if o.get("nascosto") else {}),
                **({"fonte_nascosta": True} if o.get("fonte_nascosta") else {}),
                **({"motivo": m["motivo"]} if m.get("motivo") else {})}
    if not esiti:
        return None
    applicati = [m for e in esiti for m in e.get("applicati", [])]
    scartati = [m for e in esiti for m in e.get("scartati", [])]
    if not impliciti and not any((m.get("origine") or {}).get("tipo") != "scheda" for m in [*applicati, *scartati]):
        return None
    ultimo = esiti[-1]
    return {"base": _pulito(ultimo.get("base")), "valore": _pulito(ultimo.get("valore") if valore is None else valore),
            "applicati": [voce(m) for m in applicati], "scartati": [voce(m) for m in scartati]}


def spiegazione_per(sp: dict | None, master: bool) -> dict | None:
    """La spiegazione di un calcolo per chi la legge (D53): uno status nascosto al giocatore agisce sui numeri, ma il
    suo nome lo legge solo il Master. Per gli altri la riga resta, senza nome e senza riferimento."""
    if not sp:
        return sp

    def voce(v: dict) -> dict:
        nascosto, fonte_nascosta = v.get("nascosto"), v.get("fonte_nascosta")
        v = {k: x for k, x in v.items() if k not in ("nascosto", "fonte_nascosta")}
        if nascosto and not master:
            v = {**v, "nome": "Effetto nascosto", "origine_id": None}
        if fonte_nascosta and not master:  # la passiva si vede, lo status nascosto che la concede no (D81)
            v = {**v, "concessa_da": "un effetto nascosto", "concessa_da_id": None}
        if v.get("motivo") and not master:  # il motivo nomina chi ha vinto: potrebbe essere lui quello nascosto
            v["motivo"] = v["motivo"].split(":")[0]
        return v
    return {**sp, "applicati": [voce(v) for v in sp["applicati"]], "scartati": [voce(v) for v in sp["scartati"]]}


def _pulito(v: Any) -> float | int:
    n = round(_num(v), 10)
    return int(n) if float(n).is_integer() else n
