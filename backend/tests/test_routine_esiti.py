"""D695, D695-T (studio delle routine, passo R-3; revisione 0165): l'esito di un blocco vissuto resta nel calendario; il
giocatore del PG e il Master lo leggono, gli altri per quanto sanno della routine."""
import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app import risorse
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, Innesco, RoutineEsito
from test_d541_recupero import ORA, _decidi, _orologio, _presente, _routine
from test_presenti import ERIC, GIORNO, KELVIN, _ok, passa
from test_routine_modello import R, _hp

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
COSTO = 3
LAMPO = M(EFF("cura", F("fissa", min=1), lato="se"), tipo="skill", mp=COSTO, tiro_colpire=False)


def _voci(client, h, da, a, **q) -> list[dict]:
    return _ok(client.get("/api/calendario", params={"genere": "routine", "da": da, "a": a, **q}, headers=h))["voci"]


def _salta(client, master, fino_a) -> dict:
    return _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": fino_a}, headers=master))["esito"]


def _rivela(client, master, iid, grado, atteso=200):
    r = client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": ERIC}, "dato": {"tipo": "innesco", "id": iid},
                                         "campo": "", "grado": grado}, headers=master)
    assert r.status_code == atteso, r.text


def _innesco(r) -> int:
    return r["quando"]["id"]


def test_l_esito_resta_nel_calendario_anche_se_il_salto_lo_fa_il_master(client, master):
    p1 = login(client, "giocatore1")
    ab = dai_abilita(client, master, KELVIN, "Lampo di prova", LAMPO)
    with SessionLocal() as db:
        sp = risorse.codici(db)["SP"]
        risorse.assegna(db, db.get(Character, KELVIN), sp, attuale=20)
        db.commit()
    p0 = _presente()
    r = _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA}], ogni_s=GIORNO)
    e = _salta(client, master, p0 + GIORNO)
    mie = _voci(client, p1, p0, p0 + 2 * GIORNO)
    # il blocco vissuto ha un esito, quello di domani è ancora in programma: nessuno dei due è doppio
    assert [(v["ora"], v["fine"], v["stato"], "esito" in v) for v in mie] == [
        (p0 + ORA, p0 + 3 * ORA, "vissuta", True), (p0 + GIORNO + ORA, p0 + GIORNO + 3 * ORA, "ricorre", False)]
    x = mie[0]["esito"]
    assert (x["giri"], x["vissuto_s"], x["stop"]) == (2, 2 * ORA, None)
    assert [(u["abilita_id"], u["volte"]) for u in x["usi"]] == [(ab["abilita_id"], 2)]
    speso = next(y for y in x["risorse"] if y["risorsa_id"] == sp)
    assert speso["spesa"] == pytest.approx(2 * COSTO) and speso["prima"] > 20  # nell'ora prima del blocco ha riposato
    # il progresso si dà dalla richiesta, e l'esito lo dice
    assert x["progresso"] == {"richiesta_id": e["richiesta_progresso_id"], "stato": "in_attesa"}
    _decidi(client, master, e["richiesta_progresso_id"], esito="rifiutata", motivazione="Non questa volta")
    assert _voci(client, p1, p0, p0 + GIORNO)[0]["esito"]["progresso"]["stato"] == "rifiutato"
    # è storia: rinominarla e spostarla non tocca ciò che è successo
    _ok(client.patch(f"{R}/{r['id']}", json={"nome": "Altro nome"}, headers=master))
    _ok(client.put(f"{R}/{r['id']}/quando", json={"prossima_ora": p0 + 3 * GIORNO, "durata_s": ORA}, headers=master))
    (v,) = _voci(client, p1, p0, p0 + 2 * GIORNO)
    assert v["ora"] == p0 + ORA and v["testo"].endswith("Meditare")


