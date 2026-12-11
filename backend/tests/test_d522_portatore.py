"""D522: il portatore unico (revisione 0132). Un PG, un PNG e un esemplare sono portatori allo stesso modo.

- chi nasce ha la sua riga di `portatore`, chi si elimina la porta via con tutto ciò che la indica;
- un esemplare riceve una classe, un titolo, un talento, una devozione e le loro statistiche;
- `pg_id`, `npc_id` e `creatura_id` dei modelli si ricavano dal portatore;
- la revisione 0132 avanti, indietro e di nuovo avanti, con righe di ogni famiglia di colonne.
"""
import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from sqlalchemy import func, select

from app import config, creature, portatore as PT, statistiche
from app.db import SessionLocal, engine
from app.models import (Base, Character, CreaturaIstanza, Dio, DonoStatistica, Npc, PgClasse, PgTitolo, Portatore, StatusIstanza)
from conftest import id_classe
from migrations.runner import _config, prepara, verifica
from test_passo10 import talento

KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _esemplare(nome: str = "Lupo A") -> int:
    with SessionLocal() as db:
        e = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), nome=nome, livello=4)
        db.commit()
        return e.id


def _conta(tab: str, **dove) -> int:
    t = Base.metadata.tables[tab]
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(t).where(*(t.c[k] == v for k, v in dove.items())))


# ---------------------------------------------------------------- nascita e fine

def test_chi_nasce_ha_la_sua_riga_e_chi_si_elimina_la_porta_via(client, master):
    with SessionLocal() as db:
        for m in PT.CLASSI:  # quelli del seme l'hanno già
            for x in db.scalars(select(m)).unique():
                assert db.get(Portatore, x.portatore_id).tipo == PT.tipo_di(x)
        n = Npc(name="Oste", level=3)
        db.add(n)
        e = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), nome="Lupo A", livello=4)
        db.commit()
        nati = [(Npc, n.id, n.portatore_id, "npc"), (CreaturaIstanza, e.id, e.portatore_id, "creatura"),
                (Character, KELVIN, db.get(Character, KELVIN).portatore_id, "pg")]
    veleno = _status()
    for modello, i, pid, tipo in nati:
        with SessionLocal() as db:
            assert db.get(Portatore, pid).tipo == tipo
            r = StatusIstanza(status_id=veleno, **{PT.CAMPO[tipo]: i})  # si scrive con l'id dell'entità…
            db.add(r)
            db.commit()
            assert r.portatore_id == pid                                # …e la colonna è il portatore
            assert {c: getattr(r, c) for c in PT.CAMPO.values()} == \
                {c: i if t == tipo else None for t, c in PT.CAMPO.items()}
            assert r in list(db.scalars(select(StatusIstanza).where(getattr(StatusIstanza, PT.CAMPO[tipo]) == i)))
            db.delete(db.get(modello, i))
            db.commit()
        assert _conta("portatore", id=pid) == 0
        for t in Base.metadata.tables.values():  # niente resta di lui
            for c in t.columns:
                if any(f.target_fullname == "portatore.id" for f in c.foreign_keys):
                    assert _conta(t.name, **{c.name: pid}) == 0, (t.name, c.name)
    assert verifica(engine) == []


def _status() -> int:
    from test_status_istanze import sid
    return sid("Veleno")


def test_un_id_senza_il_suo_portatore_non_si_scrive(client):
    with SessionLocal() as db:
        db.add(PgTitolo(npc_id=999999, titolo_id=1))
        with pytest.raises(LookupError):
            db.flush()


# ---------------------------------------------------------------- un esemplare riceve ciò che riceve un PG

