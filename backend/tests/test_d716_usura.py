"""D716, D716-T (revisione 0178): usare un oggetto lo consuma, consumato del tutto si rompe, e chi ha il mestiere lo aggiusta."""
import pytest
from sqlalchemy import select

from app import oggetti, status_copia as SC
from app.db import SessionLocal
from app.models import Character, OggettoIstanza, Opera, Voce, VoceFlag
from test_d224_d228 import agisci, avvia, nemico
from test_lavoro import CAT, LAV, C, banco, caso, fa  # noqa: F401 (fixture)
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_oggetti_b import comportamenti, indossa, passiva

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
KELVIN = 1


def _id(flag: str) -> int:
    with SessionLocal() as db:
        return next(iter(SC.con_flag(db, flag)))


def _catalogo(nome: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == nome))


def _copia(client, h, iid, pid=KELVIN) -> dict:
    return next(x for x in istanze(client, h, "pg", pid) if x["id"] == iid)


def _passa(secondi: float, pid=KELVIN) -> None:
    """Passa il tempo per le cose di un personaggio."""
    with SessionLocal() as db:
        oggetti.passa_cariche(db, db.get(Character, pid), secondi)
        db.commit()


def _logora(usate=(), colpito=False, pid=KELVIN) -> None:
    with SessionLocal() as db:
        oggetti.logora(db, db.get(Character, pid), usate, colpito=colpito)
        db.commit()


def _usura(client, master, iid, stack, status="soglia_durabilita") -> dict:
    return fa(client, master, "post", f"/api/oggetti/istanze/{iid}/status", 201, status_id=_id(status), stack=stack, occulta=0)


def _nudo(pid=KELVIN) -> None:
    with SessionLocal() as db:
        for r in db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == db.get(Character, pid).portatore_id)):
            r.alternativa = None
        db.commit()


# ---------------------------------------------------------------- lo scontro

def test_chi_attacca_consuma_l_arma_e_chi_e_colpito_cio_che_indossa(client, master):
    _nudo()
    spada = dai_oggetto(client, master, _catalogo("Spada di Ferro"), "pg", KELVIN)["ids"][0]
    farsetto = dai_oggetto(client, master, _catalogo("Armatura di Cuoio Morbido"), "pg", KELVIN)["ids"][0]
    borsa = dai_oggetto(client, master, _catalogo("Lancia di frassino"), "pg", KELVIN)["ids"][0]
    for iid in (spada, farsetto):
        indossa(client, master, KELVIN, iid)
    sc = avvia(client, master)
    e = nemico(sc)
    sopra = lambda i: [s["nome"] for s in _copia(client, master, i).get("status", [])]
    sc = agisci(client, master, sc, f"ogg:{spada}", [e])
    assert sopra(spada) == ["In uso"] and sopra(farsetto) == [] == sopra(borsa)
    for _ in range(12):  # il troll finché non prende
        r = client.post(f"/api/scontri/{sc['id']}/azione", headers=master, json={
            "version": sc["version"], "attore": e, "abilita": sc["state"]["combattenti"][e]["abilita"][0]["nome"], "bersagli": ["p1"], "forza": True})
        assert r.status_code == 200, r.text
        sc = r.json()
        if sopra(farsetto):
            break
    assert sopra(farsetto) == ["In uso"] and sopra(borsa) == []
    assert "logorio" not in sc["state"]
    r = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    assert sopra(farsetto) == [] and sopra(spada) == ["In uso"]  # torna com'era prima di quel colpo


def test_quanto_ci_si_consuma_non_dipende_da_quanti_colpi_ne_da_come_passa_il_tempo(client, master):
    oid = nuovo(client, master, nome="Ascia di prova", durabilita_max=10)["id"]
    a, b = (dai_oggetto(client, master, oid, "pg", KELVIN)["ids"][0] for _ in range(2))
    for _ in range(5):
        _logora([a, b])
    assert _copia(client, master, a)["durabilita"] == 10
    _passa(600)
    assert [(s["nome"], s["stack"], s["durata_s"]) for s in _copia(client, master, a)["status"]] == [("Usura", 4, None)]
    assert _copia(client, master, a)["durabilita"] == 6
    _logora([a])
    _passa(300)
    _passa(5000)
    assert _copia(client, master, a)["durabilita"] == 2 and _copia(client, master, b)["durabilita"] == 6
    _logora([a])
    _passa(601)
    c = _copia(client, master, a)
    assert (c["durabilita"], c["rotta"], [s["nome"] for s in c["status"]]) == (0, True, ["Rotta"])
    _logora([a])  # non si consuma più
    assert [s["nome"] for s in _copia(client, master, a)["status"]] == ["Rotta"]


