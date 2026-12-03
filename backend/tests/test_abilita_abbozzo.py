"""D6 per le abilità: un'abilità nata da un nome scritto al volo (una concessione, la Forgia) nasce abbozzo, compare fra
i «da completare» (D360) e diventa definita quando il Master la modifica (TRIZ giro 6, DA_RIVEDERE)."""
from app.db import SessionLocal
from app.models import Voce


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def test_abilita_al_volo_nasce_abbozzo_e_il_master_la_completa(client, master):
    cat = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Pelle di brina", "abbozzo": True},
                          headers=master), 201)
    aid = cat["id"]
    with SessionLocal() as db:
        assert db.get(Voce, aid).stato == "abbozzo"
    dc = _ok(client.get("/api/catalogo/da-completare", headers=master))
    assert "Pelle di brina" in str(dc)
    # il Master la cura nel suo editor: diventa definita
    _ok(client.patch(f"/api/abilita/{aid}", json={"descrizione": "Il gelo non la ferisce."}, headers=master))
    with SessionLocal() as db:
        assert db.get(Voce, aid).stato == "definita"
    # creata nel suo editor, senza `abbozzo`, nasce definita come sempre
    altra = _ok(client.post("/api/abilita", json={"tipo": "skill", "nome": "Pesca nel ghiaccio"}, headers=master), 201)["id"]
    with SessionLocal() as db:
        assert db.get(Voce, altra).stato == "definita"


def test_il_patch_non_accetta_abbozzo(client, master):
    aid = _ok(client.post("/api/abilita", json={"tipo": "skill", "nome": "Fischio"}, headers=master), 201)["id"]
    _ok(client.patch(f"/api/abilita/{aid}", json={"abbozzo": True}, headers=master), 422)
