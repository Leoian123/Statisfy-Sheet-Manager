"""**Gli scenari delle istantanee** (D561-T; studio del tempo asincrono §9.4): situazioni vere di gioco, giocate avanti
e indietro nel tempo, che misurano quanta informazione si perde leggendo un PNG al presente di chi è indietro.

Ogni scenario si gioca due volte, su due copie dello stesso DB appena seminato:
- **in ordine di gioco**, come lo giocano i giocatori, ognuno al suo presente: chi è avanti fa vivere i PNG oltre;
- **in ordine di tempo**, come se tutti avessero giocato insieme: il riferimento.
A ogni controllo un PG legge un PNG al suo presente T. Si confrontano col riferimento tre letture:
- **oggi**: ciò che il programma mostrava prima del seme (il PNG vero, già vissuto oltre T da chi è avanti);
- **seme, subito**: `tempo.leggi_a` al momento del controllo;
- **seme, alla fine**: `tempo.leggi_a` alla fine dello scenario, quando tutti sono andati avanti.
La perdita è ciò che una lettura dice di diverso dal riferimento, campo per campo.

Uso (da `backend/`, sempre con una cartella fuori da `backend/`, mai il DB vero):

    .venv\\Scripts\\python -m scripts.istantanee_scenari gioca --cartella C:\\…\\scenari
    .venv\\Scripts\\python -m scripts.istantanee_scenari leggi --db C:\\…\\scenari\\teodoro.db --png "Fra' Teodoro" --ore 1.5
    .venv\\Scripts\\python -m scripts.istantanee_scenari linea --db C:\\…\\scenari\\teodoro.db --png "Fra' Teodoro"

`gioca` lascia nella cartella un DB per scenario (com'è alla fine del gioco) e `rapporto.md`. `leggi` legge un PNG a
un'ora (in ore dall'inizio dello scenario): avanti e indietro a piacere. `linea` lo legge a ogni mezz'ora fra la
frontiera e la sua marca.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
H = 3600
MIN = 60


def _fuori_da_backend(p: Path) -> Path:
    p = p.resolve()
    if p == BACKEND or BACKEND in p.parents:
        sys.exit(f"{p} sta dentro backend/: gli scenari scrivono solo fuori (il DB vero è backend/statisfy.db).")
    return p


def _usa_db(file: Path) -> None:
    """Punta l'app sul file: va fatto prima di importare app.db."""
    os.environ["STATISFY_DB_URL"] = f"sqlite:///{file.as_posix()}"
    sys.path.insert(0, str(BACKEND))


# ---------------------------------------------------------------- gli scenari

