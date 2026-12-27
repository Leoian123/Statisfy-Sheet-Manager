"""D706, D707 (revisione 0172): i terreni di caccia e le prede delle routine.

Una routine cerca la preda nel terreno e ci combatte con il motore del tavolo. Chi vince prende EXP e bottino; una preda può
scappare; una condizione di stop a metà, o una preda migliore, portano lo scontro al tavolo com'era."""
import random

import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import caccia, creature, famigli, regole, rules, terreni
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import (Character, Creatura, CreaturaIstanza, OggettoIstanza, Possedimento, Rarita, Scontro, TerrenoCaccia, TerrenoVinte, Ticket, User)
from test_d344_d350 import specie
from test_d541_recupero import ORA, _presente, _routine
from test_d699_manuale import _oggetto
from test_d703_trappole import _hp_id, _vita
from test_presenti import GIORNO, KELVIN, _ok
from test_routine_esiti import _salta, _voci
from test_routine_modello import _contesto

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
C = "/api/catalogo/creature"
T = "/api/terreni"
FORTE = M(EFF("danno", F("fissa", tipo="puro", min=10 ** 7)), tipo="attacco", mp=0, tiro_colpire=False)
NIENTE = M(EFF("danno", F("fissa", tipo="puro", min=0)), tipo="attacco", mp=0, tiro_colpire=False)


@pytest.fixture(autouse=True)
def dadi(monkeypatch):
    monkeypatch.setattr(caccia, "CASO", random.Random(7))


def _abilita(client, master, nome, mech) -> int:
    return _ok(client.post("/api/abilita", json={"nome": nome, "tipo": "attiva", "mech": mech}, headers=master), 201)["id"]


def _specie(client, master, nome="Goblin minatore", abilita=(), oggetti=(), **campi) -> int:
    r = _ok(client.post(C, headers=master, json={
        "nome": nome, "concessioni": [{"oggetto_id": i} for i in (*abilita, *oggetti)], **campi}), 201)
    return next(x["id"] for x in r["creature"] if x["nome"] == nome)


def _terreno(client, master, sid, livello=(5, 5), ogni_s=ORA, nome="Cunicoli dei goblin", **campi) -> dict:
    return _ok(client.post(T, headers=master, json={"nome": nome, "specie": [
        {"specie_id": sid, "livello_da": livello[0], "livello_a": livello[1], "ogni_s": ogni_s}], **campi}), 201)


def _caccia(client, master, sid, t, *, mech=FORTE, passo_s=None, **kw) -> dict:
    """Kelvin va a caccia, con «Colpo di prova», per `passo_s` o finché ne trova una."""
    ab = dai_abilita(client, master, KELVIN, "Colpo di prova", mech)
    return _routine(client, master, [{"abilita_id": ab["abilita_id"], "terreno_id": t["id"], "specie_id": sid,
                                      **({"durata_s": passo_s} if passo_s else {})}], **kw)


def _esito(client, h) -> dict:
    return next(v["esito"] for v in _voci(client, h, _presente() - 30 * GIORNO if _presente() > 30 * GIORNO else 0, _presente() + GIORNO) if v.get("esito"))


def _exp() -> tuple[int, float]:
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        return pg.level, float(pg.exp_pct or 0)


def _esemplari() -> int:
    with SessionLocal() as db:
        return len(list(db.scalars(select(CreaturaIstanza.id))))


