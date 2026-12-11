"""D83: le fonti non hanno flag. «Incantatore» è una passiva del catalogo, che porta il flag e che una classe concede.

- classi, razze, titoli e talenti non portano né flag di comportamento né modificatori: concedono entità;
- il flag `incantatore` sta su un'abilità passiva; il programma chiede «il personaggio possiede un'abilità con quel
  flag?» (`pg_abilita.ha_flag`), mai che classe ha né come si chiama qualcosa;
- se resta dopo un cambio di classe lo decide la concessione: vincolata o no (D80);
- `scelta_creazione` resta sulla classe, ma come proprietà della definizione (una colonna, come la rarità);
- la revisione 0026 porta i due flag delle classi dove stanno oggi.
"""

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import func, select

from app import abilita, catalogo, classi
from app import pg_abilita as PA
from app.db import SessionLocal
from app.models import Classe, Npc, Voce, VoceFlag
from conftest import id_classe, id_regno
from migrations.runner import _config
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
    assert (d["nome"], d["tipo"], d["flags"], d["descrizione"]) == ("Incantatore", "passiva", [FLAG], "Chi la possiede è un incantatore.")
    # D112: fra i flag di una passiva ci sono anche i comportamenti, che gli status danno concedendo la passiva
    assert cat["flag"] == [{"v": f, "nome": catalogo.FLAGS[f]}  # D437, D439: due capacità concesse; D446: la fusione ampia
                           for f in (FLAG, "frazionamento", "reazione_improvvisata", "ubiquita", "fusione_ampia", *catalogo.COMPORTAMENTI_ABILITA)]
    assert [a["nome"] for a in cat["abilita"] if FLAG in a["flags"]] == ["Incantatore"]
    # «Mago» la concede, vincolata (D527); nessuna classe ha flag
    m = next(k for k in client.get(K, headers=master).json()["classi"] if k["nome"] == "Mago")
    # D170 (revisione 0050): concede anche il suo equipaggiamento iniziale, come oggetti
    # D397: e la conoscenza di Vis e «Dardo arcano», al grado I
    assert [(x["oggetto"], x["vincolata"]) for x in m["concessioni"] if x["oggetto_tipo"] != "oggetto"] ==         [("Incantatore", True), ("Dardo arcano", False), ("Vis", False)]
    assert m["concessioni"][0]["oggetto_id"] == inc or any(x["oggetto_id"] == inc for x in m["concessioni"])
    assert "flags" not in m
    with SessionLocal() as db:
        fonti = select(Voce.id).where(Voce.tipo.in_(catalogo.TIPI_SENZA_FLAG))
        assert db.scalar(select(func.count()).select_from(VoceFlag).where(VoceFlag.voce_id.in_(fonti))) == 0
    # chi la riceve diventa incantatore, e la scheda dice da dove viene
    did = pg_id(client, master, "Dante")
    assert mago(client, master, did) is False
    c = dai_classe(client, master, did, classe_id=id_classe("Mago"))["character"]
    [p] = ha(c, inc)
    assert p["concessione_id"] is not None and (p["concessa_da"]["fonte"], p["concessa_da"]["vincolata"]) == ("Mago", True)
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
    # «Veggente» la concede non vincolata: cambiata classe, Dante resta incantatore
    veggente = classe(client, master, "Veggente", concessioni=[{"oggetto_id": inc, "vincolata": False}])["id"]
    dai_classe(client, master, did, classe_id=veggente)
    c = dai_classe(client, master, did, classe_id=guerriero)["character"]
    assert c["classe"] == "Guerriero" and len(ha(c, inc)) == 1 and mago(client, master, did) is True
    # non vincolata: chi prende solo una sua specializzazione non la riceve (D80: non eredita le dotazioni)
    evocatore = classe(client, master, "Evocatore", parent_id=veggente)["id"]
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