# Un passo: (tipo, …). Chi agisce lo fa al suo presente; il Master all'ora del mondo.
#   ("vive", pg, secondi)             il PG vive del tempo (riposo): il suo presente avanza
#   ("legge", pg, png)                il PG guarda il PNG e salva (una scheda aperta in un'azione: il tempo pigro scrive)
#   ("ferisce", pg, png, hp)          il PG toglie hp al PNG
#   ("status", pg, png, nome, secondi, valore)  il PG mette uno status al PNG
#   ("master_hp", png, hp)            il Master scrive gli HP del PNG, all'ora del mondo
#   ("controlla", pg, png, etichetta) il PG legge il PNG al suo presente: si misura
SCENARI: list[dict] = [
    {"chiave": "allineati", "titolo": "Nessuno diverge",
     "storia": "Tutti i PG vivono insieme lo stesso tempo e guardano Teodoro: è il tavolo di oggi.",
     "atteso": "nessuna perdita e nessuna copia: con i presenti uguali il seme non c'è",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 5},
     "passi": [("vive", 1, 30 * MIN), ("vive", 2, 30 * MIN), ("vive", 3, 30 * MIN), ("vive", 4, 30 * MIN),
               ("vive", 5, 30 * MIN), ("vive", 6, 30 * MIN),
               ("legge", 1, "Fra' Teodoro"), ("controlla", 2, "Fra' Teodoro", "Eric a +30m")]},
    {"chiave": "teodoro", "titolo": "Teodoro colpito da chi è avanti",
     "storia": "Kelvin vive quattro ore e colpisce Teodoro. Eric, a un'ora, va da lui: deve trovarlo com'era.",
     "atteso": "nessuna perdita col seme; oggi Eric vede la ferita del futuro",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 5},
     "passi": [("vive", 1, 4 * H), ("ferisce", 1, "Fra' Teodoro", 30),
               ("vive", 2, 1 * H), ("controlla", 2, "Fra' Teodoro", "Eric a +1h"),
               ("vive", 3, 20 * MIN), ("controlla", 3, "Fra' Teodoro", "Corax a +20m")]},
    {"chiave": "veleno", "titolo": "Un veleno che scorre",
     "storia": "Kelvin avvelena Teodoro dopo un'ora e va avanti di sei. Eric lo guarda a due ore, Corax a mezz'ora.",
     "atteso": "nessuna perdita col seme: il veleno scorre nella copia come nel riferimento",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 40},
     "passi": [("vive", 1, 1 * H), ("status", 1, "Fra' Teodoro", "Veleno", 3 * H, 2),
               ("vive", 1, 6 * H), ("legge", 1, "Fra' Teodoro"),
               ("vive", 2, 2 * H), ("controlla", 2, "Fra' Teodoro", "Eric a +2h (veleno da 1h)"),
               ("vive", 3, 30 * MIN), ("controlla", 3, "Fra' Teodoro", "Corax a +30m (prima del veleno)")]},
    {"chiave": "a_pezzi", "titolo": "Avanti e indietro, a pezzi",
     "storia": "Kelvin guarda Teodoro ogni venti minuti mentre va avanti; Eric e Corax lo guardano a ore sfalsate, "
               "dietro di lui.",
     "atteso": "una perdita piccola possibile: il tempo pigro a pezzi arrotonda a ogni scatto (domanda 2)",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 1},
     "passi": [("vive", 1, 20 * MIN), ("legge", 1, "Fra' Teodoro"), ("vive", 1, 20 * MIN), ("legge", 1, "Fra' Teodoro"),
               ("vive", 1, 20 * MIN), ("legge", 1, "Fra' Teodoro"), ("vive", 1, 20 * MIN), ("legge", 1, "Fra' Teodoro"),
               ("vive", 2, 7 * MIN), ("controlla", 2, "Fra' Teodoro", "Eric a +7m"),
               ("vive", 2, 31 * MIN), ("controlla", 2, "Fra' Teodoro", "Eric a +38m"),
               ("vive", 3, 59 * MIN), ("controlla", 3, "Fra' Teodoro", "Corax a +59m"),
               ("vive", 2, 30 * MIN), ("controlla", 2, "Fra' Teodoro", "Eric a +68m")]},
    {"chiave": "tre_colpi", "titolo": "Tre colpi, tre copie",
     "storia": "Kelvin colpisce Teodoro a una, due e tre ore, e lo sanguina alla seconda. Eric lo guarda a mezz'ora, "
               "un'ora e mezza e due ore e mezza: ogni volta fra due colpi.",
     "atteso": "nessuna perdita col seme: ogni controllo cade nella sua copia",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 80},
     "passi": [("vive", 1, 1 * H), ("ferisce", 1, "Fra' Teodoro", 10),
               ("vive", 1, 1 * H), ("ferisce", 1, "Fra' Teodoro", 10),
               ("status", 1, "Fra' Teodoro", "Sanguinamento", 2 * H, 1),
               ("vive", 1, 1 * H), ("ferisce", 1, "Fra' Teodoro", 10),
               ("vive", 2, 30 * MIN), ("controlla", 2, "Fra' Teodoro", "Eric a +30m"),
               ("vive", 2, 1 * H), ("controlla", 2, "Fra' Teodoro", "Eric a +1h30m"),
               ("vive", 2, 1 * H), ("controlla", 2, "Fra' Teodoro", "Eric a +2h30m")]},
    {"chiave": "contatto", "titolo": "Chi è indietro colpisce (contatto)",
     "storia": "Kelvin colpisce Teodoro a quattro ore. Eric, a un'ora, lo colpisce anche lui. Corax lo guarda a due.",
     "atteso": "perdita voluta: il colpo di Eric va sul Teodoro vero e la copia non lo vede; lo decide il Master (D473)",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 60},
     "passi": [("vive", 1, 4 * H), ("ferisce", 1, "Fra' Teodoro", 10),
               ("vive", 2, 1 * H), ("ferisce", 2, "Fra' Teodoro", 25),
               ("vive", 3, 2 * H), ("controlla", 3, "Fra' Teodoro", "Corax a +2h")]},
    {"chiave": "master", "titolo": "Il Master corregge all'ora del mondo",
     "storia": "Kelvin guarda Teodoro a tre ore. Poi il Master, all'ora del mondo (l'inizio), gli rimette 50 HP. Eric "
               "lo guarda a un'ora.",
     "atteso": "perdita voluta: la correzione vale sul Teodoro vero, non sulla copia di chi è indietro",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 3},
     "passi": [("vive", 1, 3 * H), ("legge", 1, "Fra' Teodoro"), ("master_hp", "Fra' Teodoro", 50),
               ("vive", 2, 1 * H), ("controlla", 2, "Fra' Teodoro", "Eric a +1h")]},
    {"chiave": "due_png", "titolo": "Due PNG, tre presenti",
     "storia": "Kelvin ferisce Orsino a cinque ore e avvelena Teodoro a due. Eric è a tre ore, Corax a un'ora: "
               "ognuno li guarda entrambi.",
     "atteso": "nessuna perdita col seme, per ogni PNG e per ogni presente",
     "png": ["Fra' Teodoro", "Capitano Orsino"], "hp": {"Fra' Teodoro": 30, "Capitano Orsino": 20},
     "passi": [("vive", 1, 2 * H), ("status", 1, "Fra' Teodoro", "Veleno", 20 * MIN, 1),
               ("vive", 1, 3 * H), ("ferisce", 1, "Capitano Orsino", 15),
               ("vive", 2, 3 * H), ("controlla", 2, "Fra' Teodoro", "Eric a +3h, Teodoro"),
               ("controlla", 2, "Capitano Orsino", "Eric a +3h, Orsino"),
               ("vive", 3, 1 * H), ("controlla", 3, "Fra' Teodoro", "Corax a +1h, Teodoro"),
               ("controlla", 3, "Capitano Orsino", "Corax a +1h, Orsino")]},
    {"chiave": "raggiunti", "titolo": "Tutti raggiungono chi era avanti",
     "storia": "Kelvin colpisce Teodoro a due ore. Poi tutti arrivano a tre ore e lo guardano: la frontiera lo ha "
               "superato.",
     "atteso": "nessuna perdita, lettura del Teodoro vero; le copie restano (la domanda 16 è aperta) e si contano",
     "png": ["Fra' Teodoro"], "hp": {"Fra' Teodoro": 20},
     "passi": [("vive", 1, 2 * H), ("ferisce", 1, "Fra' Teodoro", 5),
               *[("vive", pg, 3 * H) for pg in (2, 3, 4, 5, 6)], ("vive", 1, 1 * H),
               ("controlla", 2, "Fra' Teodoro", "Eric a +3h")]},
]