def test_un_esemplare_ha_classe_titolo_talento_devozione_e_statistiche(client, master, p1):
    eid = _esemplare()
    with SessionLocal() as db:
        vit, stg = (statistiche.per_codice(db, x).voce_id for x in ("VIT", "STR"))
    tid = _ok(client.post("/api/titoli", json={"nome": "Capobranco", "statistiche": [
        {"statistica_id": vit, "valore": 3, "vincolata": True},
        {"statistica_id": stg, "valore": 2, "vincolata": False}]}, headers=master), 201)
    tid = next(t["id"] for t in tid["titoli"] if t["nome"] == "Capobranco")
    tal = talento(client, master, "Fiuto")["id"]
    with SessionLocal() as db:
        dio = db.scalar(select(Dio.voce_id).limit(1))
    chi = f"creatura/{eid}"
    assert client.post(f"/api/titoli/{chi}", json={"titolo_id": tid}, headers=p1).status_code == 403
    assert client.post("/api/titoli/creatura/999999", json={"titolo_id": tid}, headers=master).status_code == 404
    out = _ok(client.post(f"/api/titoli/{chi}", json={"titolo_id": tid}, headers=master), 201)
    assert [t["nome"] for t in out["creatura"]["titoli"]] == ["Capobranco"]
    letto = _ok(client.get(f"/api/famigli/fonti/{eid}", headers=master))["creatura"]
    assert [t["nome"] for t in letto["titoli"]] == ["Capobranco"]
    assert client.get(f"/api/famigli/fonti/{eid}", headers=p1).status_code == 403
    out = _ok(client.post(f"/api/classi/{chi}", json={"classe_id": id_classe("Guerriero")}, headers=master), 201)
    # il livello della classe è quello a cui l'ha ottenuta (D18): il suo
    assert [(k["nome"], k["livello_ottenuta"]) for k in out["creatura"]["classi"]] == [("Guerriero", 4)]
    out = _ok(client.post(f"/api/devozione/{chi}", json={"dio_id": dio}, headers=master), 201)
    assert [d["dio_id"] for d in out["creatura"]["devozioni"]] == [dio]
    _ok(client.post(f"/api/talenti/{chi}", json={"talento_id": tal, "rarita": "raro"}, headers=master), 201)
    assert [t["nome"] for t in _ok(client.get(f"/api/talenti/{chi}", headers=master))["talenti"]] == ["Fiuto"]
    # gli elenchi dicono chi li possiede
    [p] = next(t for t in _ok(client.get("/api/titoli", headers=master))["titoli"] if t["id"] == tid)["possessori"]
    assert (p["tipo"], p["id"]) == ("creatura", eid)
    with SessionLocal() as db:
        e = db.get(CreaturaIstanza, eid)
        # ciò che il titolo dona (D113) è suo: resta scritto come per un PG
        assert _conta("dono_statistica", portatore_id=e.portatore_id) >= 1
        del_titolo = [(r.statistica_id, r.valore) for r in db.scalars(select(DonoStatistica).where(
            DonoStatistica.creatura_id == eid, DonoStatistica.fonte_id == tid))]
        assert del_titolo == [(stg, 2.0)]
        pid = e.portatore_id
    _ok(client.delete(f"/api/titoli/{chi}/{tid}", headers=master))
    _ok(client.delete(f"/api/devozione/{chi}/{dio}", headers=master))
    _ok(client.delete(f"/api/classi/{chi}/{id_classe('Guerriero')}", headers=master))
    _ok(client.delete(f"/api/talenti/{chi}/{tal}", headers=master))
    for t in ("pg_titolo", "devozione", "pg_classe", "pg_talento"):
        assert _conta(t, portatore_id=pid) == 0, t
    assert _conta("dono_statistica", portatore_id=pid) >= 1  # il dono resta, come per tutti


# ---------------------------------------------------------------- la revisione 0132

