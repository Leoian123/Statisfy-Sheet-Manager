"""Il contratto delle risposte (D530): ogni rotta dichiara che cosa risponde, il file da cui nascono i tipi del
frontend è quello di oggi, e il controllo di `tests/contratto.py` (montato da conftest) si accorge davvero di una
risposta diversa dal suo modello."""
import pytest
from contratto import differenze

from app import risposte as RISP
from app.main import app

# Rotte che rispondono con qualcosa senza un modello, e perché. Una rotta nuova non si aggiunge qui: si dichiara la
# sua risposta con `responses=RISP.forma(…)`.
SENZA_MODELLO = {
    # le routine non hanno ancora una pagina: nessuno legge la risposta
    "GET /api/routine", "POST /api/routine", "GET /api/routine/contesti", "GET /api/routine/agenda",
    "PATCH /api/routine/{rid}", "PUT /api/routine/{rid}/quando", "DELETE /api/routine/{rid}/quando",
    # il frontend non le chiama
    "POST /api/catalogo/voci", "GET /api/catalogo/voci/tipi", "GET /api/catalogo/etichette/portate/{voce_id}",
    "PUT /api/catalogo/etichette/portate/{voce_id}",
    # un file del catalogo: la sua forma la dice il formato d'importazione (REGOLE/import_export.md)
    "GET /api/catalogo/export", "POST /api/catalogo/import",
}


def test_ogni_rotta_dichiara_la_sua_risposta():
    senza = set()
    for percorso, metodi in app.openapi()["paths"].items():
        for metodo, d in metodi.items():
            for stato, r in d["responses"].items():
                corpo = (r.get("content") or {}).get("application/json")
                if stato.startswith("2") and corpo is not None and not corpo.get("schema"):
                    senza.add(f"{metodo.upper()} {percorso}")
    assert senza == SENZA_MODELLO


def test_il_contratto_del_frontend_e_aggiornato():
    from scripts.openapi_json import FILE, genera
    assert FILE.read_text(encoding="utf-8") == genera(), (
        r"frontend/openapi.json è vecchio: .venv\Scripts\python -m scripts.openapi_json da backend/, "
        "poi `npm run tipi` da frontend/")


@pytest.mark.parametrize("corpo, dove", [
    (b'{"id": 1}', "nome"),                                   # un campo che manca
    (b'{"id": 1, "nome": "Valeria", "altro": 1}', "altro"),   # un campo in piu'
    (b'{"id": "1", "nome": "Valeria"}', "id"),                # un testo al posto di un numero
    (b'{"id": 1, "nome": null}', "nome"),                     # un vuoto dove non e' previsto
])
def test_il_controllo_si_accorge_di_una_risposta_diversa(corpo, dove):
    assert differenze(RISP.Breve, b'{"id": 1, "nome": "Valeria"}') == []
    assert [d.split(":")[0] for d in differenze(RISP.Breve, corpo)] == [dove]


def test_il_controllo_gira_su_ogni_risposta(client, master, monkeypatch):
    import contratto
    visti = []
    monkeypatch.setattr(contratto, "differenze", lambda modello, corpo: visti.append(modello) or ["per prova"])
    with pytest.raises(AssertionError, match="GET /api/characters non risponde"):
        client.get("/api/characters", headers=master)
    assert visti == [list[RISP.CharacterSummary]]