def test_chi_vince_prende_exp_e_bottino_e_il_tempo_passa(client, master):
    oro = _oggetto(client, master, "Cobalto grezzo")
    with SessionLocal() as db:
        db.get(Character, KELVIN).level = 5  # del livello della preda
        db.commit()
    sid = _specie(client, master, oggetti=(oro,))
    t = _terreno(client, master, sid)
    _caccia(client, master, sid, t)
    _vita(_vita()[1])
    prima, quanti, p0 = _exp(), _esemplari(), _presente()
    e = _salta(client, master, p0 + GIORNO)
    assert e["a"] == p0 + GIORNO and e["scontro"] is None and e["caduta"] is None
    x = _esito(client, master)
    (preda,) = x["prede"]
    # due ore di blocco, un'ora per trovarne una, e qualche turno di scontro: la seconda non ci sta più
    assert (preda["nome"], preda["livello"], preda["finale"], preda["quante"]) == ("Goblin minatore", 5, "vinta", 1)
    assert ORA < x["vissuto_s"] < 2 * ORA and x["usi"][0]["volte"] == 1
    assert x["bottino"] == [{"oggetto_id": oro, "nome": "Cobalto grezzo", "quantita": 1}]
    assert preda["exp_pct"] > 0 and _exp() > prima
    assert _esemplari() == quanti  # la preda era nata per questo scontro
    with SessionLocal() as db:
        kelvin = db.get(Character, KELVIN).portatore_id
        assert db.scalar(select(OggettoIstanza.quantita).where(OggettoIstanza.oggetto_id == oro,
                                                               OggettoIstanza.portatore_id == kelvin)) == 1
        assert db.scalar(select(TerrenoVinte.quante)) == 1
        assert "A caccia: 1 preda vinta" in " ".join(db.get(Character, KELVIN).combat["log"])


def test_con_una_durata_ne_caccia_quante_ce_ne_stanno(client, master):
    sid = _specie(client, master)
    _caccia(client, master, sid, _terreno(client, master, sid, ogni_s=600), passo_s=2 * ORA)
    _vita(_vita()[1])
    _salta(client, master, _presente() + GIORNO)
    x = _esito(client, master)
    assert x["prede"][0]["quante"] == 11  # 12 da dieci minuti, meno il tempo dei turni
    assert x["vissuto_s"] >= 2 * ORA


def test_una_preda_troppo_debole_non_da_piu_niente(client, master):
    """Non c'è un conteggio che cala: la rende inutile il livello (D408, D706)."""
    sid = _specie(client, master)
    _caccia(client, master, sid, _terreno(client, master, sid, livello=(1, 1)))
    with SessionLocal() as db:
        db.get(Character, KELVIN).level = 90
        db.commit()
    _vita(_vita()[1])
    _salta(client, master, _presente() + GIORNO)
    (p,) = _esito(client, master)["prede"]
    assert p["finale"] == "vinta" and p["exp_pct"] == 0


def test_la_preda_scappa_sotto_la_sua_soglia(client, master):
    sid = _specie(client, master, fugge_sotto_pct=99)
    piano = M(EFF("danno", F("fissa", tipo="puro", min=5)), tipo="attacco", mp=0, tiro_colpire=False)
    _caccia(client, master, sid, _terreno(client, master, sid), mech=piano)
    _vita(_vita()[1])
    prima = _exp()
    _salta(client, master, _presente() + GIORNO)
    x = _esito(client, master)
    assert x["prede"][0]["finale"] == "fuggita" and x["prede"][0]["exp_pct"] == 0 and x["bottino"] == []
    assert _exp() == prima
    with SessionLocal() as db:
        assert db.scalar(select(TerrenoVinte.quante)) is None  # non è vinta: la migliore non si avvicina


def test_chi_cade_resta_a_terra_e_il_salto_si_ferma(client, master):
    letale = _abilita(client, master, "Picconata letale", FORTE)
    sid = _specie(client, master, abilita=(letale,))
    _caccia(client, master, sid, _terreno(client, master, sid), mech=NIENTE, ogni_s=GIORNO)
    _vita(_vita()[1])
    p0 = _presente()
    e = _salta(client, master, p0 + 5 * GIORNO)
    assert "contro Goblin minatore di livello 5" in e["caduta"] and _vita()[0] == 0
    assert e["a"] == _presente() < p0 + 3 * ORA
    x = _esito(client, master)
    assert x["prede"][0]["finale"] == "persa" and x["caduta"]["contro"] == "Goblin minatore di livello 5"
    with SessionLocal() as db:
        assert db.scalar(select(Ticket).where(Ticket.title == "Kelvin è a terra")) is not None


