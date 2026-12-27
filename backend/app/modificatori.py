"""I modificatori (passo 8, docs/migrazione/SCHEMA.md §3.8; D9, D17, D25, D27, D33).

È l'unico modulo che scrive la tabella `modificatore`. Fa tre cose:

1. **Scrive le righe di una voce del catalogo** (`imposta_di_voce`: uno status, un'abilità passiva). Ogni riga ha
   un solo bersaglio, per id: una statistica, il massimo di una risorsa, la potenza di un miracolo, gli usi per
   ricarica di un'abilità (D86), il costo dell'azione, l'intensità di uno status applicato (D112), il contributo di
   una statistica in ogni formula che la legge (D113 §5); una derivata si indica con la chiave del vocabolario chiuso
   di app/rules.py (`DERIVATE`), con l'eventuale parametro della sua formula. **Una specializzazione non porta righe (D112)**: concede un'abilità del catalogo, e le righe sono di
   quell'abilità.
2. **Le legge** con i nomi, per gli editor (`di_voci`, `vocabolario`).
3. **Raccoglie i modificatori di un portatore** (`del_portatore`): è l'elenco che la funzione unica di calcolo
   (app/calcolo.py, usata da app/rules.py e dal motore) riceve. Le fonti, come in SCHEMA §3.8:
   - gli **status** che ha addosso (`status_istanza` → `status` → righe per `voce_id`, proprie ed ereditate dal
     genitore; D113: lo status agisce in proprio): fonte `attiva`, attivati quando l'istanza è stata applicata
     (`applicata_at`), con l'intensità e gli stack dell'istanza;
   - le **abilità passive che conosce** (`pg_abilita` → `abilita` di tipo `passiva` → righe per `voce_id`):
     `passiva`. **È il solo modo in cui un titolo, un talento, una classe o una razza cambia i numeri (D82)**: la
     fonte concede la passiva (app/concessioni.py), il personaggio ne ha l'istanza, e le sue righe valgono finché
     c'è. Ogni riga dice da quale fonte viene la passiva (`origine.fonte_*`, da `concessioni.provenienza`);
   - gli **status che ha per una concessione vincolata** (non hanno una riga in `status_istanza`, si leggono dalle
     concessioni): `attiva` come ogni status, attivati quando la fonte è stata acquisita.

**Una fonte non porta modificatori diretti (D82, D112).** Titoli, talenti, classi e razze non hanno righe di
`modificatore`: `imposta_di_voce` le rifiuta. Le righe stanno su ciò che agisce: le abilità passive e gli **status**
(D113: lo status agisce in proprio). Nemmeno una specializzazione ne porta (D112): concede un'abilità del catalogo,
come le altre fonti.

**Una riga senza valore (D112, D113)**: su uno status vale l'intensità dell'istanza; su un'abilità passiva vale
l'intensità con cui la fonte la concede (`concessioni.intensita_di`: `parametri.valore` della concessione, oppure
l'intensità dell'istanza dello status che la concede). Senza un'intensità non dà nulla, e la spiegazione lo dice.

**Il tetto di critico e blocco (D69)** è un parametro di quelle due derivate (`rules.PARAMETRO_TETTO`). Una riga che
lo cambia vale chiunque la porti e chiunque conceda l'abilità (D116): l'editor avvisa, non rifiuta. Resta solo la
regola del numero: un tetto è maggiore di 0.

**Il contributo di una statistica (D113 §5)** è un bersaglio come gli altri: `contributo`, con `statistica_id` e
`parametro` = `fattore` (parte da 1) o `divisore` (parte dal divisore che la formula dà al termine). Un `imposta
divisore 0` è rifiutato, come per il divisore di una derivata.

**Gli usi disponibili per ricarica di un'abilità (D86)** li cambia solo ciò che lo dichiara: una riga con bersaglio
`usi_ricarica` e l'abilità indicata per id, su una passiva (concessa da un talento, D82, o da una specializzazione,
D98 e D112) o su uno status. Mai in automatico: una seconda istanza o un ciclo chiuso, di per sé, non aumentano
gli usi. L'abilità indicata può essere anche una passiva (D113 §13.1, scelta 2567): consumare il suo scudo o il suo
salvavita è un uso, e una passiva può dichiarare gli usi per ricarica suoi o di un'altra.

**La condizione d'uso (D112).** Un'abilità passiva può dire «vale usando quell'abilità o un suo discendente»
(`abilita.vale_usando_id`). È dell'abilità, non di chi la concede, e vale per ogni sua riga: `_da_abilita` la scrive
su ciascuna (`condizione`: {abilita_id, nome} oppure None) e `calcolo.nel_contesto` decide se vale. Sulla scheda,
dove non c'è un'azione, una riga con condizione tace: il numero è quello di base e la spiegazione mostra il bonus con
il motivo. Una passiva senza condizione d'uso vale sempre.

**Costo dell'azione e intensità di uno status applicato (D112)** sono due bersagli come gli altri: `costo` (con
`risorsa_id` facoltativo: vuoto = ogni costo dell'azione) e `intensita_status` (con `status_id`, che vale anche per
gli status derivati). Si leggono solo durante un'azione (`calcolo.per_costo`, `calcolo.per_intensita_status`).
**I punti di rischio di backlash (D391)** sono un bersaglio senza colonna (`rischio_backlash`): in punti, anche
negativi. Ogni status o abilità passiva che ne porta una riga cambia il rischio di chi lancia; si leggono solo
durante un'azione (`calcolo.per_rischio_backlash`, `rules.backlash_esito`).

Se una riga è un **effetto in corso** o un **effetto permanente** (D113 §2) non è scritto sulla riga: lo decide ciò
che la porta. Uno status è in corso; un'abilità passiva è permanente, chiunque la conceda. Ogni modificatore raccolto
porta la chiave `effetto` (`calcolo.IN_CORSO`, `calcolo.PERMANENTE`).
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, aliased

from .portatore import e_portatore, Portatore
from . import anello_commercio, calcolo, derivate, memo, rules
from . import statistiche_fonte as SF
from .models import (Abilita, Modificatore, PgAbilita, Risorsa,
                     Statistica, Status, StatusIstanza, Voce, VoceFlag)


TIPI = calcolo.TIPI
BERSAGLI = calcolo.BERSAGLI
MAX_RIGHE = 200         # per fonte
VALORE_MAX = 1e9
# I tipi di voce che portano modificatori (SCHEMA §3.8; D82, D113: ciò che agisce, le abilità passive e gli status).
# Se una riga è un effetto in corso o permanente lo decide chi la porta (D113 §2: uno status è in corso, un'abilità
# passiva permanente): non si scrive.
CON_MODIFICATORI = ("abilita", "status")
# Le fonti di concessioni: non portano modificatori diretti (D82). Servono solo a dire perché, in un messaggio.
# D137: anche il dio concede soltanto; oggetti pacchetto B (D164): anche un oggetto
SENZA_MODIFICATORI = SF.TIPI_FONTE  # D524: le stesse fonti che hanno una lista di statistiche (app/statistiche_fonte.py)
PARAMETRO_TETTO = rules.PARAMETRO_TETTO
# D112: una riga di un'abilità passiva può lasciare vuoto il valore. Vale **l'intensità di chi concede l'abilità**:
# l'istanza dello status che la concede, oppure `parametri.valore` della concessione di un'altra fonte. Senza
# un'intensità la riga non dà nulla, e la spiegazione lo dice.
SENZA_INTENSITA = ("manca l'intensità: la riga non ha un valore suo e chi concede l'abilità non ne indica una "
                   "(il parametro «valore» della concessione)")
ABILITA_CON_MODIFICATORI = "passiva"  # il solo tipo di abilità che porta righe di `modificatore` sulla definizione
FLAG_MODIFICA = "stat_mod"  # lo status «Modifica»: bersaglio e valore sono dell'istanza (calcolo.da_modifica)
USI_RICARICA = calcolo.USI_RICARICA
COSTO, INTENSITA_STATUS, CONTRIBUTO = calcolo.COSTO, calcolo.INTENSITA_STATUS, calcolo.CONTRIBUTO
RISCHIO_BACKLASH = calcolo.RISCHIO_BACKLASH  # D391
TEMPO_LANCIO = calcolo.TEMPO_LANCIO  # D433
RIGENERAZIONE = calcolo.RIGENERAZIONE  # D476


class ModificatoreNonValido(ValueError):
    """Riga rifiutata: bersaglio, tipo o valore non ammessi."""


class RigaIn(BaseModel):
    """Una riga come la manda un editor. Il bersaglio è uno solo, coerente con `bersaglio_tipo`: `statistica_id`,
    `risorsa_id`, `derivata` (chiave del vocabolario, con l'eventuale `parametro` della formula), oppure, per la
    potenza, `abilita_id` (vuoto = tutti i miracoli); per gli usi per ricarica (D86), `abilita_id` dell'abilità,
    obbligatorio. Per il costo dell'azione (D112) `risorsa_id` è facoltativo: vuoto = ogni costo dell'azione. Per
    l'intensità di uno status applicato (D112), `status_id` dello status, obbligatorio. Per il contributo di una
    statistica (D113 §5), `statistica_id` e `parametro` (`fattore` o `divisore`), obbligatori. Per i punti di rischio
    di backlash (D391), nessun bersaglio.
    `valore` vuoto = l'intensità di chi concede l'abilità, per `fattore_intensita` (D395: vuoto = 1; −1 = la toglie,
    come «Protezione dal backlash»). Il fattore si indica solo senza un valore.
    `tipo` `tetto` (D395): per ultimo, il valore non supera quel numero.
    `id` = la riga che si sta correggendo; senza, è una riga nuova. Se è un effetto in corso o permanente non si
    indica: lo decide chi la porta (D113 §2)."""
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    bersaglio_tipo: Literal["statistica", "derivata", "risorsa_max", "potenza", "usi_ricarica", "costo",
                            "intensita_status", "contributo", "rischio_backlash", "tempo_lancio", "rigenerazione"]
    statistica_id: int | None = None
    risorsa_id: int | None = None
    status_id: int | None = None
    derivata: str | None = Field(None, max_length=40)
    parametro: str | None = Field(None, max_length=40)
    abilita_id: int | None = None
    tipo: Literal["imposta", "somma", "aumenta", "tetto"]
    valore: float | None = Field(None, ge=-VALORE_MAX, le=VALORE_MAX)
    fattore_intensita: float | None = Field(None, ge=-VALORE_MAX, le=VALORE_MAX)
    contro_etichetta_id: int | None = None  # D477: vale solo contro un bersaglio con quell'etichetta


def righe_di(dati: Iterable[RigaIn] | None) -> list[dict] | None:
    """Le righe arrivate da una richiesta, come dict (None = campo non indicato)."""
    return None if dati is None else [r.model_dump() for r in dati]


# ---------------------------------------------------------------- vocabolario per gli editor

def vocabolario() -> dict:
    """I vocabolari chiusi da cui un editor sceglie: tipi, tipi di bersaglio, derivate con i loro parametri.
    Statistiche, risorse e miracoli si scelgono dal catalogo, per id.
    `in_azione` (D112) = i valori che un'azione legge per chi agisce: {bersagli [tipi di bersaglio], derivate
    [chiavi]} (`calcolo.letto_in_azione`). È solo un'informazione: un modificatore su un altro valore, portato da
    un'abilità passiva con una condizione d'uso, non avrebbe mai effetto, e l'editor avvisa. Nulla è rifiutato."""
    return {"tipi": [{"v": t, "nome": calcolo.NOMI_TIPI[t]} for t in TIPI],
            "bersagli": [{"v": b, "nome": calcolo.NOMI_BERSAGLI[b]} for b in BERSAGLI],
            # D113 §5: i due parametri del contributo di una statistica (fattore: di base 1; divisore: di base quello
            # che la formula dà al termine, quindi senza un numero fisso)
            "contributo": {"parametri": [{"nome": "fattore", "predefinito": 1},
                                         {"nome": "divisore", "predefinito": None}]},
            "in_azione": {"bersagli": list(calcolo.BERSAGLI_LETTI_IN_AZIONE),
                          "derivate": [*calcolo.DERIVATE_DI_AZIONE, *calcolo.DERIVATE_DEL_LAVORO]},
            "derivate": [{"chiave": k, "nome": d["label"],
                          "parametri": [{"nome": n, "predefinito": v} for n, v in d["parametri"].items()]}
                         for k, d in rules.derivate_vocabolario().items()]}


