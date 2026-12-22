"""D609, D605-T (tappa 1 del motore economico): il registro dei movimenti.

Ogni via che cambia quante copie ha un portatore scrive il suo movimento, con la causa; le vie che non la conoscono
scrivono una rettifica; il registro e le borse coincidono (`registro.squilibri`), e `conftest` lo controlla dopo ogni
test della serie.
"""
import pytest
from sqlalchemy import func, select

from app import memo, catalogo_json, oggetti, registro
from app import richieste_catalogo as RC
from app.db import SessionLocal
from app.models import Character, CreaturaIstanza, Movimento, OggettoIstanza, Scambio
from test_d224_d228 import agisci, avvia
from test_d406_d409 import S, _abbatti, _aria, _chiudi, _scontro, _specie
from test_oggetti_a import dai, nuovo, sposta
from test_oggetti_b import BERE, comportamenti
from test_passo7b import nuova

KELVIN, ERIC = 1, 2


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _pid(tipo: str, ident: int) -> int:
    with SessionLocal() as db:
        return oggetti.portatore(db, tipo, ident).portatore_id


def _ultimo_id() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.max(Movimento.id))) or 0


def _dopo(ultimo: int, oggetto_id: int | None = None) -> list[Movimento]:
    """I movimenti scritti dopo `ultimo`, nell'ordine di scrittura."""
    with SessionLocal() as db:
        q = select(Movimento).where(Movimento.id > ultimo)
        if oggetto_id is not None:
            q = q.where(Movimento.oggetto_id == oggetto_id)
        return list(db.scalars(q.order_by(Movimento.id)))


def _torna() -> None:
    with SessionLocal() as db:
        assert registro.squilibri(db) == []


def _oggetto(nome: str) -> int:
    with SessionLocal() as db:
        return oggetti.per_nome(db, nome).voce_id


def test_il_seme_torna_e_le_tabelle_sono_stato(client):
    """Ciò che il seme dà (la dotazione dei PG, le borse delle creature) è già nel registro, con la sua causa."""
    with SessionLocal() as db:
        assert registro.squilibri(db) == []
        assert registro.borse(db)  # il seme dà davvero qualcosa
        assert set(db.scalars(select(Movimento.causa).distinct())) <= set(registro.CAUSE) - {"rettifica"}
    for t in ("movimento", "scambio"):
        assert t in memo.STATO and t in catalogo_json.FUORI


def test_dare_spostare_e_togliere_a_mano(client, master):
    oid = nuovo(client, master, nome="Gemma grezza", impilabile=True, valore=7)["id"]
    k, e = _pid("pg", KELVIN), _pid("pg", ERIC)
    ultimo = _ultimo_id()
    iid = dai(client, master, oid, "pg", KELVIN, 5)["ids"][0]
    sposta(client, master, iid, "pg", ERIC, 2)
    _ok(client.delete(f"/api/oggetti/istanze/{iid}?quantita=1", headers=master))
    righe = _dopo(ultimo, oid)
    assert [(m.quantita, m.da_portatore_id, m.a_portatore_id, m.causa) for m in righe] == [
        (5, None, k, "master"), (2, k, e, "master"), (1, k, None, "master")]
    assert all(m.valore == 7 and m.autore_id is not None and m.at and m.ora_gioco is not None for m in righe)
    assert [m.id for m in righe] == sorted(m.id for m in righe)  # l'ordine dei fatti è quello di scrittura
    with SessionLocal() as db:
        assert registro.saldi(db, k)[(k, oid)] == 2 and registro.saldi(db, e)[(e, oid)] == 2
        assert [m.id for m in registro.di(db, e, limite=1)] == [righe[1].id]
    _torna()


def test_un_oggetto_senza_valore_lascia_il_valore_vuoto(client, master):
    oid = nuovo(client, master, nome="Sasso qualunque")["id"]
    ultimo = _ultimo_id()
    dai(client, master, oid, "pg", KELVIN, 2)  # non si impila: due istanze, un movimento da due copie
    [m] = _dopo(ultimo, oid)
    assert (m.quantita, m.valore) == (2, None)  # D6: vuoto, mai zero