def _lotta(db, sid, pid=KELVIN, abilita_id=None):
    pg = db.get(Character, pid)
    u = db.scalar(select(User).where(User.role == "master"))
    return caccia._incontra(db, u, pg, [(db.get(Creatura, sid), 5)], caccia.Caccia(), abilita_id=abilita_id)


def _mossa(l) -> str:
    """Che cosa usa la preda adesso, se il turno è suo."""
    l.state["turno"] = l.state["ordine"].index(l.lei)
    visti = []
    vera = caccia._usa
    try:
        caccia._usa = lambda l_, cb, su, ab: visti.append(ab["nome"]) or True
        caccia._turno(l, l.cb(l.lei))
    finally:
        caccia._usa = vera
    return visti[0]


def test_la_preda_sceglie_per_priorita_poi_per_danno_poi_attacca(client, master):
    danno = lambda n, **k: M(EFF("danno", F("fissa", tipo="puro", min=n)), tipo="attacco", mp=0, tiro_colpire=False, **k)  # noqa: E731
    debole, forte = (_abilita(client, master, n, danno(v)) for n, v in (("Graffio", 3), ("Morso", 30)))
    sid = _specie(client, master, abilita=(debole, forte))
    with SessionLocal() as db:
        assert _mossa(_lotta(db, sid)) == "Morso"  # nessuna priorità: quella che fa più male
        db.rollback()
    r = _ok(client.patch(f"{C}/{sid}", headers=master, json={"mosse": [{"abilita_id": debole, "priorita": 5}]}))
    assert next(x for x in r["creature"] if x["id"] == sid)["mosse"] == [{"abilita_id": debole, "priorita": 5}]
    with SessionLocal() as db:
        l = _lotta(db, sid)
        assert _mossa(l) == "Graffio"
        for a in l.cb(l.lei)["abilita"]:  # non ne può pagare nessuna: l'attacco base
            if a.get("abilita_id") in (debole, forte):
                a["mech"] = {**a["mech"], "costi": [{"risorsa": "MP", "valore": 10 ** 9, "per": "lancio"}]}
        assert _mossa(l) == "Attacco"
        db.rollback()


def test_il_pg_usa_l_abilita_del_passo_o_l_attacco_base(client, master, monkeypatch):
    aid = dai_abilita(client, master, KELVIN, "Colpo di prova", FORTE)["abilita_id"]
    sid = _specie(client, master)
    visti = []
    monkeypatch.setattr(caccia, "_usa", lambda l, cb, su, ab: visti.append(ab["nome"]) or True)
    with SessionLocal() as db:
        l = _lotta(db, sid, abilita_id=aid)
        io = l.cb(l.io)
        l.state["turno"] = l.state["ordine"].index(l.io)
        caccia._turno(l, io)
        for a in io["abilita"]:
            if a.get("abilita_id") == aid:
                a["mech"] = {**a["mech"], "costi": [{"risorsa": "MP", "valore": 10 ** 9, "per": "lancio"}]}
        caccia._turno(l, io)
        db.rollback()
    assert visti == ["Colpo di prova", "Attacco"]


def _stop_a_meta(client, master) -> tuple[dict, int, dict]:
    """Kelvin si ferma sotto il 90%: la preda lo ferisce al primo colpo, e lo scontro passa al tavolo."""
    top = _vita(_vita()[1])[1]
    ferisce = _abilita(client, master, "Picconata", M(EFF("danno", F("fissa", tipo="puro", min=int(top * 0.3))),
                                                       tipo="attacco", mp=0, tiro_colpire=False, cooldown={"valore": 4, "unita": "turni"}))
    sid = _specie(client, master, abilita=(ferisce,))
    _caccia(client, master, sid, _terreno(client, master, sid), mech=NIENTE, stop=[{"risorsa_id": _hp_id(), "sotto_pct": 90}],
            ogni_s=GIORNO)
    p0 = _presente()
    return _salta(client, master, p0 + 5 * GIORNO), p0, {"specie": sid, "max": top}


