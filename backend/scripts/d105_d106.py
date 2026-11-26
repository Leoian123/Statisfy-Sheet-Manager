"""Gli elenchi di migrazione di D105 e D106 (docs/migrazione/D105_D106.md). **Solo lettura: non converte nulla.**

    python -m scripts.d105_d106 --db <copia del database> [--json]

`--db` è obbligatorio (un file SQLite o un URL): lo script non sceglie mai da solo quale database leggere, e un file
SQLite lo apre in sola lettura. Va eseguito su una **copia** del database, già portata all'ultima revisione.

Elenca all'autore, che decide:

1. **Le specializzazioni che portano bonus a statistiche, massimi di risorsa o difese (D105)**, o gli usi per ricarica
   di un'abilità che non sta sotto il loro nodo. Per ognuna propone la **passiva generale** equivalente: un nome e
   le righe di modificatore da darle. Finché l'autore non decide quelle righe restano dove sono, e tacciono.
2. **Le specializzazioni con effetti che scattano fuori dalle azioni del personaggio (D106)**: quando è colpito, a
   inizio o fine turno, sotto una soglia di vita, alla morte, «sempre», oppure agganciati all'attacco base. Per ogni
   effetto propone la forma corretta: *passiva generale*, oppure *effetto dello status creato dall'abilità* (in quel
   caso l'effetto vale già finché lo status dura, senza cambiare nulla).

Che cosa è ammesso non lo decide questo script: lo chiede alle stesse funzioni dell'applicazione
(`modificatori.non_ammesso`, `calcolo.ammesso_su_specializzazione`).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping

from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

TABELLE = ("particolarita", "modificatore", "pg_abilita", "abilita", "voce")

# D106: gli eventi di una meccanica che scattano fuori dalle azioni di chi possiede la passiva
FUORI_DALLE_AZIONI = {
    "passivo": "sempre",
    "quando_colpito": "quando il personaggio viene colpito",
    "inizio_turno": "a inizio turno",
    "fine_turno": "a fine turno",
    "soglia_hp": "quando la vita scende sotto una soglia",
    "muore": "quando il personaggio muore",
    "morte_alleato": "quando muore un alleato",
    "azione_nemica": "quando un nemico agisce",
}
SEMPRE = "passivo"
ETICHETTA_ATTACCO = "arma"      # l'etichetta dell'attacco base (engine.basic_attack)
# Le azioni di una meccanica che lasciano qualcosa che dura: uno status addosso a qualcuno
CREA_STATUS = ("status_applica", "scudo", "stat_mod", "riflesso", "salvavita", "legame", "trasforma")
DURA = ("mantenuto", "turni")

PASSIVA_GENERALE = "passiva generale"
EFFETTO_DELLO_STATUS = "effetto dello status creato dall'abilità"


def _romano(n: int) -> str:
    out = ""
    for v, s in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def _effetti(mech: Mapping | None) -> Iterable[tuple[str, Mapping]]:
    """Ogni effetto di ciò che una particolarità aggiunge, con da dove viene: (posto, effetto)."""
    def giu(effs, posto):
        for e in effs or []:
            if isinstance(e, Mapping):
                yield posto, e
                yield from giu(e.get("figli"), posto)
    mech = mech or {}
    yield from giu(mech.get("effetti"), "effetto")
    yield from giu([i.get("effetto") for i in mech.get("interazioni") or [] if isinstance(i, Mapping)], "combo")


def _crea_qualcosa_che_dura(mech: Mapping | None) -> bool:
    """L'abilità del nodo lascia qualcosa che dura (uno status, un effetto mantenuto)? Se sì, una specializzazione
    può valere fuori dalle azioni **finché quello dura** (D106)."""
    if not mech:
        return False
    if ((mech.get("durata") or {}).get("tipo")) in DURA:
        return True

    def giu(effs) -> bool:
        return any(isinstance(e, Mapping) and (((e.get("azione") or {}).get("op")) in CREA_STATUS or giu(e.get("figli")))
                   for e in effs or [])
    return giu(mech.get("effetti")) or giu([i.get("effetto") for i in mech.get("interazioni") or [] if isinstance(i, Mapping)])


def _nome_passiva(abilita: str, ciclo: int, portatore: str, usati: set[str]) -> str:
    """Il nome proposto per la passiva generale: l'autore lo rivede. Diverso per ogni proposta."""
    nome = f"Maestria di {abilita}" + (f" {_romano(ciclo)}" if ciclo > 1 else "")
    if nome in usati:
        nome = f"{nome} ({portatore})"
    n, base = 2, nome
    while nome in usati:
        nome, n = f"{base} {n}", n + 1
    usati.add(nome)
    return nome