def _rev():
    f = Path(__file__).resolve().parents[1] / "migrations" / "versions" / "0132_portatore.py"
    spec = importlib.util.spec_from_file_location("revisione_0132_di_prova", f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


R = _rev()
# dalla 0134 un insight non indica più il suo portatore (è quello della sua istanza): lo prova il test della 0134
TABELLE = {n: x for n, x in R.TABELLE.items() if n != "insight"}
# Ciò che una riga di prova dichiara oltre alle foreign key obbligatorie (prese dalla prima riga che c'è)
CAMPI = {
    "dono_statistica": {"valore": 1.0, "fonte_id": ("voce", "titolo")},
    "tratto_scatto": {"scatto_s": 1.0}, "passiva_spesa": {"scudo": True},
    "tempo_vissuto": {"ora": 1}, "reputazione_evento": {"delta": 1, "valore_dopo": 1, "origine": "manuale"},
    "visione": {"grado": 1, "fonte": "indagine"}, "tocco_tempo": {"ora": 1},
    "contatto_tempo": {"presente": 1, "presente_altro": 1}, "vassallaggio": {"dall_ora": 0},
    "seggio": {"nome": "Prova"}, "possedimento": {"nome": "Prova"}, "missione": {"titolo": "Prova"},
    "missione_membro": {"momento": "incarico"}, "missione_finale": {"titolo": "Prova"},
    "oggetto_istanza": {"quantita": 1}, "consegna": {"quante": 1},
}


def _una(db, rif: str) -> int:
    tab, col = rif.split(".")
    c = Base.metadata.tables[tab].c[col]
    return db.scalar(select(c).order_by(c).limit(1))


def _riga(db, nome: str, colonne: dict) -> dict:
    t = Base.metadata.tables[nome]
    valori = {}
    for c in t.columns:
        if c.nullable or c.primary_key or c.name in colonne:
            continue
        rif = next((f.target_fullname for f in c.foreign_keys), None)
        if rif and rif.split(".")[0] not in ("portatore", nome):
            valori[c.name] = _una(db, rif)
    return {**valori, **{k: v for k, v in CAMPI.get(nome, {}).items() if not isinstance(v, tuple)}, **colonne}


def _prepara_righe() -> int:
    """Una riga in più per ogni tabella, ogni gruppo di colonne e ogni tipo di portatore, dove i vincoli la lasciano
    entrare; ritorna quante sono entrate."""
    messe = 0
    md = Base.metadata
    with engine.begin() as db:
        porta = {}
        for tipo, nome in R.ENTITA.items():
            porta[tipo] = list(db.scalars(select(md.tables[nome].c.portatore_id).order_by(md.tables[nome].c.id)))
        for nome, spec in TABELLE.items():
            for g in spec.gruppi:
                for tipo, pids in porta.items():
                    for pid in reversed(pids):
                        altri = {h.colonna: porta["pg"][0] for h in spec.gruppi if h is not g and h.obbligatoria}
                        sp = db.begin_nested()
                        try:
                            db.execute(md.tables[nome].insert().values(**_riga(db, nome, {g.colonna: pid, **altri})))
                            sp.commit()
                            messe += 1
                            break
                        except sa.exc.IntegrityError:
                            sp.rollback()
    return messe


def _righe(colonne: dict[str, tuple[str, ...]] | None = None) -> dict[str, list]:
    """{tabella: le sue righe}, con le colonne dei portatori ridotte a (tipo, id dell'entità)."""
    out = {}
    with engine.connect() as conn:
        md = sa.MetaData()
        md.reflect(conn)
        di = {r.portatore_id: (t, r.id) for t, nome in R.ENTITA.items() if "portatore_id" in md.tables[nome].c
              for r in conn.execute(select(md.tables[nome].c.id, md.tables[nome].c.portatore_id))}
        for nome, spec in TABELLE.items():
            righe = []
            for r in conn.execute(select(md.tables[nome])).mappings():
                r = dict(r)
                r.pop("rarita_id", None)  # dalla 0134 è l'id di una voce: rifatta, ne prende uno nuovo
                for g in spec.gruppi:
                    if g.colonna in r:
                        chi = di.get(r.pop(g.colonna))
                    else:
                        tutti = {t: r.pop(c) for t, c in g.vecchie.items()}
                        chi = next(((t, i) for t, i in tutti.items() if i is not None), None)
                    r[g.prefisso + "chi"] = chi
                righe.append(tuple(sorted((k, str(v)) for k, v in r.items())))
            out[nome] = sorted(righe)
    return out


@pytest.mark.revisione
def test_revisione_0132_avanti_indietro_avanti(client, master):
    eid = _esemplare()
    with SessionLocal() as db:
        db.add(Npc(name="Oste", level=3))
        db.commit()
    talento(client, master, "Fiuto")
    assert _prepara_righe() > 60
    engine.dispose()
    with engine.connect() as conn:  # le righe com'erano alla 0132
        command.downgrade(_config(conn), "0132")
    prima = _righe()
    # ciò che lo schema di prima non sa scrivere: ogni colonna che l'esemplare (o il PNG) non aveva
    def resta(nome, riga):
        riga = dict(riga)
        for g in R.TABELLE[nome].gruppi:
            chi = riga[g.prefisso + "chi"]
            if g.ondelete == "CASCADE" and chi != "None" and not any(f"'{t}'" in chi for t in g.tipi):
                return False
        return True
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0131")
    engine.dispose()
    with engine.connect() as conn:
        assert "portatore" not in sa.inspect(conn).get_table_names()
        assert not conn.exec_driver_sql("PRAGMA foreign_key_check").all()
    indietro = _righe()
    for nome, spec in TABELLE.items():
        attese = [r for r in prima[nome] if resta(nome, r)]
        if all(g.tipi == R.TRE or g.ondelete == "CASCADE" for g in spec.gruppi) and nome != "pg_risorsa":
            assert indietro[nome] == attese, nome
        else:  # una colonna svuotata, o il massimo scritto di un PG
            assert len(indietro[nome]) == len(attese), nome
    persi = {n for n in TABELLE if len(indietro[n]) < len(prima[n])}
    assert persi >= {"pg_classe", "pg_titolo", "pg_talento", "devozione", "pg_statistica", "offerta"}
    engine.dispose()
    with engine.connect() as conn:
        command.upgrade(_config(conn), "0132")
    assert _righe() == indietro
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0132"
    assert verifica(engine) == []
    with SessionLocal() as db:  # gli id restano quelli, ognuno ha il suo portatore
        assert db.get(CreaturaIstanza, eid).portatore_id and db.get(Character, KELVIN).portatore_id
        assert db.scalar(select(func.count()).select_from(Portatore)) == sum(
            db.scalar(select(func.count()).select_from(m)) for m in PT.CLASSI)
        assert db.scalar(select(PgClasse.id).where(PgClasse.pg_id == KELVIN)) is not None


def test_i_comprimari_senza_nome_di_uno_scontro_finito_non_si_propongono(client, master):
    """Nei menu dei portatori restano chi ha un nome suo, i pet e chi è in uno scontro ancora aperto."""
    from app.models import CreaturaIstanza, Creatura, Scontro
    with SessionLocal() as db:
        sp = db.scalar(select(Creatura.voce_id).limit(1))
        fin, ape = Scontro(name="finito", active=False), Scontro(name="aperto", active=False)
        db.add_all([fin, ape])
        db.flush()
        ape.active = True
        righe = {k: CreaturaIstanza(creatura_id=sp, livello=1, nome=n, scontro_id=s) for k, n, s in (
            ("anonimo", None, fin.id), ("con nome", "Smaug", fin.id), ("in campo", None, ape.id), ("libero", None, None))}
        db.add_all(righe.values())
        db.commit()
        ids = {k: r.id for k, r in righe.items()}
    visti = {x["id"] for x in _ok(client.get("/api/gruppi", headers=master))["portatori"]["creatura"]}
    assert ids["anonimo"] not in visti
    assert {ids["con nome"], ids["in campo"], ids["libero"]} <= visti
