"""D368: le etichette sono voci del catalogo, e l'editor delle meccaniche sceglie ogni voce per id (revisione 0078;
docs/migrazione/REGOLE/etichette.md).

- un'etichetta è una voce di tipo `etichetta` (nome, altri nomi, descrizione, stato), con il suo editor nel catalogo;
- in una meccanica salvata è `voce:<id>` (fra le etichette, nel rider, citata `#voce:<id>`); un nome che il catalogo
  non ha nasce abbozzo, ed entra in «Da completare»; una sfera o un dio restano la loro voce;
- l'editor riceve tutto per id (`mech_nomi`) e un vocabolario per id (`GET /api/forge/meta` → `mech.voci`);
- rinominare un'etichetta non rompe nulla;
- il motore confronta le etichette per id, e riconosce per nome quelle che scrive da sé (l'«Arma» dell'attacco base);
- la revisione 0078 converte le etichette scritte come testo, è idempotente e torna indietro."""
import logging
import random

from alembic import command
import pytest
from sqlalchemy import select, update

from app import abilita as AB
from app import catalogo, etichette
from app import engine as E
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Voce
from migrations.runner import _config, verifica
from test_d105_d106 import del_catalogo, hp, passiva, usa
from test_engine import base_state

C = "/api/catalogo/etichette"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def _voce(db, tipo, nome) -> Voce:
    v = catalogo.trova(db, tipo, nome)
    assert v is not None, nome
    return v


def _vis(db) -> int:
    return _voce(db, "sfera", "Vis").id


def test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor(client, master, p1):
    r = _ok(client.post(C, json={"nome": "Freccia", "descrizione": "Vola verso il bersaglio.", "alias": ["Dardo"]},
                        headers=master), 201)
    pid = r["id"]
    e = next(x for x in r["etichette"] if x["id"] == pid)
    assert (e["nome"], e["alias"], e["descrizione"], e["abbozzo"], e["archiviata"]) == (
        "Freccia", ["Dardo"], "Vola verso il bersaglio.", False, False)
    _ok(client.post(C, json={"nome": "freccia"}, headers=master), 422)          # il nome è già preso
    _ok(client.post(C, json={"nome": "Dardo"}, headers=master), 422)               # anche come altro nome
    # nata al volo è un abbozzo, ed è «da completare»; il Master la cura e diventa definita
    ab = _ok(client.post(C, json={"nome": "Lama", "abbozzo": True}, headers=master), 201)["id"]
    righe = _ok(client.get("/api/catalogo/da-completare", headers=master))["righe"]
    assert {"tipo": "etichetta", "tipo_nome": "Etichetta", "id": ab} .items() <= next(x for x in righe if x["id"] == ab).items()
    _ok(client.patch(f"{C}/{ab}", json={"descrizione": "Ogni arma da taglio."}, headers=master))
    assert ab not in [x["id"] for x in _ok(client.get("/api/catalogo/da-completare", headers=master))["righe"]]
    # archiviata non si propone più all'editor; ripristinata torna
    _ok(client.post(f"{C}/{pid}/archivia", headers=master))
    assert TD.rif_voce(pid) not in _ok(client.get("/api/forge/meta", headers=master))["mech"]["voci"]["etichette"]
    _ok(client.post(f"{C}/{pid}/ripristina", headers=master))
    assert TD.rif_voce(pid) in _ok(client.get("/api/forge/meta", headers=master))["mech"]["voci"]["etichette"]
    _ok(client.post(C, json={"nome": "Rubata"}, headers=p1), 403)                  # solo il Master
    _ok(client.patch(f"{C}/999999", json={"nome": "X"}, headers=master), 404)


