"""B5 della mappa A001 (docs/artefatti/A001_mappa_strutture_dati.md) e REGOLE/import_export.md.
- Una derivata che indica una statistica per id (`{"stat": 12}`) viaggia per riferimento: l'id del DB di partenza non
  vale in un altro, il nome sì.
- L'import non toglie rarità, derivate e tabelle (D412, D413, D462): il rapporto dice quelle che il DB ha e il file
  no (`solo_nel_db`), solo per le sezioni che il file porta (scelta dell'utente, 10/12)."""
import copy

from sqlalchemy import select

from app import catalogo_json as CJ
from app import derivate as DV
from app.db import SessionLocal
from app.models import Derivata, Voce


def _statistica(db) -> Voce:
    return db.scalars(select(Voce).where(Voce.tipo == "statistica").order_by(Voce.id)).first()


def test_b5_la_statistica_di_una_derivata_viaggia_per_nome(client):
    with SessionLocal() as db:
        st = _statistica(db)
        DV.imposta(db, "prova_b5", {"nome": "Prova B5", "formato": "int", "formula": {"somma": [1, {"stat": st.id, "molt": 2}]}})
        db.commit()
        exp = CJ.esporta(db)
        riga = next(d for d in exp["derivate"] if d["chiave"] == "prova_b5")
        rif = riga["formula"]["somma"][1]["stat"]["$voce"]
        assert (rif["tipo"], rif["nome"]) == ("statistica", st.nome)
        # nel DB di arrivo la stessa statistica ha un altro id: conta il nome
        rif["id"] = 987654
        riga["formula"]["somma"][1]["molt"] = 3
        r = CJ.importa(db, {k: exp[k] for k in ("formato", "versione", "derivate")}, applica=True)
        assert not r["errori"], r["errori"]
        f = db.scalar(select(Derivata.formula).where(Derivata.chiave == "prova_b5"))
        assert f == {"somma": [1, {"stat": st.id, "molt": 3}]}


def test_b5_il_rapporto_dice_cio_che_c_e_solo_nel_db(client):
    with SessionLocal() as db:
        exp = CJ.esporta(db)
        tolta = exp["rarita"][-1]["chiave"]
        file = copy.deepcopy({k: exp[k] for k in ("formato", "versione", "rarita")})
        file["rarita"] = file["rarita"][:-1]
        r = CJ.importa(db, file, applica=False)
        assert [x["chiave"] for x in r["solo_nel_db"]["rarita"]] == [tolta]
        assert r["contatori"]["solo_nel_db"] == 1
        assert "derivate" not in r["solo_nel_db"] and "tabelle" not in r["solo_nel_db"]  # il file non le porta
        # e non la toglie
        r = CJ.importa(db, file, applica=True)
        assert tolta in [x["chiave"] for x in CJ.esporta(db)["rarita"]]
        # un file completo non segnala nulla
        assert CJ.importa(db, copy.deepcopy(CJ.esporta(db)), applica=False)["solo_nel_db"] == {}
