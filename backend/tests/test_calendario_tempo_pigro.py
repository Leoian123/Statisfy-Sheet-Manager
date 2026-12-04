"""D388 (studio del calendario, passo 7; D205, D379; revisione 0092): il tempo pigro. Un PNG o un esemplare rimasto
indietro sull'orologio vive il tempo che gli manca, come un riposo, quando qualcuno lo legge; chi quel tempo l'ha già
vissuto (scelto in «Il tempo passa», o in uno scontro) non lo rivive; un esemplare morto non vive; l'orologio che torna
indietro non toglie il tempo vissuto."""
from sqlalchemy import select

from app import creature, risorse, tempo
from app.db import SessionLocal
from app.models import CreaturaIstanza, Npc, TempoVissuto
from app.serialize import bearer_input, maxes_of, resources_of

GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100 (D269)


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _orologio(client, master, a):
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": a}, headers=master))


def _npc_ferito(client, master) -> tuple[int, float]:
    """Un PNG nuovo con gli HP a 1 (scritti e salvati), all'ora di adesso; ritorna (id, massimo degli HP)."""
    nid = _ok(client.post("/api/png/nuovo", headers=master, json={"ruolo": "cittadino", "zona": "alba-chiara", "seme": 3,
                                                                  "salva": True}))["npc"]["id"]
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        ri = bearer_input(n)
        risorse.scrivi(n, {"hp": 1}, ri)
        mx = maxes_of(ri)["hp"]
        tempo.ha_vissuto(db, [n])
        db.commit()
        return n.id, mx


def _hp(npc_id: int) -> float:
    with SessionLocal() as db:
        return resources_of(bearer_input(db.get(Npc, npc_id)))["hp"]


def _vissuto(npc_id: int) -> int:
    with SessionLocal() as db:
        return db.scalar(select(TempoVissuto.ora).where(TempoVissuto.npc_id == npc_id))


def test_chi_resta_indietro_vive_il_tempo_come_un_riposo_quando_lo_si_legge(client, master):
    nid, mx = _npc_ferito(client, master)
    assert _hp(nid) == 1
    _orologio(client, master, T0 + GIORNO)  # un giorno dopo: nessuno l'ha scelto
    assert _hp(nid) == mx  # letto, ha riposato (in 8 ore di riposo ogni risorsa torna al massimo)
    # una lettura senza salvare non scrive: il recupero si rifà uguale alla prossima lettura
    assert _vissuto(nid) == T0
    # chi scrive lo mette in pari: da lì il tempo non si rivive
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        risorse.scrivi(n, {"hp": 2}, bearer_input(n))
        db.commit()
    assert _vissuto(nid) == T0 + GIORNO and _hp(nid) == 2
    # l'orologio indietro non toglie il tempo vissuto; avanti fino a lì non lo rifà vivere
    _orologio(client, master, T0)
    assert _hp(nid) == 2
    _orologio(client, master, T0 + GIORNO)
    assert _hp(nid) == 2
    _orologio(client, master, T0 + GIORNO + 60)  # oltre: riprende a vivere
    assert _hp(nid) > 2


def test_chi_ha_vissuto_il_tempo_scelto_non_lo_rivive(client, master):
    nid, mx = _npc_ferito(client, master)
    ctx = next(c for c in _ok(client.get("/api/tempo/contesti", headers=master))["contesti"] if c["riposo"])
    r = _ok(client.post("/api/tempo/avanza", json={"portatori": [{"tipo": "npc", "id": nid}], "secondi": 60,
                                                   "contesto_id": ctx["id"]}, headers=master))
    hp = next(p for p in r["personaggi"] if p["tipo"] == "npc")["resources"]["hp"]
    assert 1 < hp < mx and _vissuto(nid) == T0 + 60
    assert _hp(nid) == hp  # l'orologio è a T0 + 60: niente da rivivere
    # il Master lo fa passare solo per lui (D268): ha vissuto oltre il mondo
    _ok(client.post("/api/tempo/avanza", json={"portatori": [{"tipo": "npc", "id": nid}], "secondi": 60,
                                               "contesto_id": ctx["id"], "muove_orologio": False}, headers=master))
    assert _vissuto(nid) == T0 + 120
    hp2 = _hp(nid)
    _orologio(client, master, T0 + 120)  # il mondo lo raggiunge: niente da rivivere
    assert _hp(nid) == hp2


def test_un_esemplare_vive_un_morto_no_e_chi_nasce_vive_da_allora(client, master):
    with SessionLocal() as db:
        specie = creature.trova_o_crea(db, "Lupo del tempo pigro")
        vivo = CreaturaIstanza(creatura_id=specie.voce_id, viva=True)
        morto = CreaturaIstanza(creatura_id=specie.voce_id, viva=False)
        db.add_all([vivo, morto])
        db.commit()
        # chi nasce ha vissuto fino all'ora a cui nasce
        assert {db.scalar(select(TempoVissuto.ora).where(TempoVissuto.creatura_id == x.id)) for x in (vivo, morto)} \
            == {T0}
        ids = vivo.id, morto.id
    _orologio(client, master, T0 + GIORNO)
    with SessionLocal() as db:
        vivo, morto = (db.get(CreaturaIstanza, i) for i in ids)
        assert tempo.vivi(db, morto) is None  # un morto non vive (ma ha vissuto: da morto)
        esito = tempo.vivi(db, vivo)
        assert esito is not None and esito["portatore"] is vivo
        assert tempo.vivi(db, vivo) is None  # una volta sola
        db.commit()
        assert {db.scalar(select(TempoVissuto.ora).where(TempoVissuto.creatura_id == i)) for i in ids} == {T0 + GIORNO}


def test_chi_combatte_ha_vissuto_i_turni(client, master):
    nid, _ = _npc_ferito(client, master)
    _orologio(client, master, T0 + 30)
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        tempo.ha_vissuto(db, [n])  # come fa lo scontro a ogni round: il motore ha già fatto passare i turni
        assert tempo.vivi(db, n) is None
        db.commit()
    assert _hp(nid) == 1 and _vissuto(nid) == T0 + 30