def test_il_giocatore_passa_e_butta(client, master, p1):
    oid = nuovo(client, master, nome="Biglia", impilabile=True)["id"]
    iid = dai(client, master, oid, "pg", KELVIN, 4)["ids"][0]
    ultimo = _ultimo_id()
    _ok(client.post(f"/api/characters/{KELVIN}/oggetti/{iid}/passa", json={"pg_id": ERIC, "quantita": 1}, headers=p1))
    _ok(client.post(f"/api/characters/{KELVIN}/oggetti/{iid}/butta", json={"quantita": 2}, headers=p1))
    k, e = _pid("pg", KELVIN), _pid("pg", ERIC)
    assert [(m.quantita, m.da_portatore_id, m.a_portatore_id, m.causa) for m in _dopo(ultimo, oid)] == [
        (1, k, e, "giocatore"), (2, k, None, "giocatore")]
    _torna()


def test_l_offerta_accettata_e_uno_scambio(client, master, p1):
    npc = client.get("/api/npcs", headers=master).json()[0]["id"]
    corona, razione = _oggetto("Corona"), _oggetto("Razione")
    dai(client, master, corona, "pg", KELVIN, 5)
    off = _ok(client.post("/api/offerte", headers=master, json={
        "da": {"tipo": "npc", "id": npc}, "a": {"tipo": "pg", "id": KELVIN},
        "voci": [{"lato": "dai", "oggetto_id": razione, "quantita": 1, "dal_catalogo": True},
                 {"lato": "chiedi", "oggetto_id": corona, "quantita": 2}]}), 201)
    ultimo = _ultimo_id()
    assert _dopo(ultimo) == []  # la proposta non muove nulla
    _ok(client.post(f"/api/offerte/{off['id']}", headers=p1, json={"esito": "accetta"}))
    k, n = _pid("pg", KELVIN), _pid("npc", npc)
    righe = _dopo(ultimo)
    assert sorted((m.oggetto_id, m.quantita, m.da_portatore_id, m.a_portatore_id) for m in righe) == sorted([
        (razione, 1, None, k), (corona, 2, k, n)])
    assert {m.causa for m in righe} == {"offerta"} and {m.offerta_id for m in righe} == {off["id"]}
    with SessionLocal() as db:
        [s] = db.scalars(select(Scambio)).all()
        assert {m.scambio_id for m in righe} == {s.id} and s.possedimento_id is None and s.eseguito_da is not None
    _torna()


def test_la_ricompensa_di_uno_scontro(client, master, p2):
    aria = _aria(client, p2)
    topo = _specie(client, master, "Topo gigante")
    sc = _scontro(client, master, [aria], {"creatura_id": topo})
    sid = sc["id"]
    [cid] = [c["id"] for c in sc["state"]["combattenti"].values() if c["lato"] == "nemici"]
    _abbatti(client, master, sid, cid)
    _chiudi(client, master, sid)
    pelle = next(x for x in _ok(client.get(f"{S}/{sid}/ricompense", headers=master))["bottino"]
                 if x["nome"] == "Pelle di topo")
    carne = _oggetto("Carne")
    ultimo = _ultimo_id()
    _ok(client.post(f"{S}/{sid}/ricompense", headers=master, json={
        "nemici": [{"cid": cid}],
        "bottino": [{"a": aria, "istanza_id": pelle["istanza_id"]}, {"a": aria, "oggetto_id": carne, "quantita": 2}]}))
    a = _pid("pg", aria)
    righe = [m for m in _dopo(ultimo) if m.causa == "ricompensa"]
    assert [(m.quantita, m.a_portatore_id, m.scontro_id) for m in righe] == [(1, a, sid), (2, a, sid)]
    assert righe[0].da_portatore_id is not None and righe[1].da_portatore_id is None  # dalla borsa, dal catalogo
    _torna()