# ---------------------------------------------------------------- il gioco

def _png(db, nome):
    from sqlalchemy import select
    from app.models import Npc
    n = db.scalar(select(Npc).where(Npc.name == nome))
    if n is None:
        sys.exit(f"Nel seme non c'è il PNG «{nome}».")
    return n


def _prepara(sc: dict) -> int:
    """Gli HP di partenza dei PNG dello scenario, all'ora di adesso; ritorna l'ora d'inizio."""
    from app import risorse, tempo
    from app.db import SessionLocal
    from app.serialize import bearer_input
    with SessionLocal() as db:
        for nome, hp in sc["hp"].items():
            n = _png(db, nome)
            risorse.scrivi(n, {"hp": hp}, bearer_input(n))
            tempo.ha_vissuto(db, [n])
        t0 = tempo.ora_di_gioco(db)
        db.commit()
    return t0


def _ora_del_passo(db, passo) -> int:
    from app import presenti, tempo
    if passo[0] == "master_hp":
        return tempo.ora_di_gioco(db)
    return presenti.presente_di_id(db, passo[1])


def _esegui(passo, riferimento: bool, controlli: list, t0: int) -> int:
    """Esegue un passo e salva. Ritorna l'ora a cui è avvenuto. Un controllo legge e non salva."""
    from app import guadagno, istantanee, presenti, risorse, tempo  # noqa: F401 (`guadagno` si registra nel registro)
    from app import status as ST
    from app import status_istanze as SI
    from app.db import SessionLocal
    from app.models import Character
    from app.serialize import bearer_input, resources_of
    with SessionLocal() as db:
        ora = _ora_del_passo(db, passo)
        tipo = passo[0]
        if tipo == "vive":
            tempo.avanza_tempo(db, [db.get(Character, passo[1])], passo[2], risorse.contesto_riposo(db)["id"])
        elif tipo == "master_hp":
            n = _png(db, passo[1])
            risorse.scrivi(n, {"hp": passo[2]}, bearer_input(n))
        elif tipo == "controlla":
            pg, n = db.get(Character, passo[1]), _png(db, passo[2])
            c = {"etichetta": passo[3], "png": passo[2], "ora": ora - t0}
            tempo.leggi_al(db, ora)
            if riferimento:
                bearer_input(n)
                c["rif"] = istantanee.fotografa(db, n)
            else:
                c["subito"] = tempo.leggi_a(db, n, ora)
                tempo.leggi_al(db, ora)
                bearer_input(n)  # oggi: il PNG vero, letto come lo legge il gesto
                c["oggi"] = istantanee.fotografa(db, n)
            controlli.append(c)
            db.rollback()
            return ora
        else:
            pg, n = db.get(Character, passo[1]), _png(db, passo[2])
            tempo.leggi_al(db, ora)
            ri = bearer_input(n)
            if tipo == "ferisce":
                risorse.scrivi(n, {"hp": max(0.0, resources_of(ri)["hp"] - passo[3])}, ri)
            elif tipo == "status":
                sid = next(d["id"] for d in ST.definizioni(db) if d["nome"] == passo[3])
                SI.applica(db, n, sid, durata_s=passo[4], valore=passo[5], veicolo="mano")
            presenti.tocca(db, pg, [n], modo=presenti.TOCCO if tipo != "legge" else presenti.LETTURA)
        db.commit()
        return ora


