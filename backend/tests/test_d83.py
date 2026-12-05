"""D83: le fonti non hanno flag. «Incantatore» è una passiva del catalogo, che porta il flag e che una classe concede.

- classi, razze, titoli e talenti non portano né flag di comportamento né modificatori: concedono entità;
- il flag `incantatore` sta su un'abilità passiva; il programma chiede «il personaggio possiede un'abilità con quel
  flag?» (`pg_abilita.ha_flag`), mai che classe ha né come si chiama qualcosa;
- se resta dopo un cambio di classe lo decide la concessione: vincolata o no (D80);
- `scelta_creazione` resta sulla classe, ma come proprietà della definizione (una colonna, come la rarità);
- la revisione 0026 porta i due flag delle classi dove stanno oggi.
"""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select

from app import abilita, catalogo, classi, config
from app import pg_abilita as PA
from app.db import SessionLocal, engine
from app.models import Character, Classe, Concessione, Npc, PgAbilita, Voce, VoceFlag
from conftest import id_classe, id_regno
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_passo7b import dai as dai_abilita
from test_passo7b import nuova, scheda
from test_passo8 import pg_id
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo
from test_passo11 import classe
from test_passo11 import dai as dai_classe

K = "/api/classi"
A = "/api/abilita"
FLAG = abilita.FLAG_INCANTATORE