def test_lo_stop_a_meta_apre_lo_scontro_al_tavolo_com_era(client, master):
    e, p0, x = _stop_a_meta(client, master)
    assert e["scontro"]["attivo"] and e["a"] == _presente() < p0 + 3 * ORA
    s = _ok(client.get("/api/scontri/attivo", headers=master))["scontro"]
    assert s["id"] == e["scontro"]["id"] and "Kelvin contro Goblin minatore di livello 5" in s["name"]
    io = next(c for c in s["state"]["combattenti"].values() if c["lato"] == "alleati")
    lei = next(c for c in s["state"]["combattenti"].values() if c["lato"] != "alleati")
    assert 0 < io["hp"] < x["max"] * 0.9 and io["hp"] == _vita()[0]
    with SessionLocal() as db:
        cb = db.get(Scontro, s["id"]).state["combattenti"][lei["id"]]
        assert cb["cooldown"]  # la ricarica della sua mossa è rimasta
        es = db.get(CreaturaIstanza, cb["creatura_id"])
        assert es.scontro_id == s["id"] and es.creatura_id == x["specie"]
        assert db.scalar(select(Ticket).where(Ticket.title == "Kelvin ha uno scontro da giocare")) is not None
    esito = _esito(client, master)
    assert esito["prede"][0]["finale"] == "al_tavolo" and esito["scontro"] == {**esito["scontro"], "id": s["id"], "finito": False}
    assert esito["stop"]["sotto_pct"] == 90
    # finché non finisce non salta ancora; poi sì
    r = client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0 + GIORNO}, headers=master)
    assert r.status_code == 422 and "scontro" in r.json()["detail"]
    _ok(client.post(f"/api/scontri/{s['id']}/fine-turno", json={"version": s["version"]}, headers=master))
    s = _ok(client.get("/api/scontri/attivo", headers=master))["scontro"]
    _ok(client.post(f"/api/scontri/{s['id']}/chiudi", json={"version": s["version"]}, headers=master))
    assert _esito(client, master)["scontro"]["finito"] is True
    with SessionLocal() as db:
        assert caccia.in_sospeso(db, db.get(Character, KELVIN)) is None


def test_se_al_tavolo_si_gioca_gia_lo_scontro_aspetta(client, master):
    altro = _ok(client.post("/api/scontri", json={"name": "Al tavolo", "pg_ids": [2], "creature": [
        {"name": "Ratto", "level": 1}]}, headers=master))
    e, _, _ = _stop_a_meta(client, master)
    assert e["scontro"]["attivo"] is False
    sid = e["scontro"]["id"]
    assert [x["id"] for x in _ok(client.get("/api/scontri/in-attesa", headers=master))] == [sid]
    assert client.get("/api/scontri/in-attesa", headers=login(client, "giocatore1")).status_code == 403
    assert client.post(f"/api/scontri/{sid}/riprendi", headers=master).status_code == 409
    assert client.post(f"/api/scontri/{sid}/ricompense", json={}, headers=master).status_code == 422
    _ok(client.post(f"/api/scontri/{altro['id']}/chiudi", json={"version": _ok(client.get(
        "/api/scontri/attivo", headers=master))["scontro"]["version"]}, headers=master))
    s = _ok(client.post(f"/api/scontri/{sid}/riprendi", headers=master))
    assert s["id"] == sid and s["active"] and _ok(client.get("/api/scontri/in-attesa", headers=master)) == []


