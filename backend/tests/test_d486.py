"""D486: come una classe si presenta a chi la sceglie (ruolo, frase d'atmosfera, «adatto a», colore, icona) e
l'anteprima della creazione che è il PG che nascerebbe (revisione 0110)."""
import importlib.util
from pathlib import Path

from conftest import id_classe

from app import classi

K = "/api/classi"


def _revisione_0110():
    p = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0110_aspetto_classi.py"
    spec = importlib.util.spec_from_file_location("rev0110_test", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_la_revisione_0110_scrive_gli_stessi_valori_del_seme():
    seme = {s["nome"]: s["aspetto"] for s in classi.SEED}
    assert _revisione_0110().SEME == seme
    assert all(v["icona"] in classi.ICONE for v in seme.values())


def test_la_creazione_mostra_come_la_classe_si_presenta(client, p1):
    per_nome = {k["nome"]: k for k in client.get(f"{K}/creazione", headers=p1).json()}
    c = per_nome["Chierico"]
    assert (c["ruolo"], c["icona"], c["colore"]) == ("Cura e supporto", "sole", "#c99a2e")
    assert c["adatto_a"] == "chi vuole restare in piedi e tenere in piedi gli altri"
    assert c["atmosfera"]


def test_il_master_scrive_corregge_e_svuota(client, master):
    monaco = id_classe("Monaco")
    r = client.patch(f"{K}/{monaco}", json={"ruolo": "  Corpo a  corpo ", "atmosfera": "Il pugno è una preghiera.",
                                            "adatto_a": "chi combatte a mani nude", "colore": "#A0522D",
                                            "icona": "pugno"}, headers=master)
    assert r.status_code == 200, r.text
    d = next(k for k in r.json()["classi"] if k["id"] == monaco)
    assert (d["ruolo"], d["colore"], d["icona"]) == ("Corpo a corpo", "#a0522d", "pugno")
    assert "pugno" in r.json()["icone"]
    # ciò che non va si rifiuta con un messaggio, e nulla cambia
    for corpo in ({"colore": "rosso"}, {"icona": "drago"}, {"ruolo": "x" * 41}):
        r = client.patch(f"{K}/{monaco}", json=corpo, headers=master)
        assert r.status_code == 422, corpo
    # null o vuoto = non ancora scritto
    r = client.patch(f"{K}/{monaco}", json={"ruolo": None, "icona": ""}, headers=master)
    d = next(k for k in r.json()["classi"] if k["id"] == monaco)
    assert (d["ruolo"], d["icona"], d["colore"]) == ("", "", "#a0522d")


def test_una_classe_nuova_nasce_con_il_suo_aspetto(client, master):
    r = client.post(K, json={"nome": "Druido", "ruolo": "Natura", "icona": "foglia", "colore": "#2f6b3a"},
                    headers=master)
    assert r.status_code in (200, 201), r.text
    d = next(k for k in r.json()["classi"] if k["nome"] == "Druido")
    assert (d["ruolo"], d["icona"], d["colore"], d["atmosfera"]) == ("Natura", "foglia", "#2f6b3a", "")
