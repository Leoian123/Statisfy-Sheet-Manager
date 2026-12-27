"""D710, D711 (revisione 0174): i branchi, i pet e i compagni nella caccia di una routine."""
import random

import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import caccia, famigli, presenti, recupero, risorse, rules, serialize, tempo, terreni
from app import ricompense as RIC
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import (Character, Creatura, CreaturaIstanza, Npc, PgAbilita, RoutineEsito, Scontro, TempoVissuto, TerrenoCaccia, Ticket, User,
                        UsoAbilita)
from test_d541_recupero import ORA, R, _presente
from test_d706_prede import C, FORTE, NIENTE, T, _abilita, _esemplari, _esito, _exp, _specie, _terreno
from test_d703_trappole import _vita
from test_presenti import ERIC, GIORNO, KELVIN, _ok
from test_routine_esiti import _salta
from test_routine_modello import _contesto

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


@pytest.fixture(autouse=True)
def dadi(monkeypatch):
    monkeypatch.setattr(caccia, "CASO", random.Random(7))


def _danno(n, **k):
    return M(EFF("danno", F("fissa", tipo="puro", min=n)), tipo="attacco", mp=0, tiro_colpire=False, **k)


def _gruppo(client, master, *membri, modo=None) -> dict:
    g = _ok(client.post("/api/gruppi", headers=master, json={"nome": "La compagnia", "membri": [
        {"tipo": t, "id": i} for t, i in (("pg", KELVIN), *membri)]}), 201)
    g = next(x for x in g["gruppi"] if x["nome"] == "La compagnia")
    if modo:
        r = _ok(client.patch(f"/api/gruppi/{g['id']}", headers=master, json={"exp_modo": modo}))
        g = next(x for x in r["gruppi"] if x["id"] == g["id"])
    return g


def _pet(client, master, nome, abilita=(), livello=50) -> int:
    sid = _specie(client, master, nome=f"Razza di {nome}", abilita=abilita)
    r = _ok(client.post(f"/api/famigli/pg/{KELVIN}", headers=master, json={
        "specie_id": sid, "nome": nome, "livello": livello, "oltre_il_limite": True}), 201)
    return next(e["id"] for e in r["esemplari"] if e["nome_proprio"] == nome)


def _portatore(modello, i) -> int:
    with SessionLocal() as db:
        return db.get(modello, i).portatore_id


def _routine(client, h, t, sid, *, abilita_id=None, pet=(), durata_s=2 * ORA, tra_s=ORA, ogni_s=GIORNO, **campi) -> dict:
    r = _ok(client.post(R, headers=h, json={
        "pg_id": KELVIN, "nome": "A caccia", "contesto_id": _contesto(), **campi,
        "passi": [{"terreno_id": t["id"], "specie_id": sid, "abilita_id": abilita_id, "pet": list(pet)}]}), 201)
    return _ok(client.put(f"{R}/{r['id']}/quando", json={"tra_s": tra_s, "durata_s": durata_s, "ogni_s": ogni_s}, headers=h))


def _colpo(client, master, pg=KELVIN, mech=FORTE) -> int:
    return dai_abilita(client, master, pg, f"Colpo di {pg}", mech)["abilita_id"]


def _in_vita(*pgs, quanta=None):
    with SessionLocal() as db:
        for i in pgs or (KELVIN,):
            pg = db.get(Character, i)
            ri = serialize.bearer_input(pg)
            top = next(x for x in risorse.pubbliche(db, ri) if x["code"] == "hp")["max"]
            risorse.scrivi(pg, {"hp": quanta or top}, ri)
        db.commit()


def _insieme(*pgs):
    """I PG allo stesso punto del tempo di Kelvin."""
    with SessionLocal() as db:
        p0 = presenti.presente(db, db.get(Character, KELVIN))
        for i in pgs:
            presenti.riga(db, db.get(Character, i)).ora = p0
        db.commit()


# ---------------------------------------------------------------- i branchi (D710)

def _con_branco(client, master, da, a, **specie):
    capo, gregario = _specie(client, master, "Capo dei goblin"), _specie(client, master, "Goblin", **specie)
    t = _ok(client.post(T, headers=master, json={"nome": "Tana", "specie": [
        {"specie_id": capo, "livello_da": 9, "livello_a": 9, "ogni_s": ORA, "branco": [{"specie_id": gregario, "da": da, "a": a}]},
        {"specie_id": gregario, "livello_da": 3, "livello_a": 4, "ogni_s": 600}]}), 201)
    return t, capo, gregario