def per_editor(db: Session) -> dict:
    """Tutto ciò che serve a un editor di modificatori: i vocabolari chiusi e, dal catalogo, le statistiche, le
    risorse, i miracoli e le abilità che si usano (`abilita`: per gli usi per ricarica, D86) fra cui scegliere il
    bersaglio, per id (le voci archiviate ci sono, segnate). Ogni abilità porta `antenati`: le definizioni da cui
    deriva, per id (D64: serve a chi mostra quali abilità stanno sotto una condizione d'uso, D112)."""
    from . import etichette, status  # import locali: la sola funzione che risale i genitori; le etichette (D477)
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
            # D477: le etichette contro cui una riga può valere («+10% contro i non-morti»), per id
            "etichette": [{"id": d["id"], "nome": d["nome"], "archiviata": d["archiviata"]}
                          for d in etichette.definizioni(db)],
            "dal_guadagno": anello_commercio.per_editor(db),  # D611: le righe che su Commercio non varrebbero
            "miracoli": [{"id": vid, "nome": nome, "archiviata": stato == "archiviata"}
                         for vid, nome, stato in db.execute(
                             select(Voce.id, Voce.nome, Voce.stato).join(Abilita, Abilita.voce_id == Voce.id)
                             .where(or_(Abilita.sottotipo == "miracolo", Abilita.potenza_a.is_not(None),
                                        Abilita.potenza_b.is_not(None))).order_by(Voce.nome))],
            "abilita": [{"id": vid, "nome": nome, "tipo": tipo, "archiviata": stato == "archiviata",
                         "antenati": [a for a in status.catena_di(madri, vid) if a != vid]}
                        for vid, nome, tipo, stato in db.execute(
                            select(Voce.id, Voce.nome, Abilita.sottotipo, Voce.stato)
                            .join(Abilita, Abilita.voce_id == Voce.id)
                            .order_by(Voce.nome, Voce.id))]}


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


