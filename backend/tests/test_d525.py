"""D525, le conferme del 10 dicembre:
- un PNG nemico sconfitto dà EXP come una creatura del suo livello, di rarità quella del livello: nella stima
  dell'incontro, alla chiusura dell'incontro della Forgia e alla chiusura dello scontro;
- chi vive in un luogo vive anche in ogni luogo che lo contiene e ne riceve le concessioni (senza cicli);
- una missione rifiutata resta conosciuta, ferma a com'era al rifiuto."""
import pytest
from sqlalchemy import select

from app import abilita as AB
from app import concessioni as CN
from app import fonti_mondo as FM
from app import pg_abilita as PA
from app import regni, regole, ricompense, rules
from app.db import SessionLocal
from app.models import Character, MissioneOffertaPng, Npc, Possedimento, Scontro, Voce
from app.png import archivio
from test_forge import preview, save
from test_missioni import ERIC, KELVIN, M, _ok, apri, chiudi, crea, finale, obiettivo, part
from test_regni import citta

pytestmark = pytest.mark.usefixtures("senza_esempi")


# ---------------------------------------------------------------- l'EXP dei PNG nemici

def _png(nome: str, level: int) -> int:
    with SessionLocal() as db:
        n = Npc(name=nome, level=level)
        db.add(n)
        db.commit()
        return n.id


def _exp_atteso(pg_level: int, livelli: list[int]) -> float:
    """Dalla formula: per ogni nemico il guadagno del canone × il moltiplicatore della rarità del suo livello."""
    with SessionLocal() as db:
        reg = regole.exp(db)
    return sum(rules.exp_gain(pg_level, lv, reg)["pct"]
               * rules.rarity_info(rules.rarity_for_level(lv))["creature_mult"] for lv in livelli)


def _bozza(png: list[dict], creature: list[dict] | None = None) -> dict:
    return {"name": "Agguato", "place": "Ponte", "env": "Foresta", "party": [KELVIN], "level": 100,
            "creatures": creature or [], "png": png}


def test_il_png_nemico_da_exp_nella_stima_e_l_alleato_no(client, master):
    nemico, amico = _png("Brigante", 120), _png("Fra' Teodoro", 120)
    with SessionLocal() as db:
        lv_kelvin = db.get(Character, KELVIN).level
    c = preview(client, master, "encounters", _bozza([{"id": nemico, "lato": "nemici"},
                                                      {"id": amico, "lato": "alleati"}]))["computed"]
    assert c["exp"]["pct"] == pytest.approx(_exp_atteso(100, [120]), rel=1e-6)
    assert c["exp_by_pc"][0]["pct"] == pytest.approx(_exp_atteso(lv_kelvin, [120]), rel=1e-6)
    assert any("Brigante" in x for x in c["exp"]["parts"])
    solo_amico = preview(client, master, "encounters", _bozza([{"id": amico, "lato": "alleati"}]))["computed"]
    assert solo_amico["exp"]["pct"] == 0


def test_la_chiusura_dell_incontro_conta_il_png_nemico(client, master):
    nemico = _png("Brigante", 90)
    r = save(client, master, "encounters", _bozza([{"id": nemico, "lato": "nemici"}]))
    assert r.status_code == 201, r.text
    e = r.json()["entry"]
    assert e["data"]["expPct"] == pytest.approx(_exp_atteso(100, [90]), rel=1e-6)
    with SessionLocal() as db:
        lv_kelvin = db.get(Character, KELVIN).level
    rows = _ok(client.get(f"/api/forge/encounters/{e['id']}/exp", headers=master))["rows"]
    assert rows[0]["full"] == pytest.approx(_exp_atteso(lv_kelvin, [90]), rel=1e-6)


def test_la_chiusura_dello_scontro_da_al_png_la_rarita_del_livello(client):
    nid = _png("Brigante", 60)
    with SessionLocal() as db:
        s = Scontro(name="Prova", state={"combattenti": {"n1": {
            "id": "n1", "lato": "nemici", "nome": "Brigante", "portatore": {"npc_id": nid}, "vivo": False}}})
        n = ricompense.nemici(db, s)[0]
        assert n["livello"] == 60 and n["rarita"] == rules.rarita_chiave(rules.rarity_for_level(60))
        pg = db.get(Character, KELVIN)
        riga = ricompense.righe_exp(db, [pg], ricompense._contati(db, s, None), "intera")[0]
        assert riga["piena"] == pytest.approx(_exp_atteso(pg.level, [60]), rel=1e-6)


# ---------------------------------------------------------------- la catena dei luoghi

