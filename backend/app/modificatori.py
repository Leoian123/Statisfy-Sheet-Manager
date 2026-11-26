"""I modificatori (passo 8, docs/migrazione/SCHEMA.md §3.8; D9, D17, D25, D27, D33).

È l'unico modulo che scrive la tabella `modificatore`. Fa tre cose:

1. **Scrive le righe di una fonte**: una voce del catalogo (`imposta_di_voce`: uno status, un titolo, un'abilità
   passiva) oppure una
   specializzazione personale (`imposta_di_particolarita`). Ogni riga ha un solo bersaglio, per id: una statistica,
   il massimo di una risorsa, la potenza di un miracolo, gli usi per ricarica di un'abilità (D86); una derivata si
   indica con la chiave del vocabolario chiuso di app/rules.py (`DERIVATE`), con l'eventuale parametro della sua
   formula.
2. **Le legge** con i nomi, per gli editor (`di_voci`, `di_particolarita`, `vocabolario`).
3. **Raccoglie i modificatori di un portatore** (`del_portatore`): è l'elenco che la funzione unica di calcolo
   (app/calcolo.py, usata da app/rules.py e dal motore) riceve. Le fonti, come in SCHEMA §3.8:
   - gli **status** che ha addosso (`status_istanza` → `status` → le abilità passive che lo status concede in modo
     vincolato, sue e del genitore → le loro righe; D112: uno status non ha righe proprie): fonte `attiva`, attivati
     quando l'istanza è stata applicata (`applicata_at`), con l'intensità e gli stack dell'istanza;
   - le **specializzazioni** delle sue istanze di abilità (`particolarita` → righe per `particolarita_id`): `passiva`.
     **Una specializzazione modifica solo ciò che un'azione legge per chi agisce con il suo nodo (D100, D105)**:
     colpire, critico, moltiplicatori del danno (`calcolo.DERIVATE_DI_AZIONE`), la potenza del suo miracolo, gli usi
     per ricarica del suo nodo o di un suo ramo. Il bonus a una di quelle derivate porta `nodo` e **tace** fuori da
     un'azione eseguita con quel nodo o con un suo discendente (`del_portatore(…, in_uso=)`). Sulla scheda, dove non
     c'è un'azione, tace sempre: il numero mostrato è quello di base e la spiegazione elenca il bonus con il motivo.
     **Non porta bonus a statistiche, massimi di risorsa o difese (D105)**: l'editor li rifiuta (`_riga`), spiegando
     l'alternativa, la passiva generale. Una riga così rimasta nel database da prima **tace sempre**: resta
     nell'elenco con il motivo, la spiegazione del numero la mostra fra gli scartati, e `scripts/d105_d106.py` la
     elenca all'autore. Nessuna riga viene tolta o convertita da sola;
   - le **abilità passive che conosce** (`pg_abilita` → `abilita` di tipo `passiva` → righe per `voce_id`):
     `passiva`. **È il solo modo in cui un titolo, un talento, una classe o una razza cambia i numeri (D82)**: la
     fonte concede la passiva (app/concessioni.py), il personaggio ne ha l'istanza, e le sue righe valgono finché
     c'è. Ogni riga dice da quale fonte viene la passiva (`origine.fonte_*`, da `concessioni.provenienza`);
   - gli **status che ha per una concessione vincolata** (non hanno una riga in `status_istanza`, si leggono dalle
     concessioni): `attiva` come ogni status, attivati quando la fonte è stata acquisita.

**Una fonte non porta modificatori diretti (D82, D112).** Titoli, talenti, classi, razze e **status** non hanno righe
di `modificatore`: `imposta_di_voce` le rifiuta. Le righe stanno sulle abilità passive, che la fonte concede.

**Una riga senza valore (D112)** vale l'intensità di chi concede l'abilità: l'istanza dello status, oppure
`parametri.valore` della concessione. Senza un'intensità non dà nulla, e la spiegazione lo dice.

**Il tetto di critico e blocco (D69)** è un parametro di quelle due derivate (`rules.PARAMETRO_TETTO`). Una riga che
lo cambia è ammessa solo su una passiva che nessuna fonte diversa da un talento concede; uno status o una
specializzazione non la portano.

**Gli usi disponibili per ricarica di un'abilità (D86)** li cambia solo ciò che lo dichiara: una riga con bersaglio
`usi_ricarica` e l'abilità indicata per id, su una passiva (anche concessa da un talento, D82), su uno status o su
una specializzazione (D98: è una passiva come le altre, se il Master la definisce così). Mai in automatico: una
seconda istanza o un ciclo chiuso, di per sé, non aumentano gli usi.

**La condizione d'uso (D112).** Un'abilità passiva può dire «vale usando quell'abilità o un suo discendente»
(`abilita.vale_usando_id`). È dell'abilità, non di chi la concede, e vale per ogni sua riga: `_da_abilita` la scrive
su ciascuna (`condizione`: {abilita_id, nome} oppure None) e `calcolo.nel_contesto` decide se vale. Sulla scheda,
dove non c'è un'azione, una riga con condizione tace: il numero è quello di base e la spiegazione mostra il bonus con
il motivo. Una passiva senza condizione d'uso vale sempre.

**Costo dell'azione e intensità di uno status applicato (D112)** sono due bersagli come gli altri: `costo` (con
`risorsa_id` facoltativo: vuoto = ogni costo dell'azione) e `intensita_status` (con `status_id`, che vale anche per
gli status derivati). Si leggono solo durante un'azione (`calcolo.per_costo`, `calcolo.per_intensita_status`).

La **fonte** (`passiva` / `attiva`, D17) la decide il tipo di chi porta la riga: uno status è un effetto in corso,
quindi `attiva`; tutto il resto è sempre attivo, quindi `passiva`.
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from . import calcolo, catalogo, rules
from .models import (Abilita, Character, CreaturaIstanza, Modificatore, Npc, Particolarita, PgAbilita, Risorsa,
                     Statistica, Status, StatusIstanza, Voce)

Portatore = Character | Npc | CreaturaIstanza

TIPI = calcolo.TIPI
BERSAGLI = calcolo.BERSAGLI
MAX_RIGHE = 200         # per fonte
VALORE_MAX = 1e9
# I tipi di voce che portano modificatori (SCHEMA §3.8; D82, D112: solo le abilità) e la fonte scritta sulla riga.
# Se la riga conta come effetto passivo o attivo (D17) lo decide **da dove il portatore ha l'abilità**: avuta per uno
# status che ha addosso è un effetto attivo, attivato quando lo status è stato applicato (`_da_status`); altrimenti
# è passiva (`_da_abilita`).
FONTE_PER_TIPO = {"abilita": "passiva"}
# Le fonti di concessioni: non portano modificatori diretti (D82; D112: nemmeno uno status). Servono solo a dire
# perché, in un messaggio.
SENZA_MODIFICATORI = ("titolo", "talento", "classe", "razza", "status")
PARAMETRO_TETTO = rules.PARAMETRO_TETTO
# D112: una riga di un'abilità passiva può lasciare vuoto il valore. Vale **l'intensità di chi concede l'abilità**:
# l'istanza dello status che la concede, oppure `parametri.valore` della concessione di un'altra fonte. Senza
# un'intensità la riga non dà nulla, e la spiegazione lo dice.
SENZA_INTENSITA = ("manca l'intensità: la riga non ha un valore suo e chi concede l'abilità non ne indica una "
                   "(il parametro «valore» della concessione)")
ABILITA_CON_MODIFICATORI = "passiva"  # il solo tipo di abilità che porta righe di `modificatore` sulla definizione
COLONNA_STATUS = {Character: "pg_id", Npc: "npc_id", CreaturaIstanza: "creatura_id"}
COLONNA_ABILITA = {Character: "pg_id", Npc: "npc_id"}
FLAG_MODIFICA = "stat_mod"  # lo status «Modifica»: bersaglio e valore sono dell'istanza (calcolo.da_modifica)
TETTO_SPECIALIZZAZIONE = "Una specializzazione non lo cambia."
# D105: la via alternativa che l'editor spiega quando rifiuta un bonus alla scheda su una specializzazione
PASSIVA_GENERALE = ("È un miglioramento generale del personaggio: crealo come passiva generale, cioè un'abilità passiva "
                    "del catalogo che porta quel modificatore, e concedila al personaggio. È sempre attiva, e il Master "
                    "può darla in qualsiasi momento, anche alla chiusura di un ciclo, insieme alla specializzazione o al "
                    "suo posto.")
USI_RICARICA = calcolo.USI_RICARICA
COSTO, INTENSITA_STATUS = calcolo.COSTO, calcolo.INTENSITA_STATUS
SENZA_USI = "passiva"  # il tipo di abilità che non si usa: non ha usi per ricarica


class ModificatoreNonValido(ValueError):
    """Riga rifiutata: bersaglio, tipo o valore non ammessi."""


class RigaIn(BaseModel):
    """Una riga come la manda un editor. Il bersaglio è uno solo, coerente con `bersaglio_tipo`: `statistica_id`,
    `risorsa_id`, `derivata` (chiave del vocabolario, con l'eventuale `parametro` della formula), oppure, per la
    potenza, `abilita_id` (vuoto = tutti i miracoli); per gli usi per ricarica (D86), `abilita_id` dell'abilità,
    obbligatorio. Per il costo dell'azione (D112) `risorsa_id` è facoltativo: vuoto = ogni costo dell'azione. Per
    l'intensità di uno status applicato (D112), `status_id` dello status, obbligatorio.
    `valore` vuoto, solo su uno status = l'intensità dell'istanza.
    `id` = la riga che si sta correggendo; senza, è una riga nuova. La fonte non si indica: la decide chi concede."""
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    bersaglio_tipo: Literal["statistica", "derivata", "risorsa_max", "potenza", "usi_ricarica", "costo",
                            "intensita_status"]
    statistica_id: int | None = None
    risorsa_id: int | None = None
    status_id: int | None = None
    derivata: str | None = Field(None, max_length=40)
    parametro: str | None = Field(None, max_length=40)
    abilita_id: int | None = None
    tipo: Literal["imposta", "somma", "aumenta"]
    valore: float | None = Field(None, ge=-VALORE_MAX, le=VALORE_MAX)


def righe_di(dati: Iterable[RigaIn] | None) -> list[dict] | None:
    """Le righe arrivate da una richiesta, come dict (None = campo non indicato)."""
    return None if dati is None else [r.model_dump() for r in dati]


# ---------------------------------------------------------------- vocabolario per gli editor

def vocabolario() -> dict:
    """I vocabolari chiusi da cui un editor sceglie: tipi, tipi di bersaglio, derivate con i loro parametri.
    Statistiche, risorse e miracoli si scelgono dal catalogo, per id.
    `specializzazione` (D105) = ciò che il modificatore di una specializzazione può cambiare, cioè ciò che un'azione
    legge per chi agisce: {bersagli [tipi di bersaglio], derivate [chiavi]}. L'editor di una specializzazione
    propone solo quelli; il resto lo rifiuta il server, spiegando l'alternativa.
    `in_azione` (D112) = i valori che un'azione legge per chi agisce: {bersagli [tipi di bersaglio], derivate
    [chiavi]} (`calcolo.letto_in_azione`). È solo un'informazione: un modificatore su un altro valore, portato da
    un'abilità passiva con una condizione d'uso, non avrebbe mai effetto, e l'editor avvisa. Nulla è rifiutato."""
    return {"tipi": [{"v": t, "nome": calcolo.NOMI_TIPI[t]} for t in TIPI],
            "bersagli": [{"v": b, "nome": calcolo.NOMI_BERSAGLI[b]} for b in BERSAGLI],
            "in_azione": {"bersagli": list(calcolo.BERSAGLI_LETTI_IN_AZIONE),
                          "derivate": list(calcolo.DERIVATE_DI_AZIONE)},
            "specializzazione": {"bersagli": ["derivata", *calcolo.BERSAGLI_DI_AZIONE],
                                 "derivate": list(calcolo.DERIVATE_DI_AZIONE)},
            "derivate": [{"chiave": k, "nome": d["label"],
                          "parametri": [{"nome": n, "predefinito": v} for n, v in d["parametri"].items()]}
                         for k, d in rules.DERIVATE.items()]}


