"""Le missioni, passo 2 (le schermate del Master; scelte tecniche 3910–3949).
- Scelta 3910: `GET /api/missioni/voci` dà all'editor le voci del catalogo per allegati e ricompense, con ciò che il
  loro tipo dichiara (si dà, in più copie, dura), senza le archiviate, e ciò che una missione può concedere."""
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Voce

M = "/api/missioni"


def test_3910_le_voci_per_l_editor(client, master, p1):
    r = client.get(f"{M}/voci", headers=master)
    assert r.status_code == 200, r.text
    dati = r.json()
    voci = {v["id"]: v for v in dati["voci"]}
    with SessionLocal() as db:
        status = db.scalar(select(Voce).where(Voce.tipo == "status", Voce.stato != "archiviata"))
        oggetto = db.scalar(select(Voce).where(Voce.tipo == "oggetto", Voce.stato != "archiviata"))
        archiviata = db.scalar(select(Voce).where(Voce.stato == "archiviata"))
    # ciò che dice il tipo, letto dal suo modulo: uno status dura, un oggetto si dà in più copie
    assert voci[status.id]["durata"] is True and voci[status.id]["si_da"] is True
    assert voci[status.id]["quantita"] is False
    assert voci[oggetto.id]["quantita"] is True and voci[oggetto.id]["durata"] is False
    assert voci[oggetto.id]["tipo"] == "oggetto" and voci[oggetto.id]["tipo_nome"]
    if archiviata is not None:
        assert archiviata.id not in voci
    # ciò che una missione può concedere: abilità e status, come per ogni fonte (D253)
    assert {"abilita", "status"} <= set(dati["concedibili"])
    # la rotta non si confonde con una missione
    assert client.get(f"{M}/1", headers=master).status_code in (200, 404)
    # solo il Master
    assert client.get(f"{M}/voci", headers=p1).status_code == 403