def elenca(db: Session) -> dict[str, Any]:
    """I due elenchi, letti dal database com'è: {specializzazioni (quante ce ne sono), bonus_alla_scheda [...],
    fuori_dalle_azioni [...]}. Non scrive nulla."""
    from app import abilita as AB
    from app import modificatori as MOD
    from app import pg_abilita as PA
    from app import status as ST
    from app.models import Particolarita, PgAbilita, Voce

    mancanti = [t for t in TABELLE if t not in inspect(db.get_bind()).get_table_names()]
    if mancanti:
        return {"specializzazioni": 0, "bonus_alla_scheda": [], "fuori_dalle_azioni": [],
                "avviso": "Il database non ha ancora le tabelle delle abilità (" + ", ".join(mancanti)
                          + "): non può avere specializzazioni. Portalo all'ultima revisione prima di leggerlo."}
    parti = list(db.scalars(select(Particolarita).where(Particolarita.tipo == "specializzazione").order_by(Particolarita.id)))
    out: dict[str, Any] = {"specializzazioni": len(parti), "bonus_alla_scheda": [], "fuori_dalle_azioni": []}
    if not parti:
        return out
    righe = MOD.di_particolarita(db, [p.id for p in parti])
    tab = ST.per_scontro(db)
    # i nomi delle abilità che il catalogo ha già: una proposta non ne ripete nessuno
    usati: set[str] = set(db.scalars(select(Voce.nome).where(Voce.tipo == "abilita")))
    for part in parti:
        istanza = db.get(PgAbilita, part.istanza_id)
        definizione = AB.per_id(db, istanza.abilita_id)
        portatore = PA.portatore_di(db, istanza)
        chi = {"particolarita_id": part.id, "istanza_id": istanza.id, "abilita_id": istanza.abilita_id,
               "abilita": definizione.voce.nome, "ciclo": part.ciclo,
               "portatore": getattr(portatore, "name", None) or "?",
               "portatore_tipo": "pg" if istanza.pg_id is not None else "png",
               "portatore_id": istanza.pg_id if istanza.pg_id is not None else istanza.npc_id}
        # ---- D105: i bonus che una specializzazione non può portare
        vietate = [m for m in righe.get(part.id, []) if m.get("non_ammesso")]
        if vietate:
            alla_scheda = [m for m in vietate if m["bersaglio_tipo"] != MOD.USI_RICARICA]
            out["bonus_alla_scheda"].append({
                **chi,
                "righe": [{"modificatore_id": m["id"], "testo": m["testo"], "motivo": m["non_ammesso"]} for m in vietate],
                "proposta": {
                    "forma": PASSIVA_GENERALE,
                    "nome": _nome_passiva(chi["abilita"], part.ciclo, chi["portatore"], usati),
                    "descrizione": f"Passiva generale nata dalla specializzazione del ciclo {part.ciclo} di «{chi['abilita']}»: "
                                   "sempre attiva, da concedere al personaggio.",
                    "modificatori": [{k: m[k] for k in ("bersaglio_tipo", "statistica_id", "risorsa_id", "derivata",
                                                        "parametro", "abilita_id", "tipo", "valore")} for m in vietate],
                    "testo": " · ".join(m["testo"] for m in vietate),
                    "nota": None if len(alla_scheda) == len(vietate) else
                    "Gli usi per ricarica di un'abilità fuori dal nodo valgono anche da uno status, se devono durare "
                    "solo per un tempo."}})
        # ---- D106: gli effetti che scattano fuori dalle azioni del personaggio
        dura = _crea_qualcosa_che_dura(definizione.mech)
        trovati = []
        for posto, e in _effetti(part.mech):
            evento = (e.get("trigger") or {}).get("evento") or "al_lancio"
            citata = str((e.get("trigger") or {}).get("abilita") or "")
            sull_attacco = evento == "dopo_abilita" and citata.strip().lstrip("#").casefold() in (AB.RIF_ATTACCO, ETICHETTA_ATTACCO)
            if evento not in FUORI_DALLE_AZIONI and not sull_attacco:
                continue
            trovati.append(_proposta(tab, e, "sull'attacco base" if sull_attacco else FUORI_DALLE_AZIONI[evento],
                                     sempre=evento == SEMPRE or sull_attacco, dura=dura, abilita=chi["abilita"]))
        for r in part.mech.get("rider") or []:
            if isinstance(r, Mapping) and str(r.get("etichetta") or "").strip().lstrip("#").casefold() == ETICHETTA_ATTACCO:
                trovati.append(_proposta(tab, r.get("effetto"), "sull'attacco base", sempre=True, dura=dura,
                                         abilita=chi["abilita"], grado=r.get("grado")))
        if trovati:
            out["fuori_dalle_azioni"].append({**chi, "abilita_crea_qualcosa_che_dura": dura, "effetti": trovati})
    return out