def test_un_altro_pg_vede_solo_cio_che_sa_della_routine(client, master):
    p2 = login(client, "giocatore2")
    ab = dai_abilita(client, master, KELVIN, "Lampo di prova", LAMPO)
    p0 = _presente()
    r = _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA}])
    iid = _innesco(r)
    _salta(client, master, p0 + GIORNO)
    passa(client, master, GIORNO, (ERIC,))
    vede = lambda: _voci(client, p2, p0, p0 + GIORNO, pg_id=ERIC)  # noqa: E731
    assert vede() == []  # la partenza è nulla (D381)
    _rivela(client, master, iid, 1)
    assert vede() == []
    _rivela(client, master, iid, 3)  # sa che l'ha fatta, non com'è andata
    (v,) = vede()
    assert v["stato"] == "vissuta" and "esito" not in v
    _rivela(client, master, iid, 4)  # il ritmo, conquistato: senza gli avvisi e la richiesta, che sono di Kelvin
    (v,) = vede()
    assert v["esito"]["usi"][0]["volte"] == 2 and not {"avvisi", "progresso"} & set(v["esito"])
    # toglierla dal programma non fa dimenticare a Eric ciò che ne sa; il modello non è più in programma
    assert _ok(client.delete(f"{R}/{r['id']}/quando", headers=master))["quando"] is None
    assert vede()[0]["esito"]["giri"] == 2
    assert client.delete(f"{R}/{r['id']}", headers=master).status_code == 204
    assert vede()[0]["esito"]["giri"] == 2
    with SessionLocal() as db:
        assert db.get(Innesco, iid).attivo is False and db.scalar(select(RoutineEsito.routine_id)) is None


def test_il_grado_intero_vale_solo_per_una_routine(client, master):
    i = _ok(client.post("/api/calendario/eventi", json={"pg_id": KELVIN, "testo": "Festa", "tra_s": ORA}, headers=master), 201)
    _rivela(client, master, i["id"], 4, 422)
    r = _routine(client, master, [{"durata_s": ORA}])
    dati = _ok(client.get("/api/visione/scelte", headers=master))["dati"]
    esiti = {d["id"]: d.get("esiti", False) for d in dati if d["tipo"] == "innesco"}
    assert esiti[_innesco(r)] is True and esiti[i["id"]] is False


def test_chi_e_indietro_non_legge_un_blocco_che_per_lui_non_e_successo(client, master):
    p2 = login(client, "giocatore2")
    p0 = _presente()
    r = _routine(client, master, [{"durata_s": ORA}])
    _rivela(client, master, _innesco(r), 4)
    _salta(client, master, p0 + GIORNO)  # Kelvin è avanti di un giorno, Eric è fermo a p0
    (v,) = _voci(client, p2, p0, p0 + GIORNO, pg_id=ERIC)
    assert v["stato"] != "vissuta" and v["quando"] == "futuro" and "esito" not in v
    # il Master, che guarda dall'ora del mondo, lo legge già vissuto: una volta sola
    assert _orologio() < v["fine"]
    (v,) = _voci(client, master, p0, p0 + GIORNO)
    assert v["stato"] == "vissuta" and "esito" in v


def test_un_blocco_vissuto_in_due_salti_ha_due_esiti(client, master):
    p0 = _presente()
    _routine(client, master, [{"durata_s": ORA}], durata_s=4 * ORA)
    _salta(client, master, p0 + 3 * ORA)
    # vissuto a metà: la prima parte ha un esito, e il blocco è ancora in programma
    assert [v["stato"] == "vissuta" for v in _voci(client, master, p0, p0 + GIORNO)].count(True) == 1
    assert len(_voci(client, master, p0, p0 + GIORNO)) == 2
    _salta(client, master, p0 + GIORNO)
    voci = [v for v in _voci(client, master, p0, p0 + GIORNO, pg_id=KELVIN)]
    assert [(v["ora"], v["fine"], v["esito"]["giri"]) for v in voci] == [
        (p0 + ORA, p0 + 3 * ORA, 2), (p0 + 3 * ORA, p0 + 5 * ORA, 2)]
    assert len({v["chiave"] for v in voci}) == 2


def test_lo_stop_e_un_dato_dell_esito(client, master):
    with SessionLocal() as db:
        risorse.assegna(db, db.get(Character, KELVIN), _hp(), attuale=1)
        db.commit()
    p0 = _presente()
    _routine(client, master, [{"durata_s": ORA}], durata_s=3 * ORA, stop=[{"risorsa_id": _hp(), "sotto_pct": 99}])
    _salta(client, master, p0 + GIORNO)
    x = _voci(client, master, p0, p0 + GIORNO, pg_id=KELVIN)[0]["esito"]
    assert x["stop"]["risorsa_id"] == _hp() and x["stop"]["sotto_pct"] == 99 and x["vissuto_s"] == ORA
    assert x["avvisi"] == [] and x["progresso"] is None  # nessuna abilità usata: niente da proporre


def test_revision_0165_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, inspect
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)
    nuove = {"routine_esito", "routine_esito_uso", "routine_esito_risorsa"}
    for verso, rev, ci_sono in (("downgrade", "0164", False), ("upgrade", "0165", True), ("downgrade", "0164", False)):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
        assert (nuove <= set(inspect(eng).get_table_names())) is ci_sono
    eng.dispose()
