"""Regola di docs/migrazione/REGOLE/modificatori.md che non aveva un test: il sistema applica i numeri del contributo,
anche fuori scala, e non uccide il personaggio né genera eventi (D113)."""
import pytest
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Character, JournalEntry, StatusIstanza, Ticket
from test_d113_b import contributo
from test_passo7b import dai, nuova, scheda
from test_passo8 import derivata, pg_id, stat_id

pytestmark = pytest.mark.usefixtures("senza_esempi")


def _conta() -> tuple[int, int, int]:
    with SessionLocal() as db:
        return tuple(db.scalar(select(func.count()).select_from(t)) for t in (Ticket, JournalEntry, StatusIstanza))


def test_a_negative_contribution_goes_below_zero_and_kills_nobody(client, master):
    kid = pg_id(client, master, "Kelvin")
    vit = stat_id(client, master, "VIT")
    prima = scheda(client, master, kid)
    V = prima["totals"]["VIT"]
    righe = _conta()
    fattore = -1
    dai(client, master, nuova(client, master, "passiva", "Sangue rovesciato",
                              modificatori=[contributo(vit, "fattore", fattore)]), pid=kid)
    dopo = scheda(client, master, kid)
    # il numero si applica com'è, sotto zero: nessun minimo (HP massimi: 100 + VIT×15, la formula-dato del seme)
    atteso = 100 + fattore * V * 15
    assert atteso < 0
    assert derivata(dopo, "hp")["base"] == pytest.approx(atteso)
    # nessuna conseguenza: nessuno status (la morte ne applica due, D50), nessuna richiesta, nessuna pagina, nessun
    # registro nuovo; il personaggio c'è ancora com'era
    assert [s["status_id"] for s in dopo["status"]] == [s["status_id"] for s in prima["status"]]
    assert _conta() == righe
    assert dopo["combat"]["log"] == prima["combat"]["log"]
    with SessionLocal() as db:
        assert db.get(Character, kid) is not None
