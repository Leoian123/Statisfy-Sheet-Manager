"""D554: le offerte che non sono oggetti (tavolo di gruppo del 16/12, risposta dell'autore del 17/12).
- Un'offerta del Master può dare a un PG una voce del catalogo che non è un oggetto (una razza, un titolo…), con il
  `dai` del suo tipo; tutto o niente.
- Il destinatario può rimandarla: resta aperta, con l'ora in cui l'ha rimandata.
- Ogni cambio di razza lascia una riga di storia, con i nomi di allora."""
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Character, Voce
from test_offerte import KELVIN, O, _npc, _ok, _oggetto


def _razza(nome: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == "razza", Voce.nome == nome))


def _razza_di(pg: int) -> int | None:
    with SessionLocal() as db:
        return db.get(Character, pg).razza_id


def _offri(client, master, doni, **altro):
    return client.post(O, headers=master, json={"da": {"tipo": "npc", "id": _npc(client, master)},
                                                "a": {"tipo": "pg", "id": KELVIN}, "doni": doni, **altro})


def test_d554_un_offerta_da_una_razza_e_il_cambio_lascia_storia(client, master, p1):
    elfo = _razza("Elfo")
    prima = _razza_di(KELVIN)
    assert elfo and prima != elfo
    off = _ok(_offri(client, master, [{"voce_id": elfo}], nota="Il patto del bosco"), 201)
    assert off["doni"] == [{"id": off["doni"][0]["id"], "voce_id": elfo, "nome": "Elfo", "tipo": "razza", "tipo_nome": "Razza",
                          "durata_s": None, "sapere": False}]
    _ok(client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "accetta"}))
    assert _razza_di(KELVIN) == elfo
    storia = _ok(client.get(f"/api/characters/{KELVIN}", headers=p1))["razza_storia"]
    assert storia[0]["dopo_id"] == elfo and storia[0]["dopo"] == "Elfo" and storia[0]["prima_id"] == prima


def test_d554_tutto_o_niente_se_il_dono_non_si_da(client, master, p1):
    elfo = _razza("Elfo")
    _ok(client.put(f"/api/razze/pg/{KELVIN}", headers=master, json={"razza_id": elfo}))  # è già elfo
    corone = _oggetto("Corona")
    off = _ok(_offri(client, master, [{"voce_id": elfo}],
                     voci=[{"lato": "dai", "oggetto_id": corone, "quantita": 3, "dal_catalogo": True}]), 201)
    r = client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "accetta"})
    assert r.status_code == 422 and "Elfo" in r.text
    assert _ok(client.get(f"{O}?pg_id={KELVIN}", headers=p1))[0]["stato"] == "aperta"  # niente è passato


def test_d554_i_doni_li_offre_il_master_a_un_pg_e_non_sono_oggetti(client, master, p1):
    elfo = _razza("Elfo")
    r = client.post(O, headers=p1, json={"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": 2},
                                         "doni": [{"voce_id": elfo}]})
    assert r.status_code == 403
    r = client.post(O, headers=master, json={"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": _npc(client, master)},
                                             "doni": [{"voce_id": elfo}]})
    assert r.status_code == 422
    assert _offri(client, master, [{"voce_id": _oggetto("Corona")}]).status_code == 422  # un oggetto va fra le voci
    assert _offri(client, master, [{"voce_id": elfo, "durata_s": 60}]).status_code == 422  # una razza non dura


def test_d554_rimanda_lascia_l_offerta_aperta(client, master, p1):
    off = _ok(_offri(client, master, [{"voce_id": _razza("Elfo")}]), 201)
    out = _ok(client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "rimanda"}))
    assert out["stato"] == "aperta" and out["rimandata_at"] and out["puoi"]["decidere"]
    assert any("ci pensa" in n for n in out["note"])
    assert client.post(f"{O}/{off['id']}", headers=master, json={"esito": "ritira"}).status_code == 200


def test_d554_il_pg_nuovo_nasce_della_sua_razza_senza_storia(client, p2):
    from test_0136_razza_di_partenza import _pg
    pg = _pg(client, p2, "NuovoDcinque")
    assert pg["razza"] is not None and pg["razza_storia"] == []  # la razza di partenza non è un cambio


def test_d554_togliere_e_ridare_la_razza_sono_cambi(client, master):
    with SessionLocal() as db:
        from app import razze
        c = db.get(Character, KELVIN)
        n = len(razze.storia(db, c))
        razze.assegna(db, c, None)  # tolta: è un cambio
        assert len(razze.storia(db, c)) == n + 1 and razze.storia(db, c)[0]["dopo_id"] is None
        razze.assegna(db, c, _razza("Elfo"))  # di nuovo una razza, dopo averla persa: è un cambio
        assert len(razze.storia(db, c)) == n + 2 and razze.storia(db, c)[0]["prima_id"] is None
        db.rollback()