def _copia_db(da: Path, a: Path) -> None:
    from app.db import engine
    engine.dispose()
    with closing(sqlite3.connect(da)) as src, closing(sqlite3.connect(a)) as dst:
        src.backup(dst)
    engine.dispose()


def _vista(stato: dict, nomi: dict) -> dict:
    """Lo stato in campi confrontabili: {campo: valore}."""
    t = stato["tabelle"]
    v: dict = {}
    for r in t["pg_risorsa"]:
        v[f"risorsa {nomi.get(r['risorsa_id'], r['risorsa_id'])}"] = r["attuale"]
    conta: dict = {}
    for r in t["status_istanza"]:
        nome = nomi.get(r["status_id"], r["status_id"])
        conta[nome] = conta.get(nome, 0) + 1
        k = f"status {nome}" + (f" #{conta[nome]}" if conta[nome] > 1 else "")
        v[k + " durata"] = r["durata_s"]
        v[k + " stack"] = r["stack"]
        v[k + " valore"] = r["valore"]
    for r in t["ricarica"]:
        v[f"ricarica {r['abilita_id']}"] = r["secondi"]
    for r in t["oggetto_istanza"]:
        v[f"oggetto {r['oggetto_id']} #{r['id']}"] = (r["quantita"], r.get("durabilita"), r["cariche_spese"])  # la colonna c'è solo prima della 0178
    for k, x in stato["entita"].items():
        v[f"entità {k}"] = json.dumps(x, sort_keys=True)
    return v


def _diff(rif: dict, letto: dict) -> list[tuple]:
    out = []
    for k in sorted(set(rif) | set(letto)):
        a, b = rif.get(k, "—"), letto.get(k, "—")
        if isinstance(a, float) and isinstance(b, float) and abs(a - b) < 1e-6:
            continue
        if a != b:
            out.append((k, a, b))
    return out


def _nomi() -> dict:
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Voce
    with SessionLocal() as db:
        return {i: n for i, n in db.execute(select(Voce.id, Voce.nome))}


