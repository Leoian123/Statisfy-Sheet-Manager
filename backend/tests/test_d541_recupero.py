"""D541: il recupero di chi è indietro (studio del tempo asincrono §8; R-2 dello studio delle routine; revisione 0137).

- Il giocatore chiede il salto a forfait, il Master lo approva (anche cambiando fin dove) o lo fa da sé.
- Nel salto il PG vive le sue routine approvate (il risolutore dei quanti, R-2) e riposa nel resto.
- Il tempo giocato al tavolo non vive le routine.
- Un passo con una preda salta, con un avviso (R-4); una condizione di stop ferma la routine.
- Gli usi diventano una richiesta di progresso: il Master scrive i punti e accetta in blocco.
"""
import pytest
from sqlalchemy import func, select

from conftest import dai_abilita, login

from app import presenti, tempo
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, PgAbilita, Ticket, UsoAbilita
from test_d344_d350 import specie
from test_presenti import ERIC, GIORNO, KELVIN, _ok, passa
from test_routine_modello import R, _contesto, _hp

pytestmark = pytest.mark.usefixtures("senza_maledizioni")

ORA = 3600
MEDITA = M(EFF("cura", F("fissa", min=1), lato="se"), tipo="skill", mp=0, tiro_colpire=False)


def _presente(pg=KELVIN) -> int:
    with SessionLocal() as db:
        return presenti.presente(db, db.get(Character, pg))


def _orologio() -> int:
    with SessionLocal() as db:
        return tempo.ora_di_gioco(db)


def _routine(client, master, passi, *, tra_s=ORA, durata_s=2 * ORA, ogni_s=None, stop=None, prossima_ora=None) -> dict:
    r = _ok(client.post(R, json={"pg_id": KELVIN, "nome": "Meditare", "contesto_id": _contesto(), "passi": passi,
                                 **({"stop": stop} if stop else {})}, headers=master), 201)
    return _ok(client.put(f"{R}/{r['id']}/quando", json={**({"prossima_ora": prossima_ora} if prossima_ora is not None else {"tra_s": tra_s}), "durata_s": durata_s,
                                                          **({"ogni_s": ogni_s} if ogni_s else {})}, headers=master))


def _medita(client, master) -> dict:
    return dai_abilita(client, master, KELVIN, "Meditazione", MEDITA)


def _usi() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(UsoAbilita))


def _decidi(client, master, tid, **corpo):
    return _ok(client.post(f"/api/tickets/{tid}/decisione", json=corpo, headers=master))


def test_d541_il_giocatore_chiede_il_salto_e_il_master_lo_approva(client, master):
    p1 = login(client, "giocatore1")
    p0, mondo = _presente(), _orologio()
    m = _ok(client.get(f"/api/presenti/{KELVIN}/recupero", headers=p1))
    assert m["presente"]["ora"] == p0 and m["mete"] == [] and m["in_attesa"] is None
    passa(client, master, GIORNO, (ERIC,))  # il mondo e Eric vanno avanti di un giorno, Kelvin no
    m = _ok(client.get(f"/api/presenti/{KELVIN}/recupero", headers=p1))
    assert [x["ora"] for x in m["mete"]][0] == p0 + GIORNO
    out = _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0 + GIORNO, "motivazione": "Ero via"},
                          headers=p1))
    assert out["esito"] is None and out["richiesta_id"]
    assert _presente() == p0  # finché il Master non decide, niente si muove
    assert _ok(client.get(f"/api/presenti/{KELVIN}/recupero", headers=p1))["in_attesa"] == out["richiesta_id"]
    # una richiesta nuova ritira quella di prima
    nuova = _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0 + ORA}, headers=p1))
    with SessionLocal() as db:
        assert db.get(Ticket, out["richiesta_id"]).status == "ritirata"
    # il Master la accetta cambiando fin dove: il presente di Kelvin, non l'orologio
    _decidi(client, master, nuova["richiesta_id"], esito="accettata_modificata",
            contenuto={"pg_id": KELVIN, "fino_a": p0 + GIORNO})
    assert _presente() == p0 + GIORNO and _orologio() == mondo + GIORNO
    # all'indietro no; un PG di un altro giocatore no
    _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0}, headers=p1), 422)
    _ok(client.post(f"/api/presenti/{ERIC}/recupero", json={"fino_a": p0 + 2 * GIORNO}, headers=p1), 404)


