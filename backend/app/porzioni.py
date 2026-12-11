"""**Le porzioni del calendario e il loro confronto** (D379, D387; studio del calendario, passo 6, C6).

Una **porzione** (`Porzione`, revisione 0091) è una finestra di tempo più un filtro, con un nome, del Master. La
finestra è fissa (dal giorno X al giorno Y), relativa all'adesso («gli ultimi 30 giorni»: si sposta con
l'orologio) o **una sessione del tavolo** (D389, app/sessioni.py: la sessione 14, o «l'ultima», che segue la sessione
in corso). Il filtro: i generi delle voci, le entità (per id), e chi guarda (tutto, o come un PG: ciò che sa).

La lettura di una porzione è la lettura unica del calendario (`calendario.leggi`) più il **riepilogo per entità**:
per ogni entità toccata, per genere, quante voci, quante sono cominciate e quante finite nella finestra, e le
**misure** che le fonti conoscono (`voce.delta`: la reputazione verso qualcuno, i possedimenti passati di mano),
sommate. Il riepilogo non decide nessun caso: conta ciò che le voci dicono.

Il **confronto** di due porzioni affianca i due riepiloghi entità per entità, con la differenza (B − A). Com'era lo
stato del mondo a una data resta fuori (D379).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import calendario as CAL
from .models import Character, Missione, Npc, Porzione, Possedimento

NOME_MAX = 80
ENTITA_MAX = 50
TIPI = ("pg", "npc", "regno", "possedimento", "missione", "vassallaggio")


class PorzioneNonValida(ValueError):
    """Una porzione scritta male (422)."""


class PorzioneInConflitto(ValueError):
    """Un nome già usato, o una sessione senza ora d'inizio da leggere (409)."""


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def nome_entita(db: Session, tipo: str, eid: int) -> str:
    """Il nome di un'entità del calendario per id; "" se non c'è."""
    if tipo == "pg":
        x = db.get(Character, eid)
        return x.name if x else ""
    if tipo == "npc":
        x = db.get(Npc, eid)
        return x.name if x else ""
    if tipo == "possedimento":
        x = db.get(Possedimento, eid)
        return x.nome if x else ""
    if tipo == "missione":
        x = db.get(Missione, eid)
        return x.titolo if x else ""
    from . import inneschi  # import locale: inneschi registra una fonte del calendario
    return inneschi.nome_entita(db, "organizzazione" if tipo == "regno" else tipo, eid)


def _entita(db: Session, valori: list) -> list[dict]:
    out: list[dict] = []
    for e in valori:
        tipo, eid = (e.get("tipo"), e.get("id")) if isinstance(e, dict) else (None, None)
        if tipo not in TIPI or not isinstance(eid, int) or isinstance(eid, bool):
            raise PorzioneNonValida(f"Un'entità è {{tipo, id}}, con il tipo fra {', '.join(TIPI)}.")
        if not nome_entita(db, tipo, eid):
            raise PorzioneNonValida(f"Entità non trovata: {tipo} {eid}.")
        if {"tipo": tipo, "id": eid} not in out:
            out.append({"tipo": tipo, "id": eid})
    if len(out) > ENTITA_MAX:
        raise PorzioneNonValida(f"Al massimo {ENTITA_MAX} entità in una porzione.")
    return out


def _generi(valori: list) -> list[str]:
    out: list[str] = []
    for g in valori:
        if g not in CAL.GENERI:
            raise PorzioneNonValida(f"Genere sconosciuto: {g} (oggi: {', '.join(CAL.GENERI)}).")
        if g not in out:
            out.append(g)
    return out


CAMPI = ("nome", "da_ora", "a_ora", "prima_s", "dopo_s", "sessione", "sessione_ultima", "generi", "entita", "pg_id")


def modo(p: Porzione) -> str:
    if p.da_ora is not None:
        return "fissa"
    return "sessione" if p.sessione_id is not None or p.sessione_ultima else "relativa"