def gioca(cartella: Path, solo: list[str] | None) -> int:
    cartella = _fuori_da_backend(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    base, lavoro = cartella / "base.db", cartella / "lavoro.db"
    _usa_db(lavoro)
    from app.seed import reset
    from app.db import SessionLocal
    from app.models import Istantanea
    from app import istantanee, tempo
    from sqlalchemy import func, select
    print("Seme del DB di prova…")
    reset()
    _copia_db(lavoro, base)
    nomi = _nomi()
    righe_md = ["# Istantanee: la perdita d'informazione, scenario per scenario", "",
                "Generato da `python -m scripts.istantanee_scenari gioca`. Ore dall'inizio dello scenario. "
                "«oggi» = senza il seme; «seme» = `tempo.leggi_a`.", ""]
    totali = {"campi": 0, "oggi": 0, "subito": 0, "fine": 0}
    esito = 0
    for sc in SCENARI:
        if solo and sc["chiave"] not in solo:
            continue
        # in ordine di gioco
        _copia_db(base, lavoro)
        t0 = _prepara(sc)
        ore = []
        ctrl_gioco: list = []
        for passo in sc["passi"]:
            ore.append(_esegui(passo, False, ctrl_gioco, t0))
        # le letture alla fine, quando tutti sono andati avanti
        with SessionLocal() as db:
            for c in ctrl_gioco:
                c["fine"] = tempo.leggi_a(db, _png(db, c["png"]), c["ora"] + t0)
            copie = db.scalar(select(func.count(Istantanea.id)))
            marche = {nome: tempo._riga(db, _png(db, nome)).ora - t0 for nome in sc["png"]}
            fr = istantanee.frontiera(db) - t0
        _copia_db(lavoro, cartella / f"{sc['chiave']}.db")
        # in ordine di tempo: il riferimento
        ctrl_rif: list = []
        _copia_db(base, lavoro)
        _prepara(sc)
        ordine = sorted(range(len(sc["passi"])), key=lambda i: (ore[i], i))
        for i in ordine:
            _esegui(sc["passi"][i], True, ctrl_rif, t0)
        rif = {c["etichetta"]: c["rif"] for c in ctrl_rif}
        righe_md += [f"## {sc['titolo']} (`{sc['chiave']}.db`)", "", sc["storia"], "",
                     f"Atteso: {sc['atteso']}.", "",
                     f"Copie nate: **{copie}**. Frontiera alla fine: +{fr / H:g}h. Marche: "
                     + ", ".join(f"{k} +{v / H:g}h" for k, v in marche.items()) + ".", "",
                     "| Controllo | Fonte | Campi | Oggi | Seme, subito | Seme, alla fine |", "|---|---|---|---|---|---|"]
        dettagli = []
        print(f"\n== {sc['titolo']} — copie {copie}")
        for c in ctrl_gioco:
            r = _vista(rif[c["etichetta"]], nomi)
            d_oggi = _diff(r, _vista(c["oggi"], nomi))
            d_sub = _diff(r, _vista(c["subito"]["stato"], nomi))
            d_fine = _diff(r, _vista(c["fine"]["stato"], nomi))
            totali["campi"] += len(r)
            totali["oggi"] += len(d_oggi)
            totali["subito"] += len(d_sub)
            totali["fine"] += len(d_fine)
            fonte = c["fine"]["fonte"]
            righe_md.append(f"| {c['etichetta']} | {fonte} | {len(r)} | {len(d_oggi)} | {len(d_sub)} | {len(d_fine)} |")
            print(f"  {c['etichetta']:<34} fonte {fonte:<5} perdite: oggi {len(d_oggi)}, seme subito {len(d_sub)}, "
                  f"seme alla fine {len(d_fine)} (su {len(r)} campi)")
            for nome, dd in (("seme, alla fine", d_fine), ("oggi", d_oggi)):
                for k, a, b in dd:
                    dettagli.append(f"- {c['etichetta']}, {nome}: **{k}** riferimento `{a}`, letto `{b}`")
            if sc["chiave"] == "allineati" and (d_fine or copie):
                esito = 1
        righe_md += ["", *(dettagli or ["Nessuna differenza."]), ""]
    righe_md += ["## Totale", "",
                 f"Campi confrontati: {totali['campi']}. Diversi dal riferimento: oggi {totali['oggi']}, "
                 f"seme subito {totali['subito']}, seme alla fine {totali['fine']}.", ""]
    (cartella / "rapporto.md").write_text("\n".join(righe_md), encoding="utf-8")
    from app.db import engine
    engine.dispose()
    for f in (base, lavoro):
        f.unlink(missing_ok=True)
    print(f"\nTotale campi {totali['campi']}: oggi {totali['oggi']} diversi, seme subito {totali['subito']}, "
          f"seme alla fine {totali['fine']}.\nRapporto: {cartella / 'rapporto.md'}")
    return esito


# ---------------------------------------------------------------- avanti e indietro su un DB di scenario

def _apri(db_file: Path):
    db_file = _fuori_da_backend(db_file)
    if not db_file.exists():
        sys.exit(f"Non c'è {db_file}: prima `gioca`.")
    _usa_db(db_file)


def _inizio(db) -> int:
    """L'ora d'inizio dello scenario: la prima marca nota (il più indietro fra i presenti e le copie)."""
    from sqlalchemy import func, select
    from app.models import Istantanea, TempoVissuto
    return min(x for x in (db.scalar(select(func.min(TempoVissuto.ora)).where(TempoVissuto.pg_id.is_not(None))),
                           db.scalar(select(func.min(Istantanea.da)))) if x is not None)


def leggi(db_file: Path, png: str, ore: float) -> None:
    _apri(db_file)
    from app import tempo
    from app.db import SessionLocal
    with SessionLocal() as db:
        t0 = _inizio(db)
        n = _png(db, png)
        r = tempo.leggi_a(db, n, t0 + round(ore * H))
        print(f"{png} a +{ore:g}h — fonte {r['fonte']}"
              + (f" (copia da +{(r['da'] - t0) / H:g}h a +{(r['a'] - t0) / H:g}h)" if r["da"] is not None else ""))
        for k, v in _vista(r["stato"], _nomi()).items():
            print(f"  {k}: {v}")


def linea(db_file: Path, png: str, passo_ore: float) -> None:
    _apri(db_file)
    from app import istantanee, tempo
    from app.db import SessionLocal
    with SessionLocal() as db:
        t0 = _inizio(db)
        n = _png(db, png)
        nomi = _nomi()
        marca = tempo._riga(db, n).ora
        print(f"{png}: marca +{(marca - t0) / H:g}h, frontiera +{(istantanee.frontiera(db) - t0) / H:g}h, copie: "
              + ", ".join(f"[+{(c.da - t0) / H:g}h, +{(c.a - t0) / H:g}h)" for c in istantanee.di(db, n.portatore_id)))
        t = t0
        while t <= marca + round(passo_ore * H):
            r = tempo.leggi_a(db, n, t)
            v = _vista(r["stato"], nomi)
            hp = v.get("risorsa Vita", next((x for k, x in v.items() if k.startswith("risorsa")), None))
            st = sorted({k.split(" durata")[0][7:] for k in v if k.startswith("status") and k.endswith("durata")})
            print(f"  +{(t - t0) / H:>5.2f}h  {r['fonte']:<5}  Vita {hp}  status: {', '.join(st) or '—'}")
            t += round(passo_ore * H)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gioca", help="gioca gli scenari e scrive il rapporto")
    g.add_argument("--cartella", type=Path, required=True)
    g.add_argument("--solo", nargs="*")
    lg = sub.add_parser("leggi", help="legge un PNG a un'ora")
    lg.add_argument("--db", type=Path, required=True)
    lg.add_argument("--png", required=True)
    lg.add_argument("--ore", type=float, required=True)
    li = sub.add_parser("linea", help="legge un PNG lungo il tempo")
    li.add_argument("--db", type=Path, required=True)
    li.add_argument("--png", required=True)
    li.add_argument("--passo", type=float, default=0.5)
    a = ap.parse_args(argv)
    if a.cmd == "gioca":
        return gioca(a.cartella, a.solo)
    if a.cmd == "leggi":
        leggi(a.db, a.png, a.ore)
    else:
        linea(a.db, a.png, a.passo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
