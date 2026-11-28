"""D113, pacchetto C — anatomia di una fonte (docs/migrazione/archivio/PIANO_D113.md §6 e §14.4, docs/migrazione/archivio/D113_C.md).

Una fonte (titolo, classe, razza, talento) ha la sua lista di statistiche: righe di bonus fissi, per id, vincolate o
no come ogni concessione (D80). Ciò che ha una condizione o cambia altro resta un'abilità passiva concessa.

- la revisione 0038 su un database di prova: una passiva «+5 STR» di un titolo diventa una riga del titolo (passiva e
  concessione via); una con una percentuale, una con una condizione d'uso, una concessa anche da uno status, una già
  consegnata non vincolata restano; avanti e indietro; idempotente; schema uguale;
- le API delle quattro fonti: righe scritte e rilette; 422 per una statistica che non c'è, un valore 0, una
  statistica ripetuta;
- riga vincolata: +10 finché ha il titolo, 0 dopo; non vincolata: resta dopo averlo perso; riacquisito, +20;
- la spiegazione «Fortuna (titolo Re dei Giochi) +10»; la colonna «Titoli» la conta; un effetto permanente;
- una riga non vincolata aggiunta a una fonte già detenuta è consegnata subito;
- una classe: le righe vincolate valgono per la classe attuale e le sue madri;
- una razza dalla Forgia con {STR: 2} → una riga della razza, nessuna passiva;
- un PNG con una razza che dà statistiche."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select

from app import concessioni as CONC
from app import config, razze
from app import modificatori as MOD
from app import statistiche_fonte as SF
from app.db import SessionLocal, engine
from app.models import (Abilita, Concessione, DonoStatistica, FonteStatistica, Modificatore, Npc, PgAbilita, Status,
                        Voce)
from migrations.runner import _config, prepara, verifica
from test_passo7b import scheda
from test_passo8 import pg_id, riga, stat_id

T, TL, K, R = "/api/titoli", "/api/talenti", "/api/classi", "/api/razze"
FONTI = {T: "titoli", TL: "talenti", K: "classi", R: "razze"}


# ---------------------------------------------------------------- aiuti

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0038").module


def crea(client, h, url, nome, atteso=201, **campi) -> dict:
    r = client.post(url, json={"nome": nome, **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def definizione(risposta: dict, url: str, vid: int | None = None) -> dict:
    vid = risposta["id"] if vid is None else vid
    return next(x for x in risposta[FONTI[url]] if x["id"] == vid)


def righe(d: dict) -> list[tuple]:
    return [(x["codice"], x["valore"], x["vincolata"]) for x in d["statistiche"]]


def dai(client, h, pid, tid, atteso=201) -> dict:
    r = client.post(f"{T}/pg/{pid}", json={"titolo_id": tid}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def togli(client, h, pid, tid) -> dict:
    r = client.delete(f"{T}/pg/{pid}/{tid}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def totale(client, h, pid, codice) -> float:
    return scheda(client, h, pid)["totals"][codice]


def bonus(sid, valore, tipo="somma") -> dict:
    return {"modificatori": [{"bersaglio_tipo": "statistica", "statistica_id": sid, "tipo": tipo, "valore": valore}]}


def passiva_concessa(fonte_id: int) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Concessione.oggetto_id).where(Concessione.fonte_id == fonte_id))


# ================================================================ le API delle quattro fonti

@pytest.mark.parametrize("url", [T, TL, K, R])
def test_the_four_sources_write_and_read_their_stat_list(client, master, url):
    s_str, s_vit = stat_id(client, master, "STR"), stat_id(client, master, "VIT")
    r = crea(client, master, url, "Fonte di prova", statistiche=[
        {"statistica_id": s_str, "valore": 5, "vincolata": True}, {"statistica_id": s_vit, "valore": -2.5}])
    d = definizione(r, url)
    assert righe(d) == [("STR", 5, True), ("VIT", -2.5, False)]
    assert d["statistiche"][0]["nome"] and d["statistiche"][0]["statistica_id"] == s_str
    assert d["statistiche"][0]["testo"] == "STR +5 · finché ha la fonte"
    assert {"id", "statistica_id", "nome", "codice", "valore", "vincolata"} <= set(d["statistiche"][0])
    # l'editor sceglie la statistica dal catalogo, per id
    assert any(x["id"] == s_str and x["codice"] == "STR" for x in r["statistiche_catalogo"])
    # PATCH sostituisce l'elenco intero
    r = client.patch(f"{url}/{d['id']}", json={"statistiche": [{"statistica_id": s_vit, "valore": 3}]}, headers=master)
    assert r.status_code == 200, r.text
    assert righe(definizione(r.json(), url, d["id"])) == [("VIT", 3, False)]
    # un PATCH che non le indica non le tocca
    r = client.patch(f"{url}/{d['id']}", json={"descrizione": "altro"}, headers=master)
    assert righe(definizione(r.json(), url, d["id"])) == [("VIT", 3, False)]
    # nessuna passiva è nata: una riga della lista non è un'abilità
    assert definizione(r.json(), url, d["id"])["concessioni"] == []
    # 422: una statistica che non c'è, un valore 0, una statistica ripetuta, un valore non finito
    for sbagliate, testo in (([{"statistica_id": 999999, "valore": 1}], "non è nel catalogo"),
                             ([{"statistica_id": s_str, "valore": 0}], "non può essere 0"),
                             ([{"statistica_id": s_str, "valore": 1}, {"statistica_id": s_str, "valore": 2}], "due volte")):
        r = client.patch(f"{url}/{d['id']}", json={"statistiche": sbagliate}, headers=master)
        assert r.status_code == 422 and testo in r.json()["detail"], r.text
        r = client.post(url, json={"nome": "Altra fonte", "statistiche": sbagliate}, headers=master)
        assert r.status_code == 422, r.text
    r = client.patch(f"{url}/{d['id']}", content=b'{"statistiche": [{"statistica_id": %d, "valore": NaN}]}' % s_str,
                     headers={**master, "content-type": "application/json"})
    assert r.status_code == 422
    # svuotata, la lista resta vuota
    r = client.patch(f"{url}/{d['id']}", json={"statistiche": []}, headers=master)
    assert definizione(r.json(), url, d["id"])["statistiche"] == []


def test_a_status_has_no_stat_list_and_modifiers_on_a_source_point_to_it(client, master):
    with SessionLocal() as db:
        sid = db.scalar(select(Status.voce_id).limit(1))
        with pytest.raises(SF.StatisticheNonValide, match="non ha una lista"):
            SF.imposta(db, sid, [])
    r = client.post(T, json={"nome": "Con modificatori", "modificatori": [{"x": 1}]}, headers=master)
    assert r.status_code == 422 and "statistiche" in r.json()["detail"]


# ================================================================ vincolata e non vincolata, sui numeri

def test_a_bound_row_lasts_while_the_title_is_held_and_an_unbound_one_stays(client, master):
    did = pg_id(client, master, "Dante")
    s_lck = stat_id(client, master, "LCK")
    prima, titoli_prima = totale(client, master, did, "LCK"), riga(scheda(client, master, did), "LCK")["titoli"]
    legato = definizione(crea(client, master, T, "Legato", statistiche=[{"statistica_id": s_lck, "valore": 10, "vincolata": True}]), T)
    libero = definizione(crea(client, master, T, "Libero", statistiche=[{"statistica_id": s_lck, "valore": 10}]), T)
    # vincolata: +10 finché ha il titolo, 0 dopo
    dai(client, master, did, legato["id"])
    assert totale(client, master, did, "LCK") == prima + 10
    togli(client, master, did, legato["id"])
    assert totale(client, master, did, "LCK") == prima
    # non vincolata: consegnata, resta dopo averlo perso; riacquisito, +20
    note = dai(client, master, did, libero["id"])["note"]
    assert any("LCK +10" in n and "Libero" in n for n in note)
    assert totale(client, master, did, "LCK") == prima + 10
    assert riga(scheda(client, master, did), "LCK")["titoli"] == titoli_prima + 10
    togli(client, master, did, libero["id"])
    assert totale(client, master, did, "LCK") == prima + 10
    # il dono è suo: la colonna «Titoli» (i titoli posseduti, D21) non lo conta più; la spiegazione dice da dove viene
    lck = riga(scheda(client, master, did), "LCK")
    assert lck["titoli"] == titoli_prima
    assert [(x["concessa_da"], x.get("concessa_da_tipo")) for x in lck["modificatori"]["applicati"]
            if x.get("concessa_da") == "Libero"] == [("Libero", None)]
    dai(client, master, did, libero["id"])
    assert totale(client, master, did, "LCK") == prima + 20
    # cambiare la riga non tocca i doni già fatti; toglierla nemmeno
    client.patch(f"{T}/{libero['id']}", json={"statistiche": [{"statistica_id": s_lck, "valore": 50}]}, headers=master)
    assert totale(client, master, did, "LCK") == prima + 20
    client.patch(f"{T}/{libero['id']}", json={"statistiche": []}, headers=master)
    assert totale(client, master, did, "LCK") == prima + 20
    with SessionLocal() as db:
        doni = list(db.scalars(select(DonoStatistica).where(DonoStatistica.pg_id == did)))
        assert [(d.valore, d.fonte_id, d.fonte_statistica_id) for d in doni] == [(10, libero["id"], None)] * 2


def test_an_unbound_row_added_to_a_held_source_is_delivered_at_once_and_a_bound_one_follows_the_source(client, master):
    did = pg_id(client, master, "Dante")
    s_str = stat_id(client, master, "STR")
    t = definizione(crea(client, master, T, "Tardivo"), T)
    dai(client, master, did, t["id"])
    prima = totale(client, master, did, "STR")
    r = client.patch(f"{T}/{t['id']}", json={"statistiche": [{"statistica_id": s_str, "valore": 4}]}, headers=master)
    assert any("STR +4" in n for n in r.json()["note"])
    assert totale(client, master, did, "STR") == prima + 4
    # rimandata uguale non consegna di nuovo
    client.patch(f"{T}/{t['id']}", json={"statistiche": [{"statistica_id": s_str, "valore": 4}]}, headers=master)
    assert totale(client, master, did, "STR") == prima + 4
    # una riga vincolata segue la definizione, in lettura: cambia, e chi ha il titolo la segue subito
    client.patch(f"{T}/{t['id']}", json={"statistiche": [{"statistica_id": s_str, "valore": 4},
                                                         {"statistica_id": stat_id(client, master, "VIT"), "valore": 1,
                                                          "vincolata": True}]}, headers=master)
    vit = totale(client, master, did, "VIT")
    client.patch(f"{T}/{t['id']}", json={"statistiche": [{"statistica_id": s_str, "valore": 4},
                                                         {"statistica_id": stat_id(client, master, "VIT"), "valore": 6,
                                                          "vincolata": True}]}, headers=master)
    assert totale(client, master, did, "VIT") == vit + 5
    # una vincolata che smette di esserlo è, per chi ha il titolo, una consegna
    client.patch(f"{T}/{t['id']}", json={"statistiche": [{"statistica_id": s_str, "valore": 4},
                                                         {"statistica_id": stat_id(client, master, "VIT"), "valore": 6}]},
                 headers=master)
    togli(client, master, did, t["id"])
    assert totale(client, master, did, "VIT") == vit + 5 and totale(client, master, did, "STR") == prima + 4


def test_the_explanation_names_the_title_and_the_titles_column_counts_it(client, master):
    did = pg_id(client, master, "Dante")
    s_lck = stat_id(client, master, "LCK")
    re_id = next(x["id"] for x in client.get(T, headers=master).json()["titoli"] if x["nome"] == "Re dei Giochi")
    r = client.patch(f"{T}/{re_id}", json={"statistiche": [{"statistica_id": s_lck, "valore": 10, "vincolata": True}]},
                     headers=master)
    assert r.status_code == 200, r.text
    prima, totale_prima = riga(scheda(client, master, did), "LCK"), totale(client, master, did, "LCK")
    dai(client, master, did, re_id)
    dopo = riga(scheda(client, master, did), "LCK")
    assert totale(client, master, did, "LCK") == totale_prima + 10
    assert dopo["titoli"] == prima["titoli"] + 10  # la colonna «Titoli» (D21) la conta
    [v] = [x for x in dopo["modificatori"]["applicati"] if x.get("concessa_da") == "Re dei Giochi"]
    assert (v["nome"], v["effetto"], v["concessa_da_tipo"], v["vincolata"]) == ("Fortuna", "+10", "titolo", True)
    with SessionLocal() as db:  # D113 §2: è un effetto permanente
        from app.models import Character
        [m] = SF.del_portatore(db, db.get(Character, did))
        assert m["effetto"] == "permanente" and m.get("fonte") != "attiva" and m["tipo"] == "somma"
        assert any(x["origine"].get("statistica_fonte") for x in MOD.del_portatore(db, db.get(Character, did)))


def test_a_class_row_follows_the_current_class_and_its_mothers(client, master):
    did = pg_id(client, master, "Dante")
    s_str = stat_id(client, master, "STR")
    madre = definizione(crea(client, master, K, "Lottatore", statistiche=[{"statistica_id": s_str, "valore": 3, "vincolata": True}]), K)
    figlia = definizione(crea(client, master, K, "Lottatore scelto", parent_id=madre["id"]), K)
    altra = definizione(crea(client, master, K, "Pescatore"), K)
    assert definizione(client.get(K, headers=master).json(), K, figlia["id"])["ereditati"]["statistiche"][0]["codice"] == "STR"
    prima = totale(client, master, did, "STR")
    assert client.post(f"{K}/pg/{did}", json={"classe_id": figlia["id"]}, headers=master).status_code == 201
    assert totale(client, master, did, "STR") == prima + 3  # la specializzazione eredita le righe vincolate della madre
    assert client.post(f"{K}/pg/{did}", json={"classe_id": altra["id"]}, headers=master).status_code == 201
    assert totale(client, master, did, "STR") == prima  # un altro albero: smettono di valere


# ================================================================ Forgia e PNG

def test_a_race_from_the_forge_gives_its_mods_as_rows_and_no_passive(client, master):
    r = client.post("/api/forge/entries", headers=master, json={"kind": "races", "draft": {
        "name": "Nani di prova", "origin": "Montagne", "desc": "Artigiani robusti delle montagne.",
        "traits": [{"name": "Pelle dura", "effect": "Resiste al freddo"}], "mods": [{"code": "STR", "val": 2}],
        "langs": "Comune, Nanico", "life": 300, "rel": [{"race": "Umani", "rel": "Alleati"}]}})
    assert r.status_code == 201, r.text
    rid = r.json()["entry"]["razza_id"]
    d = definizione(client.get(R, headers=master).json(), R, rid)
    assert righe(d) == [("STR", 2, True)] and d["concessioni"] == []
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Voce).where(Voce.nome == "Nani di prova", Voce.tipo == "abilita")) == 0
    # la libreria della Forgia rilegge i modificatori dalla lista della razza (`concessioni.bonus_fissi`)
    lib = client.get("/api/forge/library?kind=races", headers=master).json()
    assert [e["data"]["mods"] for e in lib if e["data"].get("razza_id") == rid] == [{"STR": 2}]


def test_an_npc_with_a_race_that_gives_stats(client, master):
    s_str, s_vit = stat_id(client, master, "STR"), stat_id(client, master, "VIT")
    rid = definizione(crea(client, master, R, "Gigante", statistiche=[{"statistica_id": s_str, "valore": 3, "vincolata": True},
                                                                        {"statistica_id": s_vit, "valore": 2}]), R)["id"]
    with SessionLocal() as db:
        npc = db.scalars(select(Npc).order_by(Npc.id)).first()
        razze.assegna(db, npc, rid)
        db.commit()
        mods = MOD.del_portatore(db, npc)
        assert sorted((m["statistica_id"], m["valore"], m["origine"]["vincolata"]) for m in mods
                      if m["origine"].get("fonte_id") == rid) == sorted([(s_str, 3.0, True), (s_vit, 2.0, False)])
        assert db.scalar(select(func.count()).select_from(DonoStatistica).where(DonoStatistica.npc_id == npc.id)) == 1
        razze.assegna(db, npc, None)
        db.commit()
        assert [(m["statistica_id"], m["valore"]) for m in SF.del_portatore(db, npc)] == [(s_vit, 2.0)]


# ================================================================ la revisione 0038

def test_revision_0038_constants_and_rules():
    rev = revisione()
    assert rev.revision == "0038" and rev.down_revision == "0037"
    # D137 (0046): anche il dio ha le statistiche che dà; D164 (0050): anche l'oggetto
    assert rev.TIPI_FONTE + ("dio", "oggetto") == SF.TIPI_FONTE
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0038_d113_statistiche_fonte.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    assert rev.norm("  Dàrdo   Arcano ") == "dardo arcano"


def _prepara_casi(client, master) -> dict:
    """Le passive che un database di prima avrebbe: create con il gesto «bonus» (D82), che le fa nascere e concedere."""
    did = pg_id(client, master, "Dante")
    s_str = stat_id(client, master, "STR")
    casi = {}
    casi["fisso"] = definizione(crea(client, master, T, "Forte", bonus=[{**bonus(s_str, 5), "vincolata": True}]), T)["id"]
    casi["pct"] = definizione(crea(client, master, T, "Percentuale", bonus=[{**bonus(s_str, 10, "aumenta"), "vincolata": True}]), T)["id"]
    casi["condizione"] = definizione(crea(client, master, T, "Condizionato", bonus=[{**bonus(s_str, 5), "vincolata": True}]), T)["id"]
    casi["status"] = definizione(crea(client, master, T, "Condiviso", bonus=[{**bonus(s_str, 5), "vincolata": True}]), T)["id"]
    casi["consegnata"] = definizione(crea(client, master, T, "Consegnato", bonus=[{**bonus(s_str, 5), "vincolata": False}]), T)["id"]
    casi["talento"] = definizione(crea(client, master, TL, "Talento forte", bonus=[{**bonus(s_str, 2), "vincolata": False}]), TL)["id"]
    with SessionLocal() as db:
        cond = db.get(Abilita, passiva_concessa(casi["condizione"]))
        cond.vale_usando_id = db.scalar(select(Abilita.voce_id).where(Abilita.sottotipo == "skill").limit(1))
        db.add(Concessione(fonte_id=db.scalar(select(Status.voce_id).limit(1)), oggetto_id=passiva_concessa(casi["status"]),
                           vincolata=True))
        db.commit()
    dai(client, master, did, casi["fisso"])        # un'istanza vincolata, che si ricalcola: sparisce con la concessione
    dai(client, master, did, casi["consegnata"])   # consegnata: un'istanza del personaggio
    return {**casi, "dante": did, "str": s_str, "passive": {k: passiva_concessa(v) for k, v in casi.items()}}


def test_revision_0038_converts_only_a_passive_that_is_a_fixed_stat_bonus(client, master):
    c = _prepara_casi(client, master)
    prima = totale(client, master, c["dante"], "STR")
    engine.dispose()
    with engine.begin() as conn:
        esito = revisione().converti(conn)
    # i titoli di esempio del seed danno già le loro statistiche come lista: si convertono solo le nostre
    assert sorted(n for n, _, _ in esito["convertite"]) == ["Forte", "Talento forte"]
    assert esito["tenute"] == []
    restano = dict(esito["restano"])
    assert "condizione" in restano["Condizionato"] and "status" in restano["Condiviso"]
    assert "istanza sua" in restano["Consegnato"] and "Percentuale" in restano
    with SessionLocal() as db:
        # la passiva del titolo «Forte» e la sua concessione non ci sono più; c'è la riga del titolo
        assert db.get(Voce, c["passive"]["fisso"]) is None and db.get(Abilita, c["passive"]["fisso"]) is None
        assert db.scalar(select(func.count()).select_from(Concessione).where(Concessione.fonte_id == c["fisso"])) == 0
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id == c["passive"]["fisso"])) == 0
        assert db.scalar(select(func.count()).select_from(PgAbilita).where(PgAbilita.abilita_id == c["passive"]["fisso"])) == 0
        assert [(r.statistica_id, r.valore, r.vincolata) for r in db.scalars(
            select(FonteStatistica).where(FonteStatistica.fonte_id == c["fisso"]))] == [(c["str"], 5, True)]
        assert [(r.valore, r.vincolata) for r in db.scalars(
            select(FonteStatistica).where(FonteStatistica.fonte_id == c["talento"]))] == [(2, False)]
        for k in ("pct", "condizione", "status", "consegnata"):  # le altre restano abilità concesse
            assert db.get(Voce, c["passive"][k]) is not None
            assert db.scalar(select(func.count()).select_from(FonteStatistica).where(FonteStatistica.fonte_id == c[k])) == 0
    assert verifica(engine) == []
    # i numeri di Dante non cambiano: +5 dalla riga vincolata del titolo invece che dalla passiva
    assert totale(client, master, c["dante"], "STR") == prima
    # rieseguita, non trova nulla
    engine.dispose()
    with engine.begin() as conn:
        assert revisione().converti(conn)["convertite"] == []


def test_revision_0038_keeps_in_the_catalog_a_passive_that_something_points_to(client, master):
    c = _prepara_casi(client, master)
    with SessionLocal() as db:  # un'altra abilità vale usando «Forte»: la passiva resta nel catalogo, non più concessa
        altra = db.scalars(select(Abilita).where(Abilita.sottotipo == "passiva", Abilita.voce_id != c["passive"]["fisso"])).first()
        altra.vale_usando_id = c["passive"]["fisso"]
        db.commit()
    engine.dispose()
    with engine.begin() as conn:
        esito = revisione().converti(conn)
    assert ("Forte", ["abilita"]) in esito["tenute"]
    with SessionLocal() as db:
        assert db.get(Voce, c["passive"]["fisso"]) is not None
        assert db.scalar(select(func.count()).select_from(Concessione).where(Concessione.oggetto_id == c["passive"]["fisso"])) == 0
        assert db.scalar(select(func.count()).select_from(FonteStatistica).where(FonteStatistica.fonte_id == c["fisso"])) == 1


def test_revision_0038_goes_back_and_forth(client, master):
    c = _prepara_casi(client, master)
    giu = revisione().down_revision
    s_lck = stat_id(client, master, "LCK")
    client.patch(f"{T}/{c['consegnata']}", json={"statistiche": [{"statistica_id": s_lck, "valore": 7}]}, headers=master)
    engine.dispose()
    with engine.begin() as conn:
        revisione().converti(conn)
    with SessionLocal() as db:
        prima = sorted((r.fonte_id, r.statistica_id, r.valore, r.vincolata) for r in db.scalars(select(FonteStatistica)))
    assert (c["fisso"], c["str"], 5, True) in prima and (c["consegnata"], s_lck, 7, False) in prima
    numeri = {k: totale(client, master, c["dante"], k) for k in ("STR", "LCK")}  # Dante ha «Forte» e un dono LCK +7
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), giu)
    with engine.connect() as conn:
        tabelle = set(inspect(conn).get_table_names())
        assert "fonte_statistica" not in tabelle and "dono_statistica" not in tabelle
        voce, conc, pa = (Table(n, MetaData(), autoload_with=conn) for n in ("voce", "concessione", "pg_abilita"))
        # la riga del titolo «Forte» è tornata una passiva concessa, vincolata, con il nome del titolo; chi ha il titolo
        # ne ha l'istanza vincolata, come il programma di prima se l'aspetta
        [(pid, nome, kid, vinc)] = conn.execute(select(voce.c.id, voce.c.nome, conc.c.id, conc.c.vincolata)
                                                .join(conc, conc.c.oggetto_id == voce.c.id)
                                                .where(conc.c.fonte_id == c["fisso"])).all()
        assert (nome, bool(vinc)) == ("Forte", True)
        assert conn.execute(select(pa.c.pg_id, pa.c.concessione_id).where(pa.c.abilita_id == pid)).all() == [(c["dante"], kid)]
        # «Consegnato» concede ora anche la passiva della sua riga LCK (nome già preso: «Consegnato: LCK +7»), e Dante,
        # che ne aveva ricevuto il dono, ne ha un'istanza sua
        [lck] = conn.scalars(select(voce.c.id).join(conc, conc.c.oggetto_id == voce.c.id)
                             .where(conc.c.fonte_id == c["consegnata"], voce.c.nome == "Consegnato: LCK +7")).all()
        assert conn.execute(select(pa.c.pg_id, pa.c.concessione_id).where(pa.c.abilita_id == lck)).all() == [(c["dante"], None)]
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == giu and verifica(engine) == []
    with SessionLocal() as db:  # risalendo: le vincolate tornano righe; la consegnata resta una passiva di Dante
        dopo = sorted((r.fonte_id, r.statistica_id, r.valore, r.vincolata) for r in db.scalars(select(FonteStatistica)))
    assert dopo == [r for r in prima if r != (c["consegnata"], s_lck, 7, False)]
    assert {k: totale(client, master, c["dante"], k) for k in ("STR", "LCK")} == numeri


def test_revision_0038_on_an_empty_db(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    prepara(url)
    from sqlalchemy import create_engine
    eng = create_engine(url)
    try:
        assert verifica(eng) == []
        with eng.connect() as conn:
            assert {"fonte_statistica", "dono_statistica"} <= set(inspect(conn).get_table_names())
    finally:
        eng.dispose()


def test_modifiers_module_only_collects_and_the_source_module_owns_the_tables():
    """Un solo modulo legge e scrive le due tabelle (D113 §3, PIANO §6.2)."""
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        if f.name in ("statistiche_fonte.py", "models.py"):
            continue
        testo = f.read_text(encoding="utf-8")
        assert "FonteStatistica" not in testo and "DonoStatistica" not in testo, f.name