def _riga(db: Session, g: Any, *, valore_istanza: bool) -> dict:
    """Una riga arrivata da un editor, controllata: ritorna i valori delle colonne. Nessun bersaglio è rifiutato per
    chi porta la riga o per chi concede la voce (D112, D116: anche il tetto di critico e blocco).
    I due bersagli di D112: `costo` (la risorsa è facoltativa: senza, vale per ogni costo dell'azione) e
    `intensita_status` (lo status è obbligatorio, per id). Quello di D113 §5: `contributo` (statistica e parametro
    obbligatori)."""
    if not isinstance(g, Mapping):
        raise ModificatoreNonValido("Modificatore: un oggetto con bersaglio, tipo e valore.")
    b, tipo = g.get("bersaglio_tipo"), g.get("tipo")
    if b not in BERSAGLI:
        raise ModificatoreNonValido(f"Modificatore: il bersaglio è uno fra {', '.join(BERSAGLI)}.")
    if tipo not in TIPI:
        raise ModificatoreNonValido(f"Modificatore: il tipo è uno fra {', '.join(TIPI)}.")
    out = {"bersaglio_tipo": b, "abilita_id": None, "statistica_id": None, "risorsa_id": None, "status_id": None,
           "derivata": None, "parametro": None, "tipo": tipo,
           "valore": _valore(g.get("valore"), vuoto=valore_istanza), "fattore_intensita": None,
           "contro_etichetta_id": None}
    if g.get("contro_etichetta_id") is not None:  # D477: «+10% contro i non-morti»
        from . import etichette  # import locale: solo qui
        if etichette.per_id(db, _id(g["contro_etichetta_id"], "l'etichetta")) is None:
            raise ModificatoreNonValido("Modificatore: l'etichetta contro cui vale non è nel catalogo.")
        out["contro_etichetta_id"] = g["contro_etichetta_id"]
    if g.get("fattore_intensita") is not None:  # D395: intensità × fattore, solo per una riga senza valore
        f = _valore(g["fattore_intensita"], vuoto=False)
        if out["valore"] is not None:
            raise ModificatoreNonValido("Modificatore: il fattore dell'intensità vale solo per una riga senza valore "
                                        "(quella che prende l'intensità della fonte).")
        if f == 0:
            raise ModificatoreNonValido("Modificatore: il fattore dell'intensità non può essere 0.")
        out["fattore_intensita"] = None if f == 1 else f
    if b == "statistica":
        out["statistica_id"] = _id(g.get("statistica_id"), "la statistica")
        if db.get(Statistica, out["statistica_id"]) is None:
            raise ModificatoreNonValido("Modificatore: la statistica indicata non è nel catalogo.")
    elif b in ("risorsa_max", RIGENERAZIONE):  # D476: anche la rigenerazione è di una risorsa
        out["risorsa_id"] = _id(g.get("risorsa_id"), "la risorsa")
        if db.get(Risorsa, out["risorsa_id"]) is None:
            raise ModificatoreNonValido("Modificatore: la risorsa indicata non è nel catalogo.")
    elif b == "derivata":
        d = rules.derivate_vocabolario().get(g.get("derivata")) if isinstance(g.get("derivata"), str) else None
        if d is None:
            raise ModificatoreNonValido("Modificatore: il valore derivato si sceglie dall'elenco "
                                        f"({', '.join(rules.derivate_vocabolario())}).")
        out["derivata"] = g["derivata"]
        par = g.get("parametro") or None
        if par is not None:
            if par not in d["parametri"]:
                ammessi = ", ".join(d["parametri"]) or "nessuno"
                raise ModificatoreNonValido(f"Modificatore: «{d['label']}» non ha il parametro «{par}» (ha: {ammessi}).")
            if par == "divisore" and tipo == "imposta" and out["valore"] == 0:
                raise ModificatoreNonValido("Modificatore: un divisore non può essere 0.")
            if par == PARAMETRO_TETTO:
                if tipo == "imposta" and (out["valore"] is None or out["valore"] <= 0):
                    raise ModificatoreNonValido("Modificatore: un tetto è un numero maggiore di 0. Per toglierlo, "
                                                "portalo a un valore che non taglia (100 o più).")
            out["parametro"] = par
    elif b == USI_RICARICA:
        a = db.get(Abilita, _id(g.get("abilita_id"), "l'abilità"))
        if a is None:  # D113 §13.1: anche una passiva ha usi per ricarica (scudo, salvavita)
            raise ModificatoreNonValido("Modificatore: gli usi per ricarica sono quelli di un'abilità del catalogo.")
        if tipo == "imposta" and out["valore"] is not None and out["valore"] < 1:
            raise ModificatoreNonValido("Modificatore: gli usi per ricarica sono almeno 1.")
        out["abilita_id"] = a.voce_id
    elif b == COSTO:  # D112: il costo dell'azione in corso; senza risorsa vale per ogni costo
        if g.get("risorsa_id") is not None:
            out["risorsa_id"] = _id(g["risorsa_id"], "la risorsa")
            if db.get(Risorsa, out["risorsa_id"]) is None:
                raise ModificatoreNonValido("Modificatore: la risorsa indicata non è nel catalogo.")
    elif b == CONTRIBUTO:  # D113 §5: il contributo di una statistica in ogni formula che la legge
        out["statistica_id"] = _id(g.get("statistica_id"), "la statistica")
        if db.get(Statistica, out["statistica_id"]) is None:
            raise ModificatoreNonValido("Modificatore: la statistica indicata non è nel catalogo.")
        par = g.get("parametro")
        if par not in calcolo.PARAMETRI_CONTRIBUTO:
            raise ModificatoreNonValido("Modificatore: il contributo di una statistica si cambia con il parametro "
                                        "«fattore» o «divisore».")
        if par == "divisore" and tipo == "imposta" and out["valore"] == 0:
            raise ModificatoreNonValido("Modificatore: un divisore non può essere 0.")
        out["parametro"] = par
    elif b in (RISCHIO_BACKLASH, TEMPO_LANCIO):  # D391, D433: di chi lancia; nessun bersaglio da indicare
        pass
    elif b == INTENSITA_STATUS:  # D112: l'intensità di uno status nel momento in cui un'azione lo applica
        out["status_id"] = _id(g.get("status_id"), "lo status")
        if db.get(Status, out["status_id"]) is None:
            raise ModificatoreNonValido("Modificatore: lo status indicato non è nel catalogo.")
    else:  # potenza
        if g.get("abilita_id") is not None:
            a = db.get(Abilita, _id(g["abilita_id"], "il miracolo"))
            if a is None or (a.sottotipo != "miracolo" and a.potenza_a is None and a.potenza_b is None):
                raise ModificatoreNonValido("Modificatore: la potenza è quella di un miracolo del catalogo, o di "
                                            "un'abilità che ne ha i numeri.")
            out["abilita_id"] = a.voce_id
    return out


