"""B4 della mappa A001 (docs/artefatti/A001_mappa_strutture_dati.md): il generatore dei PNG non perde dati in silenzio.
Un nome, un ruolo o un luogo più lungo della sua colonna è un errore; una corporatura si legge senza badare alle
maiuscole, e una sconosciuta lo dice; le taglie hanno una fonte sola (il CHECK del database)."""
import pytest

from app import rules as R
from app.db import SessionLocal
from app.models import _TAGLIE, Npc
from app.png import archivio
from app.png import dati as D
from app.png import genera as G

ALBA = {"zona": "alba-chiara"}


@pytest.fixture
def mondo(client):
    from app import preset
    with SessionLocal() as db:
        return preset.per_motore(db)


@pytest.mark.parametrize("campo,colonna", [("nome", "name"), ("ruolo", "role"), ("luogo", "place")])
def test_b4_un_testo_troppo_lungo_e_un_errore_non_si_tronca(client, campo, colonna):
    massimo = Npc.__table__.c[colonna].type.length
    s = {"nome": "Bram", "livello": 1, campo: "x" * (massimo + 1)}
    with SessionLocal() as db:
        with pytest.raises(archivio.PngNonValido, match=str(massimo)):
            archivio.salva(db, s)
        db.rollback()
        # al limite esatto entra intero
        n = archivio.salva(db, {**s, campo: "y" * massimo})
        assert getattr(n, colonna) == "y" * massimo
        db.rollback()


def test_b4_le_taglie_hanno_una_fonte_sola():
    assert tuple(R.TAGLIE) == _TAGLIE
    assert D.TAGLIE == {t.lower(): t for t in _TAGLIE}
    assert D.SCALE["corporatura"] == [t.lower() for t in _TAGLIE]


def test_b4_corporatura_con_la_maiuscola_e_sconosciuta(mondo):
    s = G.nuovo("fabbro", "adulto", "umano", ALBA, ["livello 61", "ex soldato"], seme=1, cat=mondo)["scheda"]
    attesa = G.combattimento(s, cat=mondo)
    assert "avvisi" not in attesa
    # la stessa corporatura scritta come nel database
    b = G.combattimento({**s, "corporatura": attesa["taglia"]}, cat=mondo)
    assert b["taglia"] == attesa["taglia"] and "avvisi" not in b
    # una che il generatore non conosce vale «normale», ma lo dice
    c = G.combattimento({**s, "corporatura": "gigante"}, cat=mondo)
    assert c["taglia"] == "Normale"
    assert any("gigante" in a for a in c["avvisi"])
