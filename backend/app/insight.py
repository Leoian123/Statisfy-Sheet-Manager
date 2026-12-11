"""Gli insight (tabella `insight`; D88, D91, D92, D95).

È **il solo modulo che legge e scrive `insight`**. Un insight è l'avanzamento che il programma dà da solo
all'istanza personale di un'abilità quando il personaggio la riceve di nuovo: una concessione che non può valere alla
lettera non va sprecata, e si converte in progresso. **Vale il grado più alto fra il suo e quello ricevuto, e il più
basso dei due diventa avanzamento su quel grado** (D91), con la funzione unica del cambio (app/progresso.py).

- **Quando**: lo decide app/concessioni.py, che chiama `ricevuta` ogni volta che una concessione viene ricevuta e
  l'abilità non nasce: la consegna di una non vincolata a chi la conosce già (ogni volta: D90), e la prima volta
  che una concessione vincolata vale per il personaggio (una volta sola: D95).
- **I due versi** (`verso`):
  - `ricevuto` (D88): la ha già di suo a un grado **non inferiore**. Resta al suo grado e riceve 100 punti maturati
    al grado ricevuto (`pg_abilita.insight_su`). Stesso grado → un grado intero; I ricevuto al V → 15%.
  - `percorso` (D91): la ha di suo **più in basso** e la concessione **non è vincolata**. Sale al grado consegnato, e
    il grado che aveva, con la percentuale già maturata, diventa avanzamento su quel grado (`pg_abilita.sale_a`):
    Spada II 0% consegnata al V → V, 24,4%. Una concessione vincolata più alta non è un insight: è un prestito (D89).
- **Su quale istanza** (D62, D92): quella su cui sta ancora imparando l'abilità
  (`pg_abilita.istanza_in_apprendimento`: la più alta sotto il grado X). **Se la ha solo a X l'insight va su un nuovo
  percorso**: nasce una nuova istanza (`istanza_nata`), al grado I, e l'insight si calcola rispetto a quel grado
  (Spada X, insight di grado I → nuova Spada al grado II, 0%). Non c'è più un «insight non applicato».
- **È del personaggio**: resta anche se la fonte si perde. Nessuna funzione qui lo toglie quando una fonte finisce.
- **Il Master ne ha notizia** con un avviso (app/avvisi.py) e può cambiarne i punti (`modifica`) o toglierlo
  (`annulla`). **Il giocatore può preferire riapprendere** l'abilità da zero come nuova istanza (D62, `riapprendi`):
  allora l'insight si toglie e nasce l'istanza nuova (o resta, vuota, quella nata per l'insight).
- **Salito al grado consegnato, può preferire tenerle separate** (D103, `separa`): la sua istanza torna com'era e
  quella consegnata nasce come istanza distinta, al grado consegnato e allo 0%. Nessun insight. È la stessa scelta
  di `riapprendi`, per il verso `percorso`: si fa dopo la consegna, finché l'istanza è rimasta come la salita l'ha
  lasciata; se non si fa vale la salita (D91). La può fare il giocatore o il Master.
- Togliere o cambiare un insight vale finché l'istanza è rimasta come l'insight l'ha lasciata: se il Master l'ha
  già toccata non si sa più che cosa togliere, e lo corregge lui a mano.
- **Un insight tolto chiude la sua richiesta** (D150): se togliendolo (o cambiandolo) l'istanza torna sotto X,
  `PA.riporta` / `PA.insight_tolto` lo dicono, e la richiesta di specializzazione in attesa per lei si chiude.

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
from . import regole
from .models import _STATI_INSIGHT, _VERSI_INSIGHT, Character, Insight, CreaturaIstanza, Npc

Portatore = Character | Npc | CreaturaIstanza
COLONNA = {Character: "pg_id", Npc: "npc_id", CreaturaIstanza: "creatura_id"}  # D386: anche un esemplare
PUNTI_MAX = 1000.0
STATI = _STATI_INSIGHT
VERSI = _VERSI_INSIGHT  # D88: il grado ricevuto diventa avanzamento; D91: sale, e il suo percorso diventa avanzamento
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
    if ins.pg_id is not None:
        return db.get(Character, ins.pg_id)
    return db.get(Npc, ins.npc_id) if ins.npc_id is not None else db.get(CreaturaIstanza, ins.creatura_id)


# ---------------------------------------------------------------- la ricezione

def ricevuta(db: Session, p: Portatore, *, concessione_id: int | None, abilita_id: int, grado: int,
             fonte: str, consegnata: bool = False) -> list[str]:
    """Il portatore ha ricevuto di nuovo `abilita_id` al grado `grado` da una concessione, e l'abilità non è nata
    perché la ha già di suo. `consegnata` = la concessione non è vincolata: ciò che dà è suo.
    - **La ha a un grado non inferiore**: insight (D88), sull'istanza in apprendimento; se la ha solo a X, su una
      nuova istanza (D92).
    - **La ha più in basso ed è una consegna**: sale al grado consegnato e il suo percorso diventa insight (D91).
    - La ha più in basso ed è vincolata: nulla, è un prestito (D89).
    Ritorna le note; vuote se non c'è nulla da dire (non la ha di suo, non è un'abilità che matura progresso)."""
    a = PA.definizione(db, abilita_id)
    if a is None or not PA.matura_progresso(a):
        return []
    x = PA.x_di(a)
    g = max(1, min(int(grado), x))
    if not PA.tenute(db, p, abilita_id):
        return []
    sale = PA.grado_proprio(db, p, abilita_id) < g
    if sale and not consegnata:
        return []
    nome = a.voce.nome
    char_id = p.id if isinstance(p, Character) else None
    nata = PA.istanza_in_apprendimento(db, p, abilita_id, crea=False) is None  # la ha solo a X: un nuovo percorso (D92)
    try:
        r = PA.istanza_in_apprendimento(db, p, abilita_id, crea=True)
    except PA.IstanzaNonValida as e:  # non deve succedere: l'abilità la ha già. Non si scarta: lo decide il Master
        avvisi.avvisa_master(db, f"Insight da decidere: «{nome}» di {p.name}",
                             f"{p.name} ha ricevuto di nuovo «{nome}» al grado {g} ({fonte}), ma il nuovo percorso su "
                             f"cui scrivere l'insight non è potuto nascere: {e} Decidi tu che cosa farne.", char_id=char_id)
        return [f"«{nome}» ({fonte}): l'insight di {p.name} non è stato applicato ({e}). Avviso al Master."]
    prima = (int(r.grado), float(r.pct))
    if sale:
        punti = PR.punti_del_percorso(prima[1])
        es = PA.sale_a(db, r, g, punti)
        verso, maturati_a = "percorso", prima[0]
    else:
        punti = regole.valore(db, "insight_punti")
        es = PA.insight_su(db, r, g, punti)
        verso, maturati_a = "ricevuto", g
    ins = Insight(**{COLONNA[type(p)]: p.id}, istanza_id=r.id, abilita_id=abilita_id, concessione_id=concessione_id,
                  grado_concesso=g, punti=punti, grado_prima=prima[0], pct_prima=prima[1],
                  grado_dopo=es.grado, pct_dopo=es.pct, stato="applicato", verso=verso, istanza_nata=nata,
                  creato_at=_ora())
    db.add(ins)
    db.flush()
    come = _come(prima, (es.grado, es.pct))
    extra = ""
    if es.avanzo > 0:  # oltre il 100% del grado X: passa al percorso successivo (D93), non si perde
        flusso, fuori = PA.oltre_x(db, p, abilita_id, es.avanzo, grado=maturati_a)
        extra = "".join(f" {_n(f['punti'])} punti oltre il grado {x}, 100% sono passati "
                        + ("a una nuova istanza" if f["nata"] else "all'istanza che sta riapprendendo")
                        + f" (ora al grado {f['grado']}, {_n(f['pct'])}%)." for f in flusso)
        if fuori > 0:
            extra += f" {_n(fuori)} punti non hanno trovato posto: non sono stati dati, decidi tu."
    if sale:
        titolo = f"Insight: «{nome}» di {p.name} sale al grado {g}"
        corpo = (f"{p.name} ha ricevuto «{nome}» al grado {g} ({fonte}) e la aveva già al grado {prima[0]}, "
                 f"{_n(prima[1])}%: sale al grado consegnato, e il percorso che aveva fatto è diventato avanzamento "
                 f"su quel grado. Ora è al grado {es.grado}, {_n(es.pct)}%.{extra} ")
        nota = (f"«{nome}» ({fonte}): {p.name} la aveva al grado {prima[0]}, {_n(prima[1])}%. Sale al grado {g}, e il "
                f"suo percorso diventa avanzamento: ora è al grado {es.grado}, {_n(es.pct)}%.")
    else:
        dove = (f"la ha già al grado {x}: l'insight è andato su un nuovo percorso, un'istanza nata adesso" if nata
                else f"la aveva già al grado {prima[0]}" if prima[0] >= g
                else f"la ha già al grado {x} e la sta riapprendendo al grado {prima[0]}: l'insight è andato lì")
        titolo = f"Insight: «{nome}» di {p.name}"
        corpo = (f"{p.name} ha ricevuto di nuovo «{nome}» al grado {g} ({fonte}) e {dove}: "
                 f"il programma ha applicato un insight, {come}.{extra} ")
        nota = (f"«{nome}» ({fonte}): {p.name} {dove}. Insight: {come}.")
    tk = avvisi.avvisa_master(
        db, titolo, corpo + "L'insight resta anche se la fonte si perde. Puoi cambiarlo o annullarlo dalle abilità del "
        "personaggio" + ("; il giocatore può invece scegliere di tenere separate le due istanze (la sua com'era, e "
                         f"quella consegnata al grado {g}, 0%)" if sale
                         else "" if nata else "; il giocatore può invece scegliere di riapprendere l'abilità da zero")
        + ". Poi chiudi questo avviso.", char_id=char_id)
    ins.ticket_id = tk.id if tk is not None else None
    db.flush()
    return [nota]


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
    """Il Master toglie l'insight: l'istanza torna al grado e alla percentuale di prima. Per un insight `percorso`
    (D91) vuol dire tornare al grado che aveva prima della consegna. Un'istanza nata per l'insight (D92) resta, al
    grado I e allo 0%: è un percorso aperto, e il Master la toglie a mano se non serve."""
    r = _istanza_intatta(db, ins)
    PA.riporta(db, r, ins.grado_prima, ins.pct_prima)
    ins.stato = "annullato"
    db.flush()
    return ins


def modifica(db: Session, ins: Insight, punti) -> Insight:
    """Il Master cambia quanto vale l'insight: `punti` maturati al grado ricevuto (il programma dà la regola `insight_punti`).
    L'istanza torna a com'era prima e avanza di nuovo con i punti indicati."""
    if isinstance(punti, bool) or not isinstance(punti, (int, float)) or not math.isfinite(punti) or not 0 < punti <= PUNTI_MAX:
        raise InsightNonValido(f"I punti dell'insight sono un numero sopra 0 (al massimo {int(PUNTI_MAX)}); per "
                               "toglierlo, annullalo.")
    r = _istanza_intatta(db, ins)
    PA.riporta(db, r, ins.grado_prima, ins.pct_prima, tolto=False)
    if ins.verso == "percorso":  # D91: i punti sono maturati al grado che aveva, e valgono sul grado consegnato
        es = PA.sale_a(db, r, ins.grado_concesso, float(punti))
    else:
        es = PA.insight_su(db, r, ins.grado_concesso, float(punti))
    if es.avanzo > 0:  # un valore scelto dal Master che supera il grado X, 100%: non si scrive a metà
        PA.riporta(db, r, ins.grado_dopo, ins.pct_dopo, tolto=False)
        raise InsightNonValido(f"Con {_n(punti)} punti l'istanza supererebbe l'ultimo grado al 100%: al massimo "
                               f"{_n(math.floor((float(punti) - es.avanzo) * 100) / 100)}. Il resto dallo come avanzamento.")
    ins.punti, ins.grado_dopo, ins.pct_dopo = float(punti), es.grado, es.pct
    db.flush()
    PA.insight_tolto(db, r)  # D150: con meno punti può tornare sotto X
    return ins


def riapprendi(db: Session, ins: Insight) -> Insight:
    """**Il giocatore preferisce riapprendere** (D88, D62): l'insight si toglie e nasce una nuova istanza della
    stessa abilità, al grado I e allo 0%, accanto a quella che ha. Nessuna approvazione, come per «torna ai
    fondamentali»."""
    r = _istanza_intatta(db, ins)
    if ins.verso == "percorso":
        raise InsightNonValido("Qui il personaggio è salito al grado consegnato (D91): non c'è un insight da scambiare "
                               "con un nuovo percorso dal grado I. Può invece tenere separate le due istanze (D103); "
                               "per riapprendere, torna ai fondamentali dall'abilità.")
    PA.riporta(db, r, ins.grado_prima, ins.pct_prima)
    if ins.istanza_nata:  # D92: l'insight era già su un nuovo percorso. Tolto l'insight, quel percorso resta, da zero
        ins.stato, ins.nuova_istanza_id = "riappreso", r.id
        db.flush()
        return ins
    try:
        nuova = PA.riapprendi(db, r)
    except PA.IstanzaNonValida as e:
        raise InsightNonValido(str(e)) from None
    ins.stato, ins.nuova_istanza_id = "riappreso", nuova.id
    db.flush()
    return ins


def separa(db: Session, ins: Insight) -> Insight:
    """**Tenere separate le istanze** (D103): al posto della salita (D91, verso `percorso`) il personaggio conserva la
    sua istanza com'era prima della consegna e riceve quella consegnata come **istanza distinta**, al grado
    consegnato e allo 0%. Nessun insight: nessuna delle due viene convertita. Nessuna approvazione, come per
    `riapprendi`; il Master ne ha notizia e può correggere.
    L'insight passa a `riappreso` con `nuova_istanza_id` = l'istanza consegnata: è lo stesso stato di chi ha
    preferito un'istanza nuova all'insight, e `verso` dice quale delle due scelte è stata."""
    r = _istanza_intatta(db, ins)
    if ins.verso != "percorso":
        raise InsightNonValido("Si tengono separate solo due istanze a gradi diversi: qui il personaggio non è salito, "
                               "ha ricevuto un insight sul grado che aveva. Può invece riapprendere l'abilità da zero.")
    PA.riporta(db, r, ins.grado_prima, ins.pct_prima)
    try:
        nuova = PA.ricevi_separata(db, r, ins.grado_concesso)
    except PA.IstanzaNonValida as e:
        PA.riporta(db, r, ins.grado_dopo, ins.pct_dopo, tolto=False)
        raise InsightNonValido(str(e)) from None
    ins.stato, ins.nuova_istanza_id = "riappreso", nuova.id
    db.flush()
    p = portatore_di(db, ins)
    a = PA.definizione(db, ins.abilita_id)
    if p is not None and a is not None:
        nome = a.voce.nome
        avvisi.avvisa_master(
            db, f"Istanze separate: «{nome}» di {p.name}",
            f"{p.name} aveva ricevuto «{nome}» al grado {ins.grado_concesso} ed era salito a quel grado. Ha scelto di "
            f"tenere separate le due istanze: quella che aveva è tornata al grado {ins.grado_prima}, "
            f"{_n(ins.pct_prima)}%, e quella consegnata è un'istanza distinta, al grado {ins.grado_concesso}, 0%. "
            "Nessun insight. Se non va bene correggi a mano dalle abilità del personaggio. Poi chiudi questo avviso.",
            char_id=p.id if isinstance(p, Character) else None)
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
        out.append({"id": i.id, "pg_id": i.pg_id, "npc_id": i.npc_id, "creatura_id": i.creatura_id, "portatore": p.name if p is not None else "",
                    "istanza_id": i.istanza_id, "abilita_id": i.abilita_id, "abilita": a.voce.nome if a else "",
                    "concessione_id": i.concessione_id if master else None, "fonte": fonte, "fonte_id": fonte_id,
                    "fonte_tipo": f.get("fonte_tipo"), "grado_concesso": i.grado_concesso,
                    "punti": PA._pulito(i.punti), "grado_prima": i.grado_prima, "pct_prima": PA._pulito(i.pct_prima),
                    "grado_dopo": i.grado_dopo, "pct_dopo": PA._pulito(i.pct_dopo), "stato": i.stato,
                    "verso": i.verso, "istanza_nata": bool(i.istanza_nata),
                    "nuova_istanza_id": i.nuova_istanza_id, "ticket_id": i.ticket_id if master else None,
                    "creato_at": i.creato_at, "modificabile": modificabile(db, i)})
    return out


def di(db: Session, p: Portatore, *, master: bool = False, limite: int = 20) -> list[dict]:
    """Gli insight **applicati** del portatore, dal più recente: ciò che la scheda mostra. [{id, pg_id, npc_id, creatura_id (D386),
    portatore, istanza_id, abilita_id, abilita, concessione_id, fonte, fonte_id, fonte_tipo, grado_concesso, punti,
    grado_prima, pct_prima, grado_dopo, pct_dopo, stato, verso (`ricevuto` | `percorso`: D88 | D91), istanza_nata
    (D92: l'istanza è nata per questo insight), nuova_istanza_id, ticket_id, creato_at, modificabile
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
