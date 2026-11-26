"""La funzione unica di calcolo dei modificatori (passo 8, docs/migrazione/SCHEMA.md §3.8; D17, D25, D27, D33).

Qui non c'è il database: solo numeri e dict. Ogni valore che un modificatore può cambiare (il totale di una
statistica, una derivata o un suo parametro, il massimo di una risorsa, la potenza di un miracolo, gli usi per
ricarica di un'abilità) passa da
`calcola`, e da nessun'altra parte:

1. la **base** viene dalla formula;
2. **`imposta`**: se ce n'è almeno uno, il suo valore sostituisce la base. Un attivo prevale su un passivo; a parità
   di fonte vince l'ultimo attivato;
3. **`+`** la somma di tutti i bonus fissi `somma` (D25);
4. **`×`** (1 + la somma di tutte le percentuali `aumenta`), applicata una volta sola.

**Un modificatore che tace (D100, D105)** non entra nel calcolo e finisce fra gli scartati, con il motivo: è il bonus
di una specializzazione **legato al suo nodo** (`legato_al_nodo`), fuori da un'azione eseguita con quel nodo o con un
suo discendente; oppure è un bonus che una specializzazione **non può portare** (`ammesso_su_specializzazione`), rimasto
nel database da prima di D105. Chi raccoglie i modificatori dice che cosa è in uso (`nel_contesto`); qui si legge solo
`tace`.

Nessun tetto qui: quello di critico e blocco è un parametro di quelle due derivate, che app/rules.py calcola con
questa stessa funzione e applica per ultimo (D69). L'esito elenca i modificatori applicati e quelli scartati, con il
motivo (`explain`).

Un **modificatore raccolto** è un dict (lo preparano app/modificatori.py dalle tabelle e il motore dallo stato di uno
scontro, con le stesse funzioni di questo modulo):
    {id (della riga di `modificatore`, None se non viene da una riga), tipo, fonte, valore (già quello che vale:
     percentuale per `aumenta`, numero per `somma` e `imposta`), bersaglio_tipo, statistica_id, risorsa_id, derivata,
     parametro, abilita_id, istanza_id (l'istanza dell'abilità, per la potenza data da una specializzazione),
     ordine ([momento di attivazione, progressivo]: decide quale `imposta` vince),
     origine {tipo: status | istanza_status | specializzazione | voce | scheda, id, nome},
     status_id (lo status di cui cambia l'intensità: solo per il bersaglio `intensita_status`),
     condizione ({abilita_id, nome} oppure None: la **condizione d'uso** dell'abilità passiva che porta la riga,
     D112: «usando quell'abilità o un suo discendente»; None = nessuna condizione d'uso),
     nodo ({abilita_id, nome}: solo per il bonus di una specializzazione legato al suo nodo, D100),
     tace (il motivo per cui adesso non vale: lo scrive `nel_contesto`)}

**La condizione d'uso (D112)** è dell'abilità passiva, non di chi la concede: vale per ogni sua riga. Una riga con
`condizione` vale solo mentre chi possiede l'abilità compie un'azione con quell'abilità o con un suo discendente;
altrimenti tace, con il motivo. Lo decide `nel_contesto`, e nessun altro.

**Due valori si leggono solo durante un'azione (D112)**: il **costo** dell'azione in corso (`per_costo`, `costo`) e
l'**intensità di uno status** nel momento in cui l'azione lo applica (`per_intensita_status`).
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Mapping

# Vocabolari chiusi (SCHEMA §11): il calcolo fa una cosa diversa per ciascun valore. Gli stessi dei vincoli del DB.
TIPI = ("imposta", "somma", "aumenta")
FONTI = ("passiva", "attiva")
USI_RICARICA = "usi_ricarica"
COSTO = "costo"                          # D112: il costo dell'azione in corso
INTENSITA_STATUS = "intensita_status"    # D112: l'intensità di uno status nel momento in cui un'azione lo applica
BERSAGLI = ("statistica", "derivata", "risorsa_max", "potenza", USI_RICARICA, COSTO, INTENSITA_STATUS)
NOMI_TIPI = {"imposta": "imposta", "somma": "somma", "aumenta": "aumenta di una percentuale"}
NOMI_BERSAGLI = {"statistica": "Statistica", "derivata": "Valore derivato", "risorsa_max": "Massimo di una risorsa",
                 "potenza": "Potenza dei miracoli", USI_RICARICA: "Usi per ricarica di un'abilità",
                 COSTO: "Costo dell'azione", INTENSITA_STATUS: "Intensità di uno status applicato"}
USI_PER_RICARICA = 1  # D86: gli usi disponibili per ricarica di ogni abilità, finché un modificatore non li cambia
# Le origini che nascono da uno status addosso al portatore: in uno scontro il motore le ricalcola dallo stato
ORIGINI_STATUS = ("status", "istanza_status")

# D100, D105: **ciò che un'azione legge per chi agisce**, ed è quindi tutto ciò che il modificatore di una
# specializzazione può cambiare. È l'unico punto che lo decide.
# - I valori derivati che il motore legge per chi compie l'azione: colpire, critico, i due moltiplicatori del danno
#   (`engine.stat(src, …)` con i valori dell'azione), al valore o a un parametro della formula. Il bonus appartiene al
#   nodo: vale usando quel nodo o un suo discendente, e tace altrimenti (`legato_al_nodo`).
# - La potenza del miracolo che si sta invocando e gli usi per ricarica di un'abilità (`BERSAGLI_DI_AZIONE`): si
#   leggono solo usando quell'abilità. Che l'abilità stia sotto il nodo lo controlla app/modificatori.py.
# Tutto il resto (statistiche, massimi delle risorse, difese, blocco, evasione, iniziativa, resistenze e ogni altro
# valore derivato) è della scheda: un'azione di chi lo possiede non lo legge. **Una specializzazione non lo porta
# (D105)**: è una passiva generale, cioè un'abilità passiva del catalogo posseduta dal personaggio.
DERIVATE_DI_AZIONE = ("precisione", "critico", "moltFis", "moltMag")
BERSAGLI_DI_AZIONE = ("potenza", USI_RICARICA)
MOTIVO_NON_AMMESSO = ("una specializzazione non porta bonus a statistiche, massimi o difese (D105): "
                      "va espresso con una passiva generale")
MOTIVO_FUORI_DAL_NODO = "una specializzazione cambia gli usi solo del suo nodo o di un suo ramo (D105)"

# D112: **i valori che un'azione legge per chi agisce**, come informazione (nulla è rifiutato). Le derivate sono
# `DERIVATE_DI_AZIONE`; le statistiche entrano nelle formule di quelle derivate; potenza, usi, costo e intensità di
# uno status applicato si leggono usando un'abilità. Il massimo di una risorsa e le altre derivate (difese, blocco,
# evasione, iniziativa, Bonus Fortuna…) nessuna azione li legge: su un'abilità passiva con una condizione d'uso un
# modificatore così non avrebbe mai effetto, e l'editor avvisa.
BERSAGLI_LETTI_IN_AZIONE = ("statistica", "potenza", USI_RICARICA, COSTO, INTENSITA_STATUS)

MOTIVO_ATTIVO = "un effetto attivo prevale su uno passivo"
MOTIVO_ULTIMO = "vince l'ultimo attivato"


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
    """**L'unico calcolo** (D17, D25): base → `imposta` → `+ Σ somma` → `× (1 + Σ aumenta / 100)`.
    Ritorna {base, valore, imposta (il modificatore che ha sostituito la base, o None), somma, aumenta (le due
    somme), applicati [modificatori, nell'ordine in cui agiscono], scartati [modificatori con `motivo`]}.
    Senza modificatori il valore è la base, intatta. Un modificatore con `tace` (D100) non agisce: è fra gli
    scartati, con quel motivo."""
    base = _num(base)
    mods = [m for m in mods or [] if m.get("tipo") in TIPI]
    esito = {"base": base, "valore": base, "imposta": None, "somma": 0.0, "aumenta": 0.0, "applicati": [], "scartati": []}
    # D100: il bonus di un nodo che non è in uso tace: non entra nel calcolo, e la spiegazione dice perché
    esito["scartati"] += [{**m, "motivo": str(m["tace"])} for m in mods if m.get("tace")]
    mods = [m for m in mods if not m.get("tace")]
    if not mods:
        return esito
    imposta = [m for m in mods if m["tipo"] == "imposta"]
    v = base
    if imposta:
        # attivo prima di passivo; a parità di fonte l'ultimo attivato (D17)
        vince = max(imposta, key=lambda m: (m.get("fonte") == "attiva", _ordine(m)))
        for m in imposta:
            if m is vince:
                continue
            motivo = MOTIVO_ATTIVO if vince.get("fonte") == "attiva" and m.get("fonte") != "attiva" else MOTIVO_ULTIMO
            esito["scartati"].append({**m, "motivo": f"{motivo}: {nome_di(vince)}"})
        v = _num(vince.get("valore"))
        esito["imposta"] = vince
        esito["applicati"].append(vince)
    somme = [m for m in mods if m["tipo"] == "somma"]
    aumenti = [m for m in mods if m["tipo"] == "aumenta"]
    esito["somma"] = sum(_num(m.get("valore")) for m in somme)
    esito["aumenta"] = sum(_num(m.get("valore")) for m in aumenti)
    esito["applicati"] += somme + aumenti
    esito["valore"] = (v + esito["somma"]) * (1 + esito["aumenta"] / 100)
    return esito


def nome_di(m: Mapping) -> str:
    return str((m.get("origine") or {}).get("nome") or "modificatore")


# ---------------------------------------------------------------- i bonus legati a un nodo (D100)

def legato_al_nodo(m: Mapping) -> bool:
    """Quel modificatore, **se lo porta una specializzazione**, vale solo sotto il suo nodo (D100)? Sì se cambia un
    valore che un'azione legge per chi agisce (`DERIVATE_DI_AZIONE`), o un parametro della sua formula."""
    return m.get("bersaglio_tipo") == "derivata" and m.get("derivata") in DERIVATE_DI_AZIONE


def ammesso_su_specializzazione(m: Mapping) -> bool:
    """**Quel modificatore può stare su una specializzazione (D105)?** Sì se cambia ciò che un'azione legge per chi
    agisce: una derivata di `DERIVATE_DI_AZIONE` (o un suo parametro), la potenza, gli usi per ricarica. No per una
    statistica, il massimo di una risorsa, una difesa e ogni altro valore della scheda."""
    b = m.get("bersaglio_tipo")
    return b in BERSAGLI_DI_AZIONE or legato_al_nodo(m)


def letto_in_azione(m: Mapping) -> bool:
    """Quel modificatore cambia un valore che un'azione legge per chi agisce (D112)? Serve solo all'avviso
    dell'editor: una riga che non lo è, su un'abilità passiva con una condizione d'uso, non avrebbe mai effetto."""
    b = m.get("bersaglio_tipo")
    return b in BERSAGLI_LETTI_IN_AZIONE or (b == "derivata" and m.get("derivata") in DERIVATE_DI_AZIONE)


def motivo_nodo(nome: Any) -> str:
    return f"vale solo usando «{nome}» o un suo ramo"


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


def nel_contesto(mods: Iterable[Mapping] | None, in_uso: Iterable[int] | None = None) -> list[dict]:
    """I modificatori di un portatore **per ciò che sta facendo** (D112). `in_uso` = le definizioni delle abilità in
    uso con tutti i loro antenati (l'abilità usata, i nodi scelti e le loro catene: `uso.paradigma`, `attivi`); vuoto
    = nessuna azione (la scheda). **È l'unico punto che decide se una riga vale.** Una riga la cui `condizione` d'uso
    non è vera **tace**: resta nell'elenco con il motivo in `tace`, così il calcolo non la applica e la spiegazione
    la mostra. Una riga senza condizione resta com'è.
    Finché esistono, vale lo stesso per le righe di una specializzazione legate al suo nodo (`nodo`, D100)."""
    attivi = set(in_uso or ())
    out = []
    for m in mods or []:
        condizione, nodo = m.get("condizione"), m.get("nodo")
        if condizione is not None and not condizione_vera(condizione, attivi):
            out.append({**m, "tace": motivo_condizione(condizione.get("nome"))})
        elif nodo is None and condizione is None:
            out.append(dict(m))
        elif nodo is None or nodo.get("abilita_id") in attivi:
            out.append({k: v for k, v in m.items() if k != "tace"})
        else:
            out.append({**m, "tace": motivo_nodo(nodo.get("nome"))})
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


def per_risorsa(mods: Iterable[Mapping] | None, risorsa_id: int | None) -> list[dict]:
    if risorsa_id is None:
        return []
    return [m for m in mods or [] if m.get("bersaglio_tipo") == "risorsa_max" and m.get("risorsa_id") == risorsa_id]


def per_potenza(mods: Iterable[Mapping] | None, abilita_id: int | None, istanza_id: int | None = None) -> list[dict]:
    """I modificatori della potenza di un miracolo: quelli senza un miracolo indicato valgono per tutti i miracoli
    del portatore; quelli di una specializzazione solo per il miracolo della sua istanza."""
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


def usi_per_ricarica(mods: Iterable[Mapping] | None = None) -> dict:
    """**Quante volte un'abilità si usa per ricarica** (D86): la base è 1 per ogni abilità, e la cambia
    solo un modificatore che la dichiara (`mods` = quelli di `per_usi_ricarica`), con il calcolo di sempre (D17).
    Nessun caso speciale: senza modificatori vale 1. Ritorna l'esito di `calcola` più `usi`: il valore intero, per
    difetto, mai meno di 1 (un'abilità che esiste si usa almeno una volta per ricarica)."""
    esito = calcola(USI_PER_RICARICA, mods)
    return {**esito, "usi": max(USI_PER_RICARICA, int(math.floor(esito["valore"] + 1e-9)))}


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
    - `valore` vuoto sulla riga = **l'intensità dell'istanza** (ciò che ha deciso chi ha applicato lo status), com'è;
    - `valore` scritto sulla riga: un `somma` o un `aumenta` vale **per ogni stack** (D57: due morti, −20%); un
      `imposta` non si moltiplica mai.
    La fonte è sempre `attiva` e il momento di attivazione è quello dell'istanza (D17)."""
    n = max(1, int(_num(stack) or 1))
    out = []
    for r in righe or []:
        if r.get("valore") is None:
            v, etichetta = _num(valore), nome
        elif r.get("tipo") == "imposta" or n == 1:
            v, etichetta = _num(r["valore"]), nome
        else:
            v, etichetta = _num(r["valore"]) * n, f"{nome} ×{n}"
        out.append({"id": r.get("id"), "tipo": r.get("tipo"), "fonte": "attiva", "valore": v,
                    "bersaglio_tipo": r.get("bersaglio_tipo"), "statistica_id": r.get("statistica_id"),
                    "risorsa_id": r.get("risorsa_id"), "derivata": r.get("derivata"),
                    "parametro": r.get("parametro") or None, "abilita_id": r.get("abilita_id"), "istanza_id": None,
                    "ordine": list(ordine or ["", 0]),
                    "origine": {"tipo": "status", "id": status_id, "nome": etichetta, "istanza": istanza}})
    return out


def da_modifica(*, nome: str, status_id: int | None, valore: Any, statistica_id: int | None = None,
                derivata: str | None = None, ordine: list | None = None, istanza: int | None = None) -> list[dict]:
    """Il modificatore di uno status «Modifica» (flag `stat_mod`): è l'istanza a dire **che cosa** modifica (una
    statistica del catalogo, per id, oppure una derivata, per chiave) e **di quanto** (il suo valore, in percentuale).
    È un `aumenta` attivo. Non viene da una riga di `modificatore`: bersaglio e valore li sceglie chi lo applica."""
    if statistica_id is None and not derivata:
        return []
    return [{"id": None, "tipo": "aumenta", "fonte": "attiva", "valore": _num(valore),
             "bersaglio_tipo": "statistica" if statistica_id is not None else "derivata",
             "statistica_id": statistica_id, "risorsa_id": None, "derivata": derivata if statistica_id is None else None,
             "parametro": None, "abilita_id": None, "istanza_id": None, "ordine": list(ordine or ["", 0]),
             "origine": {"tipo": "istanza_status", "id": status_id, "nome": nome, "istanza": istanza}}]


def implicito(nome: str, valore: Any) -> list[dict]:
    """Un bonus fisso che la scheda porta già di suo (la colonna «Oggetti», la colonna «Titoli», il bonus di un
    oggetto su una derivata): entra nel calcolo come un `somma` passivo (D25), così un `imposta` non lo cancella.
    Diventerà una riga vera quando titoli (passo 9) e oggetti saranno entità."""
    v = _num(valore)
    if not v:
        return []
    return [{"id": None, "tipo": "somma", "fonte": "passiva", "valore": v, "bersaglio_tipo": None, "statistica_id": None,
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
    if m.get("tipo") == "somma":
        return _segno(m.get("valore"))
    return f"{_segno(m.get('valore'))}%"


def spiega(*esiti: Mapping, valore: Any = None, impliciti: bool = False) -> dict | None:
    """`explain` (D17) nella forma delle risposte: {base, valore, applicati [{nome, tipo, fonte, valore, effetto,
    origine, parametro?, concessa_da?, concessa_da_id?, concessa_da_tipo?, vincolata? (la fonte che concede la
    passiva, D82: nome, id, tipo di voce)}], scartati [{…, motivo}]}. Più esiti si uniscono: prima quelli dei parametri di una formula,
    per ultimo quello del valore finale, che dà `base` e `valore` (`valore` indicato = dopo l'eventuale tetto).
    None se nessun modificatore vero ha toccato il valore: i bonus che la scheda porta di suo (oggetti, titoli) da
    soli non fanno una spiegazione, salvo `impliciti`."""
    def voce(m: Mapping) -> dict:
        o = m.get("origine") or {}
        return {"nome": nome_di(m), "tipo": m.get("tipo"), "fonte": m.get("fonte"), "valore": _pulito(m.get("valore")),
                "effetto": testo_effetto(m), "origine": o.get("tipo"), "origine_id": o.get("id"),
                # la fonte che dà la passiva (D82): il bonus si legge con il suo nome, sotto chi lo concede
                **({"concessa_da": o["fonte_nome"], "concessa_da_id": o.get("fonte_id"),
                    "concessa_da_tipo": o.get("fonte_tipo"), "vincolata": bool(o.get("vincolata"))}
                   if o.get("fonte_nome") else {}),
                **({"parametro": m["parametro"]} if m.get("parametro") else {}),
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