def test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo(client, master):
    mech = M(EFF("danno", F("fissa", min=3), evento="dopo_abilita", trig={"abilita": "#Tuono"}),
             tipo="passiva", etichette=["Tuono", "Vis", "  tuono "],
             rider=[{"etichetta": "#Tuono", "grado": 1}],
             interazioni=[{"dopo": "#Vis", "entro_turni": 2, "effetto": EFF("danno", F("fissa", min=4))}])
    a = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Eco del tuono", "mech": mech}, headers=master), 201)
    with SessionLocal() as db:
        tuono, vis = _voce(db, "etichetta", "Tuono"), _vis(db)
        assert tuono.stato == "abbozzo"                                           # nata al volo (D6)
        salvata = db.get(Abilita, a["id"]).mech
        assert AB.solo_riferimenti(salvata) == []                                 # nessun nome resta
    t, s = TD.rif_voce(tuono.id), TD.rif_voce(vis)
    assert salvata["etichette"] == [t, s]                                         # due nomi della stessa: una volta
    assert salvata["rider"][0]["etichetta"] == t
    assert salvata["effetti"][0]["trigger"]["abilita"] == "#" + t
    assert salvata["interazioni"][0]["dopo"] == "#" + s                           # una sfera resta la sfera
    # l'editor riceve tutto per id, e il vocabolario ne dice il nome
    c = next(x for x in _ok(client.get("/api/abilita", headers=master))["abilita"] if x["id"] == a["id"])
    assert c["mech_nomi"] == salvata
    assert "Tuono" in c["mech_testo"] and "voce:" not in c["mech_testo"]
    voci = _ok(client.get("/api/forge/meta", headers=master))["mech"]["voci"]
    assert voci["etichette"][t] == {"nome": "Tuono", "abbozzo": True, "gruppo": "Etichette"}
    assert voci["etichette"][s]["gruppo"] == "Sfere" and voci["abilita"]["attacco"]["nome"] == "Attacco"
    assert voci["abilita"][TD.rif_voce(a["id"])]["nome"] == "Eco del tuono"
    assert "fisico" in voci["tipi_danno"] and s in voci["tipi_danno"] and s in voci["sfere"]
    assert "precisione" in voci["stat_combattimento"] and all(k.startswith("voce:") for k in voci["statistiche"])
    assert any(v["nome"] == "MP" for v in voci["risorse"].values())
    # rimandata com'è (per id, come la manda l'editor) si salva uguale
    _ok(client.patch(f"/api/abilita/{a['id']}", json={"mech": c["mech_nomi"]}, headers=master))
    with SessionLocal() as db:
        assert db.get(Abilita, a["id"]).mech == salvata
    # un id che non è un'etichetta, una sfera o un dio è rifiutato
    r = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Strana", "mech": M(
        EFF("danno", F("fissa", min=1)), tipo="passiva", etichette=["voce:999999"])}, headers=master), 422)
    assert "etichetta" in r["detail"]


def test_rinominare_un_etichetta_non_rompe_nulla(client, master):
    pid = _ok(client.post(C, json={"nome": "Freccia"}, headers=master), 201)["id"]
    mech = M(EFF("danno", F("fissa", min=1)), tipo="passiva", rider=[{"etichetta": "freccia", "grado": 1}])
    aid = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Mira", "mech": mech}, headers=master), 201)["id"]
    with SessionLocal() as db:
        prima = db.get(Abilita, aid).mech
    assert prima["rider"][0]["etichetta"] == TD.rif_voce(pid)
    _ok(client.patch(f"{C}/{pid}", json={"nome": "Freccia"}, headers=master))
    with SessionLocal() as db:
        assert db.get(Abilita, aid).mech == prima                                 # nessun riferimento cambia
        assert etichette.trova(db, "Freccia").id == pid                        # il nome di prima resta un altro nome
    c = next(x for x in _ok(client.get("/api/abilita", headers=master))["abilita"] if x["id"] == aid)
    assert "Freccia" in c["mech_testo"]
    # scritta ancora con il nome di prima, è la stessa
    m2 = M(EFF("danno", F("fissa", min=1)), tipo="passiva", etichette=["Freccia"])
    a2 = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Mira 2", "mech": m2}, headers=master), 201)["id"]
    with SessionLocal() as db:
        assert db.get(Abilita, a2).mech["etichette"] == [TD.rif_voce(pid)]


