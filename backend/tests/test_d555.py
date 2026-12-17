"""D555: l'anteprima dello scontro dice anche la probabilità del critico; i d100 tirati dal server restano nel registro."""
from test_d552 import _agisci, _attacco, _righe
from test_missioni_1c import _ok, _scontro

SC = "/api/scontri"


def test_d555_l_anteprima_dice_il_critico_accanto_al_colpire(client, master):
    s = _scontro(client, master)
    chi, ab, b = _attacco(s)
    pv = _ok(client.post(f"{SC}/{s['id']}/anteprima", json={"attore": chi, "abilita": ab, "bersagli": [b]},
                         headers=master))
    assert b in pv["colpire"]
    soglia = next(r["soglia"] for r in pv["richieste"] if r["key"].startswith("crit:") and r["key"].endswith(":" + b))
    assert pv["critico"] == {b: soglia}


def test_d555_i_dadi_del_server_si_leggono_nel_registro(client, master, p1):
    s = _scontro(client, master)
    chi, ab, b = _attacco(s)
    dopo = _agisci(client, master, s, chi, ab, [b])
    tiri = dopo["result"]["tiri"]
    colpo = next(k for k in tiri if k.startswith("colpo:"))
    riga = next(t for t in _righe(dopo) if t.startswith("Dadi: "))
    assert f"{tiri[colpo]:g}" in riga
    # la riga la leggono anche i giocatori, senza la soglia che dice l'evasione del bersaglio (D354)
    vista = _ok(client.get(f"{SC}/attivo", headers=p1))["scontro"]
    riga_g = next(t for t in _righe(vista) if t.startswith("Dadi: "))
    assert "≤" not in riga_g