def _madri(db: Session) -> Mapping:
    from . import abilita as AB  # import locale: abilita usa questo modulo
    return AB.genitori(db)


_BERSAGLIO = ("bersaglio_tipo", "abilita_id", "statistica_id", "risorsa_id", "status_id", "derivata", "parametro",
              "contro_etichetta_id")  # D477: contro un'etichetta è un'altra riga
_COLONNE = (*_BERSAGLIO, "tipo", "valore", "fattore_intensita")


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
            if c == "derivata":
                m.derivata_id = derivate.id_di(db, r[c])
            else:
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
    if v.tipo not in CON_MODIFICATORI:
        raise ModificatoreNonValido(f"Una voce di tipo «{v.tipo}» non concede modificatori.")
    return v


def _concede(v: Voce, righe: Any) -> None:
    """Fra le abilità solo una **passiva** cambia i numeri da sola (D9, D17: «passive di titoli»). Un'attiva lo fa con
    lo status che applica; skill, incantesimi e miracoli con l'abilità passiva che una loro specializzazione
    concede (D112)."""
    if v.tipo == "abilita" and v.sottotipo != ABILITA_CON_MODIFICATORI and righe:
        raise ModificatoreNonValido("Fra le abilità solo una passiva porta modificatori: un'attiva cambia i numeri con "
                                    "lo status che applica, le altre con un'abilità passiva concessa (anche da una loro "
                                    "specializzazione).")


def imposta_di_voce(db: Session, voce: Voce | int, righe: Any) -> list[Modificatore]:
    """I modificatori che una voce del catalogo porta diventano esattamente `righe`:
    [{id?, bersaglio_tipo, statistica_id | risorsa_id | derivata (+ parametro) | abilita_id, tipo, valore}].
    **Solo ciò che agisce**: un'abilità passiva o uno status (D113). Una fonte di concessioni (titolo, talento,
    classe, razza) è rifiutata con la spiegazione di D82: un bonus è un'abilità passiva che porta il modificatore,
    concessa dalla fonte. `valore` può mancare (D112): su uno status vale l'intensità dell'istanza, su una passiva
    quella con cui la fonte la concede. Il tetto di critico e blocco lo può cambiare ogni riga (D116)."""
    v = _voce(db, voce)
    _concede(v, righe)
    volute = _valide(db, righe, valore_istanza=True)
    attuali = list(db.scalars(select(Modificatore).where(Modificatore.voce_id == v.id).order_by(Modificatore.id)))
    return _porta_a(db, attuali, volute, voce_id=v.id)


def valide_per_nuova(db: Session, righe: Any, sottotipo: str = ABILITA_CON_MODIFICATORI) -> list[dict]:
    """Le righe che un'abilità **non ancora nel catalogo** porterebbe, controllate senza scrivere nulla: serve a chi
    crea un'abilità e la concede in un solo gesto (la chiusura di un ciclo, D112) e alle richieste, che tengono le
    righe nel contenuto finché il Master non decide. Tornano nella forma di `RigaIn`. Valgono le regole di ogni
    abilità: solo una passiva porta righe. Il tetto di critico e blocco lo può cambiare anche lei (D116)."""
    if righe and sottotipo != ABILITA_CON_MODIFICATORI:
        raise ModificatoreNonValido("Fra le abilità solo una passiva porta modificatori: un'attiva cambia i numeri con "
                                    "lo status che applica.")
    volute = _valide(db, righe, valore_istanza=False)
    return [{k: r[k] for k in ("id", *_BERSAGLIO, "tipo", "valore", "fattore_intensita")} for r in volute]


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
        per_fonte.setdefault((m.voce_id, m.tipo, m.valore), set()).add(m.statistica_id)
    nuove = 0
    for (voce_id, tipo, valore), coperte in per_fonte.items():
        if altre <= coperte and statistica_id not in coperte:
            db.add(Modificatore(voce_id=voce_id, bersaglio_tipo="statistica", statistica_id=statistica_id, tipo=tipo,
                                valore=valore))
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
    et = {m.contro_etichetta_id for m in righe if m.contro_etichetta_id is not None}  # D477
    voci = {m.voce_id for m in righe if m.voce_id is not None}
    return {
        "etichetta": dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(et))).all()) if et else {},
        "tipo_voce": dict(db.execute(select(Voce.id, Voce.tipo).where(Voce.id.in_(voci))).all()) if voci else {},
        "status": dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(st))).all()) if st else {},
        "statistica": dict(db.execute(select(Statistica.voce_id, Statistica.codice).where(Statistica.voce_id.in_(stat))).all()) if stat else {},
        "risorsa": dict(db.execute(select(Risorsa.voce_id, Risorsa.codice).where(Risorsa.voce_id.in_(ris))).all()) if ris else {},
        "abilita": dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(ab))).all()) if ab else {}}


