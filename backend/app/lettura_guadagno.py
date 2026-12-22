"""**Quanto vale una voce del guadagno per un portatore** (D610, D634; tappa 7 del motore economico, D613): le voci del
catalogo (app/voci_guadagno.py) sulle somme del registro (app/guadagno.py), contate dal suo presente (D561).

`valori` è il numero che le formule delle abilità leggono; `lettura` è la stessa cosa per chi guarda, con gli scambi da
cui viene. Sola lettura.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from . import catalogo, guadagno, memo, presenti, uso
from . import portatore as PT
from . import voci_guadagno as VG

def _da_ora(adesso: int, periodo_s: int | None) -> int | None:
    return None if periodo_s is None else adesso - periodo_s


def valori(db: Session, p: PT.Portatore) -> dict[int, float | None]:
    """**Quanto vale ogni voce per il portatore, adesso**: {id: valore}, vuoto se non è definita. Letto una volta per
    sessione finché nessuno scrive."""
    p = PT.corpo(p)

    def leggi() -> dict[int, float | None]:
        c, adesso = guadagno.conto(db, p.portatore_id), presenti.ora_di(db, p)
        return {d["id"]: VG.calcola(d["formula"], c.somme(_da_ora(adesso, d["periodo_s"]))) for d in VG.definizioni(db)}
    return memo.di_sessione(db, ("lettura_guadagno.valori", p.portatore_id), leggi)


def lettura(db: Session, p: PT.Portatore, *, limite: int = 100) -> dict:
    """**Il guadagno di un portatore, da leggere**: ogni voce con il valore, il periodo, le grandezze che la fanno e gli
    scambi da cui viene; poi il costo di ciò che ha. I `fatti` sono in ordine, dal più recente; ognuno dice in
    `voci` a quali voci conta. Oltre `limite`, `altri` dice quanti ne restano fuori: i valori li contano lo stesso."""
    p = PT.corpo(p)
    c, adesso = guadagno.conto(db, p.portatore_id), presenti.ora_di(db, p)
    voci, conta = [], {}
    for d in VG.definizioni(db):
        if d["archiviata"]:
            continue
        da_ora, lette = _da_ora(adesso, d["periodo_s"]), VG.usa(d["formula"])
        somme = c.somme(da_ora)
        suoi = [f for f in c.nel_periodo(da_ora) if f.fuori or any(g in f.grandezze for g in lette)]
        for f in suoi:
            conta.setdefault(id(f), []).append(d["id"])
        voci.append({**{k: d[k] for k in ("id", "nome", "descrizione", "formula_testo", "periodo_s", "abbozzo")},
                     "valore": VG.calcola(d["formula"], somme),
                     "grandezze": [{"chiave": g, "nome": VG.GRANDEZZE[g], "valore": float(somme[g])} for g in lette],
                     "fuori": sum(f.fuori for f in suoi)})
    con_qualcosa = [f for f in reversed(c.fatti) if f.grandezze or f.fuori]
    costi = guadagno.costi_di(db, p.portatore_id)
    return {"adesso": adesso, "voci": voci, "fatti": [
        {"scambio_id": f.scambio_id, "ora_gioco": f.ora, "fuori": f.fuori, "voci": conta.get(id(f), []),
         "movimenti": f.movimenti,
         "grandezze": [{"chiave": g, "nome": VG.GRANDEZZE[g], "valore": float(f.grandezze[g])} for g in VG.GRANDEZZE
                       if g in f.grandezze]} for f in con_qualcosa[:limite]],
        "altri": max(0, len(con_qualcosa) - limite),
        "costi": sorted(({"oggetto_id": oid, "nome": catalogo.nome(db, oid) or "", "copie": x.copie,
                          "medio": float(x.medio) if x.medio is not None else None, "ignote": x.ignote}
                         for oid, x in costi.items()), key=lambda r: catalogo.norm(r["nome"]))}


# chi usa un'abilità sta sotto il registro: riceve il lettore, senza importarlo
uso.registra_guadagno(valori)