def per_editor(db: Session) -> dict:
    """Tutto ciò che serve a un editor di modificatori: i vocabolari chiusi e, dal catalogo, le statistiche, le
    risorse, i miracoli e le abilità che si usano (`abilita`: per gli usi per ricarica, D86) fra cui scegliere il
    bersaglio, per id (le voci archiviate ci sono, segnate). Ogni abilità porta `antenati`: le definizioni da cui
    deriva, per id (D105: una specializzazione cambia gli usi solo del suo nodo o di un suo ramo)."""
    from . import status  # import locale: la sola funzione che risale i genitori
    madri = _madri(db)
    def voci(q) -> list[dict]:
        return [{"id": vid, "codice": codice, "nome": nome, "archiviata": stato == "archiviata"}
                for vid, codice, nome, stato in db.execute(q)]
    return {**vocabolario(),
            "statistiche": voci(select(Statistica.voce_id, Statistica.codice, Voce.nome, Voce.stato)
                                .join(Voce, Voce.id == Statistica.voce_id)
                                .order_by(Statistica.di_sistema.desc(), Statistica.voce_id)),
            "risorse": voci(select(Risorsa.voce_id, Risorsa.codice, Voce.nome, Voce.stato)
                            .join(Voce, Voce.id == Risorsa.voce_id).order_by(Risorsa.voce_id)),
            # D112: gli status fra cui scegliere per il bersaglio «intensità di uno status applicato», per id
            "status": [{"id": vid, "nome": nome, "archiviata": stato == "archiviata"}
                       for vid, nome, stato in db.execute(
                           select(Voce.id, Voce.nome, Voce.stato).join(Status, Status.voce_id == Voce.id)
                           .order_by(Voce.nome_norm, Voce.id))],
            "miracoli": [{"id": vid, "nome": nome, "archiviata": stato == "archiviata"}
                         for vid, nome, stato in db.execute(
                             select(Voce.id, Voce.nome, Voce.stato).join(Abilita, Abilita.voce_id == Voce.id)
                             .where(Abilita.sottotipo == "miracolo").order_by(Voce.nome))],
            "abilita": [{"id": vid, "nome": nome, "tipo": tipo, "archiviata": stato == "archiviata",
                         "antenati": [a for a in status.catena_di(madri, vid) if a != vid]}
                        for vid, nome, tipo, stato in db.execute(
                            select(Voce.id, Voce.nome, Abilita.sottotipo, Voce.stato)
                            .join(Abilita, Abilita.voce_id == Voce.id)
                            .where(Abilita.sottotipo != SENZA_USI).order_by(Voce.nome, Voce.id))]}