def test_una_preda_si_presenta_con_il_suo_branco(client, master):
    t, capo, gregario = _con_branco(client, master, 2, 4)
    assert next(s for s in t["specie"] if s["specie_id"] == capo)["branco"] == [
        {"specie_id": gregario, "nome": "Goblin", "da": 2, "a": 4}]
    with SessionLocal() as db:
        riga, visti = db.get(TerrenoCaccia, t["id"]), set()
        for n in range(30):
            chi = terreni.branco(db, riga, capo, random.Random(n))
            assert (chi[0][0].voce_id, chi[0][1]) == (capo, 9)
            assert all(c.voce_id == gregario and 3 <= lv <= 4 for c, lv in chi[1:])
            visti.add(len(chi) - 1)
        assert visti == {2, 3, 4}
        assert len(terreni.branco(db, riga, gregario, random.Random(1))) == 1  # da sola: nessun branco scritto


def test_il_branco_si_vince_tutto_e_ognuno_ha_la_sua_riga(client, master):
    t, capo, gregario = _con_branco(client, master, 2, 2)
    _routine(client, master, t, capo, abilita_id=_colpo(client, master))
    _in_vita()
    prima = _esemplari()
    e = _salta(client, master, _presente() + 5 * ORA)
    assert e["scontro"] is None and e["caduta"] is None
    prede = _esito(client, master)["prede"]
    assert {x["finale"] for x in prede} == {"vinta"}
    assert [sum(x["quante"] for x in prede if x["specie_id"] == s) for s in (capo, gregario)] == [1, 2]
    assert _esemplari() == prima


def test_ognuno_del_branco_scappa_per_conto_suo(client, master):
    t, capo, gregario = _con_branco(client, master, 1, 1, fugge_sotto_pct=99)
    _routine(client, master, t, capo, abilita_id=_colpo(client, master, mech=M(
        EFF("danno", F("fissa", tipo="puro", min=5), forma="tutti"), tipo="attacco", mp=0, tiro_colpire=False)))
    _in_vita()
    _salta(client, master, _presente() + 5 * ORA)
    finali = {x["specie_id"]: x["finale"] for x in _esito(client, master)["prede"]}
    assert finali == {capo: "vinta", gregario: "fuggita"}


@pytest.mark.parametrize("branco", [[{"specie_id": 0, "da": 1, "a": 1}], [{"specie_id": -1, "da": 3, "a": 1}],
                                    [{"specie_id": -1, "da": 1, "a": 1}] * 2])
def test_un_branco_scritto_male_non_si_salva(client, master, branco):
    sid = _specie(client, master)
    branco = [{**b, "specie_id": sid if b["specie_id"] == -1 else 999999} for b in branco]
    assert client.post(T, headers=master, json={"nome": "Tana", "specie": [
        {"specie_id": sid, "livello_da": 1, "livello_a": 1, "ogni_s": 60, "branco": branco}]}).status_code == 422


# ---------------------------------------------------------------- i pet (D711)

