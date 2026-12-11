"""Regola di docs/migrazione/REGOLE/scambio_di_progresso.md che non aveva un test: le specializzazioni di un'abilità
bloccata restano, con ciò che concedono (D89, D112)."""
import pytest

from test_d81 import nuovo_status, togli_status
from test_d88_d90 import blocca, sua
from test_passo7b import BONUS, conosciute, dai, nodo, nuova, particolare
from test_passo7c import FENDENTE

pytestmark = pytest.mark.usefixtures("senza_esempi")


def test_the_specializations_of_a_blocked_ability_stay_with_what_they_grant(client, master):
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    iid = dai(client, master, spada, grado=10)["id"]
    a = nodo(particolare(client, master, iid, "specializzazioni", BONUS), iid)
    [spec] = a["specializzazioni"]
    concessa = next(x for x in conosciute(client, master) if x["particolarita_id"] is not None)
    malus = nuovo_status(client, master, "Braccio rotto", polarita="cattivo")["id"]
    r = blocca(client, master, malus, spada, 3, perenne=True)
    assert sua(client, master, spada)["grado_abilita"] == 3  # il blocco vale
    # la specializzazione resta sull'istanza, e l'abilità che concede resta al personaggio
    dopo = conosciute(client, master)
    a = nodo({"abilita": dopo}, iid)
    assert [s["id"] for s in a["specializzazioni"]] == [spec["id"]] and (a["grado"], a["cicli_chiusi"]) == (10, 1)
    assert [x["id"] for x in dopo if x["particolarita_id"] is not None] == [concessa["id"]]
    # tolto il blocco non è cambiato nulla
    togli_status(client, master, next(x["id"] for x in r["status"] if x["blocco"]))
    assert [x["id"] for x in conosciute(client, master) if x["particolarita_id"] is not None] == [concessa["id"]]