def mago(client, h, pid) -> bool:
    """Ciò che la Forgia degli incantesimi dice del personaggio: è un incantatore?"""
    r = client.post("/api/forge/preview", json={"kind": "spells", "draft": {"name": "Prova", "charId": pid}}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()["computed"]["char"]["mage"]


def passiva_incantatore() -> int:
    with SessionLocal() as db:
        [a] = abilita.con_flag(db, FLAG)
        return a.voce_id


def ha(c: dict, abilita_id: int) -> list[dict]:
    return [a for a in c["abilita"] if a["abilita_id"] == abilita_id]


# ---------------------------------------------------------------- la passiva e chi la concede

def test_mage_grants_the_caster_passive_and_it_is_a_catalog_ability(client, master):
    inc = passiva_incantatore()
    cat = client.get(A, headers=master).json()
    d = next(a for a in cat["abilita"] if a["id"] == inc)
    assert (d["nome"], d["tipo"], d["flags"], d["descrizione"]) == ("Incantatore", "passiva", [FLAG], abilita.SEED_INCANTATORE["descrizione"])
    # D112: fra i flag di una passiva ci sono anche i comportamenti, che gli status danno concedendo la passiva
    assert cat["flag"] == [{"v": f, "nome": catalogo.FLAGS[f]}  # D437, D439: due capacità concesse; D446: la fusione ampia
                           for f in (FLAG, "frazionamento", "reazione_improvvisata", "fusione_ampia", *catalogo.COMPORTAMENTI_ABILITA)]
    assert [a["nome"] for a in cat["abilita"] if FLAG in a["flags"]] == ["Incantatore"]
    # «Mago» la concede, non vincolata (D80: predefinito); nessuna classe ha flag
    m = next(k for k in client.get(K, headers=master).json()["classi"] if k["nome"] == "Mago")
    # D170 (revisione 0050): concede anche il suo equipaggiamento iniziale, come oggetti
    # D397: e la conoscenza di Vis e «Dardo arcano», al grado I
    assert [(x["oggetto"], x["vincolata"]) for x in m["concessioni"] if x["oggetto_tipo"] != "oggetto"] ==         [("Incantatore", False), ("Vis", False), ("Dardo arcano", False)]
    assert m["concessioni"][0]["oggetto_id"] == inc or any(x["oggetto_id"] == inc for x in m["concessioni"])
    assert "flags" not in m
    with SessionLocal() as db:
        fonti = select(Voce.id).where(Voce.tipo.in_(catalogo.TIPI_SENZA_FLAG))
        assert db.scalar(select(func.count()).select_from(VoceFlag).where(VoceFlag.voce_id.in_(fonti))) == 0
    # chi la riceve diventa incantatore; la passiva è sua (consegnata), e la scheda dice da dove viene
    did = pg_id(client, master, "Dante")
    assert mago(client, master, did) is False
    c = dai_classe(client, master, did, classe_id=id_classe("Mago"))["character"]
    [p] = ha(c, inc)
    assert p["concessione_id"] is None and (p["concessa_da"]["fonte"], p["concessa_da"]["vincolata"]) == ("Mago", False)
    assert mago(client, master, did) is True


def test_the_question_is_about_abilities_never_classes_or_names(client, master):
    """Il programma chiede se il personaggio possiede un'abilità con il flag: da qualunque fonte, e mai per nome."""
    inc = passiva_incantatore()
    did, kid = pg_id(client, master, "Dante"), pg_id(client, master, "Kelvin")
    # i nomi non contano: né quello della classe né quello di un'abilità senza il flag
    dai_classe(client, master, did, nome="Mago di corte")
    dai_abilita(client, master, nuova(client, master, "passiva", "Incantatore di serpenti"), pid=did)
    assert mago(client, master, did) is False
    # data a mano dal Master, senza nessuna classe
    dai_abilita(client, master, inc, pid=did)
    assert mago(client, master, did) is True
    # concessa da un titolo, vincolata: vale finché ha il titolo
    tid = titolo(client, master, "Arcimago onorario", concessioni=[{"oggetto_id": inc, "vincolata": True}])["id"]
    dai_titolo(client, master, kid, tid)
    assert mago(client, master, kid) is True
    togli_titolo(client, master, kid, tid)
    assert mago(client, master, kid) is False
    # un'altra passiva con lo stesso flag vale quanto «Incantatore»: il flag, non l'abilità
    r = client.post(A, json={"tipo": "passiva", "nome": "Sangue di drago", "flags": [FLAG]}, headers=master)
    assert r.status_code == 201, r.text
    drago = r.json()["id"]
    dai_abilita(client, master, drago, pid=kid)
    assert mago(client, master, kid) is True
    # tolto il flag dalla definizione, smette subito di valere per chi la possiede (indicata per id)
    r = client.patch(f"{A}/{drago}", json={"flags": []}, headers=master)
    assert r.status_code == 200 and next(a for a in r.json()["abilita"] if a["id"] == drago)["flags"] == []
    assert mago(client, master, kid) is False
    # archiviata, chi la possiede la conserva
    client.post(f"{A}/{inc}/archivia", headers=master)
    assert mago(client, master, did) is True
    with SessionLocal() as db:  # anche un PNG: la domanda è la stessa per ogni portatore
        n = db.scalars(select(Npc).order_by(Npc.id)).first()
        assert PA.ha_flag(db, n, FLAG) is False
        PA.dai(db, n, drago)
        assert PA.ha_flag(db, n, FLAG) is False  # «Sangue di drago» non ha più il flag
        catalogo.imposta_flags(db, db.get(Voce, drago), [FLAG], abilita.FLAG)
        assert PA.ha_flag(db, n, FLAG) is True
        db.rollback()


def test_after_a_class_change_the_grant_decides(client, master):
    """Non vincolata: resta. Vincolata: vale finché la classe attuale è quella o una sua specializzazione (D80)."""
    inc = passiva_incantatore()
    did, kid = pg_id(client, master, "Dante"), pg_id(client, master, "Kelvin")
    guerriero = id_classe("Guerriero")
    # «Mago» la concede non vincolata: cambiata classe, Dante resta incantatore
    dai_classe(client, master, did, classe_id=id_classe("Mago"))
    c = dai_classe(client, master, did, classe_id=guerriero)["character"]
    assert c["classe"] == "Guerriero" and len(ha(c, inc)) == 1 and mago(client, master, did) is True
    # non vincolata: chi prende solo una specializzazione di «Mago» non la riceve (D80: non eredita le dotazioni)
    evocatore = classe(client, master, "Evocatore", parent_id=id_classe("Mago"))["id"]
    dai_classe(client, master, kid, classe_id=evocatore)
    assert mago(client, master, kid) is False
    client.delete(f"{K}/pg/{kid}/{evocatore}", headers=master)
    # «Stregone» la concede vincolata: Kelvin lo è finché è Stregone (o una sua specializzazione)
    stregone = classe(client, master, "Stregone", concessioni=[{"oggetto_id": inc, "vincolata": True}])["id"]
    negromante = classe(client, master, "Negromante", parent_id=stregone)["id"]
    c = dai_classe(client, master, kid, classe_id=negromante)["character"]
    [p] = ha(c, inc)
    assert p["concessione_id"] is not None and p["concessa_da"]["fonte"] == "Stregone" and mago(client, master, kid) is True
    c = dai_classe(client, master, kid, classe_id=guerriero)["character"]
    assert not ha(c, inc) and mago(client, master, kid) is False
    # tornato alla classe di prima, torna incantatore
    client.delete(f"{K}/pg/{kid}/{guerriero}", headers=master)
    assert mago(client, master, kid) is True
    # la concessione cambia: da vincolata a non vincolata è una consegna, e da lì resta (scelta 1005)
    conc = next(k for k in client.get(K, headers=master).json()["classi"] if k["id"] == stregone)["concessioni"]
    r = client.patch(f"{K}/{stregone}", json={"concessioni": [{"id": conc[0]["id"], "oggetto_id": inc, "vincolata": False}]}, headers=master)
    assert r.status_code == 200, r.text
    dai_classe(client, master, kid, classe_id=guerriero)
    assert mago(client, master, kid) is True


# ---------------------------------------------------------------- nessun flag sulle fonti

def test_sources_refuse_behaviour_flags(client, master):
    for flags in ([FLAG], ["scelta_creazione"], ["fede"]):
        r = client.post(K, json={"nome": "X", "flags": flags}, headers=master)
        assert r.status_code == 422 and r.json()["detail"] == catalogo.SENZA_FLAG
    assert client.patch(f"{K}/{id_classe('Mago')}", json={"flags": [FLAG]}, headers=master).status_code == 422
    assert client.post(K, json={"nome": "Senza flag", "flags": []}, headers=master).status_code == 201  # vuoto = nessuno
    for rotta in ("/api/razze", "/api/titoli", "/api/talenti"):
        assert client.post(rotta, json={"nome": "X", "flags": [FLAG]}, headers=master).status_code == 422, rotta
    with SessionLocal() as db:  # … e comunque il servizio dei flag li rifiuta su ogni fonte, da qualunque parte arrivino
        for tipo in catalogo.TIPI_SENZA_FLAG:
            v = db.scalars(select(Voce).where(Voce.tipo == tipo)).first() or catalogo.crea(db, tipo, f"Prova {tipo}")
            with pytest.raises(catalogo.VoceNonValida):
                catalogo.imposta_flag(db, v, FLAG)
            with pytest.raises(catalogo.VoceNonValida):
                catalogo.imposta_flags(db, v, [FLAG], abilita.FLAG)
        db.rollback()
    assert set(catalogo.TIPI_SENZA_FLAG) == {"classe", "razza", "titolo", "talento", "dio"} and "classe" not in catalogo.FLAG_PER_TIPO
    assert "scelta_creazione" not in catalogo.FLAGS and not hasattr(classi, "pg_ha_flag")


def test_only_a_passive_carries_a_flag_and_only_a_known_one(client, master):
    for tipo in ("skill", "incantesimo", "miracolo", "attiva"):
        r = client.post(A, json={"tipo": tipo, "nome": f"Con flag {tipo}", "flags": [FLAG]}, headers=master)
        assert r.status_code == 422 and "passiva" in r.json()["detail"], tipo
    r = client.post(A, json={"tipo": "passiva", "nome": "Volante", "flags": ["avvisa_scadenza"]}, headers=master)  # è di uno status
    assert r.status_code == 422 and "non è un flag" in r.json()["detail"]
    # D112: un comportamento («salta il turno») è un flag di un'abilità passiva (tests/test_d112_c.py)
    assert client.post(A, json={"tipo": "passiva", "nome": "Volante", "flags": ["salta_turno"]}, headers=master).status_code == 201
    spada = nuova(client, master, "skill", "Spada")
    assert client.patch(f"{A}/{spada}", json={"flags": [FLAG]}, headers=master).status_code == 422
    assert client.patch(f"{A}/{spada}", json={"flags": []}, headers=master).status_code == 200
    # una passiva porta insieme flag e modificatori; cambiare altro non tocca i flag
    pid = client.post(A, json={"tipo": "passiva", "nome": "Dono arcano", "flags": [FLAG]}, headers=master).json()["id"]
    r = client.patch(f"{A}/{pid}", json={"descrizione": "Un dono."}, headers=master)
    assert next(a for a in r.json()["abilita"] if a["id"] == pid)["flags"] == [FLAG]


# ---------------------------------------------------------------- scelta_creazione: una proprietà della classe

def test_creation_choice_is_a_property_of_the_class(client, master, p2):
    body = {"name": "Aria", "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10}, "regno_id": id_regno("valeria")}
    nomi = lambda: [k["nome"] for k in client.get(f"{K}/creazione", headers=p2).json()]  # noqa: E731
    assert nomi() == ["Chierico", "Guerriero", "Ladro", "Mago"]
    r = classe(client, master, "Druido", scelta_creazione=True)
    druido = r["id"]
    assert next(k for k in r["classi"] if k["id"] == druido)["scelta_creazione"] is True and "Druido" in nomi()
    assert next(k for k in classe(client, master, "Eremita")["classi"] if k["nome"] == "Eremita")["scelta_creazione"] is False
    assert "Eremita" not in nomi()
    with SessionLocal() as db:  # una colonna della classe, non un flag
        assert db.get(Classe, druido).scelta_creazione is True
        assert db.scalar(select(func.count()).select_from(VoceFlag).where(VoceFlag.voce_id == druido)) == 0
    # chi sceglie «Mago» alla creazione nasce con la passiva
    r = client.post("/api/characters", json={**body, "classe_id": id_classe("Mago")}, headers=p2)
    # D397: e con la conoscenza di Vis e «Dardo arcano»
    assert r.status_code == 201 and passiva_incantatore() in [a["abilita_id"] for a in r.json()["abilita"]]
    # D485: e con le passive della dotazione, che nasce indossata (Bastone di Frassino, Vesti di Stoffa)
    assert sorted(a["nome"] for a in r.json()["abilita"]) == ["Bastone di Frassino", "Dardo arcano", "Incantatore",
                                                              "Vesti di Stoffa", "Vis"]
    assert mago(client, master, r.json()["id"]) is True
    # tolta la scelta, la classe non si propone più e non si può più scegliere; chi la ha la conserva
    r = client.patch(f"{K}/{druido}", json={"scelta_creazione": False}, headers=master)
    assert r.status_code == 200 and "Druido" not in nomi()
    assert client.post("/api/characters", json={**body, "name": "Bea", "classe_id": druido}, headers=p2).status_code == 422
    assert client.patch(f"{K}/{druido}", json={"scelta_creazione": None}, headers=master).status_code == 422
    assert client.patch(f"{K}/{druido}", json={"scelta_creazione": "sì"}, headers=master).status_code == 422
    # archiviata non si propone, anche se si sceglie alla creazione
    client.patch(f"{K}/{druido}", json={"scelta_creazione": True}, headers=master)
    client.post(f"{K}/{druido}/archivia", headers=master)
    assert "Druido" not in nomi()


# ---------------------------------------------------------------- la revisione 0026

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0026").module


def test_revision_0026_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0026_flag_classi.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo
    rev = revisione()
    assert rev.revision == "0026" and rev.PASSIVA == abilita.SEED_INCANTATORE and rev.TIPO_PASSIVA == abilita.TIPO_CON_FLAG
    # dalla 0033 (D112) una passiva porta anche i comportamenti
    # D4, D41 (0052): in più l'immunità, un comportamento solo delle abilità
    assert (rev.FLAG_INCANTATORE, *catalogo.COMPORTAMENTI, catalogo.IMMUNITA, catalogo.PORTATA,
            catalogo.PERCEPIRE, catalogo.CELARE) == abilita.FLAG and set(rev.FONTI) == set(catalogo.TIPI_SENZA_FLAG) - {"dio"}  # D137: il dio è una fonte dalla 0046


def _flag(conn, rev) -> set[tuple[str, str]]:
    return set(conn.execute(select(rev.voce.c.nome, rev.voce_flag.c.flag).join(rev.voce, rev.voce.c.id == rev.voce_flag.c.voce_id)
                            .where(rev.voce.c.tipo.in_(("classe", "abilita")),
                                   # i comportamenti sulle passive sono della 0033 (D112), non di questa revisione
                                   rev.voce_flag.c.flag.not_in(catalogo.COMPORTAMENTI))).all())


def test_revision_0026_back_and_forth(client, master):
    rev = revisione()
    inc = passiva_incantatore()
    did, kid, eid = (pg_id(client, master, n) for n in ("Dante", "Kelvin", "Eric"))
    stregone = classe(client, master, "Stregone")["id"]
    negromante = classe(client, master, "Negromante", parent_id=stregone)["id"]
    bardo = classe(client, master, "Bardo")["id"]
    dai_classe(client, master, did, classe_id=negromante)              # una specializzazione di «Stregone»
    dai_classe(client, master, kid, classe_id=stregone)
    dai_classe(client, master, kid, classe_id=id_classe("Guerriero"))  # … che poi ha cambiato classe
    dai_classe(client, master, eid, classe_id=id_classe("Mago"))       # ha già la passiva, da «Mago»
    tid = titolo(client, master, "Arcimago onorario", concessioni=[{"oggetto_id": inc}])["id"]
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    assert "scelta_creazione" not in {c["name"] for c in inspect(engine).get_columns("classe")}
    with engine.begin() as conn:
        # il flag torna sulle classi che concedono la passiva, e si toglie dall'abilità; nulla si cancella
        assert _flag(conn, rev) == {("Mago", "incantatore")} | {(n, "scelta_creazione") for n in ("Chierico", "Guerriero", "Ladro", "Mago")}
        assert conn.scalar(select(func.count()).select_from(rev.concessione).where(rev.concessione.c.oggetto_id == inc)) == 2
        assert conn.scalar(select(func.count()).select_from(rev.pg_abilita).where(rev.pg_abilita.c.abilita_id == inc)) == 1
        assert rev.ritorna(conn) == (0, 0)  # rieseguita non fa nulla: nessuna abilità ha più il flag, la colonna non c'è
        assert _flag(conn, rev) == {("Mago", "incantatore")} | {(n, "scelta_creazione") for n in ("Chierico", "Guerriero", "Ladro", "Mago")}
        # com'era prima di D83: «Stregone» è una classe di incantatori, «Bardo» si sceglie alla creazione
        conn.execute(rev.voce_flag.insert().values(voce_id=stregone, flag="incantatore", valore=None))
        conn.execute(rev.voce_flag.insert().values(voce_id=bardo, flag="scelta_creazione", valore=None))
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        # una sola passiva, la stessa di prima (adottata per nome), con il flag; nessun flag sulle fonti
        assert [a.voce_id for a in abilita.con_flag(db, FLAG)] == [inc]
        assert db.scalar(select(func.count()).select_from(Voce).where(Voce.tipo == "abilita", Voce.nome_norm == "incantatore")) == 1
        fonti = select(Voce.id).where(Voce.tipo.in_(catalogo.TIPI_SENZA_FLAG))
        assert db.scalar(select(func.count()).select_from(VoceFlag).where(VoceFlag.voce_id.in_(fonti))) == 0
        # «Stregone» e «Mago» la concedono, non vincolata; il titolo che la concedeva la concede ancora
        chi = {(db.get(Voce, c.fonte_id).nome, c.vincolata) for c in db.scalars(select(Concessione).where(Concessione.oggetto_id == inc))}
        assert chi == {("Mago", False), ("Stregone", False), ("Arcimago onorario", False)}
        # la riceve chi aveva la classe o una sua specializzazione, anche se poi ha cambiato classe; una volta sola
        for pid in (did, kid, eid):
            assert [r.concessione_id for r in PA.istanze_di(db, db.get(Character, pid), inc)] == [None], pid
            assert PA.ha_flag(db, db.get(Character, pid), FLAG) is True
        assert db.scalar(select(func.count()).select_from(PgAbilita).where(PgAbilita.abilita_id == inc)) == 3
        assert {k.voce.nome for k in db.scalars(select(Classe).where(Classe.scelta_creazione.is_(True)))} == \
            {"Chierico", "Guerriero", "Ladro", "Mago", "Bardo"}
        prima = [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Concessione, PgAbilita, VoceFlag)]
    engine.dispose()
    with engine.begin() as conn:  # rieseguita, la trasformazione non fa nulla
        assert rev.trasforma(conn) == {"creazione": 0, "classi": [], "ricevute": 0, "passiva": None, "tolti": 0}
    with SessionLocal() as db:
        assert [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Concessione, PgAbilita, VoceFlag)] == prima
    # il programma funziona: la Forgia riconosce gli incantatori, la creazione propone «Bardo»
    assert mago(client, master, did) is True and mago(client, master, kid) is True
    assert "Bardo" in [k["nome"] for k in client.get(f"{K}/creazione", headers=master).json()]
    assert tid and scheda(client, master, did)["classe"] == "Negromante"


