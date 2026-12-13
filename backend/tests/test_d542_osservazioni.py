"""D542: il registro delle osservazioni esteso (studio del tempo asincrono §5.2 punto 1, §8.3 C).

Contano come osservazione le letture che mostrano lo stato di un'entità: la scheda pubblica di un regno (D481) e ciò
che il Master rivela a un PG con la visione. Elenchi e mappe che mostrano solo nomi e presenza no.
"""
from sqlalchemy import select

from app import presenti
from app.db import SessionLocal
from app.models import Character, ContattoTempo, Npc, ToccoTempo
from app.tempo import ORA_DI_PARTENZA as T0
from conftest import id_regno
from test_presenti import ERIC, GIORNO, KELVIN

VIS = "/api/visione"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _png() -> int:
    with SessionLocal() as db:
        return db.scalars(select(Npc.id).order_by(Npc.id)).first()


def _kelvin_avanti_tocca(png_id: int) -> None:
    with SessionLocal() as db:
        presenti.riga(db, db.get(Character, KELVIN)).ora = T0 + GIORNO
        presenti.tocca(db, db.get(Character, KELVIN), [db.get(Npc, png_id)])
        db.commit()


def _rivela(client, master, oss, dato, grado, campo="vita"):
    return _ok(client.put(VIS, json={"osservatore": oss, "dato": dato, "campo": campo, "grado": grado,
                                     "fonte": "master"}, headers=master))


def _segno(pg, png_id):
    with SessionLocal() as db:
        return db.scalar(select(ToccoTempo).where(ToccoTempo.pg_id == pg, ToccoTempo.su_npc_id == png_id))


def test_d542_cio_che_il_master_mostra_a_un_pg_e_un_osservazione(client, master):
    png = _png()
    _kelvin_avanti_tocca(png)
    # Eric, indietro, vede la vita del PNG che Kelvin ha già toccato più avanti: un contatto di lettura
    _rivela(client, master, {"tipo": "pg", "id": ERIC}, {"tipo": "npc", "id": png}, 3)
    t = _segno(ERIC, png)
    assert t is not None and t.modo == "lettura" and t.ora == T0
    with SessionLocal() as db:
        c = db.scalar(select(ContattoTempo).where(ContattoTempo.pg_id == ERIC, ContattoTempo.su_npc_id == png))
        assert (c.altro_pg_id, c.modo) == (KELVIN, "lettura")


def test_d542_negare_non_osserva_e_chi_non_e_un_pg_non_ha_presente(client, master):
    png = _png()
    _rivela(client, master, {"tipo": "pg", "id": ERIC}, {"tipo": "npc", "id": png}, 0)
    assert _segno(ERIC, png) is None
    # un'organizzazione che guarda non ha un presente: nessun segno
    _rivela(client, master, {"tipo": "organizzazione", "id": id_regno("valeria")}, {"tipo": "npc", "id": png}, 3)
    with SessionLocal() as db:
        assert db.scalar(select(ToccoTempo).where(ToccoTempo.su_npc_id == png)) is None


def test_d542_l_entita_di_un_dato(client, master):
    """Lo status mostra il suo portatore; il narrativo che non è un'entità condivisa non lascia segni."""
    from app.models import Missione, PngAlias, StatusIstanza
    png = _png()
    with SessionLocal() as db:
        p = db.get(Npc, png)
        assert presenti.entita_del_dato(db, p) == [p]
        assert presenti.entita_del_dato(db, PngAlias(npc_id=png, nome="x")) == [p]
        assert presenti.entita_del_dato(db, StatusIstanza(portatore_id=p.portatore_id)) == [p]
        assert presenti.entita_del_dato(db, Missione()) == []