# ---------------------------------------------------------------- validazione

def _id(v, cosa: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise ModificatoreNonValido(f"Modificatore: {cosa} si indica con il suo id.")
    return v


def _valore(v, *, vuoto: bool) -> float | None:
    if v is None:
        if not vuoto:
            raise ModificatoreNonValido("Modificatore: manca il valore.")
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > VALORE_MAX:
        raise ModificatoreNonValido("Modificatore: il valore è un numero.")
    return float(v)


def _riga(db: Session, g: Any, *, fonte: str, valore_istanza: bool, miracolo_fisso: int | None,
          solo_miracolo_fisso: bool, tetto: str | None = None, nodo: int | None = None) -> dict:
    """Una riga arrivata da un editor, controllata: ritorna i valori delle colonne. `miracolo_fisso` = il miracolo
    dell'istanza di una specializzazione: la sua potenza è l'unica che può modificare. `tetto` = perché chi porta la
    riga **non** può cambiare il tetto di critico e blocco (D69); None = può. Gli usi per ricarica di un'abilità (D86) li
    può cambiare ogni cosa che porta modificatori, anche una specializzazione (D98).
    `nodo` = la definizione dell'abilità di cui la riga è una **specializzazione** (None = non lo è). Una
    specializzazione modifica solo ciò che un'azione legge per chi agisce con quel nodo (D105,
    `calcolo.ammesso_su_specializzazione`): una statistica, il massimo di una risorsa, una difesa o un altro valore
    della scheda sono rifiutati, con l'alternativa; e gli usi per ricarica solo del nodo o di un suo ramo.
    I due bersagli di D112: `costo` (la risorsa è facoltativa: senza, vale per ogni costo dell'azione) e
    `intensita_status` (lo status è obbligatorio, per id)."""
    if not isinstance(g, Mapping):
        raise ModificatoreNonValido("Modificatore: un oggetto con bersaglio, tipo e valore.")
    b, tipo = g.get("bersaglio_tipo"), g.get("tipo")
    if b not in BERSAGLI:
        raise ModificatoreNonValido(f"Modificatore: il bersaglio è uno fra {', '.join(BERSAGLI)}.")
    if tipo not in TIPI:
        raise ModificatoreNonValido(f"Modificatore: il tipo è uno fra {', '.join(TIPI)}.")
    out = {"bersaglio_tipo": b, "abilita_id": None, "statistica_id": None, "risorsa_id": None, "status_id": None,
           "derivata": None, "parametro": None, "tipo": tipo, "fonte": fonte,
           "valore": _valore(g.get("valore"), vuoto=valore_istanza)}
    if b == "statistica":
        out["statistica_id"] = _id(g.get("statistica_id"), "la statistica")
        if db.get(Statistica, out["statistica_id"]) is None:
            raise ModificatoreNonValido("Modificatore: la statistica indicata non è nel catalogo.")
    elif b == "risorsa_max":
        out["risorsa_id"] = _id(g.get("risorsa_id"), "la risorsa")
        if db.get(Risorsa, out["risorsa_id"]) is None:
            raise ModificatoreNonValido("Modificatore: la risorsa indicata non è nel catalogo.")
    elif b == "derivata":
        d = rules.DERIVATE.get(g.get("derivata")) if isinstance(g.get("derivata"), str) else None
        if d is None:
            raise ModificatoreNonValido("Modificatore: il valore derivato si sceglie dall'elenco "
                                        f"({', '.join(rules.DERIVATE)}).")
        out["derivata"] = g["derivata"]
        par = g.get("parametro") or None
        if par is not None:
            if par not in d["parametri"]:
                ammessi = ", ".join(d["parametri"]) or "nessuno"
                raise ModificatoreNonValido(f"Modificatore: «{d['label']}» non ha il parametro «{par}» (ha: {ammessi}).")
            if par == "divisore" and tipo == "imposta" and out["valore"] == 0:
                raise ModificatoreNonValido("Modificatore: un divisore non può essere 0.")
            if par == PARAMETRO_TETTO:
                if tetto is not None:
                    raise ModificatoreNonValido(f"Modificatore: il tetto di «{d['label']}» lo cambia solo un talento, "
                                                f"con una passiva che concede. {tetto}")
                if tipo == "imposta" and (out["valore"] is None or out["valore"] <= 0):
                    raise ModificatoreNonValido("Modificatore: un tetto è un numero maggiore di 0. Per toglierlo, "
                                                "portalo a un valore che non taglia (100 o più).")
            out["parametro"] = par
    elif b == USI_RICARICA:
        a = db.get(Abilita, _id(g.get("abilita_id"), "l'abilità"))
        if a is None or a.sottotipo == SENZA_USI:
            raise ModificatoreNonValido("Modificatore: gli usi per ricarica sono quelli di un'abilità del catalogo che "
                                        "si usa (non di una passiva).")
        if tipo == "imposta" and out["valore"] is not None and out["valore"] < calcolo.USI_PER_RICARICA:
            raise ModificatoreNonValido("Modificatore: gli usi per ricarica sono almeno 1.")
        if nodo is not None and fuori_dal_nodo(_madri(db), nodo, a.voce_id):  # D100, D105: non varrebbe mai
            raise ModificatoreNonValido(_rifiuto_usi(db, nodo, a.voce_id))
        out["abilita_id"] = a.voce_id
    elif b == COSTO:  # D112: il costo dell'azione in corso; senza risorsa vale per ogni costo
        if g.get("risorsa_id") is not None:
            out["risorsa_id"] = _id(g["risorsa_id"], "la risorsa")
            if db.get(Risorsa, out["risorsa_id"]) is None:
                raise ModificatoreNonValido("Modificatore: la risorsa indicata non è nel catalogo.")
    elif b == INTENSITA_STATUS:  # D112: l'intensità di uno status nel momento in cui un'azione lo applica
        out["status_id"] = _id(g.get("status_id"), "lo status")
        if db.get(Status, out["status_id"]) is None:
            raise ModificatoreNonValido("Modificatore: lo status indicato non è nel catalogo.")
    else:  # potenza
        if solo_miracolo_fisso:
            if miracolo_fisso is None:
                raise ModificatoreNonValido("Modificatore: solo la specializzazione di un miracolo agisce sulla potenza.")
            out["abilita_id"] = miracolo_fisso
        elif g.get("abilita_id") is not None:
            a = db.get(Abilita, _id(g["abilita_id"], "il miracolo"))
            if a is None or a.sottotipo != "miracolo":
                raise ModificatoreNonValido("Modificatore: la potenza è quella di un miracolo del catalogo.")
            out["abilita_id"] = a.voce_id
    if nodo is not None and not calcolo.ammesso_su_specializzazione(out):  # D105: dopo aver capito che cosa indica
        raise ModificatoreNonValido(_rifiuto_d105(db, out))
    return out


def _madri(db: Session) -> Mapping:
    from . import abilita as AB  # import locale: abilita usa questo modulo
    return AB.genitori(db)


def _nome_bersaglio(db: Session, g: Mapping) -> str:
    """Il bersaglio di una riga con il suo nome, per un messaggio: «PF max», «VIT», «Difesa»."""
    b = g.get("bersaglio_tipo")
    if b == "statistica":
        st = db.get(Statistica, g["statistica_id"]) if isinstance(g.get("statistica_id"), int) else None
        return st.codice if st is not None else "una statistica"
    if b == "risorsa_max":
        r = db.get(Risorsa, g["risorsa_id"]) if isinstance(g.get("risorsa_id"), int) else None
        return f"{r.codice} max" if r is not None else "il massimo di una risorsa"
    d = rules.DERIVATE.get(g.get("derivata")) if isinstance(g.get("derivata"), str) else None
    return d["label"] if d is not None else "quel valore"


def _rifiuto_d105(db: Session, g: Mapping) -> str:
    """Perché una specializzazione non porta quella riga, e che cosa fare invece (D105)."""
    b = g.get("bersaglio_tipo")
    cosa = {"statistica": "un bonus a una statistica", "risorsa_max": "un bonus al massimo di una risorsa"}.get(
        b, "un bonus a una difesa o a un altro valore della scheda")
    ammessi = ", ".join(rules.DERIVATE[k]["label"] for k in calcolo.DERIVATE_DI_AZIONE)
    return (f"Modificatore: una specializzazione non porta {cosa} («{_nome_bersaglio(db, g)}»). Modifica solo ciò che "
            f"un'azione legge per chi agisce con il suo nodo: {ammessi}, la potenza del suo miracolo, gli usi per "
            f"ricarica del suo nodo. {PASSIVA_GENERALE}")


def _rifiuto_usi(db: Session, nodo: int, abilita_id: int) -> str:
    def nome(vid: int) -> str:
        v = db.get(Voce, vid)
        return v.nome if v is not None else f"abilità {vid}"
    return (f"Modificatore: la specializzazione di «{nome(nodo)}» cambia gli usi per ricarica solo di «{nome(nodo)}» o "
            f"di un suo ramo: «{nome(abilita_id)}» non sta sotto quel nodo, e il bonus non varrebbe mai. Per dare più "
            "usi a un'altra abilità usa una passiva generale (un'abilità passiva del catalogo, concessa al "
            "personaggio) o uno status.")


_BERSAGLIO = ("bersaglio_tipo", "abilita_id", "statistica_id", "risorsa_id", "status_id", "derivata", "parametro")
_COLONNE = (*_BERSAGLIO, "tipo", "fonte", "valore")


def _valide(db: Session, righe: Any, **kw) -> list[dict]:
    if righe is None:
        return []
    if isinstance(righe, (str, bytes, Mapping)) or not isinstance(righe, Iterable):
        raise ModificatoreNonValido("Modificatori: un elenco.")
    righe = list(righe)
    if len(righe) > MAX_RIGHE:
        raise ModificatoreNonValido(f"Modificatori: al massimo {MAX_RIGHE} per fonte.")
    out, visti = [], set()
    for g in righe:
        r = _riga(db, g, **kw)
        chiave = tuple(r[c] for c in (*_BERSAGLIO, "tipo"))
        if chiave in visti:
            raise ModificatoreNonValido("Modificatori: due righe uguali per bersaglio e tipo. Tienine una sola.")
        visti.add(chiave)
        out.append({**r, "id": g.get("id") if isinstance(g.get("id"), int) and not isinstance(g.get("id"), bool) else None})
    return out


def _porta_a(db: Session, attuali: list[Modificatore], volute: list[dict], **fonte) -> list[Modificatore]:
    """Le righe della fonte diventano esattamente `volute`. Una riga indicata con il suo `id` resta quella e cambia;
    una senza id nasce; quelle non più indicate spariscono."""
    per_id = {m.id: m for m in attuali}
    tenute: set[int] = set()
    out = []
    for r in volute:
        m = per_id.get(r["id"]) if r["id"] is not None and r["id"] not in tenute else None
        if m is None:
            m = Modificatore(**fonte)
            db.add(m)
        else:
            tenute.add(m.id)
        for c in _COLONNE:
            setattr(m, c, r[c])
        out.append(m)
    for m in attuali:
        if m.id not in tenute:
            db.delete(m)
    db.flush()
    return out


# ---------------------------------------------------------------- scrittura

def _voce(db: Session, voce: Voce | int) -> Voce:
    v = voce if isinstance(voce, Voce) else db.get(Voce, voce) if isinstance(voce, int) else None
    if v is None:
        raise ModificatoreNonValido("La voce che concede il modificatore non esiste.")
    if v.tipo in SENZA_MODIFICATORI:
        raise ModificatoreNonValido(f"«{v.nome}» è una fonte ({v.tipo}): non porta modificatori diretti. Un bonus è "
                                    "un'abilità passiva che porta il modificatore, concessa dalla fonte.")
    if v.tipo not in FONTE_PER_TIPO:
        raise ModificatoreNonValido(f"Una voce di tipo «{v.tipo}» non concede modificatori.")
    return v


def _tetto_di_voce(db: Session, v: Voce, per_fonte: str | None) -> str | None:
    """Perché quella voce non può portare un modificatore sul tetto (D69); None se può. Lo può una passiva che nessuna
    fonte diversa da un talento concede. `per_fonte` = il tipo della fonte che sta per concederla (il bonus scritto
    nell'editor di una fonte: la passiva nasce adesso)."""
    if v.tipo != "abilita" or v.sottotipo != ABILITA_CON_MODIFICATORI:
        return "Uno status non lo cambia."
    if per_fonte is not None and per_fonte != rules.FONTE_DEL_TETTO:
        return f"Una fonte di tipo «{per_fonte}» non lo cambia."
    from . import concessioni  # import locale: concessioni usa questo modulo
    altre = concessioni.fonti_non_talento(db, v.id)
    if altre:
        return f"«{v.nome}» è concessa anche da {', '.join('«' + n + '»' for n in altre)}, che non è un talento."
    return None


def tocca_tetto(db: Session, voce_id: int) -> bool:
    """Quella voce porta una riga sul tetto di critico o blocco? (Lo chiede app/concessioni.py: D69.)"""
    return db.scalar(select(Modificatore.id).where(Modificatore.voce_id == voce_id,
                                                   Modificatore.parametro == PARAMETRO_TETTO).limit(1)) is not None


def _concede(v: Voce, righe: Any) -> None:
    """Fra le abilità solo una **passiva** cambia i numeri da sola (D9, D17: «passive di titoli»). Un'attiva lo fa con
    lo status che applica; skill, incantesimi e miracoli con le loro specializzazioni (D33)."""
    if v.tipo == "abilita" and v.sottotipo != ABILITA_CON_MODIFICATORI and righe:
        raise ModificatoreNonValido("Fra le abilità solo una passiva porta modificatori: un'attiva cambia i numeri con "
                                    "lo status che applica, le altre con le loro specializzazioni.")


def imposta_di_voce(db: Session, voce: Voce | int, righe: Any, *, fonte_tetto: str | None = None) -> list[Modificatore]:
    """I modificatori che una voce del catalogo porta diventano esattamente `righe`:
    [{id?, bersaglio_tipo, statistica_id | risorsa_id | derivata (+ parametro) | abilita_id, tipo, valore}].
    **Solo un'abilità passiva**: una fonte di concessioni (titolo, talento, classe, razza, **status**) è rifiutata
    con la spiegazione di D82: un bonus è un'abilità passiva che porta il modificatore, concessa dalla fonte.
    `valore` può mancare (D112): vale l'intensità di chi concede l'abilità (l'istanza dello status, oppure
    `parametri.valore` della concessione). `fonte_tetto` = il tipo della fonte che sta per concedere questa passiva
    (solo app/concessioni.py)."""
    v = _voce(db, voce)
    _concede(v, righe)
    volute = _valide(db, righe, fonte=FONTE_PER_TIPO[v.tipo], valore_istanza=True,
                     miracolo_fisso=None, solo_miracolo_fisso=False, tetto=_tetto_di_voce(db, v, fonte_tetto))
    attuali = list(db.scalars(select(Modificatore).where(Modificatore.voce_id == v.id).order_by(Modificatore.id)))
    return _porta_a(db, attuali, volute, voce_id=v.id)


def imposta_di_particolarita(db: Session, part: Particolarita, righe: Any) -> list[Modificatore]:
    """I modificatori di una **specializzazione** (D33) diventano esattamente `righe`. Fonte `passiva`. Sulla potenza
    agisce solo se l'istanza è un miracolo, e solo su quel miracolo. Una variante non ne ha: cambia come si usa
    l'abilità, non i numeri del personaggio. **Solo ciò che un'azione legge per chi agisce con quel nodo (D105)**:
    statistiche, massimi di risorsa, difese e gli usi di un'abilità fuori dal nodo sono rifiutati, con l'alternativa.
    Vale per tutte le righe mandate: chi corregge una specializzazione di prima di D105 toglie quelle non ammesse."""
    if part.id is None:
        db.flush()
    if part.tipo != "specializzazione":
        if righe:
            raise ModificatoreNonValido("Solo una specializzazione porta modificatori: una variante cambia come si usa "
                                        "l'abilità.")
        return []
    istanza = db.get(PgAbilita, part.istanza_id)
    a = db.get(Abilita, istanza.abilita_id) if istanza is not None else None
    volute = _valide(db, righe, fonte="passiva", valore_istanza=False,
                     miracolo_fisso=a.voce_id if a is not None and a.sottotipo == "miracolo" else None,
                     solo_miracolo_fisso=True, tetto=TETTO_SPECIALIZZAZIONE,
                     nodo=istanza.abilita_id if istanza is not None else None)
    attuali = list(db.scalars(select(Modificatore).where(Modificatore.particolarita_id == part.id).order_by(Modificatore.id)))
    return _porta_a(db, attuali, volute, particolarita_id=part.id)


def valide_per_istanza(db: Session, istanza: PgAbilita, righe: Any) -> list[dict]:
    """Le righe che una specializzazione di quell'istanza porterebbe, controllate senza scrivere nulla: serve alle
    richieste, che le tengono nel contenuto finché il Master non decide. Tornano nella forma di `RigaIn`. L'abilità
    resta scritta solo per gli usi per ricarica (D98): per la potenza è sempre il miracolo dell'istanza."""
    a = db.get(Abilita, istanza.abilita_id)
    volute = _valide(db, righe, fonte="passiva", valore_istanza=False,
                     miracolo_fisso=a.voce_id if a is not None and a.sottotipo == "miracolo" else None,
                     solo_miracolo_fisso=True, tetto=TETTO_SPECIALIZZAZIONE,
                     nodo=istanza.abilita_id if istanza is not None else None)
    return [{k: r[k] for k in ("id", *_BERSAGLIO, "tipo", "valore")
             if k != "status_id" and (k != "abilita_id" or r["bersaglio_tipo"] == USI_RICARICA)} for r in volute]


def copri_statistica(db: Session, statistica_id: int) -> int:
    """Una statistica nuova entra in «tutte le statistiche»: ogni voce che modifica **allo stesso modo tutte le altre**
    statistiche del catalogo (la «Debolezza post-mortem»: −10% a tutte) riceve la stessa riga anche per lei.
    La chiama app/statistiche.py quando una statistica nasce. Ritorna quante righe ha aggiunto."""
    altre = set(db.scalars(select(Statistica.voce_id).where(Statistica.voce_id != statistica_id)))
    if not altre:
        return 0
    per_fonte: dict[tuple, set[int]] = {}
    for m in db.scalars(select(Modificatore).where(Modificatore.bersaglio_tipo == "statistica",
                                                    Modificatore.voce_id.is_not(None))):
        per_fonte.setdefault((m.voce_id, m.tipo, m.fonte, m.valore), set()).add(m.statistica_id)
    nuove = 0
    for (voce_id, tipo, fonte, valore), coperte in per_fonte.items():
        if altre <= coperte and statistica_id not in coperte:
            db.add(Modificatore(voce_id=voce_id, bersaglio_tipo="statistica", statistica_id=statistica_id, tipo=tipo,
                                fonte=fonte, valore=valore))
            nuove += 1
    if nuove:
        db.flush()
    return nuove


# ---------------------------------------------------------------- lettura per gli editor

def _nomi(db: Session, righe: Iterable[Modificatore]) -> dict:
    righe = list(righe)
    stat = {m.statistica_id for m in righe if m.statistica_id is not None}
    ris = {m.risorsa_id for m in righe if m.risorsa_id is not None}
    ab = {m.abilita_id for m in righe if m.abilita_id is not None}
    st = {m.status_id for m in righe if m.status_id is not None}
    return {
        "status": dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(st))).all()) if st else {},
        "statistica": dict(db.execute(select(Statistica.voce_id, Statistica.codice).where(Statistica.voce_id.in_(stat))).all()) if stat else {},
        "risorsa": dict(db.execute(select(Risorsa.voce_id, Risorsa.codice).where(Risorsa.voce_id.in_(ris))).all()) if ris else {},
        "abilita": dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(ab))).all()) if ab else {}}


