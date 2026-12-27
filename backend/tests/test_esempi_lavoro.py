"""Gli esempi del crafting caricati in un gioco che c'è già (D692, app/esempi_lavoro.py): solo ciò che manca, prima a secco."""
import pytest
from sqlalchemy import and_, delete, func, or_, select, text

from app import pezzi as PZ, quadro
from app.db import SessionLocal
from app.models import Abilita, AbilitaCompatibilita, Oggetto, Voce, VoceAlias
from conftest import login

NATE = {"oggetto": ("Stufato", "Tonico", "Lancia di frassino", "Cuoio conciato", "Asta di frassino"),
        "abilita": ("Intaglio", "Cuoio e cucito", "Cucina", "Alchimia", "Mangiare", "Bere", "Arma bilanciata", "Sbilanciata in punta")}


def _carica(client, master, applica=False):
    r = client.post("/api/catalogo/esempi-lavoro", data={"applica": str(applica).lower()}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def _conta():
    with SessionLocal() as db:
        return (db.scalar(select(func.count()).select_from(Voce)), db.scalar(select(func.count()).select_from(AbilitaCompatibilita)))


@pytest.fixture()
def senza(client, master):
    """Il gioco di chi aveva solo «Forgia»: niente pezzi, progetti, altri mestieri e parte dei materiali."""
    prima = _conta()
    with SessionLocal() as db:
        db.execute(text("PRAGMA defer_foreign_keys = ON"))  # le righe che indicano una voce tolta si tolgono dopo
        db.execute(delete(Voce).where(or_(Voce.tipo.in_(("pezzo", "progetto")),
                                          *(and_(Voce.tipo == t, Voce.nome.in_(nomi)) for t, nomi in NATE.items()))))
        db.execute(delete(AbilitaCompatibilita))
        while orfane := db.execute(text("PRAGMA foreign_key_check")).all():
            for tabella, riga, *_ in orfane:
                db.execute(text(f"DELETE FROM {tabella} WHERE rowid = {riga}"))
        db.commit()
    return prima


def test_the_dry_run_writes_nothing_and_the_loading_gives_everything_back(client, master, senza):
    vuoto = _conta()
    r = _carica(client, master)
    assert not r["applicato"] and r["errori"] == [] and r["abbozzi"] == [] and _conta() == vuoto
    lavoro = quadro.file_del_lavoro()
    nate = {(v["tipo"], v["nome"]) for v in r["voci"] if v["esito"] == "crea"}
    assert nate == ({(t, n) for t, nomi in NATE.items() for n in nomi} | {("pezzo", p["nome"]) for p in lavoro["pezzi"]}
                    | {("progetto", p["nome"]) for p in lavoro["progetti"]})
    r = _carica(client, master, True)
    assert r["applicato"] and _conta() == senza
    r = _carica(client, master, True)  # una seconda volta non c'è niente da aggiungere
    assert r["contatori"]["crea"] == 0 and _conta() == senza


def test_what_is_there_is_not_touched(client, master, senza):
    with SessionLocal() as db:
        spada = db.scalar(select(Voce).where(Voce.tipo == "oggetto", Voce.nome == "Spada di Ferro"))
        spada.descrizione = "La mia"
        db.get(Oggetto, spada.id).durabilita_max = 7
        forgia = db.scalar(select(Voce).where(Voce.tipo == "abilita", Voce.nome == "Forgia"))
        mia = Voce(tipo="abilita", sottotipo="skill", nome="Arte del legno", nome_norm="arte del legno")
        db.add(mia)
        db.flush()
        db.add_all([Abilita(voce_id=mia.id, sottotipo="skill"), VoceAlias(voce_id=mia.id, testo="Intaglio", testo_norm="intaglio")])
        db.flush()
        PZ.imposta_compatibilita(db, [{"abilita_id": forgia.id, "altra_id": mia.id, "legame": "gemelle"}])
        db.commit()
        ids, mio = spada.id, mia.id
    assert _carica(client, master, True)["applicato"]
    with SessionLocal() as db, quadro.con(db):
        assert db.get(Voce, ids).descrizione == "La mia" and db.get(Oggetto, ids).durabilita_max == 7
        assert db.scalar(select(Voce).where(Voce.nome == "Intaglio")) is None  # il mestiere ha già un altro nome
        manico = next(p for p in PZ.pezzi(db) if p["nome"] == "Bilanciamento migliore")
        assert manico["abilita_id"] == mio
        coppie = {frozenset((x["abilita_nome"], x["altra_nome"])): x["legame"] for x in PZ.compatibilita(db)}
        assert coppie[frozenset(("Forgia", "Arte del legno"))] == "gemelle"  # quella del Master resta
        assert coppie[frozenset(("Cucina", "Alchimia"))] == "compatibili"


def test_a_statistic_with_another_name_is_not_born_again(client, master, senza):
    with SessionLocal() as db:
        v = db.scalar(select(Voce).where(Voce.tipo == "statistica", Voce.nome == "Destrezza"))
        v.nome, v.nome_norm = "Agilità", "agilita"
        db.execute(delete(VoceAlias).where(VoceAlias.voce_id == v.id))
        db.commit()
        vid = v.id
    prima = _conta()
    r = _carica(client, master, True)
    assert not r["applicato"] and any("Destrezza" in e for e in r["errori"]) and _conta() == prima
    with SessionLocal() as db:
        db.add(VoceAlias(voce_id=vid, testo="Destrezza", testo_norm="destrezza"))
        db.commit()
    assert _carica(client, master, True)["applicato"]


def test_only_the_master_loads_them(client):
    assert client.post("/api/catalogo/esempi-lavoro", headers=login(client, "giocatore2")).status_code == 403
