"""D519: i tipi di legame della mappa come voci del catalogo (revisione 0129; mappa A001, tema T3). La conversione dei
dati di prima (scelta dell'utente, 10/12): ogni tipo, di partenza o aggiunto, rinominato, nascosto o riordinato,
diventa una voce, e legami e segreti prendono il suo id."""

from app import tipi_legame as TL
from app.db import SessionLocal
from app.models import TipoLegame, Voce


L, U = "/api/legami", "/api/legami/impostazioni"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def test_i_tipi_di_partenza_sono_voci_del_catalogo(client, master):
    m = _ok(client.get(L, headers=master))
    nomi = ["Famiglia",
            "Amore",
            "Amicizia",
            "Alleanza",
            "Mentore di",
            "Conoscenza",
            "Lavoro",
            "Debito / favore",
            "Rivalità",
            "Ostilità",
            "Paura"]
    assert [t["nome"] for t in m["tipi"]] == nomi
    with SessionLocal() as db:
        for t in m["tipi"]:
            v = db.get(Voce, t["id"])
            assert v.tipo == TL.TIPO and db.get(TipoLegame, t["id"]).tono == t["tono"]
    assert [t["tono"] for t in m["toni"]] == list(TL.TONI)