def test_l_uso_consuma_e_l_annullamento_rettifica(client, master):
    bere = nuova(client, master, "attiva", "Bere la pozione", mech=BERE)
    oid = nuovo(client, master, nome="Pozione minore", impilabile=True)["id"]
    comportamenti(client, master, oid, uso={"abilita_id": bere, "consuma": True})
    iid = dai(client, master, oid, "pg", KELVIN, 2)["ids"][0]
    k = _pid("pg", KELVIN)
    sc = avvia(client, master)
    ultimo = _ultimo_id()
    sc = agisci(client, master, sc, f"ogg:{iid}", ["p1"])
    [bevuta] = _dopo(ultimo, oid)
    assert (bevuta.quantita, bevuta.da_portatore_id, bevuta.a_portatore_id) == (1, k, None)
    assert (bevuta.causa, bevuta.voce_id, bevuta.scontro_id) == ("uso", bere, sc["id"])
    _ok(client.post(f"{S}/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master))
    [_, torna] = _dopo(ultimo, oid)
    assert (torna.quantita, torna.da_portatore_id, torna.a_portatore_id, torna.causa) == (1, None, k, "rettifica")
    with SessionLocal() as db:
        assert db.get(OggettoIstanza, iid).quantita == 2
        assert db.get(Movimento, bevuta.id) is not None  # ciò che è scritto non si toglie (D263)
    _torna()


def test_un_portatore_eliminato_lascia_i_movimenti_con_il_lato_vuoto(client, master, p2):
    aria = _aria(client, p2)
    a = _pid("pg", aria)
    oid = nuovo(client, master, nome="Fischietto", impilabile=True, valore=3)["id"]
    dai(client, master, oid, "pg", aria, 3)
    iid = dai(client, master, oid, "pg", KELVIN, 1)["ids"][0]
    sposta(client, master, iid, "pg", aria)
    with SessionLocal() as db:
        aveva = registro.borse(db, a)
        assert aveva[(a, oid)] == 4
    ultimo = _ultimo_id()
    assert client.delete(f"/api/characters/{aria}", headers=master).status_code in (200, 204)
    with SessionLocal() as db:
        assert db.get(Character, aria) is None
        assert not db.scalar(select(func.count()).select_from(Movimento).where(
            (Movimento.da_portatore_id == a) | (Movimento.a_portatore_id == a)))
        fine = list(db.scalars(select(Movimento).where(Movimento.id > ultimo).order_by(Movimento.id)))
        # una riga di rettifica per oggetto che aveva: le copie sono tornate al mondo, e ora «da» è vuoto
        assert sorted((m.oggetto_id, m.quantita) for m in fine) == sorted((o, n) for (_, o), n in aveva.items())
        assert all(m.causa == "rettifica" and m.da_portatore_id is None and m.a_portatore_id is None for m in fine)
        assert next(m for m in fine if m.oggetto_id == oid).valore == 3
        # i movimenti di prima restano: quello da Kelvin ad Aria ha perso solo il lato di Aria
        k = oggetti.portatore(db, "pg", KELVIN).portatore_id
        passato = db.scalars(select(Movimento).where(Movimento.oggetto_id == oid, Movimento.da_portatore_id == k)).one()
        assert passato.a_portatore_id is None and passato.quantita == 1
        assert registro.squilibri(db) == []


def test_l_esemplare_che_diventa_png_passa_le_sue_copie(client, master, p2):
    aria = _aria(client, p2)
    sc = _scontro(client, master, [aria], {"creatura_id": _specie(client, master, "Topo gigante")})
    _chiudi(client, master, sc["id"])
    with SessionLocal() as db:
        e = db.scalars(select(CreaturaIstanza).order_by(CreaturaIstanza.id.desc())).first()
        eid, ep = e.id, e.portatore_id
        aveva = registro.borse(db, ep)
        assert aveva  # il topo porta la sua pelle
    ultimo = _ultimo_id()
    nid = _ok(client.post(f"/api/png/da-esemplare/{eid}", json={}, headers=master), 201)["npc"]["id"]
    n = _pid("npc", nid)
    righe = _dopo(ultimo)
    assert sorted((m.oggetto_id, m.quantita) for m in righe) == sorted((o, q) for (_, o), q in aveva.items())
    assert all((m.da_portatore_id, m.a_portatore_id, m.causa) == (ep, n, "rettifica") for m in righe)
    with SessionLocal() as db:
        # la storia dell'esemplare resta sua: il registro non si riscrive
        assert db.scalar(select(func.count()).select_from(Movimento).where(Movimento.a_portatore_id == ep))
        assert registro.borse(db, ep) == {} and {(o, q) for (_, o), q in registro.borse(db, n).items()} \
            == {(o, q) for (_, o), q in aveva.items()}
    _torna()


def test_la_causa_di_chi_da_per_una_via_generica(client, master):
    """Il `dai` di un tipo di voce (richieste, missioni, offerte) trova la causa di chi sta dando; senza una causa
    dichiarata non dà nulla, invece di segnare il movimento come del Master."""
    oid = nuovo(client, master, nome="Medaglia", impilabile=True)["id"]
    ultimo = _ultimo_id()
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        with pytest.raises(TypeError, match="chiede una causa"):
            RC.dai_voce(db, pg, oid, quantita=2)
        db.rollback()
        pg = db.get(Character, KELVIN)
        with registro.per(db, registro.Causa("missione")):
            RC.dai_voce(db, pg, oid, quantita=1)
            assert registro.in_corso(db).tipo == "missione"
        assert registro.in_corso(db) is None
        db.commit()
    assert [(m.quantita, m.causa) for m in _dopo(ultimo, oid)] == [(1, "missione")]
    _torna()


def test_senza_causa_non_si_muove_nulla(client, master):
    oid = nuovo(client, master, nome="Chiodo", impilabile=True)["id"]
    with pytest.raises(ValueError, match="Causa sconosciuta"):
        registro.Causa("regalo")
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        with pytest.raises(TypeError):
            oggetti.dai(db, pg, oid)  # la causa è obbligatoria
        with pytest.raises(TypeError):
            oggetti.dai(db, pg, oid, causa="master")
        db.rollback()
    _torna()


@pytest.mark.borse_a_mano
def test_la_rettifica_riallinea_cio_che_e_scritto_a_mano(client, master):
    """Il controllo trova una borsa cambiata senza un movimento, e la rettifica scrive la differenza nei due versi."""
    oid = nuovo(client, master, nome="Bottone", impilabile=True)["id"]
    iid = dai(client, master, oid, "pg", KELVIN, 5)["ids"][0]
    k = _pid("pg", KELVIN)
    for quante, verso in ((8, (None, k)), (2, (k, None))):
        ultimo = _ultimo_id()
        with SessionLocal() as db:
            prima = db.get(OggettoIstanza, iid).quantita
            db.get(OggettoIstanza, iid).quantita = quante
            db.flush()
            [x] = registro.squilibri(db, k)
            assert x == {"portatore_id": k, "oggetto_id": oid, "registro": prima, "borse": quante}
            [m] = registro.rettifica(db, k)
            assert (m.quantita, (m.da_portatore_id, m.a_portatore_id), m.causa) == (abs(quante - prima), verso,
                                                                                   "rettifica")
            assert registro.squilibri(db) == [] and registro.rettifica(db) == []
            db.commit()
        assert len(_dopo(ultimo, oid)) == 1


@pytest.mark.borse_a_mano
def test_verifica_dice_dove_il_registro_e_le_borse_non_coincidono(client, master, capsys):
    """`python -m migrations verifica` controlla anche la conservazione (D609): con le copie che tornano non dice
    nulla; una borsa cambiata senza il suo movimento è un problema, con il nome di chi e di che cosa; non scrive."""
    from app.db import engine
    from migrations import runner
    from migrations.__main__ import main
    oid = nuovo(client, master, nome="Bottone", impilabile=True)["id"]
    iid = dai(client, master, oid, "pg", KELVIN, 5)["ids"][0]
    k = _pid("pg", KELVIN)
    assert runner.conservazione(engine) == [] and main(["verifica"]) == 0
    with SessionLocal() as db:
        db.get(OggettoIstanza, iid).quantita = 8
        db.commit()
    ultimo = _ultimo_id()
    [riga] = runner.conservazione(engine)
    assert "«Bottone»" in riga and "il registro dice 5" in riga and "le borse 8" in riga
    with SessionLocal() as db:
        assert db.get(Character, KELVIN).name in riga
    capsys.readouterr()
    assert main(["verifica"]) == 1 and riga in capsys.readouterr().out
    assert _ultimo_id() == ultimo  # il controllo legge soltanto
    with SessionLocal() as db:
        registro.rettifica(db, k)
        db.commit()
    assert runner.conservazione(engine) == [] and main(["verifica"]) == 0