def _proposta(tab: Mapping, effetto: Mapping | None, quando: str, *, sempre: bool, dura: bool, abilita: str,
              grado: Any = None) -> dict:
    """Un effetto che scatta fuori dalle azioni, con la forma proposta (D106)."""
    from app import abilita as AB
    testo = ""
    if effetto:
        testo = AB.descrivi(tab, {"v": 1, "tipo": "passiva", "effetti": [dict(effetto)]}) or ""
    if not testo and grado:
        testo = f"{'+' if grado > 0 else ''}{grado} al grado"
    if sempre:
        forma, perche = PASSIVA_GENERALE, ("L'attacco base non usa nessun nodo: riceve solo le passive generali."
                                           if quando == "sull'attacco base" else
                                           "Un effetto sempre attivo non è di nessuna azione: è del personaggio.")
    elif dura:
        forma, perche = EFFETTO_DELLO_STATUS, (
            f"«{abilita}» lascia qualcosa che dura: l'effetto vale già finché dura, senza cambiare nulla. Se deve "
            f"valere sempre, anche senza usare «{abilita}», diventa una passiva generale.")
    else:
        forma, perche = PASSIVA_GENERALE, (
            f"«{abilita}» non lascia nulla che duri: così com'è l'effetto non scatterebbe mai. Diventa una passiva "
            f"generale, oppure «{abilita}» applica uno status che lo porta.")
    return {"quando": quando, "testo": testo, "forma": forma, "perche": perche}


def racconta(esito: Mapping) -> str:
    """Gli elenchi da leggere."""
    r = ["Elenchi di migrazione D105 e D106 (sola lettura: nulla è stato cambiato)", ""]
    if esito.get("avviso"):
        r += [esito["avviso"], ""]
    r.append(f"Specializzazioni nel database: {esito['specializzazioni']}")
    r += ["", "1. Specializzazioni con bonus a statistiche, massimi o difese (D105)"]
    if not esito["bonus_alla_scheda"]:
        r.append("   Nessuna.")
    for x in esito["bonus_alla_scheda"]:
        r.append(f"   - {x['portatore']} · «{x['abilita']}», specializzazione del ciclo {x['ciclo']} (id {x['particolarita_id']})")
        for m in x["righe"]:
            r.append(f"       {m['testo']}: {m['motivo']}")
        p = x["proposta"]
        r.append(f"       Proposta: {p['forma']} «{p['nome']}» con {p['testo']}.")
        if p.get("nota"):
            r.append(f"       {p['nota']}")
    r += ["", "2. Specializzazioni con effetti che scattano fuori dalle azioni del personaggio (D106)"]
    if not esito["fuori_dalle_azioni"]:
        r.append("   Nessuna.")
    for x in esito["fuori_dalle_azioni"]:
        r.append(f"   - {x['portatore']} · «{x['abilita']}», specializzazione del ciclo {x['ciclo']} (id {x['particolarita_id']})")
        for e in x["effetti"]:
            r.append(f"       {e['quando']}: {e['testo'] or 'effetto'}")
            r.append(f"       Proposta: {e['forma']}. {e['perche']}")
    r += ["", "Decide l'autore: il programma non converte nulla da solo."]
    return "\n".join(r)


def _url(db: str) -> str:
    """L'URL da aprire. Un file SQLite si apre **in sola lettura**: lo script non può scrivere nemmeno per errore."""
    if "://" in db:
        if not db.startswith("sqlite:///"):
            return db
        db = db[len("sqlite:///"):]
    percorso = Path(db).resolve()
    if not percorso.is_file():
        raise SystemExit(f"Il database «{percorso}» non esiste.")
    return f"sqlite:///file:{percorso.as_posix()}?mode=ro&uri=true"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scripts.d105_d106", description="Elenchi di migrazione D105 e D106 (sola lettura).")
    ap.add_argument("--db", required=True, help="la copia del database da leggere: un file SQLite o un URL")
    ap.add_argument("--json", action="store_true", help="stampa gli elenchi in JSON")
    args = ap.parse_args(argv)
    eng = create_engine(_url(args.db))
    try:
        with Session(eng) as db:
            esito = elenca(db)
            db.rollback()
    finally:
        eng.dispose()
    testo = json.dumps(esito, ensure_ascii=False, indent=2) if args.json else racconta(esito)
    sys.stdout.buffer.write((testo + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