def test_d541_nel_salto_si_vivono_le_routine_e_il_master_scrive_il_progresso(client, master):
    ab = _medita(client, master)
    p0 = _presente()
    _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA}], tra_s=ORA, durata_s=2 * ORA + 600)
    prima = _usi()
    out = _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0 + GIORNO}, headers=master))
    e = out["esito"]
    assert e["da"] == p0 and e["a"] == p0 + GIORNO and out["richiesta_id"] is None
    (b,) = e["routine"]
    # due giri da un'ora; i 10 minuti che restano sono ancora la routine; il resto del giorno è riposo
    assert (b["inizio"], b["fine"], b["giri"], b["vissuto"]) == (p0 + ORA, p0 + 3 * ORA + 600, 2, 2 * ORA)
    assert e["riposo_s"] == GIORNO - 2 * ORA - 600 and b["fermata"] is None
    assert _usi() == prima + 2
    with SessionLocal() as db:  # D540: gli usi portano il presente di Kelvin nel salto
        ore = sorted(db.scalars(select(UsoAbilita.ora_gioco).order_by(UsoAbilita.id.desc()).limit(2)))
        assert ore == [p0 + ORA, p0 + 2 * ORA]
    # il progresso: una richiesta per il Master, con gli usi; scrive i punti e accetta in blocco
    tid = e["richiesta_progresso_id"]
    with SessionLocal() as db:
        tk = db.get(Ticket, tid)
        (riga,) = tk.contenuto["righe"]
        assert tk.decisione_tipo == "progresso_routine" and riga["usi"] == 2 and riga["punti"] is None
        pct = float(db.get(PgAbilita, riga["istanza_id"]).pct)
    r = client.post(f"/api/tickets/{tid}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 422 and "punti" in r.json()["detail"]
    _decidi(client, master, tid, esito="accettata_modificata",
            contenuto={**tk.contenuto, "righe": [{**riga, "punti": 5}]})
    with SessionLocal() as db:
        assert float(db.get(PgAbilita, riga["istanza_id"]).pct) > pct


def test_d693_un_abilita_senza_meccanica_si_conta(client, master):
    """Studiare un manuale: l'abilità è solo testo, ma l'uso si registra e il progresso si propone. Una passiva no."""
    vis = dai_abilita(client, master, KELVIN, "Studio di prova")
    passiva = dai_abilita(client, master, KELVIN, "Passiva di prova", tipo="passiva")
    attacco = dai_abilita(client, master, KELVIN, "Colpo di prova", M(EFF("danno", F("fissa", min=1)), tipo="attacco"))
    medita = _medita(client, master)
    p1 = login(client, "giocatore1")
    offerte = {x["id"] for x in _ok(client.get(f"{R}/abilita?pg_id={KELVIN}", headers=p1))["abilita"]}
    assert {vis["abilita_id"], medita["abilita_id"]} <= offerte
    assert not {passiva["abilita_id"], attacco["abilita_id"]} & offerte
    _ok(client.get(f"{R}/abilita?pg_id={ERIC}", headers=p1), 404)
    p0 = _presente()
    _routine(client, master, [{"abilita_id": vis["abilita_id"], "durata_s": ORA},
                              {"abilita_id": passiva["abilita_id"], "durata_s": ORA}], durata_s=4 * ORA)
    prima = _usi()
    e = _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0 + GIORNO}, headers=master))["esito"]
    (b,) = e["routine"]
    assert b["usi"] == [{"istanza_id": vis["istanza_id"], "volte": 2}] and _usi() == prima + 2
    assert len(e["avvisi"]) == 1 and "Passiva di prova" in e["avvisi"][0]
    with SessionLocal() as db:
        assert db.get(PgAbilita, vis["istanza_id"]).usi == 2
        (riga,) = db.get(Ticket, e["richiesta_progresso_id"]).contenuto["righe"]
        assert riga["istanza_id"] == vis["istanza_id"] and riga["usi"] == 2


def test_d541_il_tempo_giocato_non_vive_le_routine(client, master):
    ab = _medita(client, master)
    _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA}])
    prima = _usi()
    passa(client, master, GIORNO, (KELVIN,), orologio=False)  # «Il tempo passa» al tavolo
    assert _usi() == prima


def test_d541_la_preda_aspetta_r4_e_lo_stop_ferma_la_routine(client, master):
    ab = _medita(client, master)
    lupo = specie(client, master, "Lupo del recupero")
    p0 = _presente()
    prima = _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA},
                                      {"specie_id": lupo, "livello": 2}], durata_s=3 * ORA)
    e = _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0 + GIORNO}, headers=master))["esito"]
    (b,) = e["routine"]
    assert b["giri"] == 3 and any("R-4" in a for a in e["avvisi"])
    # lo stop: con la vita a 1 la condizione «sotto il 99%» scatta dopo il primo passo
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        from app import risorse
        risorse.assegna(db, pg, _hp(), attuale=1)
        db.commit()
    p1 = _presente()
    assert client.delete(f"{R}/{prima['id']}", headers=master).status_code == 204
    _routine(client, master, [{"abilita_id": ab["abilita_id"], "durata_s": ORA}], prossima_ora=p1 + ORA,
             durata_s=3 * ORA, stop=[{"risorsa_id": _hp(), "sotto_pct": 99}])
    e = _ok(client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p1 + 5 * ORA}, headers=master))["esito"]
    fermate = [x for x in e["routine"] if x["fermata"]]
    assert fermate and fermate[0]["vissuto"] == ORA and any("si è fermata" in a for a in e["avvisi"])
    assert _presente() == p1 + 5 * ORA


def test_d541_chi_e_fermo_non_salta(client, master):
    p0 = _presente()
    _ok(client.put(f"/api/presenti/{KELVIN}/fermo", json={"fermo": True}, headers=master))
    r = client.post(f"/api/presenti/{KELVIN}/recupero", json={"fino_a": p0 + ORA}, headers=master)
    assert r.status_code == 422 and "fermo" in r.json()["detail"]