def test_revision_0026_uses_an_ability_that_already_has_the_flag_or_makes_one(client, master):
    """Senza una passiva «Incantatore» ne nasce una; con un'abilità che ha già il flag si usa quella."""
    rev = revisione()
    inc = passiva_incantatore()
    engine.dispose()
    with engine.begin() as conn:
        assert rev.passiva_incantatore(conn) == (inc, "c'era")
        # tolti il flag e il nome: la revisione non la riconosce più, e ne fa nascere una
        conn.execute(rev.voce_flag.delete().where(rev.voce_flag.c.voce_id == inc))
        conn.execute(rev.voce.update().where(rev.voce.c.id == inc).values(nome="Altro", nome_norm="altro"))
        nuova_, come = rev.passiva_incantatore(conn)
        assert come == "nata" and nuova_ != inc
        riga = conn.execute(select(rev.voce.c.nome, rev.voce.c.sottotipo, rev.voce.c.descrizione, rev.voce.c.stato)
                            .where(rev.voce.c.id == nuova_)).one()
        assert tuple(riga) == (rev.PASSIVA["nome"], "passiva", rev.PASSIVA["descrizione"], "definita")
        assert rev.passiva_incantatore(conn) == (nuova_, "c'era")
    engine.dispose()
    assert verifica(engine) == []
    d = next(a for a in client.get(A, headers=master).json()["abilita"] if a["id"] == nuova_)
    assert (d["nome"], d["flags"], d["mech"]) == ("Incantatore", [FLAG], None)