def test_un_oggetto_robusto_si_rompe_alla_sua_durabilita_e_resta_rotto(client, master):
    """La soglia è la durabilità dell'oggetto, anche oltre i 99 accumuli di uno status addosso a qualcuno."""
    oid = nuovo(client, master, nome="Incudine di prova", durabilita_max=240)["id"]
    iid = dai_oggetto(client, master, oid, "pg", KELVIN)["ids"][0]
    _usura(client, master, iid, 238)
    assert _copia(client, master, iid)["durabilita"] == 2
    _logora([iid])
    _passa(600)
    assert [(s["nome"], s["durata_s"]) for s in _copia(client, master, iid)["status"]] == [("Rotta", None)]


def test_di_una_pila_se_ne_consuma_una(client, master):
    oid = nuovo(client, master, nome="Coltelli di prova", impilabile=True, durabilita_max=10)["id"]
    pila = dai_oggetto(client, master, oid, "pg", KELVIN, 3)["ids"][0]
    with SessionLocal() as db:
        fuori = oggetti.logora(db, db.get(Character, KELVIN), [pila])
        db.commit()
    assert _copia(client, master, pila)["quantita"] == 2 and len(fuori) == 1
    assert [s["nome"] for s in _copia(client, master, fuori[0])["status"]] == ["In uso"]


def test_non_si_consuma_chi_non_ha_una_durabilita_ne_cio_che_si_finisce_usandolo(client, master):
    pietra = dai_oggetto(client, master, nuovo(client, master, nome="Pietra di prova")["id"], "pg", KELVIN)["ids"][0]
    tonico = dai_oggetto(client, master, _catalogo("Tonico"), "pg", KELVIN, 3)["ids"][0]
    _logora([pietra, tonico])
    assert not _copia(client, master, pietra).get("status") and not _copia(client, master, tonico).get("status")
    assert _copia(client, master, pietra)["durabilita"] is None


def test_senza_lo_status_nel_catalogo_niente_si_consuma(client, master):
    iid = dai_oggetto(client, master, _catalogo("Lancia di frassino"), "pg", KELVIN)["ids"][0]
    with SessionLocal() as db:
        db.delete(db.get(VoceFlag, (_id("in_uso"), "in_uso")))
        db.flush()
        oggetti.logora(db, db.get(Character, KELVIN), [iid])
        assert not SC.di(db, [iid])
        db.rollback()


# ---------------------------------------------------------------- rotto

def test_un_oggetto_rotto_resta_addosso_ma_non_da_niente_finche_non_lo_si_toglie(client, master):
    _nudo()
    aid = passiva(client, master, "Tiene il freddo")
    oid = nuovo(client, master, nome="Mantello di prova", slot=[["collo"]], durabilita_max=8)["id"]
    comportamenti(client, master, oid, concessioni=[{"oggetto_id": aid, "vincolata": True, "vale_se": "indossato"}])
    iid = dai_oggetto(client, master, oid, "pg", KELVIN)["ids"][0]
    indossa(client, master, KELVIN, iid)
    ha = lambda: any(a["abilita_id"] == aid for a in fa(client, master, "get", f"/api/characters/{KELVIN}")["abilita"])
    assert ha()
    _usura(client, master, iid, 7)
    assert ha() and _copia(client, master, iid)["durabilita"] == 1
    _usura(client, master, iid, 8)  # alla soglia si rompe, anche per mano del Master
    c = _copia(client, master, iid)
    assert c["rotta"] and c["indossata"] and c["durabilita"] == 0 and not ha()
    assert client.delete(f"/api/oggetti/status/{c['status'][0]['id']}", headers=master).status_code == 200
    assert ha() and _copia(client, master, iid)["durabilita"] == 8


def test_un_arma_rotta_non_si_usa(client, master):
    _nudo()
    iid = dai_oggetto(client, master, _catalogo("Spada di Ferro"), "pg", KELVIN)["ids"][0]
    indossa(client, master, KELVIN, iid)

    def ce_l_ha() -> bool:
        with SessionLocal() as db:
            return any(a["oggetto_istanza_id"] == iid for a in oggetti.usi_per_motore(db, db.get(Character, KELVIN)))
    assert _copia(client, master, iid)["uso"]["usabile"] and ce_l_ha()
    _usura(client, master, iid, 1, "rotto")
    assert not _copia(client, master, iid)["uso"]["usabile"] and not ce_l_ha()
    with SessionLocal() as db, pytest.raises(oggetti.OggettoNonValido, match="rotto"):
        oggetti.puo_usare(db, iid)