def test_la_preda_migliore_si_avvicina_con_le_vittorie_e_si_gioca_al_tavolo(client, master, monkeypatch):
    sid = _specie(client, master)
    t = _terreno(client, master, sid)
    with SessionLocal() as db:
        riga, pg = db.get(TerrenoCaccia, t["id"]).riga(sid), db.get(Character, KELVIN)
        assert terreni.probabilita_migliore(db, pg, riga) == 0
        for _ in range(3):
            terreni.segna_vinta(db, pg, riga)
            db.flush()
        assert terreni.probabilita_migliore(db, pg, riga) == pytest.approx(3 * regole.valore(db, "caccia_migliore_per_vinta"))
        db.scalar(select(TerrenoVinte)).quante = 10 ** 6  # adesso è certa
        db.commit()
    _caccia(client, master, sid, t)
    _vita(_vita()[1])
    e = _salta(client, master, _presente() + GIORNO)
    assert e["scontro"]["attivo"]
    with SessionLocal() as db:
        assert db.scalar(select(TerrenoVinte.quante)) == 0  # si riparte
        cb = next(c for c in db.get(Scontro, e["scontro"]["id"]).state["combattenti"].values() if c["lato"] != "alleati")
        es = db.get(CreaturaIstanza, cb["creatura_id"])
        solita = creature.rarita_della_specie(es.creatura, 5)
        assert rules.rarita_grado(es.rarita) == rules.rarita_grado(solita) + 1 and cb["rarita"] == es.rarita
        assert db.scalar(select(Rarita.voce_id).where(Rarita.chiave == es.rarita)) == es.rarita_id
    assert _esito(client, master)["prede"][0]["rarita"]


def test_un_esemplare_di_rarita_piu_alta_ha_statistiche_piu_alte(client, master):
    sid = specie(client, master)
    with SessionLocal() as db:
        c = db.get(Creatura, sid)
        solito, migliore = (creature.nuovo_esemplare(db, c, livello=9) for _ in range(2))
        chiavi = rules.rarita_chiavi()
        su = chiavi[rules.rarita_grado(c.rarita)]
        migliore.rarita_id = db.scalar(select(Rarita.voce_id).where(Rarita.chiave == su))
        db.flush()
        valore = lambda e: rules.stat_total(famigli.scheda(db, e)["stats"][0])  # noqa: E731
        atteso = regole.crescita(db, su) / regole.crescita(db, c.rarita)
        assert atteso > 1 and valore(migliore) == pytest.approx(valore(solito) * atteso, rel=0.05)
        db.rollback()


def test_il_giocatore_caccia_solo_dove_conosce(client, master):
    p1 = login(client, "giocatore1")
    sid = _specie(client, master)
    t = _terreno(client, master, sid)
    assert client.get(T, headers=p1).status_code == 403
    url = f"{T}/pg/{KELVIN}"
    assert _ok(client.get(url, headers=p1)) == []
    assert client.get(url, headers=login(client, "giocatore2")).status_code == 404
    corpo = {"pg_id": KELVIN, "nome": "A caccia", "contesto_id": _contesto(),
             "passi": [{"terreno_id": t["id"], "specie_id": sid}]}
    r = client.post("/api/routine", json=corpo, headers=p1)
    assert r.status_code == 422 and "non trovato" in r.json()["detail"]
    _ok(client.put("/api/visione", headers=master, json={
        "osservatore": {"tipo": "pg", "id": KELVIN}, "dato": {"tipo": "terreno", "id": t["id"]}, "grado": 3}))
    assert [x["nome"] for x in _ok(client.get(url, headers=p1))] == ["Cunicoli dei goblin"]
    r = _ok(client.post("/api/routine", json=corpo, headers=p1), 201)
    assert r["stato"] == "proposta" and "in «Cunicoli dei goblin»" in r["passi"][0]["testo"]
    # dove una routine caccia non si toglie
    assert client.delete(f"{T}/{t['id']}", headers=master).status_code == 409
    assert client.delete(f"/api/routine/{r['id']}", headers=p1).status_code == 204
    assert client.delete(f"{T}/{t['id']}", headers=master).status_code == 204