def test_il_padrone_decide_che_cosa_preferisce_usare_il_pet(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    morso, graffio = _abilita(client, master, "Morso", _danno(30)), _abilita(client, master, "Graffio", _danno(3))
    e = _pet(client, master, "Zanna", (morso, graffio))
    specie = next(x for x in _ok(client.get(f"/api/famigli/pg/{KELVIN}", headers=p1))["esemplari"] if x["id"] == e)
    assert {m["nome"]: m["priorita"] for m in specie["mosse"]} == {"Morso": 0, "Graffio": 0}
    url = f"/api/famigli/pg/{KELVIN}/{e}/mosse"
    corpo = {"mosse": [{"abilita_id": graffio, "priorita": 4}]}
    r = _ok(client.put(url, headers=p1, json=corpo))
    assert {m["nome"]: m["priorita"] for x in r["esemplari"] if x["id"] == e for m in x["mosse"]} == {"Morso": 0, "Graffio": 4}
    assert client.put(url, headers=p2, json=corpo).status_code == 404
    estranea = _abilita(client, master, "Ruggito", _danno(1))
    assert client.put(url, headers=p1, json={"mosse": [{"abilita_id": estranea, "priorita": 1}]}).status_code == 422
    # la specie dice una cosa, il padrone un'altra: vale il padrone, anche per dire «nessuna preferenza»
    with SessionLocal() as db:
        sid = db.get(CreaturaIstanza, e).creatura_id
    _ok(client.patch(f"{C}/{sid}", headers=master, json={"mosse": [{"abilita_id": morso, "priorita": 9}]}))
    r = _ok(client.put(url, headers=p1, json={"mosse": [{"abilita_id": morso, "priorita": 0}, {"abilita_id": graffio, "priorita": 1}]}))
    assert {m["nome"]: m["priorita"] for x in r["esemplari"] if x["id"] == e for m in x["mosse"]} == {"Morso": 0, "Graffio": 1}


def _lotta(db, chi, *, pet=(), con=None, abilita_id=None):
    pg, u = db.get(Character, KELVIN), db.scalar(select(User).where(User.role == "master"))
    pets = [db.get(CreaturaIstanza, e) for e in pet]
    con = con or caccia.Compagnia(pet=pets)
    return caccia._incontra(db, u, pg, [(db.get(Creatura, s), lv) for s, lv in chi], caccia.Caccia(), con=con, pet=pets,
                            abilita_id=abilita_id)


def _tocca_a(l, cid):
    l.state["turno"] = l.state["ordine"].index(cid)
    l.cb(cid)["azioni"] = {"principale": 1, "bonus": 1, "reazione": 1}


def test_quando_un_pet_va_giu_entra_il_successivo(client, master):
    zanna, artiglio = _pet(client, master, "Zanna"), _pet(client, master, "Artiglio")
    sid = _specie(client, master)
    with SessionLocal() as db:
        l = _lotta(db, [(sid, 5)], pet=(artiglio, zanna))
        assert famigli.in_campo(famigli._ri(l.pg)) == 1
        _tocca_a(l, l.io)
        caccia._chiama_i_pet(l)
        assert list(l.amici) == [l.io, f"f{artiglio}"]  # nell'ordine del passo, e uno alla volta
        _tocca_a(l, l.io)
        caccia._chiama_i_pet(l)
        assert len(l.amici) == 2
        l.cb(f"f{artiglio}").update(hp=0, vivo=False)
        l.cb(l.io)["azioni"]["bonus"] = 0
        caccia._chiama_i_pet(l)
        assert len(l.amici) == 2  # costa l'azione bonus
        l.cb(l.io)["azioni"]["bonus"] = 1
        caccia._chiama_i_pet(l)
        assert list(l.amici)[2] == f"f{zanna}" and l.in_piedi(f"f{zanna}")
        db.rollback()


def _pet_letale(client, master, **campi):
    """Kelvin non fa danno; la preda colpisce solo il pet, che ha meno vita e perde di più."""
    morde = _abilita(client, master, "Azzannata", _danno(100))
    sid = _specie(client, master, abilita=(morde,))
    t = _terreno(client, master, sid)
    primo, secondo = _pet(client, master, "Zanna", livello=1), _pet(client, master, "Artiglio", livello=1)
    _routine(client, master, t, sid, abilita_id=_colpo(client, master, mech=NIENTE), pet=(primo, secondo), **campi)
    _in_vita()
    return primo, secondo


def test_la_routine_si_ferma_quando_va_giu_un_pet_e_si_continua_al_tavolo(client, master):
    primo, _ = _pet_letale(client, master, pet_giu=1)
    e = _salta(client, master, _presente() + 5 * ORA)
    assert e["scontro"]["attivo"] and "Zanna è a terra" in e["routine"][0]["fermata"]
    with SessionLocal() as db:
        cs = db.get(Scontro, e["scontro"]["id"]).state["combattenti"]
        assert cs[f"f{primo}"]["hp"] == 0 and cs[f"f{primo}"]["padrone"] == next(iter(cs))
        pet = db.get(CreaturaIstanza, primo)
        assert pet.viva and caccia.vita_di(pet)[0] == 0  # D441: a terra, non morto
    assert any("Zanna è a terra" in a for a in _esito(client, master)["avvisi"])


def test_la_routine_si_ferma_sotto_una_vita_dei_pet(client, master):
    _pet_letale(client, master, pet_sotto_pct=99)
    e = _salta(client, master, _presente() + 5 * ORA)
    assert e["scontro"] is not None and "Zanna ha meno del 99% della vita" in e["routine"][0]["fermata"]


def test_il_pet_vive_il_tempo_accanto_al_padrone(client, master):
    sid = _specie(client, master)
    zanna = _pet(client, master, "Zanna")
    _routine(client, master, _terreno(client, master, sid), sid, abilita_id=_colpo(client, master), pet=(zanna,))
    _in_vita()
    p0 = _presente()
    e = _salta(client, master, p0 + 3 * ORA)
    with SessionLocal() as db:
        ora = db.scalar(select(TempoVissuto.ora).where(TempoVissuto.portatore_id == db.get(CreaturaIstanza, zanna).portatore_id))
        assert ora == max(e["routine"][0]["fine"], tempo.ora_di_gioco(db))


def test_il_giocatore_porta_solo_i_suoi_pet_e_solo_a_caccia(client, master):
    p1 = login(client, "giocatore1")
    sid = _specie(client, master)
    t, zanna = _terreno(client, master, sid), _pet(client, master, "Zanna")
    _ok(client.put("/api/visione", headers=master, json={
        "osservatore": {"tipo": "pg", "id": KELVIN}, "dato": {"tipo": "terreno", "id": t["id"]}, "grado": 3}))
    con = _ok(client.get(f"{R}/con", params={"pg_id": KELVIN}, headers=p1))
    assert con["pet"] == [{"id": zanna, "nome": "Zanna", "livello": 50}] and con["in_campo"] == 1
    assert "Eric" in [x["nome"] for x in con["compagni"]] and "Kelvin" not in [x["nome"] for x in con["compagni"]]
    corpo = {"pg_id": KELVIN, "nome": "A caccia", "contesto_id": _contesto()}
    passo = {"terreno_id": t["id"], "specie_id": sid}
    r = _ok(client.post(R, headers=p1, json={**corpo, "passi": [{**passo, "pet": [zanna]}], "pet_giu": 1}), 201)
    assert r["passi"][0]["pet"] == [{"id": zanna, "nome": "Zanna"}] and r["pet_giu"] == 1 and "con Zanna" in r["passi"][0]["testo"]
    for passi, altro in (([{**passo, "pet": [999999]}], {}), ([{**passo, "pet": [zanna, zanna]}], {}),
                         ([{"abilita_id": _colpo(client, master), "durata_s": ORA, "pet": [zanna]}], {}),
                         ([passo], {"pet_giu": 0}), ([passo], {"pet_sotto_pct": 100}), ([passo], {"compagni": [_portatore(Character, KELVIN)]})):
        assert client.post(R, headers=p1, json={**corpo, "passi": passi, **altro}).status_code == 422
    # il Master accetta: i pet restano
    with SessionLocal() as db:
        tk = db.scalar(select(Ticket.id).where(Ticket.decisione_tipo == "routine").order_by(Ticket.id.desc()))
    _ok(client.post(f"/api/tickets/{tk}/decisione", json={"esito": "accettata"}, headers=master))
    r = next(x for x in _ok(client.get(R, params={"pg_id": KELVIN}, headers=p1)) if x["id"] == r["id"])
    assert r["stato"] == "approvata" and [x["id"] for x in r["passi"][0]["pet"]] == [zanna] and r["pet_giu"] == 1


# ---------------------------------------------------------------- i compagni (D711)

def _a_caccia_con_eric(client, master, modo=None, accetta=True, **campi):
    """La routine di Kelvin con Eric, che risponde all'invito. Ritorna (la routine, la specie, la mossa di Eric)."""
    _gruppo(client, master, ("pg", ERIC), modo=modo)
    sid = _specie(client, master)
    p2 = login(client, "giocatore2")
    r = _routine(client, master, _terreno(client, master, sid, livello=(100, 100)), sid, abilita_id=_colpo(client, master),
                 compagni=[_portatore(Character, ERIC)], **campi)
    assert [c["risposta"] for c in r["compagni"]] == ["invitato"]
    mossa = _colpo(client, master, ERIC)
    if accetta:
        (i,) = _ok(client.post(f"{R}/{r['id']}/invito", headers=p2, json={"pg_id": ERIC, "accetta": True, "abilita_id": mossa}))
        assert (i["risposta"], i["abilita_id"], i["di"]["id"]) == ("accettato", mossa, KELVIN)
    _insieme(ERIC)
    with SessionLocal() as db:  # del livello delle prede
        for i in (KELVIN, ERIC):
            db.get(Character, i).level = 100
        db.commit()
    _in_vita(KELVIN, ERIC)
    return r, sid, mossa


@pytest.mark.parametrize("modo", ["divisa", "intera"])
def test_due_pg_cacciano_insieme_e_l_exp_segue_il_party(client, master, monkeypatch, modo):
    _a_caccia_con_eric(client, master, modo)
    visti, vera = [], RIC.righe_exp
    monkeypatch.setattr(RIC, "righe_exp", lambda db, pcs, contati, m: visti.append((m, vera(db, pcs, contati, m))) or visti[-1][1])
    p0 = _presente()
    prima = _exp()
    e = _salta(client, master, p0 + 3 * ORA + 600)
    assert e["scontro"] is None and e["caduta"] is None and _exp() > prima
    with SessionLocal() as db:
        lui, eric = (db.scalar(select(RoutineEsito).where(RoutineEsito.pg_id == i)) for i in (KELVIN, ERIC))
        assert eric.innesco_id is None and lui.innesco_id is not None and (eric.inizio, eric.nome) == (lui.inizio, lui.nome)
        (a,), (b,) = lui.prede, eric.prede
        assert (a.finale, a.quante, b.finale, b.quante) == ("vinta", 1, "vinta", 1) and a.exp_pct > 0 and b.exp_pct > 0
        ((usato, righe),) = visti
        assert usato == modo and [a.exp_pct, b.exp_pct] == [pytest.approx(float(x["pct"])) for x in righe]
        assert righe[0]["pct"] == pytest.approx(RIC.con_bonus(db.get(Character, KELVIN), righe[0]["piena"]) / (2 if modo == "divisa" else 1), rel=1e-3)
        pgs = [db.get(Character, KELVIN), db.get(Character, ERIC)]
        # Eric resta alla fine del blocco; Kelvin è andato avanti
        assert presenti.presente(db, pgs[1]) == lui.fine < presenti.presente(db, pgs[0])


def test_divisa_fra_due_e_la_meta(client, master):
    assert rules.exp_share({1: 10, 2: 10}, "divisa") == {1: 5, 2: 5} and rules.EXP_MODES == ["intera", "divisa"]
    g = _gruppo(client, master)
    assert g["exp_modo"] == "divisa"
    assert client.patch(f"/api/gruppi/{g['id']}", headers=master, json={"exp_modo": "boh"}).status_code == 422


def test_ognuno_combatte_con_la_sua_mossa_e_ha_il_suo_progresso(client, master, monkeypatch):
    _, sid, mossa = _a_caccia_con_eric(client, master)
    with SessionLocal() as db:
        eric = db.get(Character, ERIC)
        l = _lotta(db, [(sid, 5)], con=caccia.Compagnia([(eric, mossa)]))
        cid = next(k for k, p in l.amici.items() if p is eric)
        _tocca_a(l, cid)
        caccia._turno(l, l.cb(cid))
        assert sum(l.conto.altri[ERIC].usi.values()) == 1 and not l.conto.usi and not l.in_piedi(l.lei)
        assert db.get(PgAbilita, db.scalar(select(UsoAbilita.istanza_id).order_by(UsoAbilita.id.desc()))).pg_id == ERIC
        db.rollback()


def test_chi_non_ha_accettato_non_c_e(client, master):
    r, _, _ = _a_caccia_con_eric(client, master, accetta=False)
    p0 = _presente()
    _salta(client, master, p0 + 3 * ORA)
    assert _presente(ERIC) == p0
    p2 = login(client, "giocatore2")
    (i,) = _ok(client.get(f"{R}/inviti", params={"pg_id": ERIC}, headers=p2))
    assert i["routine_id"] == r["id"] and i["risposta"] == "invitato" and "a caccia" in i["passi"][0].lower()
    assert client.get(f"{R}/inviti", params={"pg_id": KELVIN}, headers=p2).status_code == 404
    assert client.post(f"{R}/{r['id']}/invito", headers=p2, json={"pg_id": ERIC, "accetta": True, "abilita_id": 999999}).status_code == 422
    (i,) = _ok(client.post(f"{R}/{r['id']}/invito", headers=p2, json={"pg_id": ERIC, "accetta": False}))
    assert i["risposta"] == "rifiutato"


def test_se_la_routine_cambia_si_richiede_ai_compagni(client, master):
    r, _, _ = _a_caccia_con_eric(client, master)
    r = _ok(client.patch(f"{R}/{r['id']}", headers=master, json={"nome": "Battuta"}))
    assert r["compagni"][0]["risposta"] == "accettato"  # il nome non cambia ciò che ha accettato
    r = _ok(client.patch(f"{R}/{r['id']}", headers=master, json={"pet_giu": 1}))
    assert r["compagni"][0]["risposta"] == "invitato"
    r = _ok(client.patch(f"{R}/{r['id']}", headers=master, json={"compagni": []}))
    assert r["compagni"] == []


def test_un_compagno_a_un_altro_punto_del_tempo_non_viene(client, master):
    _a_caccia_con_eric(client, master)
    with SessionLocal() as db:
        presenti.riga(db, db.get(Character, ERIC)).ora += GIORNO
        db.commit()
    _salta(client, master, _presente() + 3 * ORA)
    x = _esito(client, master)
    assert any("Eric non è andato a caccia: non è allo stesso punto del tempo" in a for a in x["avvisi"])
    assert x["prede"][0]["finale"] == "vinta"  # Kelvin caccia lo stesso


def test_il_compagno_vive_il_suo_tempo_fino_al_blocco_e_torna_a_quello_dopo(client, master):
    _a_caccia_con_eric(client, master)
    p0 = _presente()
    e = _salta(client, master, p0 + 2 * GIORNO)
    assert len(e["routine"]) == 2
    with SessionLocal() as db:
        suoi = list(db.scalars(select(RoutineEsito).where(RoutineEsito.pg_id == ERIC).order_by(RoutineEsito.inizio)))
        assert [x.inizio for x in suoi] == [x["inizio"] for x in e["routine"]]
        assert all(x.richiesta_id is not None or not x.usi for x in suoi)
        assert presenti.presente(db, db.get(Character, ERIC)) == suoi[-1].fine
        tk = list(db.scalars(select(Ticket).where(Ticket.decisione_tipo == "progresso_routine")))
        assert sorted(t.char_id for t in tk) in ([KELVIN], [ERIC], sorted([KELVIN, ERIC]))


def _png(client, master, nome="Bruna", livello=100) -> int:
    with SessionLocal() as db:
        n = Npc(name=nome, level=livello)
        db.add(n)
        db.commit()
        return n.id


def test_un_png_del_gruppo_viene_senza_chiedere_e_non_prende_exp(client, master):
    nid = _png(client, master)
    _gruppo(client, master, ("npc", nid))
    sid = _specie(client, master)
    r = _routine(client, master, _terreno(client, master, sid), sid, abilita_id=_colpo(client, master),
                 compagni=[_portatore(Npc, nid)])
    assert r["compagni"] == [{"portatore_id": _portatore(Npc, nid), "nome": "Bruna", "png": True, "risposta": "accettato"}]
    _in_vita()
    visti = []
    vera = caccia._finisci
    try:
        caccia._finisci = lambda l, t, **k: visti.append([p.name for p in l.amici.values()]) or vera(l, t, **k)
        e = _salta(client, master, _presente() + 3 * ORA)
    finally:
        caccia._finisci = vera
    assert visti == [["Kelvin", "Bruna"]] and _esito(client, master)["prede"][0]["quante"] == 1
    with SessionLocal() as db:
        ora = db.scalar(select(TempoVissuto.ora).where(TempoVissuto.portatore_id == db.get(Npc, nid).portatore_id))
        assert ora == max(e["routine"][0]["fine"], tempo.ora_di_gioco(db))


def test_se_cade_il_pg_gli_altri_finiscono_e_lui_resta_a_terra(client, master):
    _, sid, mossa = _a_caccia_con_eric(client, master)
    with SessionLocal() as db:
        l = _lotta(db, [(sid, 5)], con=caccia.Compagnia([(db.get(Character, ERIC), mossa)]))
        l.cb(l.io).update(hp=0, vivo=False)
        assert not caccia._finito(l)
        t = db.scalar(select(TerrenoCaccia))
        assert caccia._combatti(l, lambda _: {"testo": "non deve scattare"}) is None
        caccia._finisci(l, t, al_tavolo=False)
        assert "Kelvin resta a terra" in l.conto.caduta["testo"] and l.conto.fermata is None
        assert [k[3] for k in l.conto.prede] == ["vinta"]
        db.rollback()


def test_un_compagno_a_terra_ferma_la_routine(client, master):
    _, sid, mossa = _a_caccia_con_eric(client, master)
    with SessionLocal() as db:
        eric = db.get(Character, ERIC)
        l = _lotta(db, [(sid, 5)], con=caccia.Compagnia([(eric, mossa)]), abilita_id=None)
        l.cb(next(k for k, p in l.amici.items() if p is eric)).update(hp=0, vivo=False)
        l.cb(l.lei).update(hp=0, vivo=False)
        caccia._finisci(l, db.scalar(select(TerrenoCaccia)), al_tavolo=False)
        assert l.conto.fermata == {"testo": "Eric è a terra"} and l.conto.caduta is None
        assert "Eric resta a terra" in l.conto.altri[ERIC].caduta["testo"]
        db.rollback()


def test_una_preda_va_su_chi_perde_di_piu_e_i_pg_su_chi_ha_meno_vita(client, master):
    nid = _png(client, master, livello=1)
    a, b = _specie(client, master, "Lupo", abilita=(_abilita(client, master, "Morso", _danno(20)),)), _specie(client, master, "Orso")
    with SessionLocal() as db:
        l = _lotta(db, [(a, 30), (b, 30)], con=caccia.Compagnia([(db.get(Npc, nid), None)]))
        debole = next(k for k, p in l.amici.items() if isinstance(p, Npc))
        visti = []
        vera, caccia._usa = caccia._usa, lambda l_, cb, su, ab: visti.append((ab["nome"], su)) or True
        try:
            l.cb(l.io)["hp"], l.cb(debole)["hp"] = 5000, 100
            _tocca_a(l, l.lei)
            caccia._turno(l, l.cb(l.lei))
            orso = list(l.prede)[1]
            l.cb(orso)["hp"] = 1
            _tocca_a(l, l.io)
            caccia._turno(l, l.cb(l.io))
        finally:
            caccia._usa = vera
        assert visti[0] == ("Morso", [debole]) and visti[1][1] == [orso]
        db.rollback()


def test_chi_cura_non_spreca_la_cura_e_la_da_a_chi_sta_peggio(client, master):
    cura = _abilita(client, master, "Leccata", M(EFF("cura", F("fissa", min=50), lato="alleato"), tipo="skill", mp=0, tiro_colpire=False))
    zanna = _pet(client, master, "Zanna", (cura,))
    _ok(client.put(f"/api/famigli/pg/{KELVIN}/{zanna}/mosse", headers=master, json={"mosse": [{"abilita_id": cura, "priorita": 5}]}))
    sid = _specie(client, master)
    _in_vita()
    with SessionLocal() as db:
        l = _lotta(db, [(sid, 5)], pet=(zanna,))
        _tocca_a(l, l.io)
        caccia._chiama_i_pet(l)
        cid, visti = f"f{zanna}", []
        vera, caccia._usa = caccia._usa, lambda l_, cb, su, ab: visti.append((ab["nome"], su)) or True
        try:
            _tocca_a(l, cid)
            caccia._turno(l, l.cb(cid))
            l.cb(l.io)["hp"] = 10
            caccia._turno(l, l.cb(cid))
        finally:
            caccia._usa = vera
        assert visti[0][0] != "Leccata" and visti[1] == ("Leccata", [l.io])
        db.rollback()


def test_la_richiesta_di_recupero_dice_chi_viene(client, master):
    _a_caccia_con_eric(client, master)
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        u = db.get(User, pg.owner_id)
        x = recupero.chiedi(db, u, pg, _presente() + 3 * ORA)
        assert "vanno anche Eric" in db.get(Ticket, x["richiesta_id"]).body
        db.rollback()
