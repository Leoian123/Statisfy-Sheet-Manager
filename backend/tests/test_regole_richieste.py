"""Regole di docs/migrazione/REGOLE/richieste.md che non avevano un test: lo storico d'uso dell'istanza è il
materiale della specializzazione (D2, D22, D62) e la variante nasce prima della chiusura del ciclo (D32)."""
import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Particolarita, Ticket
from test_d61_d73 import riapprendi, storico, usa
from test_passo7a import cat, sfera
from test_passo7b import DARDO, INSEGUE, conosciute, dai, imposta, nodo, nuova, particolare
from test_passo7c import FENDENTE

pytestmark = pytest.mark.usefixtures("senza_esempi")


def test_the_specialization_request_points_to_the_instance_whose_use_history_is_its_material(client, master):
    """La richiesta nasce per l'istanza arrivata a X; lo storico d'uso di quell'istanza, e solo di lei, è ciò su cui
    il Master costruisce la specializzazione."""
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    iid = dai(client, master, spada, grado=9)["id"]
    usa(client, master, iid)
    usa(client, master, iid)
    tid = imposta(client, master, iid, grado=10)["richiesta_id"]
    with SessionLocal() as db:
        assert db.get(Ticket, tid).contenuto["istanza_id"] == iid
    usi = storico(client, master, iid)
    assert len(usi) == 2
    # un'altra istanza della stessa abilità ha il suo storico: non si mescola
    altra = riapprendi(client, master, iid)["id"]
    usa(client, master, altra)
    assert len(storico(client, master, altra)) == 1 and len(storico(client, master, iid)) == 2


def test_a_variant_is_born_before_the_cycle_closes(client, master):
    """D32: la variante nasce durante il ciclo, sotto X, e non lo chiude; cambia come il personaggio usa la sua
    versione, non la definizione del catalogo."""
    dardo = nuova(client, master, "incantesimo", "Saetta Arcana", sfere=[sfera(cat(client, master), "Vis")], mech=DARDO)
    iid = dai(client, master, dardo, grado=3)["id"]
    r = particolare(client, master, iid, "varianti", INSEGUE)
    a = nodo(r, iid)
    assert (a["grado"], a["cicli_chiusi"], a["ciclo_chiuso"]) == (3, 0, False)
    [v] = a["varianti"]
    assert "Applica Veleno" in v["mech_testo"] and "Applica Veleno" not in a["mech_testo"]
    with SessionLocal() as db:
        part = db.scalar(select(Particolarita).where(Particolarita.istanza_id == iid, Particolarita.tipo == "variante"))
        assert (part.grado_nascita, part.ciclo) == (3, 1)  # il ciclo in corso, il primo
    # la definizione del catalogo resta com'era: un altro personaggio la riceve senza la variante
    altra = nodo(dai(client, master, dardo, pid=2))
    assert altra["varianti"] == [] and "Applica Veleno" not in altra["mech_testo"]
    assert [x["id"] for x in conosciute(client, master) if x["abilita_id"] == dardo] == [iid]
