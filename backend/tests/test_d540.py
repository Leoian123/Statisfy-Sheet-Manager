"""D540: i fatti di un PG portano il suo presente (studio del tempo asincrono §8.2, domanda 18; estende D472).

L'uso di un'abilità, una ricompensa, un cambio di reputazione, un report di missione di un PG sono datati al suo
presente, non all'ora del mondo; quelli di un PNG o di un esemplare restano all'ora del mondo. La ricarica di
un'idea improvvisata si conta sullo stesso asse: `test_prove_05_12.py::test_d416_l_improvvisato_ha_la_ricarica_del_suo_livello`.
"""
import pytest
from sqlalchemy import func, select

from conftest import dai_abilita

from app import presenti, reputazione, ricompense, tempo, uso
from app.db import SessionLocal
from app.models import Character, MissioneReport, Npc, PgAbilita, ReputazioneEvento, Ricompensa, UsoAbilita
from test_missioni import M as MISSIONI
from test_missioni_4 import _giudicata
from test_presenti import COLPO, ERIC, GIORNO, KELVIN, _ok, passa

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _avanti(client, master) -> tuple[int, int]:
    """Kelvin vive un giorno da solo: (il suo presente, l'orologio del mondo)."""
    passa(client, master, GIORNO, (KELVIN,), orologio=False)
    with SessionLocal() as db:
        return presenti.presente(db, db.get(Character, KELVIN)), tempo.ora_di_gioco(db)


def _npc() -> int:
    with SessionLocal() as db:
        n = Npc(name="Fra' Teodoro", level=3)
        db.add(n)
        db.commit()
        return n.id


def test_d540_l_uso_di_un_pg_porta_il_suo_presente_quello_di_un_png_l_ora_del_mondo(client, master):
    k = dai_abilita(client, master, KELVIN, "Pugno", COLPO, grado=3)["chiave"]
    e = dai_abilita(client, master, ERIC, "Pugno", COLPO, grado=3)["chiave"]
    suo, mondo = _avanti(client, master)
    assert suo == mondo + GIORNO
    teodoro = _npc()
    for chi, ab in ((KELVIN, k), (ERIC, e)):
        _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": chi}, "abilita": ab, "modo": "applica",
                                            "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=master))
    with SessionLocal() as db:
        ore = {db.get(PgAbilita, u.istanza_id).pg_id: u.ora_gioco  # l'uso di un'abilità del catalogo: dalla sua istanza
               for u in db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id.is_not(None)))}
        assert (ore.get(KELVIN), ore.get(ERIC)) == (suo, mondo), ore
        u = uso.registra_gesto(db, db.get(Npc, teodoro), {"nome": "Bastone"})
        assert u.ora_gioco == mondo


def test_d540_ricompense_e_reputazione_di_un_pg_al_suo_presente(client, master):
    suo, mondo = _avanti(client, master)
    teodoro = _npc()
    with SessionLocal() as db:
        kelvin, eric = db.get(Character, KELVIN), db.get(Character, ERIC)
        prima = db.scalar(select(func.max(ReputazioneEvento.id))) or 0
        assert ricompense.registra_exp(db, kelvin, 1.0).ora_gioco == suo
        assert ricompense.registra_exp(db, eric, 1.0).ora_gioco == mondo
        r = reputazione.cambia(db, kelvin, "npc", teodoro, delta=2, motivo="Lo ha aiutato")
        reputazione.togli(db, kelvin, r["id"], "Dimenticato")
        db.commit()
        assert [e.ora_gioco for e in db.scalars(select(ReputazioneEvento).where(
            ReputazioneEvento.pg_id == KELVIN, ReputazioneEvento.id > prima))] == [suo, suo]
        assert db.scalar(select(Ricompensa.ora_gioco).where(Ricompensa.pg_id == KELVIN)) == suo


def test_d540_il_report_di_missione_al_presente_di_chi_lo_manda(client, master, p1):
    _m, pk, _ = _giudicata(client, master)
    suo, _mondo = _avanti(client, master)
    _ok(client.post(f"{MISSIONI}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN}, headers=p1), 201)
    with SessionLocal() as db:
        assert db.scalar(select(MissioneReport.ora_gioco).where(MissioneReport.da_pg_id == KELVIN)) == suo