def imposta(db: Session, p: Porzione, campi: dict) -> Porzione:
    """I campi inviati (`CAMPI`). La finestra è fissa (`da_ora` e `a_ora`), relativa (`prima_s` e `dopo_s`) o una
    sessione (`sessione`: il numero, o `sessione_ultima`: l'ultima, D389): mandarne una toglie le altre. Lunga al
    massimo `calendario.SPAN_MAX`."""
    from . import sessioni
    if "nome" in campi:
        nome = " ".join(str(campi["nome"] or "").split())[:NOME_MAX]
        if not nome:
            raise PorzioneNonValida("La porzione ha un nome.")
        gia = db.scalar(select(Porzione.id).where(func.lower(Porzione.nome) == nome.lower(), Porzione.id != (p.id or 0)))
        if gia is not None:
            raise PorzioneInConflitto(f"C'è già una porzione «{nome}».")
        p.nome = nome
    fissa = {"da_ora", "a_ora"} & set(campi)
    relativa = {"prima_s", "dopo_s"} & set(campi)
    sessione = {"sessione", "sessione_ultima"} & set(campi)
    if (bool(fissa) + bool(relativa) + bool(sessione)) > 1:
        raise PorzioneNonValida("La finestra è fissa (da, a), relativa all'adesso (prima, dopo) o una sessione, "
                                "una sola.")
    if fissa:
        p.da_ora, p.a_ora = campi.get("da_ora", p.da_ora), campi.get("a_ora", p.a_ora)
        p.prima_s = p.dopo_s = p.sessione_id = None
        p.sessione_ultima = False
    if relativa:
        p.prima_s, p.dopo_s = campi.get("prima_s", p.prima_s), campi.get("dopo_s", p.dopo_s)
        p.da_ora = p.a_ora = p.sessione_id = None
        p.sessione_ultima = False
    if sessione:
        numero, ultima = campi.get("sessione"), bool(campi.get("sessione_ultima"))
        if (numero is None) == (not ultima):
            raise PorzioneNonValida("Una porzione di sessione indica una sessione (il numero) oppure l'ultima.")
        if numero is not None and not 1 <= numero <= sessioni.corrente(db):
            raise PorzioneNonValida(f"La sessione {numero} non c'è ancora (siamo alla {sessioni.corrente(db)}).")
        p.sessione_id = sessioni.id_di(db, numero) if numero is not None else None
        p.sessione_ultima = ultima
        p.da_ora = p.a_ora = p.prima_s = p.dopo_s = None
    if p.sessione_id is not None or p.sessione_ultima:
        lunga = 0  # la finestra la dice la sessione; la lettura la controlla
    elif p.da_ora is not None or p.a_ora is not None:
        if p.da_ora is None or p.a_ora is None or p.da_ora < 0 or p.a_ora < p.da_ora:
            raise PorzioneNonValida("Una finestra fissa ha un inizio e una fine dopo l'inizio.")
        lunga = p.a_ora - p.da_ora
    else:
        if p.prima_s is None or p.dopo_s is None or p.prima_s < 0 or p.dopo_s < 0:
            raise PorzioneNonValida("Una finestra relativa dice quanto prima e quanto dopo l'adesso (0 o più).")
        lunga = p.prima_s + p.dopo_s
    if lunga > CAL.SPAN_MAX:
        raise PorzioneNonValida(f"Una finestra lunga al massimo {CAL.SPAN_MAX // CAL.ANNO} anni di gioco.")
    if "generi" in campi:
        p.generi = _generi(campi["generi"] or [])
    if "entita" in campi:
        p.entita = _entita(db, campi["entita"] or [])
    if "pg_id" in campi:
        if campi["pg_id"] is not None and db.get(Character, campi["pg_id"]) is None:
            raise PorzioneNonValida(f"PG non trovato: {campi['pg_id']}.")
        p.pg_id = campi["pg_id"]
    return p


def crea(db: Session, campi: dict) -> Porzione:
    p = Porzione(generi=[], entita=[], creato_at=_ora())
    if "nome" not in campi:
        raise PorzioneNonValida("La porzione ha un nome.")
    imposta(db, p, campi)
    db.add(p)
    db.flush()
    return p