def test_revision_0026_on_an_empty_db(tmp_path):
    from sqlalchemy import MetaData, Table, create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)

    def stato(c) -> tuple:
        v, k = Table("voce", MetaData(), autoload_with=c), Table("classe", MetaData(), autoload_with=c)
        vf, co = Table("voce_flag", MetaData(), autoload_with=c), Table("concessione", MetaData(), autoload_with=c)
        ogg = v.alias("ogg")
        return (sorted(c.execute(select(v.c.nome, k.c.scelta_creazione).join(k, k.c.voce_id == v.c.id)).all()),
                c.execute(select(v.c.nome, ogg.c.nome, ogg.c.sottotipo, co.c.vincolata).join(co, co.c.fonte_id == v.c.id)
                          .join(ogg, ogg.c.id == co.c.oggetto_id)
                          .where(v.c.tipo == "classe", ogg.c.tipo != "oggetto")).all(),  # D170: gli oggetti a parte
                c.execute(select(v.c.tipo, v.c.nome, vf.c.flag).join(vf, vf.c.voce_id == v.c.id)
                          .where(v.c.tipo.in_(("classe", "abilita", "razza", "titolo", "talento")),
                                 vf.c.flag.not_in(catalogo.COMPORTAMENTI))).all())  # quelli sono della 0033 (D112)
    with eng.connect() as c:
        col = next(x for x in inspect(c).get_columns("classe") if x["name"] == "scelta_creazione")
        assert col["nullable"] is False
        assert {x["name"] for x in inspect(c).get_check_constraints("classe")} == {"ck_classe_rarita", "ck_classe_non_se_stessa"}
        atteso = ([(s["nome"], s["scelta_creazione"]) for s in sorted(classi.SEED, key=lambda s: s["nome"])],
                  [("Mago", "Incantatore", "passiva", False)], [("abilita", "Incantatore", "incantatore")])
        assert stato(c) == atteso  # le classi di partenza nascono con le revisioni: lo stesso seed dell'app
    assert verifica(eng) == []
    assert prepara(url, copia=False)["a"] == ultima_revisione() and verifica(eng) == []   # rieseguita
    with eng.connect() as c:
        command.downgrade(_config(c), revisione().down_revision)
    with eng.connect() as c:
        assert "scelta_creazione" not in {x["name"] for x in inspect(c).get_columns("classe")}
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    with eng.connect() as c:
        assert stato(c) == atteso
    assert verifica(eng) == []
    eng.dispose()
