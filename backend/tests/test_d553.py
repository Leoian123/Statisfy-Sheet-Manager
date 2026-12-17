"""D553: come si chiude uno scontro (tavolo di gruppo del 16/12, risposta dell'autore del 17/12).
- Il bottino di un incontro della Forgia è un elenco di oggetti del catalogo con la quantità (`incontro_bottino`); il
  testo libero (`lootNote`) resta accanto come contratto.
- Alla vittoria (un nemico abbattuto, catturato o arreso) la chiusura dello scontro lo propone, e il Master lo dà.
- Gli esiti «arreso» e «allenamento» valgono la parte dell'EXP della loro regola (`exp_arresi_fattore`,
  `exp_allenamento_fattore`), che il Master cambia."""
import pytest
from sqlalchemy import select

from app import regole
from app.db import SessionLocal
from app.models import IncontroBottino
from test_d506_scontro import S, _chiudi, _ok
from test_forge import save
from test_oggetti_a import nuovo


def _incontro(client, master, bottino, nota="Una zanna e qualche moneta"):
    d = {"name": "Lupi al guado", "place": "Guado", "env": "Foresta", "party": [1], "level": 1,
         "creatures": [{"name": "Lupo", "level": 200, "rarity": "Comune", "size": "Normale", "count": 1}],
         "lootNote": nota, "bottino": bottino}
    return save(client, master, "encounters", d)


def test_d553_il_bottino_dell_incontro_e_fatto_di_oggetti_e_tiene_il_testo(client, master):
    zanna = nuovo(client, master, nome="Zanna di lupo D553")["id"]
    r = _incontro(client, master, [{"oggetto_id": zanna, "quantita": 2}, {"oggetto_id": zanna, "quantita": 1}])
    assert r.status_code == 201, r.text
    e = r.json()["entry"]
    assert e["data"]["loot"]["items"] == [{"oggetto_id": zanna, "nome": "Zanna di lupo D553", "quantita": 3}]
    assert e["data"]["loot"]["note"] == "Una zanna e qualche moneta"  # il testo resta
    with SessionLocal() as db:
        righe = list(db.scalars(select(IncontroBottino).where(IncontroBottino.incontro_id == e["id"])))
        assert [(x.oggetto_id, x.quantita) for x in righe] == [(zanna, 3)]
        from app.models import ForgeEntry
        assert "items" not in (db.get(ForgeEntry, e["id"]).data.get("loot") or {})  # non in `data`: nella tabella


def test_d553_un_oggetto_che_non_e_nel_catalogo_non_entra(client, master):
    r = _incontro(client, master, [{"oggetto_id": 987654, "quantita": 1}])
    assert r.status_code == 422 and "bottino" in r.text
    zanna = nuovo(client, master, nome="Zanna D553 b")["id"]
    assert _incontro(client, master, [{"oggetto_id": zanna, "quantita": 0}]).status_code == 422


def test_d553_riscrivere_l_incontro_riscrive_il_bottino(client, master):
    a = nuovo(client, master, nome="Pelle D553")["id"]
    b = nuovo(client, master, nome="Carne D553")["id"]
    eid = _incontro(client, master, [{"oggetto_id": a, "quantita": 1}]).json()["entry"]["id"]
    d = {"name": "Lupi al guado", "place": "Guado", "env": "Foresta", "party": [1], "level": 1,
         "creatures": [{"name": "Lupo", "level": 200, "rarity": "Comune", "size": "Normale", "count": 1}],
         "bottino": [{"oggetto_id": b, "quantita": 4}]}
    r = client.put(f"/api/forge/entries/{eid}", json={"kind": "encounters", "draft": d}, headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["entry"]["data"]["loot"]["items"] == [{"oggetto_id": b, "nome": "Carne D553", "quantita": 4}]


def test_d553_alla_vittoria_la_chiusura_propone_il_bottino_dell_incontro(client, master):
    zanna = nuovo(client, master, nome="Zanna D553 c", impilabile=True)["id"]
    eid = _incontro(client, master, [{"oggetto_id": zanna, "quantita": 2}]).json()["entry"]["id"]
    sc = _ok(client.post(S, json={"encounter_id": eid}, headers=master))
    _chiudi(client, master, sc["id"])
    pv = _ok(client.get(f"{S}/{sc['id']}/ricompense", headers=master))
    assert pv["bottino_incontro"] == [{"oggetto_id": zanna, "nome": "Zanna D553 c", "quantita": 2}]
    assert pv["vittoria"] is False  # il lupo è ancora in piedi
    assert {x["esito"] for x in pv["esiti"]} >= {"arreso", "allenamento"}
    cid = pv["nemici"][0]["cid"]
    out = _ok(client.post(f"{S}/{sc['id']}/ricompense", headers=master, json={
        "nemici": [{"cid": cid, "esito": "arreso"}], "bottino": [{"a": 1, "oggetto_id": zanna, "quantita": 2}]}))
    assert out["bottino"][0]["quantita"] == 2 and out["bottino"][0]["oggetto_id"] == zanna


@pytest.mark.parametrize("esito,chiave", [("arreso", "exp_arresi_fattore"), ("allenamento", "exp_allenamento_fattore")])
def test_d553_arreso_e_allenamento_valgono_la_parte_della_loro_regola(client, master, esito, chiave):
    from test_d506_scontro import _scontro
    sc = _scontro(client, master, livello=200)
    _chiudi(client, master, sc["id"])
    piena = _ok(client.get(f"{S}/{sc['id']}/ricompense", headers=master))
    with SessionLocal() as db:
        fattore = regole.valore(db, chiave)
        regole.imposta(db, chiave, 0.25)
        db.commit()
    try:
        out = _ok(client.post(f"{S}/{sc['id']}/ricompense", headers=master,
                              json={"nemici": [{"cid": "n1", "esito": esito}]}))
        # la parte è il 25% di ciò che lo stesso nemico dà abbattuto (calcolata dalla formula, con una tolleranza)
        from app import rules
        with SessionLocal() as db:
            reg = regole.exp(db)
        lv = piena["exp"][0]["livello"]
        intera = rules.exp_for(lv, [{"level": 200, "rarity": piena["nemici"][0]["rarita"], "count": 1}], reg)["pct"]
        attesa = rules.exp_for(lv, [{"level": 200, "rarity": piena["nemici"][0]["rarita"], "count": 1,
                                     "esito": esito}], reg)["pct"]
        assert attesa == pytest.approx(intera * 0.25, rel=1e-6)
        assert out["exp"][0]["piena"] == pytest.approx(attesa, rel=1e-3)
    finally:
        with SessionLocal() as db:
            regole.imposta(db, chiave, fattore)
            db.commit()


def test_d553_i_semi_arreso_come_abbattuto_allenamento_meta():
    assert regole.EXP["exp_arresi_fattore"] == 1.0  # D506: arreso vale come abbattuto
    assert regole.EXP["exp_allenamento_fattore"] == 0.5  # seme provvisorio (D26)
