"""**L'esito di un blocco di routine** (D695, D695-T; revisione 0165; passo R-3 dello studio delle routine).

Ogni blocco che un PG ha vissuto lascia una riga (`RoutineEsito`): quando, quanti giri, quante volte ha usato ogni
abilità, che cosa ha speso, che cosa l'ha fermato. La scrive solo il salto (`recupero.salta`), e resta com'è: il
nome della routine è quello di allora (D263), e cambiare, spostare o togliere la routine non la tocca.

**Nel calendario** (`_voci`, la fonte «esiti»): una voce «routine» con lo stato «vissuta», al posto del blocco che era
in programma (`routine._vissuti` dice alla fonte degli inneschi quali tacere). Questo modulo sta sopra il ciclo degli
import: lo importa solo `recupero`, con le rotte, e la fonte si registra allora (come i pagamenti, scelta 5911).
**Chi vede che cosa** lo dice la visione dell'innesco della routine (D381, D695): saperla (esatto) dà il nome e l'orario; saperla per intero dà anche com'è
andata. Il giocatore del PG e il Master hanno tutto, con gli avvisi e il progresso, che sono solo loro. Chi è indietro
nel tempo non legge un blocco che per lui non è ancora successo (D472).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import calendario as CAL
from . import catalogo, testimoni
from . import routine as R
from . import visione as V
from .models import (Character, Innesco, PgAbilita, Routine, RoutineEsito, RoutineEsitoBottino, RoutineEsitoPreda,
                     RoutineEsitoRisorsa, RoutineEsitoUso, Scontro, Ticket)


def registra(db: Session, pg: Character, r: Routine, inizio: int, fine: int, e: dict, *, compagno: bool = False) -> RoutineEsito:
    """L'esito del blocco [inizio, fine) appena vissuto: `e` è ciò che ritorna `recupero.vivi_blocco`. `compagno`: è l'esito di
    chi è andato con il PG della routine (D711). Non segue la visione dell'innesco: chi conosce la routine di uno non sa per
    questo come va all'altro."""
    stop, caduta = e["stop"] or {}, e["caduta"] or {}
    riga = RoutineEsito(pg_id=pg.id, routine_id=r.id, innesco_id=None if compagno else r.innesco_id, nome=r.nome, contesto_id=r.contesto_id,
                        inizio=inizio, fine=fine, giri=e["giri"], vissuto_s=min(e["vissuto"], fine - inizio),
                        stop_risorsa_id=stop.get("risorsa_id"), stop_pct=stop.get("sotto_pct"),
                        stop_oggetto_id=stop.get("oggetto_id"), stop_grado=stop.get("grado"),
                        caduto=bool(caduta), caduto_status_id=caduta.get("status_id"),
                        caduto_oggetto_id=caduta.get("oggetto_id"),
                        # lo stop e la caduta sono già un dato loro: il loro avviso sarebbe un doppione. Quello per un pet o un
                        # compagno (D711) è solo un testo, e resta
                        avvisi=[a for a in e["avvisi"] if not ((stop.get("risorsa_id") or stop.get("oggetto_id"))
                                                               and a.endswith(stop["testo"]))
                                and a != caduta.get("testo")])
    volte: dict[int, int] = {}
    for iid, n in e["usi"].items():
        ist = db.get(PgAbilita, iid)
        if ist is not None:
            volte[ist.abilita_id] = volte.get(ist.abilita_id, 0) + n
    riga.usi = [RoutineEsitoUso(abilita_id=a, volte=n) for a, n in sorted(volte.items())]
    riga.risorse = [RoutineEsitoRisorsa(**x) for x in e["risorse"]]
    riga.prede = [RoutineEsitoPreda(specie_id=s, livello=lv, rarita_id=rar, finale=f, quante=n, exp_pct=round(exp, 6))
                  for (s, lv, rar, f), (n, exp) in sorted(e["prede"].items(), key=lambda x: (x[0][3] != "vinta", x[0][:2]))]
    riga.bottino = [RoutineEsitoBottino(oggetto_id=o, quantita=n) for o, n in sorted(e["bottino"].items())]
    riga.scontro_id = e["scontro"].id if e["scontro"] is not None else None
    db.add(riga)
    db.flush()
    testimoni.segue(db, pg)  # D717: chi lo sta seguendo ha visto com'è andata
    return riga