@pytest.mark.parametrize("campi", [
    {"nome": ""}, {"specie": [{"specie_id": 999999, "livello_da": 1, "livello_a": 1, "ogni_s": 60}]},
    {"specie": [{"specie_id": 0, "livello_da": 5, "livello_a": 1, "ogni_s": 60}]},
    {"posizione": {"piano_id": 999999, "x": 0, "y": 0}}])
def test_un_terreno_scritto_male_non_si_salva(client, master, campi):
    sid = _specie(client, master)
    if campi.get("specie") and campi["specie"][0]["specie_id"] == 0:
        campi = {"specie": [{**campi["specie"][0], "specie_id": sid}]}
    assert client.post(T, json={"nome": "Tana", **campi}, headers=master).status_code in (404, 422)


def test_un_terreno_sta_nella_casella_di_un_luogo_e_non_e_un_luogo(client, master):
    pezzi = _ok(client.get("/api/regni/pezzi", headers=master))
    piano, tipo = pezzi["piano"][0]["id"], pezzi["tipo_possedimento"][0]["id"]
    p = _ok(client.post("/api/regni/possedimenti", headers=master, json={
        "nome": "Miniera di cobalto", "tipo_id": tipo, "posizione": {"piano_id": piano, "x": 4.2, "y": 7.9}}), 201)
    sid = _specie(client, master)
    t = _terreno(client, master, sid, posizione={"piano_id": piano, "x": 4.8, "y": 7.1})
    assert [x["nome"] for x in t["nella_casella"]] == ["Miniera di cobalto"] and p
    t = _ok(client.patch(f"{T}/{t['id']}", json={"posizione": {"piano_id": piano, "x": 5.1, "y": 7.1}}, headers=master))
    assert t["nella_casella"] == [] and len(t["specie"]) == 1
    assert _ok(client.patch(f"{T}/{t['id']}", json={"posizione": None}, headers=master))["posizione"] is None


def test_il_viaggio_verso_il_terreno_viene_dalle_distanze_dei_luoghi(client, master):
    """D709: il contratto con la mappa. Le distanze sono quelle dei luoghi nella casella del terreno."""
    pezzi = _ok(client.get("/api/regni/pezzi", headers=master))
    piano, tipo = pezzi["piano"][0]["id"], pezzi["tipo_possedimento"][0]["id"]
    for nome, x in (("Miniera di prova", 4.2), ("Villaggio di prova", 40.5)):
        _ok(client.post("/api/regni/possedimenti", headers=master, json={
            "nome": nome, "tipo_id": tipo, "posizione": {"piano_id": piano, "x": x, "y": 7.9}}), 201)
    with SessionLocal() as db:
        miniera, villaggio = (db.scalar(select(Possedimento.id).where(Possedimento.nome == n))
                              for n in ("Miniera di prova", "Villaggio di prova"))
    tid = _terreno(client, master, _specie(client, master), posizione={"piano_id": piano, "x": 4.8, "y": 7.1})["id"]

    def viaggio(da, rientro):
        with SessionLocal() as db:
            return tuple(terreni.viaggio(db, db.get(TerrenoCaccia, tid), da, rientro).values())
    assert viaggio(villaggio, villaggio) == (None, None) == viaggio(None, None)  # non si sa: non costa niente
    piedi, cavallo = (m["id"] for m in _ok(client.get("/api/viaggi/mezzi", headers=master))[:2])
    for da, a, mezzo, ore in ((villaggio, miniera, piedi, 5), (villaggio, miniera, cavallo, 2), (miniera, villaggio, cavallo, 3)):
        _ok(client.put("/api/viaggi/distanze", headers=master, json={"da_id": da, "a_id": a, "mezzo_id": mezzo, "ore": ore}))
    assert viaggio(villaggio, villaggio) == (2 * ORA, 3 * ORA)
    assert viaggio(miniera, villaggio) == (0, 3 * ORA)  # è già lì
    assert viaggio(villaggio, None) == (2 * ORA, None)