def testo(r: Mapping, nomi: Mapping | None = None) -> str:
    """Una riga da leggere: «STR −10%», «Bonus Fortuna sui tiri: divisore = 50», «Potenza dei miracoli +valore%»,
    «Usi per ricarica di «Dardo Arcano» +1», «Costo dell'azione (MP) −10», «Intensità di «Veleno» applicato +20%»,
    «Contributo di LCK: fattore = 2», «Rischio di backlash +1»."""
    nomi = nomi or {}
    b = r.get("bersaglio_tipo")
    if b == CONTRIBUTO:
        stat = (nomi.get("statistica") or {}).get(r.get("statistica_id")) or r.get("statistica") or "una statistica"
        cosa = f"Contributo di {stat}" + (f": {r['parametro']}" if r.get("parametro") else "")
    elif b == "statistica":
        cosa = str((nomi.get("statistica") or {}).get(r.get("statistica_id")) or r.get("statistica") or "statistica")
    elif b == "risorsa_max":
        cosa = f"{(nomi.get('risorsa') or {}).get(r.get('risorsa_id')) or r.get('risorsa') or 'risorsa'} max"
    elif b == RIGENERAZIONE:  # D476
        cosa = f"Regen {(nomi.get('risorsa') or {}).get(r.get('risorsa_id')) or r.get('risorsa') or 'risorsa'}"
    elif b == "derivata":
        cosa = (rules.derivate_vocabolario().get(r.get("derivata")) or {}).get("label") or str(r.get("derivata"))
        if r.get("parametro"):
            cosa += f": {r['parametro']}"
    elif b == USI_RICARICA:
        nome = (nomi.get("abilita") or {}).get(r.get("abilita_id")) or r.get("abilita")
        cosa = f"Usi per ricarica di «{nome}»" if nome else "Usi per ricarica"
    elif b == COSTO:
        risorsa = (nomi.get("risorsa") or {}).get(r.get("risorsa_id")) or r.get("risorsa")
        cosa = f"Costo dell'azione ({risorsa})" if risorsa else "Costo dell'azione"
    elif b == RISCHIO_BACKLASH:
        cosa = "Rischio di backlash"
    elif b == TEMPO_LANCIO:
        cosa = "Tempo di lancio (turni)"
    elif b == INTENSITA_STATUS:
        nome = (nomi.get("status") or {}).get(r.get("status_id")) or r.get("status")
        cosa = f"Intensità di «{nome}» applicato" if nome else "Intensità di uno status applicato"
    else:
        nome = (nomi.get("abilita") or {}).get(r.get("abilita_id")) or r.get("abilita")
        cosa = f"Potenza di «{nome}»" if nome else "Potenza dei miracoli"
    if r.get("valore") is None:  # D395: l'intensità per il suo fattore («−valore», «+2 × valore»)
        f = calcolo.fattore_intensita(r)
        quanto = "valore" if abs(f) == 1 else f"{calcolo.testo_effetto({'tipo': 'imposta', 'valore': abs(f)})[2:]} × valore"
        meno = "−" if f < 0 else ""
        effetto = {"imposta": f"= {meno}{quanto}", "somma": f"{meno or '+'}{quanto}",
                   "aumenta": f"{meno or '+'}{quanto}%", "tetto": f"≤ {meno}{quanto}"}.get(r.get("tipo"), quanto)
    else:
        effetto = calcolo.testo_effetto(r)
    contro = ""
    if r.get("contro_etichetta_id") is not None:  # D477
        nome = (nomi.get("etichetta") or {}).get(r.get("contro_etichetta_id")) or r.get("contro") or "un'etichetta"
        contro = f" per gli oggetti «{nome}»" if r.get("derivata") == rules.QUOTA_REQUISITI else f" contro «{nome}»"
    return f"{cosa} {effetto}{contro}"


def _out(m: Modificatore, nomi: Mapping) -> dict:
    """Una riga per gli editor. `effetto` (D113 §2): `in_corso` se la porta uno status, `permanente` altrimenti; lo
    decide chi la porta (`nomi["tipo_voce"]`)."""
    tipo_voce = (nomi.get("tipo_voce") or {}).get(m.voce_id)
    r = {"id": m.id, "bersaglio_tipo": m.bersaglio_tipo, "statistica_id": m.statistica_id,
         "statistica": nomi["statistica"].get(m.statistica_id), "risorsa_id": m.risorsa_id,
         "risorsa": nomi["risorsa"].get(m.risorsa_id), "status_id": m.status_id,
         "status": nomi["status"].get(m.status_id), "derivata": m.derivata, "parametro": m.parametro,
         "abilita_id": m.abilita_id, "abilita": nomi["abilita"].get(m.abilita_id), "tipo": m.tipo,
         "effetto": effetto_di(tipo_voce), "valore": rules.clean(m.valore) if m.valore is not None else None,
         "fattore_intensita": rules.clean(m.fattore_intensita) if m.fattore_intensita is not None else None,
         "contro_etichetta_id": m.contro_etichetta_id,
         "contro": (nomi.get("etichetta") or {}).get(m.contro_etichetta_id)}
    return {**r, "testo": testo(r, nomi)}


def righe_della_voce(db: Session, voce_id: int) -> list[Modificatore]:
    """Le righe che una voce del catalogo concede, così come sono salvate."""
    return list(db.scalars(select(Modificatore).where(Modificatore.voce_id == voce_id).order_by(Modificatore.id)))


