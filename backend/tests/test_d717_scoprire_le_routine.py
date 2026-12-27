"""D717, D717-T (revisione 0179): le routine di un PG si scoprono incontrandolo, oppure con uno status che le mostra a chi
glielo ha messo. Chi le ha viste ne tiene un ricordo; da lontano, la sola percezione non basta."""
from datetime import datetime

import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import status as ST
from app import status_istanze as SI
from app import visione as V
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, Innesco, Ricordo, StatusMostra
from test_d541_recupero import ORA, _presente, _routine
from test_presenti import ERIC, GIORNO, KELVIN, _ok, passa
from test_routine_esiti import _innesco, _salta, _voci
from test_visione_percepire import _passiva, valori  # noqa: F401 (la fixture)

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
LAMPO = M(EFF("cura", F("fissa", min=1), lato="se"), tipo="skill", mp=0, tiro_colpire=False)
SALUTO = M(EFF("cura", F("fissa", min=1)), tipo="skill", mp=0, tiro_colpire=False)
NOTA = "Ha delle abitudini, ma non si capisce quali"


def _programma(client, master) -> dict:
    ab = dai_abilita(client, master, KELVIN, "Lampo di prova", LAMPO)
    return _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA}], ogni_s=GIORNO)


def _status(client, master, nome="Pedinato", mostra=({"campo": "routine", "grado": 3},), atteso=201, **campi) -> int:
    r = client.post("/api/status", json={"nome": nome, "polarita": "cattivo", "mostra": list(mostra), **campi}, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()["id"] if atteso == 201 else 0


def _gesto(client, master, nome, mech) -> str:
    return _usa(client, master, dai_abilita(client, master, ERIC, nome, mech)["chiave"])


def _usa(client, master, chiave, chi=ERIC, su=KELVIN) -> str:
    _ok(client.post("/api/gesto", headers=master, json={"chi": {"tipo": "pg", "id": chi}, "abilita": chiave,
                                                        "bersagli": [{"tipo": "pg", "id": su}], "modo": "applica"}))
    return chiave


def _pedina(client, master, sid, durata_s=3 * GIORNO) -> None:
    _gesto(client, master, "Pedinare", M(EFF("status_applica", applicazione={"status_id": sid, "durata_s": durata_s}),
                                         tipo="skill", mp=0, tiro_colpire=False))


def _ricorda(client, h, campo="routine", chi=ERIC) -> list[str]:
    return [r["testo"] for r in _ok(client.get("/api/ricordi", headers=h, params={"tipo": "pg", "id": chi})) if r["campo"] == campo]


def _alla_pari(valori, lettura=20, furtivita=10) -> None:  # noqa: F811
    valori[("Character", ERIC, "lettura")] = lettura
    valori[("Character", KELVIN, "furtivita")] = furtivita


def test_chi_percepisce_nota_le_routine_solo_di_chi_incontra(client, master, valori):  # noqa: F811
    p2 = login(client, "giocatore2")
    r = _programma(client, master)
    _alla_pari(valori)
    _passiva(client, master, "Occhio per le abitudini", "percepire", [{"campo": "routine", "grado": V.ESATTO}], pid=ERIC)
    p0 = _presente()
    vede = lambda: _voci(client, p2, p0, p0 + 2 * GIORNO, pg_id=ERIC)  # noqa: E731
    passa(client, master, ORA // 2, (KELVIN, ERIC))
    assert _ricorda(client, p2) == [] and vede() == []  # non l'ha davanti: non sa nulla
    saluto = _gesto(client, master, "Saluto", SALUTO)
    (testo,) = _ricorda(client, p2)
    assert testo.startswith("Meditare (ogni giorno, ") and testo.count(":") == 2
    assert vede() == []  # lo ha notato allora: il suo calendario resta chiuso
    # la routine cambia: chi non lo incontra più ricorda quella di prima
    _ok(client.patch(f"/api/routine/{r['id']}", json={"nome": "Correre"}, headers=master))
    passa(client, master, ORA // 2, (KELVIN, ERIC))
    assert _ricorda(client, p2) == [testo]
    _usa(client, master, saluto)
    nuovo, vecchio = _ricorda(client, p2)
    assert nuovo.startswith("Correre (") and vecchio == testo


def test_sotto_la_furtivita_sa_solo_che_ne_ha(client, master, valori):  # noqa: F811
    p2 = login(client, "giocatore2")
    _programma(client, master)
    _alla_pari(valori, 10, 20)
    saluto = _gesto(client, master, "Saluto", SALUTO)
    assert _ricorda(client, p2) == []  # chi non percepisce non nota nulla
    _passiva(client, master, "Occhio per le abitudini", "percepire", [{"campo": "routine", "grado": V.ESATTO}], pid=ERIC)
    _usa(client, master, saluto)
    assert _ricorda(client, p2) == [NOTA]


def test_pedinare_mostra_le_routine_a_chi_pedina_finche_dura(client, master, valori):  # noqa: F811
    p2, p3 = login(client, "giocatore2"), login(client, "giocatore3")
    r = _programma(client, master)
    _alla_pari(valori)
    _pedina(client, master, _status(client, master))
    p0 = _presente()
    vede = lambda h=p2, pg=ERIC: _voci(client, h, p0, p0 + 2 * GIORNO, pg_id=pg)  # noqa: E731
    assert [v["testo"] for v in vede()] == ["Kelvin: Meditare"] * 2 and "esito" not in vede()[0]
    assert vede(p3, 3) == []  # solo chi gli ha messo lo status
    with SessionLocal() as db:
        f = V.spiega(db, db.get(Character, ERIC), db.get(Innesco, _innesco(r)))["fonti"][0]
        assert (f["fonte"], f["grado"]) == ("mostra", V.ESATTO) and "Pedinato" in f["perche"]
        assert V.grado(db, db.get(Character, ERIC), db.get(Character, KELVIN), "statistiche") == V.NULLA  # nient'altro
    assert len(_ricorda(client, p2)) == 1
    passa(client, master, 3 * GIORNO, (KELVIN, ERIC))
    assert vede() == [] and _ricorda(client, p2)[0].startswith("Meditare (")  # è finito: resta il ricordo
    _ok(client.patch(f"/api/routine/{r['id']}", json={"nome": "Correre"}, headers=master))
    passa(client, master, GIORNO, (KELVIN, ERIC))
    assert len(_ricorda(client, p2)) == 1  # e non si aggiorna più
    (x,) = [x for x in _ok(client.get("/api/ricordi", headers=p2, params={"tipo": "pg", "id": ERIC})) if x["campo"] == "routine"]
    assert x["come"] in ("in un gesto", "da uno status che gli ha messo")


def test_chi_pedina_senza_farcela_sa_solo_che_ha_un_abitudine(client, master, valori):  # noqa: F811
    p2 = login(client, "giocatore2")
    _programma(client, master)
    _alla_pari(valori, 10, 20)
    _pedina(client, master, _status(client, master))
    p0 = _presente()
    assert _voci(client, p2, p0, p0 + GIORNO, pg_id=ERIC) == [] and _ricorda(client, p2) == [NOTA]
    from app import ricordi
    with SessionLocal() as db:
        assert [x["testo"] for x in ricordi.esistenze(db, db.get(Character, ERIC))] == ["Un'abitudine di Kelvin"]


def test_chi_segue_per_intero_ricorda_com_e_andata(client, master, valori):  # noqa: F811
    p2 = login(client, "giocatore2")
    _programma(client, master)
    _alla_pari(valori)
    _pedina(client, master, _status(client, master, mostra=[{"campo": "routine", "grado": 4}]))
    p0 = _presente()
    passa(client, master, GIORNO, (ERIC,))
    _salta(client, master, p0 + GIORNO)
    ultimo, prima = _ricorda(client, p2)
    assert "l'ultima volta: 2 giri" in ultimo and "ultima" not in prima
    (v,) = [v for v in _voci(client, p2, p0, p0 + GIORNO, pg_id=ERIC) if "esito" in v]
    assert v["esito"]["giri"] == 2 and "avvisi" not in v["esito"]


def test_chi_e_indietro_non_ricorda_un_esito_che_per_lui_non_c_e_ancora(client, master, valori):  # noqa: F811
    p2 = login(client, "giocatore2")
    _programma(client, master)
    _alla_pari(valori)
    _pedina(client, master, _status(client, master, mostra=[{"campo": "routine", "grado": 4}]))
    passa(client, master, GIORNO, (3,))
    _salta(client, master, _presente() + GIORNO)
    assert all("ultima" not in t for t in _ricorda(client, p2))


def test_analisi_e_il_pg_rivelato_non_dicono_le_routine(client, master):
    with SessionLocal() as db:
        k, e = db.get(Character, KELVIN), db.get(Character, ERIC)
        SI.applica(db, k, ST.id_di(db, "Rivelato"), durata_s=60, usata_da_pg_id=ERIC)
        db.flush()
        assert V.grado(db, e, k, "statistiche") == V.INTERO and V.grado(db, e, k, "routine") == V.NULLA
        V.rivela(db, e, k, "", V.INTERO)
        assert V.grado(db, e, k, "routine") == V.NULLA and V.grado(db, k, k, "routine") == V.INTERO
        db.rollback()


def test_il_master_rivela_le_routine_di_un_pg_tutte_insieme(client, master):
    p2 = login(client, "giocatore2")
    _programma(client, master)
    p0 = _presente()
    _ok(client.put("/api/visione", headers=master, json={"osservatore": {"tipo": "pg", "id": ERIC}, "grado": 3,
                                                         "dato": {"tipo": "pg", "id": KELVIN}, "campo": "routine"}))
    assert len(_voci(client, p2, p0, p0 + 2 * GIORNO, pg_id=ERIC)) == 2 and _ricorda(client, p2)[0].startswith("Meditare (")


def test_lo_status_mostra_qualunque_campo_anche_in_uno_scontro(client, master, valori):  # noqa: F811
    """Il pezzo è generale: un marchio che mostra la vita, a chi l'ha messo e a nessun altro."""
    valori[("Character", ERIC, "lettura")] = 20
    sid = _status(client, master, "Marchio di sangue", [{"campo": "vita", "grado": 3}])
    ab = dai_abilita(client, master, ERIC, "Marchiare", M(EFF("status_applica", applicazione={"status_id": sid, "durata_s": 60}),
                                                          tipo="skill", mp=0, tiro_colpire=False))
    sc = _ok(client.post("/api/scontri", headers=master, json={"pg_ids": [KELVIN, ERIC], "tiri": {"ini:p2": 20, "ini:p1": 1, "ini:n1": 1},
                                                               "creature": [{"name": "Lupo", "count": 1, "level": 30}]}))
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    lupo = lambda h: _ok(client.get("/api/scontri/attivo", headers=h))["scontro"]["state"]["combattenti"]["n1"]  # noqa: E731
    assert lupo(p2)["hp"] is None
    _ok(client.post(f"/api/scontri/{sc['id']}/azione", headers=master, json={
        "version": sc["version"], "attore": "p2", "abilita": ab["chiave"], "bersagli": ["n1"]}))
    assert lupo(p2)["hp"] > 0 and lupo(p2)["stat"] == {} and lupo(p1)["hp"] is None


def _sua_scheda(client, h, chi=KELVIN) -> list[str]:
    return [x["nome"] for x in _ok(client.get(f"/api/characters/{chi}", headers=h))["status"]]


def test_chi_e_pedinato_non_lo_sa_e_chi_pedina_si(client, master, valori):  # noqa: F811
    """`arriva_nascosto`: messo da un'abilità, lo vedono il Master e chi l'ha messo; a mano sceglie il Master (D53)."""
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    _alla_pari(valori)
    sid = _status(client, master, flags=["arriva_nascosto"])
    _pedina(client, master, sid)
    assert "Pedinato" in _sua_scheda(client, master) and "Pedinato" not in _sua_scheda(client, p1)
    # nemmeno il gesto: né sul suo registro, né fra i suoi ricordi, né nel racconto della sessione
    plancia = lambda h, chi: str(_ok(client.get(f"/api/characters/{chi}", headers=h))["combat"]["log"])  # noqa: E731
    racconto = lambda h: str(_ok(client.get(f"/api/calendario/sessioni/15/racconto", headers=h))["gesti"])  # noqa: E731
    assert "Pedinare" not in plancia(p1, KELVIN) and "Pedinare" in plancia(p2, ERIC)
    assert "Pedinare" not in racconto(p1) and "Pedinare" in racconto(p2) and "Pedinare" in racconto(master)
    assert _ok(client.get("/api/ricordi", headers=p1, params={"tipo": "pg", "id": KELVIN})) == []
    with SessionLocal() as db:
        ist = next(r for r in SI._righe(db, db.get(Character, KELVIN)) if r.status_id == sid)
        assert V.grado(db, db.get(Character, ERIC), ist) == V.ESATTO and V.grado(db, db.get(Character, 3), ist) == V.NULLA
    sc = _ok(client.post("/api/scontri", headers=master, json={"pg_ids": [KELVIN, ERIC], "creature": [{"name": "Lupo", "count": 1, "level": 1}]}))
    nomi = lambda h: {x["nome"] for x in _ok(client.get("/api/scontri/attivo", headers=h))["scontro"]["state"]["combattenti"]["p1"]["status"]}  # noqa: E731
    assert sc and "Pedinato" in nomi(p2) and "Pedinato" not in nomi(p1)


def test_la_definizione_si_eredita_e_si_controlla(client, master):
    padre = _status(client, master, mostra=[{"campo": "routine", "grado": 3}, {"campo": "vita", "grado": 2}])
    figlio = _status(client, master, "Pedinato da vicino", (), parent_id=padre)
    di = lambda i: next(s for s in client.get("/api/status", headers=master).json()["status"] if s["id"] == i)  # noqa: E731
    assert di(figlio)["mostra"] == di(padre)["mostra"] == [{"campo": "vita", "grado": 2}, {"campo": "routine", "grado": 3}]
    assert di(figlio)["propri"]["mostra"] == []
    _ok(client.patch(f"/api/status/{figlio}", json={"mostra": [{"campo": "routine", "grado": 4}]}, headers=master))
    assert di(figlio)["mostra"] == [{"campo": "routine", "grado": 4}]
    _ok(client.patch(f"/api/status/{figlio}", json={"nome": "Pedinato stretto"}, headers=master))
    assert di(figlio)["mostra"] == [{"campo": "routine", "grado": 4}]  # ciò che non si manda non cambia
    _ok(client.patch(f"/api/status/{figlio}", json={"mostra": None}, headers=master))
    assert di(figlio)["mostra"] == di(padre)["mostra"]
    for male in ([{"campo": "aura", "grado": 1}], [{"campo": "vita", "grado": 0}], [{"campo": "vita", "grado": 5}],
                 [{"campo": "vita", "grado": 1}, {"campo": "vita", "grado": 2}]):
        _status(client, master, "Non nasce", male, atteso=422)
    with SessionLocal() as db:
        assert len(db.scalars(select(StatusMostra).where(StatusMostra.status_id == padre)).all()) == 2


def test_revision_0179_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import MetaData, Table, create_engine, inspect
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def ammette() -> bool:
        return all("'routine'" in next(k["sqltext"] for k in inspect(eng).get_check_constraints(t) if k["name"] == f"ck_{t}_{c}")
                   for t, c in (("abilita_dato", "campo_visione"), ("visione", "campo"), ("ricordo", "campo")))
    t = Table("ricordo", MetaData(), autoload_with=eng)
    with eng.begin() as c:
        pid = c.execute(Table("portatore", MetaData(), autoload_with=eng).insert().values(tipo="npc")).inserted_primary_key[0]
        for campo, fonte in (("vita", "gesto"), ("routine", "gesto"), ("vita", "status")):
            c.execute(t.insert().values(portatore_id=pid, di_portatore_id=pid, campo=campo, grado=3, valore={}, nome="x", ora=0,
                                        vista_fino=0, fonte=fonte, created_at=datetime(2026, 1, 1)))
    for verso, rev, c_e in (("downgrade", "0178", False), ("upgrade", "0179", True), ("downgrade", "0178", False)):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
        assert inspect(eng).has_table("status_mostra") is c_e and ammette() is c_e
        with eng.connect() as c:
            assert [(r.campo, r.fonte) for r in c.execute(select(t))] == [("vita", "gesto")]
    eng.dispose()