def numero_sessione(db: Session, p: Porzione) -> int | None:
    """La sessione della porzione (l'ultima: quella in corso); None se la porzione non è di sessione."""
    from . import sessioni
    return sessioni.corrente(db) if p.sessione_ultima else sessioni.numero_di(db, p.sessione_id)


def finestra(db: Session, p: Porzione) -> tuple[int, int] | None:
    """[da, a] della porzione adesso: fissa, attorno all'ora di gioco, o la sessione (None se la sessione non ha
    un'ora d'inizio)."""
    if p.da_ora is not None:
        return p.da_ora, p.a_ora
    if p.sessione_id is not None or p.sessione_ultima:
        from . import sessioni
        return sessioni.finestra(db, numero_sessione(db, p))
    from . import tempo
    adesso = tempo.ora_di_gioco(db)
    return max(0, adesso - p.prima_s), adesso + p.dopo_s


def api(db: Session, p: Porzione) -> dict:
    from . import calendari
    f = finestra(db, p)
    da, a = f if f is not None else (None, None)
    pg = db.get(Character, p.pg_id) if p.pg_id is not None else None
    return {"id": p.id, "nome": p.nome, "modo": modo(p),
            "da_ora": p.da_ora, "a_ora": p.a_ora, "prima_s": p.prima_s, "dopo_s": p.dopo_s,
            "sessione": numero_sessione(db, p), "sessione_ultima": bool(p.sessione_ultima),
            "generi": list(p.generi or []),
            "entita": [{**e, "nome": nome_entita(db, e["tipo"], e["id"])} for e in p.entita or []],
            "pg": {"id": pg.id, "nome": pg.name} if pg is not None else None,
            "da": da, "a": a, "data_da": calendari.leggi(db, da) if da is not None else None,
            "data_a": calendari.leggi(db, a) if a is not None else None}


def elenco(db: Session) -> list[dict]:
    return [api(db, p) for p in db.scalars(select(Porzione).order_by(func.lower(Porzione.nome), Porzione.id))]


# ---------------------------------------------------------------- la lettura e il riepilogo

def _chiave(e: dict | None) -> tuple:
    return (e["tipo"], e["id"]) if e else ("", 0)


def riepilogo(voci: list[dict], da: int, a: int, solo: list[dict] | None = None) -> list[dict]:
    """**Il riepilogo per entità**: [{entita: {tipo, id, nome} | None (le voci di nessuno: il mondo), generi:
    {genere: {voci, cominciate, finite}}, misure: [{misura, verso, valore}]}], in ordine di nome (nessuno in fondo).
    `cominciate`: l'ora è nella finestra; `finite`: la fine è nella finestra. Le misure sommano i `delta` delle voci.
    `solo` = le entità del filtro: con un filtro, il riepilogo è solo di quelle."""
    tenute = {_chiave(e) for e in solo} if solo else None
    righe: dict[tuple, dict] = {}

    def riga(e: dict | None) -> dict | None:
        k = _chiave(e)
        if tenute is not None and k not in tenute:
            return None
        if k not in righe:
            righe[k] = {"entita": {"tipo": e["tipo"], "id": e["id"], "nome": e.get("nome") or ""} if e else None,
                        "generi": {}, "_misure": {}}
        return righe[k]

    for v in voci:
        for e in v["entita"] or [None]:
            r = riga(e)
            if r is None:
                continue
            g = r["generi"].setdefault(v["genere"], {"voci": 0, "cominciate": 0, "finite": 0})
            g["voci"] += 1
            g["cominciate"] += da <= v["ora"] <= a
            g["finite"] += v["fine"] is not None and da <= v["fine"] <= a
        for d in v.get("delta") or []:
            r = riga(d["entita"])
            if r is None:
                continue
            verso = d.get("verso")
            k = (d["misura"], verso.get("tipo") if verso else None, verso.get("id") if verso else None,
                 None if verso and verso.get("id") is not None else (verso or {}).get("nome"))
            m = r["_misure"].setdefault(k, {"misura": d["misura"], "verso": verso, "valore": 0})
            m["valore"] += d["valore"]
    out = []
    for r in righe.values():
        misure = sorted(r.pop("_misure").values(), key=lambda m: (m["misura"], ((m["verso"] or {}).get("nome") or "").lower()))
        out.append({**r, "misure": misure})
    out.sort(key=lambda r: (r["entita"] is None, (r["entita"] or {}).get("nome", "").lower(), _chiave(r["entita"])))
    return out