def di_voci(db: Session, voce_ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{id della voce: [righe con i nomi]} dei modificatori concessi dalle voci indicate (tutte, senza indicarle).
    Ogni riga: {id, bersaglio_tipo, statistica_id, statistica (codice), risorsa_id, risorsa (codice), status_id,
    status (nome), derivata,
    parametro, abilita_id, abilita (nome), tipo, effetto (`permanente` / `in_corso`, D113 §2), valore (None = quello
    dell'istanza), testo}."""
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
        if isinstance(g.get("contro_etichetta_id"), int) and (v := db.get(Voce, g["contro_etichetta_id"])) is not None:
            nomi["etichetta"] = {v.id: v.nome}
        out.append(testo(g, nomi))
    return out


# ---------------------------------------------------------------- raccolta per portatore

def effetto_di(tipo_voce: str | None) -> str:
    """D113 §2: una riga portata da uno status è un **effetto in corso**; da ogni altra voce (un'abilità passiva) è un
    **effetto permanente**. È l'unico punto che lo decide da chi porta la riga."""
    return calcolo.IN_CORSO if tipo_voce == "status" else calcolo.PERMANENTE


def _riga_calcolo(m: Modificatore, etichette: Mapping | None = None) -> dict:
    """Una riga per il calcolo, senza `effetto`: lo aggiunge chi la raccoglie, che sa chi la porta. D477: `contro` =
    {etichetta_id, nome} se la riga vale solo contro un bersaglio con quell'etichetta (`etichette` = {id: nome})."""
    r = {"id": m.id, "bersaglio_tipo": m.bersaglio_tipo, "statistica_id": m.statistica_id,
         "risorsa_id": m.risorsa_id, "status_id": m.status_id, "derivata": m.derivata, "parametro": m.parametro,
         "abilita_id": m.abilita_id, "tipo": m.tipo, "valore": m.valore,
         "fattore_intensita": m.fattore_intensita}
    if m.contro_etichetta_id is not None:
        r["contro"] = {"etichetta_id": m.contro_etichetta_id,
                       "nome": (etichette or {}).get(m.contro_etichetta_id) or f"etichetta {m.contro_etichetta_id}"}
    return r


def _nomi_etichette(db: Session, righe: Iterable[Modificatore]) -> dict[int, str]:
    ids = {m.contro_etichetta_id for m in righe if m.contro_etichetta_id is not None}
    return dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(ids))).all()) if ids else {}