def _legge(db: Session, lettore, e: RoutineEsito, adesso: int) -> int:
    """Il grado con cui chi guarda conosce l'esito (la scala della visione)."""
    if R.e_suo(lettore, e.pg_id):
        return V.INTERO
    i = db.get(Innesco, e.innesco_id) if e.innesco_id is not None else None
    return lettore.grado(i) if i is not None and e.fine <= adesso else V.NULLA


def _progresso(db: Session, e: RoutineEsito) -> dict | None:
    tk = db.get(Ticket, e.richiesta_id) if e.richiesta_id is not None else None
    if tk is None:
        return None
    stato = {"risolta": "dato", "respinta": "rifiutato", "ritirata": "rifiutato"}.get(tk.status, "in_attesa")
    return {"richiesta_id": tk.id, "stato": stato}


def api(db: Session, e: RoutineEsito, *, suo: bool) -> dict:
    """Com'è andata. `suo`: chi legge è il giocatore del PG o il Master, e ha anche gli avvisi e il progresso."""
    nome = lambda vid: catalogo.nome(db, vid) or ""  # noqa: E731
    persa = next((x for x in e.prede if x.finale == "persa"), None)
    s = db.get(Scontro, e.scontro_id) if e.scontro_id is not None else None
    out = {"id": e.id, "giri": e.giri, "vissuto_s": e.vissuto_s,
           "contesto": {"id": e.contesto_id, "nome": nome(e.contesto_id)},
           "usi": [{"abilita_id": u.abilita_id, "nome": nome(u.abilita_id), "volte": u.volte} for u in e.usi],
           "risorse": [{"risorsa_id": x.risorsa_id, "nome": nome(x.risorsa_id), "spesa": x.spesa, "prima": x.prima,
                        "dopo": x.dopo} for x in e.risorse],
           "stop": None if e.stop_risorsa_id is None and e.stop_oggetto_id is None else
           {"nome": nome(e.stop_risorsa_id or e.stop_oggetto_id), "risorsa_id": e.stop_risorsa_id,
            "sotto_pct": e.stop_pct, "oggetto_id": e.stop_oggetto_id, "grado": e.stop_grado},
           "caduta": None if not e.caduto else
           {"status_id": e.caduto_status_id, "status": nome(e.caduto_status_id) or None,
            "oggetto_id": e.caduto_oggetto_id, "oggetto": nome(e.caduto_oggetto_id) or None,
            "contro": f"{nome(persa.specie_id)} di livello {persa.livello}" if persa is not None else None},
           "prede": [{"specie_id": x.specie_id, "nome": nome(x.specie_id), "livello": x.livello,
                      "rarita": nome(x.rarita_id) or None, "finale": x.finale, "quante": x.quante, "exp_pct": x.exp_pct}
                     for x in e.prede],
           "bottino": [{"oggetto_id": x.oggetto_id, "nome": nome(x.oggetto_id), "quantita": x.quantita} for x in e.bottino],
           "scontro": {"id": s.id, "nome": s.name, "finito": s.closed_at is not None} if s is not None else None}
    if suo:
        out |= {"avvisi": list(e.avvisi), "progresso": _progresso(db, e)}
    return out


def _voci(db: Session, f: CAL.Finestra, lettore) -> list[dict]:
    """La fonte del calendario: i blocchi vissuti che toccano la finestra, secondo ciò che chi guarda ne sa."""
    out = []
    for e in db.scalars(select(RoutineEsito).where(RoutineEsito.inizio <= f.a, RoutineEsito.fine >= f.da)
                        .order_by(RoutineEsito.inizio, RoutineEsito.id)):
        g = _legge(db, lettore, e, f.adesso)
        if g < V.ESATTO:
            continue
        pg = db.get(Character, e.pg_id)
        v = CAL.voce(db, e.inizio, "routine", testo=f"{pg.name}: {e.nome}", stato="vissuta", fine=e.fine,
                     dato=("innesco", e.innesco_id) if e.innesco_id is not None else ("esito_routine", e.id),
                     entita=[{"tipo": "pg", "id": pg.id, "nome": pg.name}])
        v["chiave"] = f"esito_routine:{e.id}:{e.inizio}"  # un blocco vissuto in due salti dà due voci
        if g >= V.INTERO:
            v["esito"] = api(db, e, suo=R.e_suo(lettore, e.pg_id))
        out.append(v)
    return out


CAL.registra_fonte("esiti_routine", _voci)