def _lettore(db: Session, p: Porzione):
    from . import visione as V
    pg = db.get(Character, p.pg_id) if p.pg_id is not None else None
    return V.Lettore(db, pg) if pg is not None else V.Lettore(db, master=True)


def leggi(db: Session, p: Porzione) -> dict:
    """La porzione adesso: {porzione, adesso, voci, troncato, riepilogo}. Una sessione senza ora d'inizio non si
    legge finché il Master non la scrive (409)."""
    f = finestra(db, p)
    if f is None:
        raise PorzioneInConflitto(f"La sessione {numero_sessione(db, p)} non ha un'ora d'inizio: scrivila nelle "
                                  "sessioni del calendario.")
    da, a = f
    ents = [(e["tipo"], e["id"]) for e in p.entita or []]
    lettura = CAL.leggi(db, _lettore(db, p), da=da, a=a, generi=list(p.generi or []) or None, entita=ents or None)
    return {"porzione": api(db, p), "adesso": lettura["adesso"], "voci": lettura["voci"],
            "troncato": lettura["troncato"], "riepilogo": riepilogo(lettura["voci"], da, a, p.entita or None)}


def _chiave_misura(m: dict) -> tuple:
    v = m["verso"] or {}
    return (m["misura"], v.get("tipo"), v.get("id"), None if v.get("id") is not None else v.get("nome"))


def differenza(ra: dict | None, rb: dict | None) -> dict:
    """B − A di una riga del riepilogo: {generi: {genere: voci B − voci A}, misure: [{misura, verso, a, b,
    differenza}]}. Una riga che manca conta zero."""
    ga, gb = (ra or {}).get("generi", {}), (rb or {}).get("generi", {})
    generi = {g: gb.get(g, {}).get("voci", 0) - ga.get(g, {}).get("voci", 0) for g in CAL.GENERI if g in ga or g in gb}
    ma = {_chiave_misura(m): m for m in (ra or {}).get("misure", [])}
    mb = {_chiave_misura(m): m for m in (rb or {}).get("misure", [])}
    misure = []
    for k in list(ma) + [k for k in mb if k not in ma]:
        x, y = ma.get(k), mb.get(k)
        va, vb = (x or {}).get("valore", 0), (y or {}).get("valore", 0)
        misure.append({"misura": k[0], "verso": (x or y)["verso"], "a": va, "b": vb, "differenza": vb - va})
    return {"generi": generi, "misure": misure}


def confronta(db: Session, pa: Porzione, pb: Porzione) -> dict:
    """**Il differenziale delle voci** (C6, livelli 1 e 2): le due porzioni lette adesso e, entità per entità, i due
    riepiloghi affiancati con la differenza B − A."""
    la, lb = leggi(db, pa), leggi(db, pb)
    a = {_chiave(r["entita"]): r for r in la["riepilogo"]}
    b = {_chiave(r["entita"]): r for r in lb["riepilogo"]}
    righe = []
    for k in list(a) + [k for k in b if k not in a]:
        ra, rb = a.get(k), b.get(k)
        righe.append({"entita": (ra or rb)["entita"], "a": ra, "b": rb, "differenza": differenza(ra, rb)})
    righe.sort(key=lambda r: (r["entita"] is None, (r["entita"] or {}).get("nome", "").lower(), _chiave(r["entita"])))
    return {"a": {k: la[k] for k in ("porzione", "voci", "troncato")},
            "b": {k: lb[k] for k in ("porzione", "voci", "troncato")}, "adesso": la["adesso"], "righe": righe}