def per_status(db: Session, status_ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{id dello status: righe per il calcolo}, **proprie ed ereditate** (D113: lo status agisce in proprio): uno
    status derivato porta anche i modificatori del genitore, come ne eredita i flag, dal genitore più lontano allo
    status. È ciò che il motore riceve con il catalogo degli status."""
    from . import status as ST  # import locale: status usa questo modulo
    tutti = ST.genitori(db)  # D122: con più genitori, ogni linea
    ids = list(tutti) if status_ids is None else [i for i in status_ids if i in tutti]
    catene = {i: ST.catena_di(tutti, i) for i in ids}
    servono = {a for c in catene.values() for a in c}
    if not servono:
        return {}
    proprie: dict[int, list[dict]] = {}
    righe = list(db.scalars(select(Modificatore).where(Modificatore.voce_id.in_(servono)).order_by(Modificatore.id)))
    et = _nomi_etichette(db, righe)
    for m in righe:
        proprie.setdefault(m.voce_id, []).append(_riga_calcolo(m, et))
    return {i: [r for a in reversed(c) for r in proprie.get(a, [])] for i, c in catene.items()}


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
    **Vale per ogni fonte, uno status compreso (D113)**: un'abilità passiva concessa da uno status è un'abilità del
    personaggio come le altre, e le sue righe sono un **effetto permanente** (D113 §2: lo decide chi porta la riga);
    ciò che lo status fa da sé lo conta `_da_status`, come effetto in corso.
    **Una riga senza valore** vale l'intensità con cui la fonte concede l'abilità (`concessioni.intensita_di`:
    `parametri.valore` della concessione, oppure l'intensità dell'istanza dello status che la concede); senza, non dà
    nulla: resta nell'elenco con `tace` e la spiegazione del numero ne dice il motivo."""
    if not e_portatore(p):
        return []
    usata = aliased(Voce)  # l'abilità della condizione d'uso, per il suo nome
    q = (select(Modificatore, PgAbilita, Voce.nome, Abilita.vale_usando_id, usata.nome)
         .join(PgAbilita, Modificatore.voce_id == PgAbilita.abilita_id)
         .join(Abilita, Abilita.voce_id == PgAbilita.abilita_id)
         .join(Voce, Voce.id == PgAbilita.abilita_id)
         .outerjoin(usata, usata.id == Abilita.vale_usando_id)
         .where(PgAbilita.portatore_id == p.portatore_id, Abilita.sottotipo == ABILITA_CON_MODIFICATORI)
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
    intensita = concessioni.intensita_di(db, senza_valore, p) if senza_valore else {}
    from . import regole  # import locale: D443, l'intensità di partenza
    partenza = regole.valore(db, regole.INTENSITA_PARTENZA) if any(r[0].valore is None for r in righe) else 0.0
    et = _nomi_etichette(db, [r[0] for r in righe])
    out = []
    for m, istanza, nome, usando_id, usando_nome in righe:
        f = da.get(istanza.id)
        origine = {"tipo": "abilita", "id": istanza.abilita_id, "nome": nome, "voce_tipo": "abilita",
                   "istanza": istanza.id}
        if f is not None:
            origine.update(fonte_id=f["fonte_id"], fonte_nome=f["fonte"], fonte_tipo=f["fonte_tipo"],
                           vincolata=f["vincolata"])
            if f["fonte_tipo"] == "status" and f["fonte_id"] in celate:
                origine["fonte_nascosta"] = True
        riga = _riga_calcolo(m, et)
        if m.valore is None:  # l'intensità la dà chi concede l'abilità
            v = intensita.get(f["concessione_id"]) if f is not None else None
            if v is None and partenza:  # D443: senza un'intensità detta vale la regola (seed 1)
                v = partenza
                origine["intensita_dalla_regola"] = True
            riga["valore"] = calcolo.per_intensita(riga, v) if v is not None else 0.0  # D395: × il fattore
            if v is None:
                riga["senza_intensita"] = True  # tace sempre: lo scrive `del_portatore`, dopo la condizione d'uso
        out.append({**riga, "effetto": calcolo.PERMANENTE, "istanza_id": None,
                    "ordine": [istanza.acquisita_at or "", m.id], "origine": origine,
                    "condizione": ({"abilita_id": usando_id, "nome": usando_nome or f"abilità {usando_id}"}
                                   if usando_id is not None else None)})
    return out


def _statistica_modificata(db: Session, p: Portatore) -> list[dict]:
    """**«Statistica modificata» di un'abilità passiva** (flag `stat_mod`, D121): le statistiche sono il dato
    dell'abilità (`abilita_dato`, per id: una statistica del catalogo o una derivata), il numero è l'intensità con cui
    la fonte la concede (`concessioni.intensita_di`; senza, la regola `intensita_partenza`, D443, D453), in percentuale come lo status «Modifica»
    (`calcolo.da_modifica`). È un effetto permanente, con la condizione d'uso dell'abilità. Senza il dato non dà
    nulla (D121: al posto della scelta provvisoria 2413)."""
    if not e_portatore(p):
        return []
    usata = aliased(Voce)
    righe = db.execute(select(PgAbilita, Voce.nome, Abilita.vale_usando_id, usata.nome)
                       .join(Abilita, Abilita.voce_id == PgAbilita.abilita_id)
                       .join(Voce, Voce.id == PgAbilita.abilita_id)
                       .join(VoceFlag, (VoceFlag.voce_id == PgAbilita.abilita_id) & (VoceFlag.flag == FLAG_MODIFICA))
                       .outerjoin(usata, usata.id == Abilita.vale_usando_id)
                       .where(PgAbilita.portatore_id == p.portatore_id, Abilita.sottotipo == ABILITA_CON_MODIFICATORI)
                       .order_by(PgAbilita.id)).all()
    if not righe:
        return []
    from . import concessioni  # import locale: concessioni usa questo modulo
    from . import dati_comportamento as DC
    dati = DC.di(db, {r[0].abilita_id for r in righe})
    da = concessioni.provenienza(db, p, [r[0] for r in righe])
    intensita = concessioni.intensita_di(db, {f["concessione_id"] for f in da.values()}, p)
    from . import regole  # import locale: D443, D453 — l'intensità di partenza vale anche qui
    partenza = regole.valore(db, regole.INTENSITA_PARTENZA)
    out = []
    for istanza, nome, usando_id, usando_nome in righe:
        lista = (dati.get(istanza.abilita_id) or {}).get(FLAG_MODIFICA) or []
        f = da.get(istanza.id)
        v = intensita.get(f["concessione_id"]) if f is not None else None
        if v is None:
            v = partenza
        origine = {"tipo": "abilita", "id": istanza.abilita_id, "nome": nome, "voce_tipo": "abilita",
                   "istanza": istanza.id}
        if f is not None:
            origine.update(fonte_id=f["fonte_id"], fonte_nome=f["fonte"], fonte_tipo=f["fonte_tipo"],
                           vincolata=f["vincolata"])
        for e in lista:
            for m in calcolo.da_modifica(nome=nome, status_id=None, valore=v or 0.0,
                                         statistica_id=e.get("statistica_id"), derivata=e.get("derivata"),
                                         ordine=[istanza.acquisita_at or "", istanza.id]):
                out.append({**m, "effetto": calcolo.PERMANENTE, "origine": origine,
                            "condizione": ({"abilita_id": usando_id, "nome": usando_nome or f"abilità {usando_id}"}
                                           if usando_id is not None else None)})
    return out


def _da_status(db: Session, p: Portatore) -> list[dict]:
    """I modificatori che gli status addosso al portatore gli danno **da sé** (D113): le righe di ogni status,
    proprie ed ereditate (`status.definizioni`), valutate con l'intensità e gli stack dell'istanza da
    `calcolo.da_status`, l'unico punto che decide quanto vale una riga su un'istanza. Contano come effetto **attivo**,
    attivato quando lo status è stato applicato (D17). Lo status «Modifica» si riconosce dal flag `stat_mod` della
    definizione: bersaglio e valore sono dell'istanza (`calcolo.da_modifica`). Ciò che lo status **concede** è del
    personaggio e lo conta `_da_abilita`."""
    if not e_portatore(p):
        return []
    istanze = list(db.scalars(select(StatusIstanza).where(StatusIstanza.portatore_id == p.portatore_id)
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
        suoi = _righe_dello_status(d, nome=nome, status_id=r.status_id, stack=r.stack, valore=r.valore, ordine=ordine,
                                   istanza=r.id)
        if FLAG_MODIFICA in (d.get("flags") or ()):  # «Modifica»: bersaglio e valore li legge dall'istanza
            suoi += calcolo.da_modifica(nome=nome, status_id=r.status_id, valore=r.valore, statistica_id=r.statistica_id,
                                        derivata=r.chiave if r.chiave in rules.derivate_vocabolario() else None, ordine=ordine,
                                        istanza=r.id)
        for a in r.aggiunte:  # D120: ciò che l'istanza porta in più, con la sua intensità e gli stack dell'istanza
            suoi += _righe_dello_status(defs.get(a.status_id) or {}, nome=nome, status_id=a.status_id, stack=r.stack,
                                        valore=a.valore, ordine=ordine, istanza=r.id)
        if not r.visibile_al_giocatore:  # D53: agisce, ma il suo nome lo legge solo il Master
            for m in suoi:
                m["origine"]["nascosto"] = True
        out += suoi
    for t in tratti:
        d = defs.get(t["status_id"]) or {}
        nome = f"{d.get('nome') or 'status'} ({t['fonte']})"
        suoi = _righe_dello_status(d, nome=nome, status_id=t["status_id"], stack=t["stack"], valore=t["valore"],
                                   ordine=[t.get("acquisito_at") or "", t["concessione_id"]])
        for m in suoi:  # la fonte che lo concede (D177: i requisiti di un oggetto si guardano senza ciò che lui dà)
            m["origine"].setdefault("fonte_id", t["fonte_id"])
            m["origine"].setdefault("vincolata", True)
        out += suoi
    return out


def _righe_dello_status(d: Mapping, **istanza) -> list[dict]:
    """Le righe della definizione `d` (ereditate, poi proprie) valutate sull'istanza; ognuna tiene, per l'intensità
    di uno status, lo status indicato (`status_id`)."""
    righe = [*(d.get("modificatori_ereditati") or ()), *(d.get("modificatori") or ())]
    out = []
    for r, m in zip(righe, calcolo.da_status(righe, **istanza)):
        if r.get("status_id") is not None:
            m["status_id"] = r["status_id"]
        out.append(m)
    return out


def del_portatore(db: Session, p: Portatore, *, in_uso: Iterable[int] | None = None) -> list[dict]:
    """**Tutti i modificatori che valgono per un portatore adesso** (SCHEMA §3.8), nella forma che la funzione unica
    riceve (app/calcolo.py): prima i passivi (le abilità passive che possiede, da qualunque fonte vengano: un
    titolo, un talento, una classe, la razza, uno status, una specializzazione, il Master), poi quelli degli status
    che ha addosso, nell'ordine in cui sono stati applicati.
    `in_uso` (D112) = le definizioni delle abilità che sta usando, con i loro antenati (`uso.paradigma`, `attivi`):
    le righe di un'abilità passiva con una condizione d'uso valgono solo se l'abilità indicata è fra quelle. Senza
    (la scheda, fuori da un'azione) **tacciono**: restano nell'elenco con `tace`, e la spiegazione di ogni numero
    le mostra con il motivo.
    Calcolati una volta per sessione, portatore e contesto finché nessuno scrive (app/memo.py, scelta 3950; scelta 4453):
    la scheda li chiede più volte per lo stesso portatore. Chi chiama riceve una sua copia."""
    attivi = None if in_uso is None else frozenset(in_uso)
    if getattr(p, "id", None) is None:
        return _del_portatore(db, p, attivi)
    return memo.di_sessione(db, ("modificatori.del_portatore", type(p).__name__, p.id, attivi),
                            lambda: _del_portatore(db, p, attivi))


def _del_portatore(db: Session, p: Portatore, in_uso: frozenset[int] | None) -> list[dict]:
    # D113 §3: anche le statistiche che le fonti danno (effetti permanenti)
    mods = calcolo.nel_contesto([*_da_abilita(db, p), *_statistica_modificata(db, p),
                                 *SF.del_portatore(db, p), *_da_status(db, p)], in_uso)
    for m in mods:  # D112: una riga senza valore e senza un'intensità da chi concede l'abilità non dà nulla, mai
        if m.pop("senza_intensita", False):
            m["tace"] = SENZA_INTENSITA
    anello_commercio.zittisci(db, mods)  # D611: Commercio non legge mai il guadagno
    _solo_dei_loro_oggetti(db, p, mods)
    return mods


# ---------------------------------------------------------------- quanto contano i requisiti degli oggetti (D649)

SOLO_SUO = "vale solo per i requisiti dell'oggetto che la concede"


def sulla_quota(mods: Iterable[Mapping]) -> list:
    """I modificatori della quota dei requisiti, del valore finale o di un parametro della sua formula."""
    return [m for m in mods if m.get("bersaglio_tipo") == "derivata" and m.get("derivata") == rules.QUOTA_REQUISITI]


def _solo_dei_loro_oggetti(db: Session, p: Portatore, mods: list[dict]) -> None:
    """**Ciò che un oggetto dà sulla quota dei requisiti non tocca gli altri oggetti** (D177, D649): la riga tace e porta
    `solo_suo`. Per i requisiti dell'oggetto che la dà la legge `quota_requisiti_di`. Una riga che il portatore ha
    anche da un'altra fonte vale per tutti; ciò che un oggetto ha consegnato per sempre è del personaggio (D186)."""
    righe = [m for m in sulla_quota(mods) if (m.get("origine") or {}).get("vincolata")
             and m["origine"].get("fonte_id") is not None]
    if not righe:
        return
    from . import concessioni  # import locale: concessioni usa questo modulo
    altrove = concessioni.vincolate_senza(db, p, "oggetto")
    for m in righe:
        if m["origine"].get("id") not in altrove:
            m["tace"], m["solo_suo"] = SOLO_SUO, True


def quota_requisiti_di(db: Session, oggetti: Iterable[Voce]) -> dict[int, list[dict]]:
    """**Ciò che ogni oggetto fa ai propri requisiti** (D649): {id: [modificatori della quota]}, dalle passive e dagli
    status che concede in modo vincolato, comunque li conceda (`concessioni.date_da`): si leggono dalla definizione,
    perché prima di indossarlo il portatore non li ha ancora."""
    from . import concessioni, dati_comportamento as DC, regole  # import locali: concessioni usa questo modulo

    def leggi() -> frozenset[int]:
        # le voci che toccano la quota, con una riga loro o con «Statistica modificata»: quasi sempre nessuna, e si
        # legge una volta per sessione, prima di guardare ogni oggetto
        did = derivate.id_di(db, rules.QUOTA_REQUISITI)
        return frozenset() if did is None else frozenset(
            [*db.scalars(select(Modificatore.voce_id).where(Modificatore.derivata_id == did)),
             *DC.abilita_su(db, rules.QUOTA_REQUISITI)])
    toccano = memo.di_sessione(db, ("modificatori.requisiti",), leggi, copia=False)
    if not toccano:
        return {}
    out: dict[int, list[dict]] = {}
    for v in oggetti:
        date = concessioni.date_da(db, v)
        mods: list[dict] = []
        abilita = {t["oggetto_id"]: t for t in reversed(date["abilita"])}
        if toccano & set(abilita):
            forza = concessioni.intensita_di(db, {t["concessione_id"] for t in abilita.values()})
            partenza = regole.valore(db, regole.INTENSITA_PARTENZA)
            info = {a.voce_id: a for a in db.scalars(select(Abilita).where(Abilita.voce_id.in_(abilita)))
                    if a.sottotipo == ABILITA_CON_MODIFICATORI}
            con_flag = set(db.scalars(select(VoceFlag.voce_id).where(VoceFlag.voce_id.in_(info), VoceFlag.flag == FLAG_MODIFICA)))
            dati = DC.di(db, con_flag) if con_flag else {}
            righe = list(db.scalars(select(Modificatore).where(Modificatore.voce_id.in_(info)).order_by(Modificatore.id)))
            etichette = _nomi_etichette(db, righe)
            def porta(aid: int, r: dict) -> dict:
                usando = info[aid].vale_usando_id
                return {**r, "effetto": calcolo.PERMANENTE, "ordine": ["", r.get("id") or 0],
                        "origine": {"tipo": "abilita", "id": aid, "nome": info[aid].voce.nome},
                        "condizione": {"abilita_id": usando, "nome": db.get(Voce, usando).nome} if usando is not None else None}
            for m in righe:
                r = _riga_calcolo(m, etichette)
                if m.valore is None:
                    r["valore"] = calcolo.per_intensita(r, forza.get(abilita[m.voce_id]["concessione_id"], partenza))
                mods.append(porta(m.voce_id, r))
            for aid in sorted(con_flag):
                for e in (dati.get(aid) or {}).get(FLAG_MODIFICA) or []:
                    mods += [porta(aid, m) for m in calcolo.da_modifica(
                        nome=info[aid].voce.nome, status_id=None, derivata=e.get("derivata"), statistica_id=e.get("statistica_id"),
                        valore=forza.get(abilita[aid]["concessione_id"], partenza))]
        status = {t["oggetto_id"]: t for t in reversed(date["status"])}
        if status:
            nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(status))).all())
            for sid, righe_s in per_status(db, status).items():
                par = status[sid]["parametri"]
                mods += calcolo.da_status(righe_s, nome=nomi.get(sid, ""), status_id=sid, stack=par.get("stack") or 1,
                                          valore=par.get("valore") or 0)
        mods = sulla_quota(mods)
        if mods:
            out[v.id] = mods
    return out


DERIVATA_EXP = "bonusExp"  # la derivata del Bonus EXP (app/ricompense.py)
