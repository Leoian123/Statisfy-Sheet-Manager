"""Gli insight (tabella `insight`; D88).

È **il solo modulo che legge e scrive `insight`**. Un insight è l'avanzamento che il programma dà da solo
all'istanza personale di un'abilità quando il personaggio la riceve di nuovo a un grado non superiore al suo: una
concessione che non può valere alla lettera non va sprecata, e si converte in progresso.

- **Quando**: lo decide app/concessioni.py, che chiama `ricevuta` ogni volta che una concessione viene ricevuta e
  l'abilità non nasce (la consegna di una non vincolata a chi la conosce già; l'arrivo di una fonte che la concede
  in modo vincolato). Qui si guarda solo se il personaggio la ha già, di suo, a un grado **non inferiore** a quello
  ricevuto.
- **Quanto**: 100 punti maturati al grado ricevuto, scritti sull'istanza personale con il cambio fra i gradi
  (`pg_abilita.insight_su`, la funzione unica di app/progresso.py). Stesso grado → un grado intero; grado più basso
  → sempre meno (I ricevuto al V → 15%).
- **Su quale istanza** (D62: possono essere più d'una): quella di grado più alto fra le sue che sono almeno al grado
  ricevuto e non sono già al grado X; a parità la più recente. Se le sole istanze abbastanza alte sono già a X
  l'insight non ha dove scriversi: **non si applica e non si scarta** (D88), il Master riceve un avviso e decide.
- **È del personaggio**: resta anche se la fonte si perde. Nessuna funzione qui lo toglie quando una fonte finisce.
- **Il Master ne ha notizia** con un avviso (app/avvisi.py) e può cambiarne i punti (`modifica`) o toglierlo
  (`annulla`). **Il giocatore può preferire riapprendere** l'abilità da zero come nuova istanza (D62, `riapprendi`):
  allora l'insight si toglie e nasce l'istanza nuova.
- Togliere o cambiare un insight vale finché l'istanza è rimasta come l'insight l'ha lasciata: se il Master l'ha
  già toccata non si sa più che cosa togliere, e lo corregge lui a mano.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import avvisi
from . import pg_abilita as PA
from . import progresso as PR
from .models import Character, Insight, Npc

Portatore = Character | Npc
COLONNA = {Character: "pg_id", Npc: "npc_id"}
PUNTI_MAX = 1000.0
STATI = ("applicato", "annullato", "riappreso")
_TOLLERANZA = 1e-6


class InsightNonValido(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _n(v: float) -> str:
    v = round(float(v), 2)
    return (str(int(v)) if v.is_integer() else str(v)).replace(".", ",")


def per_id(db: Session, insight_id: int) -> Insight | None:
    return db.get(Insight, insight_id)


def portatore_di(db: Session, ins: Insight) -> Portatore | None:
    return db.get(Character, ins.pg_id) if ins.pg_id is not None else db.get(Npc, ins.npc_id)


# ---------------------------------------------------------------- la ricezione

def ricevuta(db: Session, p: Portatore, *, concessione_id: int | None, abilita_id: int, grado: int,
             fonte: str) -> list[str]:
    """Il portatore ha ricevuto di nuovo `abilita_id` al grado `grado` da una concessione, e l'abilità non è nata
    perché la ha già. **Se la ha di suo a un grado non inferiore, è un insight** (D88). Ritorna le note; vuote se
    non c'è nulla da dire (non la ha di suo, la ha più in basso, non è un'abilità che matura progresso)."""
    a = PA.definizione(db, abilita_id)
    if a is None or not PA.matura_progresso(a):
        return []
    x = PA.x_di(a)
    g = max(1, min(int(grado), x))
    sue = PA.tenute(db, p, abilita_id)
    if not sue or PA.grado_proprio(db, p, abilita_id) < g:
        return []
    nome = a.voce.nome
    char_id = p.id if isinstance(p, Character) else None
    candidate = [r for r in sue if g <= int(r.grado) < x]
    if not candidate:
        # la ha già al grado massimo: l'insight non ha dove scriversi. Non si applica e non si scarta (D88)
        avvisi.avvisa_master(
            db, f"Insight non applicato: «{nome}» di {p.name}",
            f"{p.name} ha ricevuto di nuovo «{nome}» al grado {g} ({fonte}), ma la ha già al grado {x}: l'insight "
            "non ha un'istanza su cui scriversi. Il programma non lo ha applicato e non lo ha scartato: decidi tu "
            "che cosa farne (per esempio far riapprendere l'abilità e dare lì l'avanzamento), poi chiudi questo avviso.",
            char_id=char_id)
        return [f"«{nome}» ({fonte}): {p.name} la ha già al grado {x}. L'insight non è stato applicato: avviso al Master."]
    r = max(candidate, key=lambda i: (int(i.grado), i.id))
    prima = (int(r.grado), float(r.pct))
    es = PA.insight_su(db, r, g)
    ins = Insight(**{COLONNA[type(p)]: p.id}, istanza_id=r.id, abilita_id=abilita_id, concessione_id=concessione_id,
                  grado_concesso=g, punti=PR.INSIGHT_PUNTI, grado_prima=prima[0], pct_prima=prima[1],
                  grado_dopo=es.grado, pct_dopo=es.pct, stato="applicato", creato_at=_ora())
    db.add(ins)
    db.flush()
    come = _come(prima, (es.grado, es.pct))
    extra = (f" {_n(es.avanzo)} punti non hanno trovato posto (grado {x}, 100%): non sono stati dati, decidi tu."
             if es.avanzo > 0 else "")
    tk = avvisi.avvisa_master(
        db, f"Insight: «{nome}» di {p.name}",
        f"{p.name} ha ricevuto di nuovo «{nome}» al grado {g} ({fonte}) e la aveva già al grado {prima[0]}: "
        f"il programma ha applicato un insight, {come}.{extra} L'insight resta anche se la fonte si perde. "
        "Puoi cambiarlo o annullarlo dalle abilità del personaggio; il giocatore può invece scegliere di "
        "riapprendere l'abilità da zero. Poi chiudi questo avviso.", char_id=char_id)
    ins.ticket_id = tk.id if tk is not None else None
    db.flush()
    return [f"«{nome}» ({fonte}): {p.name} la aveva già al grado {prima[0]}. Insight: {come}."]


def _come(prima: tuple[int, float], dopo: tuple[int, float]) -> str:
    return f"dal grado {prima[0]}, {_n(prima[1])}% al grado {dopo[0]}, {_n(dopo[1])}%"


# ---------------------------------------------------------------- cambiare, annullare, riapprendere

def _istanza_intatta(db: Session, ins: Insight):
    """L'istanza su cui l'insight è scritto, se è rimasta come l'insight l'ha lasciata."""
    if ins.stato != "applicato":
        raise InsightNonValido("Questo insight non è più applicato: è già stato annullato o convertito.")
    r = PA.istanza(db, ins.istanza_id)
    if r is None:
        raise InsightNonValido("L'istanza su cui era scritto non c'è più.")
    if int(r.grado) != int(ins.grado_dopo) or abs(float(r.pct) - float(ins.pct_dopo)) > _TOLLERANZA:
        raise InsightNonValido("L'istanza è cambiata dopo l'insight: non si sa più che cosa togliere. Correggi a mano "
                               "grado e percentuale dell'abilità.")
    return r


def modificabile(db: Session, ins: Insight) -> bool:
    try:
        _istanza_intatta(db, ins)
        return True
    except InsightNonValido:
        return False


def annulla(db: Session, ins: Insight) -> Insight:
    """Il Master toglie l'insight: l'istanza torna al grado e alla percentuale di prima."""
    r = _istanza_intatta(db, ins)
    PA.riporta(db, r, ins.grado_prima, ins.pct_prima)
    ins.stato = "annullato"
    db.flush()
    return ins


def modifica(db: Session, ins: Insight, punti) -> Insight:
    """Il Master cambia quanto vale l'insight: `punti` maturati al grado ricevuto (100 = quello che il programma dà).
    L'istanza torna a com'era prima e avanza di nuovo con i punti indicati."""
    if isinstance(punti, bool) or not isinstance(punti, (int, float)) or not math.isfinite(punti) or not 0 < punti <= PUNTI_MAX:
        raise InsightNonValido(f"I punti dell'insight sono un numero sopra 0 (al massimo {int(PUNTI_MAX)}); per "
                               "toglierlo, annullalo.")
    r = _istanza_intatta(db, ins)
    PA.riporta(db, r, ins.grado_prima, ins.pct_prima)
    es = PA.insight_su(db, r, ins.grado_concesso, float(punti))
    ins.punti, ins.grado_dopo, ins.pct_dopo = float(punti), es.grado, es.pct
    db.flush()
    return ins


def riapprendi(db: Session, ins: Insight) -> Insight:
    """**Il giocatore preferisce riapprendere** (D88, D62): l'insight si toglie e nasce una nuova istanza della
    stessa abilità, al grado I e allo 0%, accanto a quella che ha. Nessuna approvazione, come per «torna ai
    fondamentali»."""
    r = _istanza_intatta(db, ins)
    PA.riporta(db, r, ins.grado_prima, ins.pct_prima)
    try:
        nuova = PA.riapprendi(db, r)
    except PA.IstanzaNonValida as e:
        raise InsightNonValido(str(e)) from None
    ins.stato, ins.nuova_istanza_id = "riappreso", nuova.id
    db.flush()
    return ins


# ---------------------------------------------------------------- lettura

def _out(db: Session, righe: list[Insight], *, master: bool) -> list[dict]:
    if not righe:
        return []
    from . import concessioni  # import locale: concessioni usa questo modulo
    from . import status_istanze as SI
    fonti = concessioni.fonti_di(db, {i.concessione_id for i in righe if i.concessione_id is not None})
    out = []
    visibili: dict[tuple, set[int]] = {}
    for i in righe:
        p = portatore_di(db, i)
        a = PA.definizione(db, i.abilita_id)
        f = fonti.get(i.concessione_id) or {}
        fonte, fonte_id = f.get("fonte"), f.get("fonte_id")
        if not master and f.get("fonte_tipo") == "status":
            # D53: il giocatore legge il nome di uno status solo se lo ha addosso adesso e lo vede
            chiave = (type(p).__name__, p.id)
            if chiave not in visibili:
                visibili[chiave] = {s["status_id"] for s in SI.di(db, p)}
            if fonte_id not in visibili[chiave]:
                fonte, fonte_id = PA.FONTE_NASCOSTA, None
        out.append({"id": i.id, "pg_id": i.pg_id, "npc_id": i.npc_id, "portatore": p.name if p is not None else "",
                    "istanza_id": i.istanza_id, "abilita_id": i.abilita_id, "abilita": a.voce.nome if a else "",
                    "concessione_id": i.concessione_id if master else None, "fonte": fonte, "fonte_id": fonte_id,
                    "fonte_tipo": f.get("fonte_tipo"), "grado_concesso": i.grado_concesso,
                    "punti": PA._pulito(i.punti), "grado_prima": i.grado_prima, "pct_prima": PA._pulito(i.pct_prima),
                    "grado_dopo": i.grado_dopo, "pct_dopo": PA._pulito(i.pct_dopo), "stato": i.stato,
                    "nuova_istanza_id": i.nuova_istanza_id, "ticket_id": i.ticket_id if master else None,
                    "creato_at": i.creato_at, "modificabile": modificabile(db, i)})
    return out


def di(db: Session, p: Portatore, *, master: bool = False, limite: int = 20) -> list[dict]:
    """Gli insight **applicati** del portatore, dal più recente: ciò che la scheda mostra. [{id, pg_id, npc_id,
    portatore, istanza_id, abilita_id, abilita, concessione_id, fonte, fonte_id, fonte_tipo, grado_concesso, punti,
    grado_prima, pct_prima, grado_dopo, pct_dopo, stato, nuova_istanza_id, ticket_id, creato_at, modificabile
    (l'istanza è rimasta come l'insight l'ha lasciata: si può ancora cambiare, annullare o convertire)}]."""
    col = getattr(Insight, COLONNA[type(p)])
    righe = list(db.scalars(select(Insight).where(col == p.id, Insight.stato == "applicato")
                            .order_by(Insight.id.desc()).limit(limite)))
    return _out(db, righe, master=master)


def tutti(db: Session, *, stato: str | None = "applicato", limite: int = 100) -> list[dict]:
    """Gli insight di tutti, dal più recente, per il Master. `stato` vuoto = di ogni stato."""
    q = select(Insight).order_by(Insight.id.desc()).limit(limite)
    if stato is not None:
        q = q.where(Insight.stato == stato)
    return _out(db, list(db.scalars(q)), master=True)


def uno(db: Session, ins: Insight) -> dict:
    return _out(db, [ins], master=True)[0]