def testo(r: Mapping, nomi: Mapping | None = None) -> str:
    """Una riga da leggere: «STR −10%», «Bonus Fortuna sui tiri: divisore = 50», «Potenza dei miracoli +valore%»,
    «Usi per ricarica di «Dardo Arcano» +1», «Costo dell'azione (MP) −10», «Intensità di «Veleno» applicato +20%»."""
    nomi = nomi or {}
    b = r.get("bersaglio_tipo")
    if b == "statistica":
        cosa = str((nomi.get("statistica") or {}).get(r.get("statistica_id")) or r.get("statistica") or "statistica")
    elif b == "risorsa_max":
        cosa = f"{(nomi.get('risorsa') or {}).get(r.get('risorsa_id')) or r.get('risorsa') or 'risorsa'} max"
    elif b == "derivata":
        cosa = (rules.DERIVATE.get(r.get("derivata")) or {}).get("label") or str(r.get("derivata"))
        if r.get("parametro"):
            cosa += f": {r['parametro']}"
    elif b == USI_RICARICA:
        nome = (nomi.get("abilita") or {}).get(r.get("abilita_id")) or r.get("abilita")
        cosa = f"Usi per ricarica di «{nome}»" if nome else "Usi per ricarica"
    elif b == COSTO:
        risorsa = (nomi.get("risorsa") or {}).get(r.get("risorsa_id")) or r.get("risorsa")
        cosa = f"Costo dell'azione ({risorsa})" if risorsa else "Costo dell'azione"
    elif b == INTENSITA_STATUS:
        nome = (nomi.get("status") or {}).get(r.get("status_id")) or r.get("status")
        cosa = f"Intensità di «{nome}» applicato" if nome else "Intensità di uno status applicato"
    else:
        nome = (nomi.get("abilita") or {}).get(r.get("abilita_id")) or r.get("abilita")
        cosa = f"Potenza di «{nome}»" if nome else "Potenza dei miracoli"
    if r.get("valore") is None:
        effetto = {"imposta": "= valore", "somma": "+valore", "aumenta": "+valore%"}[r.get("tipo")]
    else:
        effetto = calcolo.testo_effetto(r)
    return f"{cosa} {effetto}"