# ---------------------------------------------------------------- aggiustare

@pytest.fixture
def officina(client, master, banco):  # noqa: F811
    """Un progetto che toglie l'usura e aggiusta ciò che è rotto, per le armi; e un'arma di Kelvin."""
    armi = next(c["id"] for c in fa(client, master, "get", f"{CAT}/oggetti")["categorie"] if c["nome"] == "Armi")
    una = next(c["id"] for c in fa(client, master, "get", f"{CAT}/oggetti")["categorie"] if c["nome"] == "Armi a una mano")
    p = banco.pezzo("Filo nuovo", difficolta=40, effetti=[{"cosa": "toglie", "status_id": _id(f)} for f in ("soglia_durabilita", "rotto")])
    g = banco.progetto(p, nome="Rimettere a filo", oggetto_id=None, categoria_id=armi)
    oid = nuovo(client, master, nome="Spada consumata", durabilita_max=30, danno_base=10, categorie=[una])["id"]
    return p, g, dai_oggetto(client, master, oid, "pg", banco.pid)["ids"][0]


def _insegna(client, master, b, g):
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": b.pid}, progetto_id=g, come="ricetta")


def test_con_la_ricetta_l_usura_se_ne_va_e_l_oggetto_resta_quello(client, master, banco, officina):  # noqa: F811
    p, g, iid = officina
    _insegna(client, master, banco, g)
    corpo = {"portatore": {"tipo": "pg", "id": banco.pid}, "progetto_id": g, "bottone": True}
    assert "niente da aggiustare" in fa(client, master, "post", LAV, 422, **corpo, istanza_id=iid)["detail"]
    altro = dai_oggetto(client, master, nuovo(client, master, nome="Sgabello", durabilita_max=9)["id"], "pg", banco.pid)["ids"][0]
    _usura(client, master, altro, 3)
    assert "Armi" in fa(client, master, "post", LAV, 422, **corpo, istanza_id=altro)["detail"]
    _usura(client, master, iid, 12)
    prima, ferro = _copia(client, master, iid, banco.pid), banco.ha(banco.ferro)
    r = fa(client, master, "post", LAV, 201, **corpo, istanza_id=iid)["lavoro"]
    dopo = _copia(client, master, iid, banco.pid)
    assert prima["durabilita"] == 18 and dopo["durabilita"] == 30 and dopo["oggetto_id"] == prima["oggetto_id"]
    assert r["stato"] == "concluso" and r["ripara"] and r["opera_nome"] == "Spada consumata" and banco.ha(banco.ferro) == ferro - 2
    with SessionLocal() as db:
        assert db.scalar(select(Opera.oggetto_id).where(Opera.lavoro_id == r["id"])) is None


def test_un_oggetto_rotto_si_aggiusta_a_mano_e_si_rischia(client, master, banco, officina, caso):  # noqa: F811
    p, g, iid = officina
    _insegna(client, master, banco, g)
    _usura(client, master, iid, 1, "rotto")
    lav = banco.apri(g, istanza_id=iid)
    assert lav["rotta"] and lav["pezzi"][0]["pronto"] is False
    lav = lav["id"]
    assert "si tira" in banco.comincia(lav, p, 422, senza_tirare=True)["detail"]
    caso(1)
    banco.comincia(lav, p)
    banco.passa(lav, p, stop=3)
    banco.azione(lav, "finisci")
    r = banco.azione(lav, "concludi")["lavoro"]
    c = _copia(client, master, iid, banco.pid)
    assert (c["rotta"], c["durabilita"], c.get("status")) == (False, 30, None) and r["stato"] == "concluso"


def test_il_bottone_non_aggiusta_un_oggetto_rotto(client, p2, master, banco, officina):  # noqa: F811
    _, g, iid = officina
    _insegna(client, master, banco, g)
    _usura(client, master, iid, 1, "rotto")
    with SessionLocal() as db:
        from app import lavoro as LV
        with pytest.raises(LV.LavoroNonValido, match="a mano"):
            LV.usa_ricetta(db, db.get(Character, banco.pid), g, istanza_id=iid)


def test_un_pezzo_che_toglie_non_serve_a_creare(client, master, banco, officina):  # noqa: F811
    p, _, _ = officina
    assert "rielabora" in banco.progetto(p, nome="Spada nuova", atteso=422)["detail"]
    banco.pezzo("Senza dire che cosa", 422, effetti=[{"cosa": "toglie"}])