def test_il_motore_confronta_le_etichette_per_id():
    """Rider e «dopo un'abilità con #etichetta» per id; l'«Arma» dell'attacco base, scritta dal motore con il nome, è
    l'etichetta del catalogo con quel nome."""
    freccia, arma = "voce:500", "voce:501"
    dardo = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False,
              etichette=[freccia])
    rider = passiva(rider=[{"etichetta": freccia, "effetto": EFF("danno", F("fissa", tipo="fisico", min=7))}])
    dopo = passiva(EFF("danno", F("fissa", tipo="fisico", min=5), evento="dopo_abilita", trig={"abilita": "#" + freccia}))
    lama = passiva(rider=[{"etichetta": arma, "effetto": EFF("danno", F("fissa", tipo="fisico", min=3))}])
    s = base_state([del_catalogo("Dardo", dardo, 1, 100), del_catalogo("Spinta", rider, 2, 200),
                    del_catalogo("Eco", dopo, 3, 300), del_catalogo("Lama", lama, 4, 400)])
    s["catalogo_status"]["etichette"] = {"arma": 501, "freccia": 500}
    usa(s, "ist:1", ["n2"])
    assert hp(s, "n2") == 1000 - 10 - 7 - 5                                      # rider e «dopo #Freccia»: per id
    E.act(s, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "forza": True}, random.Random(1),
          mode="max", reactions=False)
    assert hp(s, "n1") == 1000 - 50 - 3                                          # «Arma» del motore = voce:501
    # senza l'etichetta nel catalogo l'attacco base resta «arma»: il rider per id non lo raggiunge
    s = base_state([del_catalogo("Lama", lama, 4, 400)])
    E.act(s, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "forza": True}, random.Random(1),
          mode="max", reactions=False)
    assert hp(s, "n1") == 1000 - 50


@pytest.mark.revisione
def test_revisione_0078_converte_le_etichette_ed_e_idempotente(client, master, caplog):
    aid = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Vecchia", "mech": M(
        EFF("danno", F("fissa", min=1)), tipo="passiva")}, headers=master), 201)["id"]
    with SessionLocal() as db:
        vis = _vis(db)
        esistente = etichette.crea(db, "Freccia", alias=["Dardo"]).id
        db.commit()
    # una meccanica salvata prima di D368: le etichette sono testo
    a_nomi = M(EFF("danno", F("fissa", min=3), evento="dopo_abilita", trig={"abilita": "#Tuono"}), tipo="passiva",
               etichette=["Tuono", "Vis", "dardo"], rider=[{"etichetta": "tuono", "grado": 1}],
               interazioni=[{"dopo": "#Fulmine", "entro_turni": 1, "effetto": EFF("danno", F("fissa", min=2))}])
    with SessionLocal() as db:
        db.get(Abilita, aid).mech = a_nomi
        db.commit()
    # il registro torna alla 0077 senza toccare le voci: l'etichetta «Freccia» c'è già e si riusa
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0131")  # D522: prima delle colonne del portatore unico
        command.stamp(_config(conn), "0077")
        conn.commit()
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"), engine.connect() as conn:
        command.upgrade(_config(conn), "head")
    assert "Revisione 0078: " in caplog.text and "2 etichette nate abbozzo, 1 riusate" in caplog.text
    with SessionLocal() as db:
        m = db.get(Abilita, aid).mech
        tuono, fulmine = _voce(db, "etichetta", "Tuono"), _voce(db, "etichetta", "Fulmine")
        assert tuono.stato == fulmine.stato == "abbozzo"
        assert AB.solo_riferimenti(m) == []
    t = TD.rif_voce(tuono.id)
    assert m["etichette"] == [t, TD.rif_voce(vis), TD.rif_voce(esistente)]
    assert m["rider"][0]["etichetta"] == t and m["effetti"][0]["trigger"]["abilita"] == "#" + t
    assert m["interazioni"][0]["dopo"] == "#" + TD.rif_voce(fulmine.id)
    # idempotente: una seconda volta nulla da convertire, nessuna voce nuova
    caplog.clear()
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"), engine.connect() as conn:
        command.downgrade(_config(conn), "0077")
        # all'indietro i riferimenti tornano nomi e le etichette lasciano il catalogo
    with SessionLocal() as db:
        giu = db.scalar(select(Abilita.mech).where(Abilita.voce_id == aid))
        assert db.query(Voce).filter(Voce.tipo == "etichetta").count() == 0
    assert giu["etichette"] == ["Tuono", TD.rif_voce(vis), "Freccia"] and giu["rider"][0]["etichetta"] == "Tuono"
    assert giu["interazioni"][0]["dopo"] == "#Fulmine"
    assert "Revisione 0078, all'indietro" in caplog.text
    engine.dispose()
    with engine.connect() as conn:
        command.upgrade(_config(conn), "head")
    caplog.clear()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0077")
    engine.dispose()
    with SessionLocal() as db:
        db.execute(update(Abilita).where(Abilita.voce_id == aid).values(mech=m))  # già per id: nulla da fare
        db.commit()
    with SessionLocal() as db:
        n_prima = db.query(Voce).count()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"), engine.connect() as conn:
        command.upgrade(_config(conn), "head")
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert db.get(Abilita, aid).mech["etichette"][1:] == m["etichette"][1:]
        assert db.query(Voce).count() >= n_prima