def _out(m: Modificatore, nomi: Mapping) -> dict:
    r = {"id": m.id, "bersaglio_tipo": m.bersaglio_tipo, "statistica_id": m.statistica_id,
         "statistica": nomi["statistica"].get(m.statistica_id), "risorsa_id": m.risorsa_id,
         "risorsa": nomi["risorsa"].get(m.risorsa_id), "status_id": m.status_id,
         "status": nomi["status"].get(m.status_id), "derivata": m.derivata, "parametro": m.parametro,
         "abilita_id": m.abilita_id, "abilita": nomi["abilita"].get(m.abilita_id), "tipo": m.tipo, "fonte": m.fonte,
         "valore": rules.clean(m.valore) if m.valore is not None else None}
    return {**r, "testo": testo(r, nomi)}


def righe_della_voce(db: Session, voce_id: int) -> list[Modificatore]:
    """Le righe che una voce del catalogo concede, così come sono salvate."""
    return list(db.scalars(select(Modificatore).where(Modificatore.voce_id == voce_id).order_by(Modificatore.id)))


def di_voci(db: Session, voce_ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{id della voce: [righe con i nomi]} dei modificatori concessi dalle voci indicate (tutte, senza indicarle).
    Ogni riga: {id, bersaglio_tipo, statistica_id, statistica (codice), risorsa_id, risorsa (codice), status_id,
    status (nome), derivata,
    parametro, abilita_id, abilita (nome), tipo, fonte, valore (None = quello dell'istanza), testo}."""
    q = select(Modificatore).where(Modificatore.voce_id.is_not(None)).order_by(Modificatore.id)
    if voce_ids is not None:
        ids = list(voce_ids)
        if not ids:
            return {}
        q = q.where(Modificatore.voce_id.in_(ids))
    righe = list(db.scalars(q))
    nomi = _nomi(db, righe)
    out: dict[int, list[dict]] = {}
    for m in righe:
        out.setdefault(m.voce_id, []).append(_out(m, nomi))
    return out


def di_particolarita(db: Session, ids: Iterable[int]) -> dict[int, list[dict]]:
    """{id della particolarità: [righe con i nomi]}, nella stessa forma di `di_voci`. In più ogni riga dice
    `non_ammesso`: il motivo per cui una specializzazione non la può portare (D105; vuoto = ammessa). È una riga
    rimasta da prima: tace sempre, e chi corregge la specializzazione la deve togliere."""
    ids = list(ids)
    if not ids:
        return {}
    righe = list(db.scalars(select(Modificatore).where(Modificatore.particolarita_id.in_(ids)).order_by(Modificatore.id)))
    nomi = _nomi(db, righe)
    nodi = dict(db.execute(select(Particolarita.id, PgAbilita.abilita_id)
                           .join(PgAbilita, PgAbilita.id == Particolarita.istanza_id)
                           .where(Particolarita.id.in_(ids))).all()) if righe else {}
    madri = _madri(db) if any(m.bersaglio_tipo == USI_RICARICA for m in righe) else {}
    out: dict[int, list[dict]] = {}
    for m in righe:
        r = _out(m, nomi)
        out.setdefault(m.particolarita_id, []).append(
            {**r, "non_ammesso": non_ammesso(madri, nodi.get(m.particolarita_id), r)})
    return out


def non_ammesso(madri: Mapping, nodo_abilita_id: int | None, riga: Mapping) -> str | None:
    """**Perché una specializzazione non può portare quella riga (D105)**; None se può. È l'unico punto che lo dice
    per le righe già salvate: una statistica, il massimo di una risorsa, una difesa o un altro valore della scheda
    (`calcolo.ammesso_su_specializzazione`), oppure gli usi per ricarica di un'abilità che non sta sotto il nodo."""
    if not calcolo.ammesso_su_specializzazione(riga):
        return calcolo.MOTIVO_NON_AMMESSO
    if riga.get("bersaglio_tipo") == USI_RICARICA and nodo_abilita_id is not None \
            and fuori_dal_nodo(madri, nodo_abilita_id, riga.get("abilita_id")):
        return calcolo.MOTIVO_FUORI_DAL_NODO
    return None


def testi(db: Session, righe: Any) -> list[str]:
    """Le righe di una richiesta (ancora da salvare) da leggere, con i nomi del catalogo. Non valida nulla."""
    out = []
    for g in righe or []:
        if not isinstance(g, Mapping) or g.get("tipo") not in TIPI or g.get("bersaglio_tipo") not in BERSAGLI:
            continue
        nomi = {"statistica": {}, "risorsa": {}, "abilita": {}, "status": {}}
        if isinstance(g.get("statistica_id"), int) and (s := db.get(Statistica, g["statistica_id"])) is not None:
            nomi["statistica"][s.voce_id] = s.codice
        if isinstance(g.get("risorsa_id"), int) and (r := db.get(Risorsa, g["risorsa_id"])) is not None:
            nomi["risorsa"][r.voce_id] = r.codice
        if isinstance(g.get("abilita_id"), int) and (v := db.get(Voce, g["abilita_id"])) is not None:
            nomi["abilita"][v.id] = v.nome
        if isinstance(g.get("status_id"), int) and (v := db.get(Voce, g["status_id"])) is not None:
            nomi["status"][v.id] = v.nome
        out.append(testo(g, nomi))
    return out


# ---------------------------------------------------------------- raccolta per portatore

def _riga_calcolo(m: Modificatore) -> dict:
    return {"id": m.id, "bersaglio_tipo": m.bersaglio_tipo, "statistica_id": m.statistica_id,
            "risorsa_id": m.risorsa_id, "status_id": m.status_id, "derivata": m.derivata, "parametro": m.parametro,
            "abilita_id": m.abilita_id, "tipo": m.tipo, "fonte": m.fonte, "valore": m.valore}


def per_status(db: Session, status_ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{id dello status: righe per il calcolo}: **le righe delle abilità passive che lo status concede in modo
    vincolato (D112)**, sue e degli status da cui deriva, dal genitore più lontano allo status. Uno status non ha
    righe proprie. Le ricompone `status.definizioni`; ogni riga porta `passiva` ({id, nome}: l'abilità che la porta)
    e `condizione` (la condizione d'uso di quell'abilità, o None). È ciò che il motore riceve con il catalogo degli
    status."""
    from . import status as ST  # import locale: status usa questo modulo
    voluti = None if status_ids is None else set(status_ids)
    return {d["id"]: [*d["modificatori_ereditati"], *d["modificatori"]] for d in ST.definizioni(db)
            if voluti is None or d["id"] in voluti}


def _catena(genitori: Mapping, sid) -> list:
    out, visti = [], set()
    while sid is not None and sid in genitori and sid not in visti:
        visti.add(sid)
        out.append(sid)
        sid = genitori[sid]
    return out


def _da_abilita(db: Session, p: Portatore) -> list[dict]:
    """Le righe delle **abilità passive** che il portatore conosce: valgono finché ne ha l'istanza. È da qui che
    passa ogni bonus di un titolo, di un talento, di una classe o di una razza (D82): una passiva concessa in modo
    vincolato ha l'istanza finché la concessione vale (app/concessioni.py), una consegnata è del personaggio.
    `origine` porta il nome della passiva e, se viene da una fonte che il portatore ha, **da quale**:
    `fonte_id`, `fonte_nome`, `fonte_tipo`, `vincolata` (`concessioni.provenienza`). Da lì la spiegazione mostra il
    bonus sotto la sua fonte, la scheda calcola la colonna «Titoli» (D21) e il tetto riconosce un talento (D69).
    **Ogni riga porta `condizione` (D112)**: la condizione d'uso dell'abilità, {abilita_id, nome} («vale usando
    quell'abilità o un suo discendente»), oppure None se l'abilità non ne ha. È dell'abilità: vale per tutte le sue
    righe, chiunque l'abbia concessa. Se vale adesso lo decide `calcolo.nel_contesto`.
    **Un'abilità avuta per uno status che il portatore ha addosso non si conta qui (D112)**: l'istanza vincolata a
    uno status la conta `_da_status`, che conosce l'intensità e gli stack dello status e la fa valere come effetto
    attivo (D17). Così una creatura, che non ha istanze di abilità, e un personaggio leggono le stesse righe.
    **Una riga senza valore** vale l'intensità scritta nella concessione da cui l'abilità viene (`parametri.valore`);
    senza, non dà nulla: resta nell'elenco con `tace` e la spiegazione del numero ne dice il motivo."""
    col = COLONNA_ABILITA.get(type(p))
    if col is None:
        return []
    usata = aliased(Voce)  # l'abilità della condizione d'uso, per il suo nome
    q = (select(Modificatore, PgAbilita, Voce.nome, Abilita.vale_usando_id, usata.nome)
         .join(PgAbilita, Modificatore.voce_id == PgAbilita.abilita_id)
         .join(Abilita, Abilita.voce_id == PgAbilita.abilita_id)
         .join(Voce, Voce.id == PgAbilita.abilita_id)
         .outerjoin(usata, usata.id == Abilita.vale_usando_id)
         .where(getattr(PgAbilita, col) == p.id, Abilita.sottotipo == ABILITA_CON_MODIFICATORI)
         .order_by(PgAbilita.id, Modificatore.id))
    righe = db.execute(q).all()
    if not righe:
        return []
    from . import concessioni  # import locale: concessioni usa questo modulo
    da = concessioni.provenienza(db, p, {r[1].id: r[1] for r in righe}.values())
    # D53: se la fonte è uno status che il giocatore non vede, il suo nome lo legge solo il Master (D81)
    from . import status_istanze
    celate = status_istanze.fonti_nascoste(db, p) if any(f["fonte_tipo"] == "status" for f in da.values()) else set()
    senza_valore = {da[r[1].id]["concessione_id"] for r in righe if r[0].valore is None and r[1].id in da}
    intensita = concessioni.intensita_di(db, senza_valore) if senza_valore else {}
    out = []
    for m, istanza, nome, usando_id, usando_nome in righe:
        f = da.get(istanza.id)
        if f is not None and f["fonte_tipo"] == "status" and istanza.concessione_id is not None:
            continue  # avuta per uno status addosso: la conta `_da_status`, con la sua intensità e i suoi stack
        origine = {"tipo": "abilita", "id": istanza.abilita_id, "nome": nome, "voce_tipo": "abilita",
                   "istanza": istanza.id}
        if f is not None:
            origine.update(fonte_id=f["fonte_id"], fonte_nome=f["fonte"], fonte_tipo=f["fonte_tipo"],
                           vincolata=f["vincolata"])
            if f["fonte_tipo"] == "status" and f["fonte_id"] in celate:
                origine["fonte_nascosta"] = True
        riga = _riga_calcolo(m)
        if m.valore is None:  # l'intensità la dà chi concede l'abilità
            v = intensita.get(f["concessione_id"]) if f is not None else None
            riga["valore"] = v if v is not None else 0.0
            if v is None:
                riga["senza_intensita"] = True  # tace sempre: lo scrive `del_portatore`, dopo la condizione d'uso
        out.append({**riga, "fonte": "passiva", "istanza_id": None,
                    "ordine": [istanza.acquisita_at or "", m.id], "origine": origine,
                    "condizione": ({"abilita_id": usando_id, "nome": usando_nome or f"abilità {usando_id}"}
                                   if usando_id is not None else None)})
    return out


def _da_specializzazioni(db: Session, p: Portatore) -> list[dict]:
    col = COLONNA_ABILITA.get(type(p))
    if col is None:
        return []
    q = (select(Modificatore, Particolarita, PgAbilita, Voce.nome)
         .join(Particolarita, Modificatore.particolarita_id == Particolarita.id)
         .join(PgAbilita, Particolarita.istanza_id == PgAbilita.id)
         .join(Voce, Voce.id == PgAbilita.abilita_id)
         .where(getattr(PgAbilita, col) == p.id, Particolarita.tipo == "specializzazione")
         .order_by(Particolarita.id, Modificatore.id))
    out = []
    madri: Mapping | None = None
    for m, part, istanza, nome in db.execute(q):
        riga = _riga_calcolo(m)
        if riga["bersaglio_tipo"] == USI_RICARICA and madri is None:
            madri = _madri(db)
        # D105: una riga che una specializzazione non può portare (rimasta da prima) tace sempre, con il motivo
        vietata = non_ammesso(madri or {}, istanza.abilita_id, riga)
        out.append({**riga, "fonte": "passiva",
                    # sulla potenza una specializzazione vale solo per il miracolo della sua istanza
                    "istanza_id": istanza.id if m.bersaglio_tipo == "potenza" else None,
                    "ordine": ["", part.id],
                    # D100: il bonus appartiene al nodo (la definizione dell'istanza): vale usando lui o un discendente
                    **({"nodo": {"abilita_id": istanza.abilita_id, "nome": nome}}
                       if vietata is None and legato_al_nodo(riga) else {}),
                    **({"tace": vietata, "non_ammesso": True} if vietata is not None else {}),
                    "origine": {"tipo": "specializzazione", "id": part.id,
                                "nome": f"{nome}: specializzazione del ciclo {part.ciclo}"}})
    return out


def legato_al_nodo(riga: Mapping) -> bool:
    """La riga di una specializzazione vale solo sotto il suo nodo (D100)? Lo decide `calcolo.legato_al_nodo`."""
    return calcolo.legato_al_nodo(riga)


def fuori_dal_nodo(madri: Mapping, nodo_abilita_id: int, abilita_id: int | None) -> bool:
    """**Gli usi per ricarica dati da una specializzazione (D98) valgono solo sotto il suo nodo (D100).** Gli usi di
    un'abilità si contano quando la si usa: il modificatore vale se l'abilità indicata è il nodo della
    specializzazione o un suo discendente (`madri` = `abilita.genitori`). Per ogni altra abilità non varrebbe mai: il
    nodo non è mai in uso mentre la si usa. Ritorna vero se la riga è fuori dal suo nodo: l'editor la rifiuta
    (`_riga`, D105), e una riga così già salvata tace sempre (`non_ammesso`)."""
    from . import status  # import locale: la sola funzione che risale i genitori
    return abilita_id is None or nodo_abilita_id not in status.catena_di(madri, abilita_id)


def _da_status(db: Session, p: Portatore) -> list[dict]:
    col = COLONNA_STATUS.get(type(p))
    if col is None:
        return []
    istanze = list(db.scalars(select(StatusIstanza).where(getattr(StatusIstanza, col) == p.id)
                              .order_by(StatusIstanza.applicata_at, StatusIstanza.id)))
    from . import concessioni  # import locale: concessioni usa i servizi che usano questo modulo
    tratti = concessioni.status_vincolati(db, p)  # status che ha finché ha la fonte: nessuna riga, si leggono
    if not istanze and not tratti:
        return []
    from . import status as ST  # import locale: status usa questo modulo
    defs = {d["id"]: d for d in ST.definizioni(db)}
    out = []
    for r in istanze:
        d = defs.get(r.status_id) or {}
        nome = r.etichetta or d.get("nome") or f"status {r.status_id}"
        ordine = [r.applicata_at or "", r.id]
        suoi = _dalle_passive(d, nome=nome, status_id=r.status_id, stack=r.stack, valore=r.valore, ordine=ordine,
                              istanza=r.id)
        modifica = next((c for c in d.get("comportamenti") or () if c["flag"] == FLAG_MODIFICA), None)
        if modifica is not None:  # «Statistica modificata»: bersaglio e valore li legge dall'istanza dello status
            fatti = calcolo.da_modifica(nome=nome, status_id=r.status_id, valore=r.valore, statistica_id=r.statistica_id,
                                        derivata=r.chiave if r.chiave in rules.DERIVATE else None, ordine=ordine,
                                        istanza=r.id)
            suoi += [_sotto_lo_status(m, {"id": modifica["abilita_id"], "nome": modifica["abilita"]}, r.status_id)
                     for m in fatti]
        if not r.visibile_al_giocatore:  # D53: agisce, ma né il suo nome né quello dell'abilità li legge il giocatore
            for m in suoi:
                m["origine"]["nascosto"] = True
                m["origine"]["fonte_nascosta"] = True
        out += suoi
    for t in tratti:
        d = defs.get(t["status_id"]) or {}
        nome = f"{d.get('nome') or 'status'} ({t['fonte']})"
        out += _dalle_passive(d, nome=nome, status_id=t["status_id"], stack=t["stack"], valore=t["valore"],
                              ordine=[t.get("acquisito_at") or "", t["concessione_id"]])
    return out


def _sotto_lo_status(m: dict, passiva: Mapping, status_id: int | None) -> dict:
    """Un modificatore che viene da un'abilità passiva concessa da uno status addosso: nella spiegazione porta il
    nome dell'abilità e, sotto, lo status da cui viene («Corpo provato dalla morte», concessa da «Debolezza
    post-mortem ×2»), come ogni bonus concesso da una fonte (D82). `m` è ciò che ha calcolato app/calcolo.py: il suo
    nome è quello dello status, con gli stack."""
    o = m["origine"]
    o.update(fonte_nome=o.get("nome"), fonte_id=status_id, fonte_tipo="status", vincolata=True,
             nome=passiva.get("nome") or o.get("nome"), abilita_id=passiva.get("id"))
    return m


def _dalle_passive(d: Mapping, **istanza) -> list[dict]:
    """I modificatori che un'istanza di status dà a chi la porta, **dalle abilità passive che lo status concede**
    (D112): le righe della definizione ricomposta (`status.definizioni`: proprie ed ereditate), valutate con
    l'intensità e gli stack dell'istanza da `calcolo.da_status`, l'unico punto che decide quanto vale una riga su
    un'istanza. Contano come effetto **attivo**, attivato quando lo status è stato applicato (D17). Ogni riga tiene
    la condizione d'uso della sua passiva (`condizione`) e, per l'intensità di uno status, lo status indicato."""
    righe = [*(d.get("modificatori_ereditati") or ()), *(d.get("modificatori") or ())]
    out = []
    for r, m in zip(righe, calcolo.da_status(righe, **istanza)):
        m["condizione"] = r.get("condizione")
        m["status_id"] = r.get("status_id")
        out.append(_sotto_lo_status(m, r.get("passiva") or {}, istanza.get("status_id")))
    return out


def del_portatore(db: Session, p: Portatore, *, in_uso: Iterable[int] | None = None) -> list[dict]:
    """**Tutti i modificatori che valgono per un portatore adesso** (SCHEMA §3.8), nella forma che la funzione unica
    riceve (app/calcolo.py): prima i passivi (abilità passive, fra cui i bonus concessi da titoli, talenti, classi e
    razza; specializzazioni), poi quelli degli status che ha addosso, nell'ordine in cui sono stati applicati.
    `in_uso` (D100) = le definizioni delle abilità che sta usando, con i loro antenati (`uso.paradigma`, `attivi`):
    i bonus delle specializzazioni legati a un nodo valgono solo per quelli. Senza (la scheda, fuori da un'azione)
    **tacciono tutti**: restano nell'elenco con `tace`, e la spiegazione di ogni numero li mostra con il motivo."""
    mods = calcolo.nel_contesto([*_da_abilita(db, p), *_da_specializzazioni(db, p), *_da_status(db, p)], in_uso)
    for m in mods:  # D112: una riga senza valore e senza un'intensità da chi concede l'abilità non dà nulla, mai
        if m.pop("senza_intensita", False):
            m["tace"] = SENZA_INTENSITA
    return mods


# ---------------------------------------------------------------- valori di partenza

# Gli stessi che la revisione 0017 scrive nei DB esistenti (D50, D57; valori provvisori, D26): lo status della morte
# con il flag `malus_morte` toglie il 10% a ogni statistica, quello con `bonus_morte` aggiunge 50 al Bonus EXP.
SEED_MALUS_MORTE_PCT = -10.0
SEED_BONUS_MORTE_EXP = 50.0
SEED_DERIVATA_EXP = "bonusExp"


# D112: ciò che i due status della morte fanno ai numeri sono due abilità passive, che gli status concedono in modo
# vincolato. I nomi sono proposte (D26); la revisione 0033 scrive gli stessi nei DB esistenti.
SEED_PASSIVE_MORTE = {
    "malus_morte": {"nome": "Corpo provato dalla morte",
                    "descrizione": "−10% a ogni statistica, per ogni stack dello status che la concede."},
    "bonus_morte": {"nome": "Esperienza della rinascita", "descrizione": "+50 al Bonus EXP."}}


def assicura_seed(db: Session) -> None:
    """Per i DB ricreati da zero (sviluppo e test), dopo il seed degli status: ciò che i due status della morte fanno
    ai numeri. **Uno status non porta righe (D82, D112)**: nasce un'abilità passiva che le porta («Corpo provato
    dalla morte», «Esperienza della rinascita») e lo status la concede in modo vincolato. Uno status che dà già dei
    modificatori, suoi o ereditati, non si tocca."""
    from . import status as ST  # import locale: status usa questo modulo
    defs = {d["id"]: d for d in ST.definizioni(db)}
    statistiche = list(db.scalars(select(Statistica.voce_id).order_by(Statistica.voce_id)))
    righe = {"malus_morte": [{"bersaglio_tipo": "statistica", "statistica_id": st, "tipo": "aumenta",
                              "valore": SEED_MALUS_MORTE_PCT} for st in statistiche],
             "bonus_morte": [{"bersaglio_tipo": "derivata", "derivata": SEED_DERIVATA_EXP, "tipo": "somma",
                              "valore": SEED_BONUS_MORTE_EXP}]}
    for flag, s in SEED_PASSIVE_MORTE.items():
        for sid, d in defs.items():
            if flag not in d["flags_propri"] or d["modificatori"] or d["modificatori_ereditati"]:
                continue
            ST.aggiungi_bonus(db, sid, [{"nome": ST.nome_passiva_libero(db, s["nome"]), "descrizione": s["descrizione"],
                                         "vincolata": True, "modificatori": righe[flag]}])
