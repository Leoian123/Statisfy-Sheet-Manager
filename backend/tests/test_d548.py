"""D548: l'effetto di un talento è il dato della sua definizione. Si scrive alla creazione e all'assegnazione, e un
cambio vale per tutti i portatori, PG e PNG, anche per chi lo ha già (D82: il talento concede, la passiva agisce)."""
from sqlalchemy import select

from app import modificatori as MOD
from app import talenti
from app.db import SessionLocal
from app.models import Npc
from test_passo10 import T, dai, talento
from test_passo7b import scheda
from test_passo8 import pg_id, stat_id
from test_passo9 import somma_stat


def _int_del_png(db, png, s_int) -> float:
    return sum(m["valore"] for m in MOD.del_portatore(db, png)
               if m.get("statistica_id") == s_int and m["origine"].get("fonte_tipo") == "talento")


def test_d548_cambiare_il_talento_vale_per_chi_lo_ha_gia_pg_e_png(client, master):
    s_int = stat_id(client, master, "INT")
    piero, gianni = pg_id(client, master, "Dante"), 2
    tid = talento(client, master, "Mente ampia", rarita="comune")["id"]
    prima = {p: scheda(client, master, p)["totals"]["INT"] for p in (piero, gianni)}
    dai(client, master, piero, tid)
    dai(client, master, gianni, tid)
    with SessionLocal() as db:
        png = db.scalars(select(Npc).order_by(Npc.id)).first()
        talenti.dai(db, png, tid, rarita="comune")
        db.commit()
        png_id = png.id
    # il Master decide che Mente ampia dà anche +5 INT: lo scrive una volta, sul talento
    r = client.patch(f"{T}/{tid}", json={"bonus": [{"nome": "Mente ampia", "vincolata": True,
                                                     "modificatori": [somma_stat(s_int, 5)]}]}, headers=master)
    assert r.status_code == 200, r.text
    for p in (piero, gianni):
        assert scheda(client, master, p)["totals"]["INT"] == prima[p] + 5
    with SessionLocal() as db:
        assert _int_del_png(db, db.get(Npc, png_id), s_int) == 5
    # e se lo porta a +8, cambia per tutti: la passiva è una voce sola
    conc = next(t for t in r.json()["talenti"] if t["id"] == tid)["concessioni"]
    [pid] = [c["oggetto_id"] for c in conc]
    assert client.patch(f"/api/abilita/{pid}", json={"modificatori": [somma_stat(s_int, 8)]}, headers=master).status_code == 200
    for p in (piero, gianni):
        assert scheda(client, master, p)["totals"]["INT"] == prima[p] + 8
    with SessionLocal() as db:
        assert _int_del_png(db, db.get(Npc, png_id), s_int) == 8