def test_chi_vive_nel_quartiere_vive_anche_nella_citta(client, master):
    casa = citta(client, master, "Brina")["id"]
    with SessionLocal() as db:
        passo, voce = AB.crea(db, "skill", "Passo di città").voce_id, AB.crea(db, "skill", "Voce del vicolo").voce_id
        citta_tipo = db.get(Possedimento, casa).tipo_id
        altro = next(v.id for v in db.scalars(select(Voce).where(Voce.tipo == "tipo_possedimento"))
                     if v.id != citta_tipo)
        quartiere = regni.crea_possedimento(db, "Vicolo Stretto", altro, contenitore_id=casa)
        vicolo = regni.crea_possedimento(db, "Corte", altro, contenitore_id=quartiere.id)
        CN.imposta(db, CN.fonte_per(db, "possedimento", casa), [{"oggetto_id": passo, "vincolata": True}])
        CN.imposta(db, citta_tipo, [{"oggetto_id": voce, "vincolata": True}])  # il tipo della città
        n = Npc(name="Ugo", level=3)
        db.add(n)
        db.flush()
        archivio.colloca(db, n, vicolo.id)  # vive nella corte, dentro il quartiere, dentro la città
        assert FM.catena(db, vicolo.id) == [vicolo.id, quartiere.id, casa]
        assert PA.concessa(db, n, passo) is not None and PA.concessa(db, n, voce) is not None
        assert n.id in {x.id for x in FM.abitanti(db, casa)}
        # si trova soltanto dove si trova: la catena è di chi ci vive
        archivio.colloca(db, n, None)
        assert PA.concessa(db, n, passo) is None and PA.concessa(db, n, voce) is None
        archivio.colloca(db, n, vicolo.id)
        # il quartiere esce dalla città: chi ci vive non ci vive più
        regni.modifica_possedimento(db, quartiere.id, contenitore_id=None)
        assert PA.concessa(db, n, passo) is None and PA.concessa(db, n, voce) is None
        regni.modifica_possedimento(db, quartiere.id, contenitore_id=casa)
        assert PA.concessa(db, n, passo) is not None
        # un ciclo scritto nei dati non blocca la catena
        db.get(Possedimento, casa).contenitore_id = vicolo.id
        db.flush()
        assert sorted(FM.catena(db, vicolo.id)) == sorted([vicolo.id, quartiere.id, casa])
        assert FM.contenuti(db, [casa]) == {casa, quartiere.id, vicolo.id}
        db.rollback()


# ---------------------------------------------------------------- la missione rifiutata

def _offri_e_rifiuta(client, master, p1, mid: int) -> int:
    piero = _ok(client.post("/api/npcs", json={"name": "Piero"}, headers=master), 201)["id"]
    oid = _ok(client.post(f"{M}/{mid}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": piero},
                          headers=master), 201)["offerta_png_id"]
    _ok(client.post(f"{M}/offerte-png/{oid}", json={"esito": "rifiuta"}, headers=p1))
    with SessionLocal() as db:  # il rifiuto è di un'ora prima: ciò che segue è «dopo», anche nello stesso secondo
        db.get(MissioneOffertaPng, oid).decisa_at = "2000-01-01T00:00:00+00:00"
        db.commit()
    return oid


def _vista(client, p1, mid: int) -> dict | None:
    return next((m for m in _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))["missioni"] if m["id"] == mid),
                None)


def test_la_missione_rifiutata_resta_conosciuta_ma_ferma(client, master, p1):
    m = crea(client, master, titolo="La cantina di Piero")
    prima = obiettivo(client, master, missione_id=m["id"], testo="Scendere in cantina")["obiettivo_id"]
    with SessionLocal() as db:  # nato prima del rifiuto
        from app.models import MissioneObiettivo
        db.get(MissioneObiettivo, prima).creato_at = "1999-01-01T00:00:00+00:00"
        db.commit()
    _offri_e_rifiuta(client, master, p1, m["id"])
    v = _vista(client, p1, m["id"])
    assert v is not None and v["ferma_al"] == "2000-01-01T00:00:00+00:00"
    assert [o["id"] for o in v["obiettivi"]] == [prima]
    # dopo il rifiuto: un obiettivo nuovo e una chiusura riuscita di chi la porta avanti
    obiettivo(client, master, missione_id=m["id"], testo="Trovare il vino")
    fid = finale(client, master, missione_id=m["id"], titolo="Fatto")["finali"][0]["id"]
    d = apri(client, master, m["id"], tid=ERIC)
    pid = d["partecipazione_id"]
    pf = next(f["id"] for f in part(d, pid)["finali"] if f["titolo"] == "Fatto")
    chiudi(client, master, pid, pf, obiettivi_aperti=[{"obiettivo_id": o["id"], "esito": "fatto"}
                                                     for o in part(d, pid)["obiettivi"]])
    assert fid
    v = _vista(client, p1, m["id"])
    assert [o["id"] for o in v["obiettivi"]] == [prima]  # non vede l'obiettivo nato dopo
    assert v["chiusure"] == 0 and v["partecipazioni"] == []  # né la chiusura di Eric
    assert _ok(client.get(f"{M}/{m['id']}", headers=master))["chiusure"] == 1
    # «Me la prendo» passa da un'offerta nuova
    assert client.post(f"{M}/{m['id']}/prendi", json={"pg_id": KELVIN}, headers=p1).status_code == 409


def test_la_missione_conosciuta_anche_per_altra_via_non_e_ferma(client, master, p1):
    m = crea(client, master, titolo="La fiera", pubblica=True)
    _offri_e_rifiuta(client, master, p1, m["id"])
    v = _vista(client, p1, m["id"])
    assert v is not None and v["ferma_al"] is None
