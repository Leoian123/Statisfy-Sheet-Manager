"""D552: «Annulla ultima azione» conserva i tiri. La stessa azione ripetuta subito dopo riusa gli stessi dadi (e il
registro lo dice); un'altra azione, o un'altra mossa in mezzo, tira di nuovo."""
from test_missioni_1c import _annulla, _ok, _scontro

SC = "/api/scontri"


def _attacco(s: dict) -> tuple[str, str, str]:
    st = s["state"]
    chi = st["ordine"][st["turno"]]
    c = st["combattenti"][chi]
    ab = next(a for a in c["abilita"] if a.get("base") or a.get("tipo") == "attacco")
    bersaglio = next(k for k, x in st["combattenti"].items() if x["lato"] != c["lato"] and x.get("vivo", True))
    return chi, ab["id"], bersaglio


def _agisci(client, master, s, chi, ab, bersagli) -> dict:
    return _ok(client.post(f"{SC}/{s['id']}/azione", json={"version": s["version"], "attore": chi, "abilita": ab,
                                                          "bersagli": bersagli, "forza": True}, headers=master))


def _righe(s) -> list[str]:
    return [r["t"] for r in s["state"]["registro"]]


def test_d552_annulla_e_la_stessa_azione_riusa_i_dadi(client, master):
    s = _scontro(client, master)
    chi, ab, b = _attacco(s)
    dopo = _agisci(client, master, s, chi, ab, [b])
    tiri = dopo["result"]["tiri"]
    assert tiri
    s = _annulla(client, master, dopo)
    di_nuovo = _agisci(client, master, s, chi, ab, [b])
    assert di_nuovo["result"]["tiri"] == tiri
    assert "Stessi dadi dell'azione annullata." in _righe(di_nuovo)
    assert di_nuovo["result"]["tiri_a_mano"] == []  # non sono tiri dati a mano


def test_d552_un_altra_mossa_in_mezzo_fa_tirare_di_nuovo(client, master):
    """Annullare anche la mossa in mezzo riporta al momento dopo il primo «Annulla», con i suoi dadi: è lo stesso
    momento. Qui la mossa resta."""
    s = _scontro(client, master)
    chi, ab, b = _attacco(s)
    s = _annulla(client, master, _agisci(client, master, s, chi, ab, [b]))
    s = _ok(client.post(f"{SC}/{s['id']}/fine-turno", json={"version": s["version"]}, headers=master))
    di_nuovo = _agisci(client, master, s, chi, ab, [b])  # la stessa azione, ma dopo un'altra mossa: dadi nuovi
    assert "Stessi dadi dell'azione annullata." not in _righe(di_nuovo)


def test_d551_la_riga_dell_annullamento_la_leggono_anche_i_giocatori(client, master, p1):
    s = _scontro(client, master)
    chi, ab, b = _attacco(s)
    _annulla(client, master, _agisci(client, master, s, chi, ab, [b]))
    vista = _ok(client.get(f"{SC}/attivo", headers=p1))["scontro"]
    assert "Master: ultima azione annullata." in _righe(vista)
