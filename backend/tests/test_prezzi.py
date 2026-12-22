"""D605 passi 1–3, D606, D605-T (tappa 3 del motore economico): il prezzo con il suo perché.

Il valore di mercato è la base con le righe dei dati che ci sono (`calcolo.calcola`), mai sotto il pavimento; lo scarto
è il Commercio della controparte meno quello di chi agisce, mai sotto il minimo. I numeri attesi si calcolano dalle
regole, non si copiano dagli esempi di A011: con i valori di partenza danno 52,25, 42,75 e lo scarto minimo.
"""
from fractions import Fraction

import pytest
from sqlalchemy import select

from app import catalogo, oggetti, prezzi, regni, regole, statistiche
from app.db import SessionLocal
from app.models import Character, Npc, Oggetto, PgStatistica
from app.valute import frazione

KELVIN = 1


def R(db, chiave: str) -> Fraction:
    return frazione(regole.valore(db, chiave))


def commercio(db, p, n: float | None) -> int:
    """`p` ha la statistica del Commercio con quel totale (None = la statistica esiste e lui non la ha)."""
    ids = catalogo.con_flag(db, "statistica", prezzi.FLAG_COMMERCIO)
    sid = ids[0] if ids else statistiche.crea(db, "COM", "Commercio", flags=[prezzi.FLAG_COMMERCIO]).voce_id
    if n is not None:
        statistiche.assegna(db, p, sid)
        riga = db.scalar(select(PgStatistica).where(PgStatistica.portatore_id == p.portatore_id,
                                                    PgStatistica.statistica_id == sid))
        riga.altro = float(n)
        db.flush()
        db.expire_all()
    return sid


def png(db, nome: str, luogo_id: int | None = None) -> Npc:
    n = Npc(name=nome, level=3, possedimento_id=luogo_id)
    db.add(n)
    db.flush()
    return n


def luogo(db, nome: str, *, regno_id: int | None = None, dentro: int | None = None):
    tipo = catalogo.trova(db, "tipo_possedimento", "Città").id
    return regni.crea_possedimento(db, nome, tipo, contenitore_id=dentro,
                                   titolare={"tipo": "regno", "id": regno_id} if regno_id is not None else None)


def scena(client, master, db, *, valore=50, verso="produce"):
    """Una spada che vale `valore` nella categoria «Armi di prova»; il regno di Lumengarde la produce (o la cerca);
    la Fucina sta dentro Lumengarde, che è del regno; il fabbro vive nella Fucina."""
    cid = oggetti.crea_categoria(db, "Armi di prova").voce_id
    sid = oggetti.crea_categoria(db, "Spade di prova", genitori=[cid]).voce_id
    oid = oggetti.crea(db, "Spada di Ferro di prova", valore=valore, categorie=[sid]).voce_id
    r = regni.crea(db, "Regno di prova dei prezzi")
    if verso:
        regni.imposta_mercato(db, r.voce_id, voci=[{"verso": verso, "categoria_id": cid}])
    citta = luogo(db, "Lumengarde di prova", regno_id=r.voce_id)
    fucina = luogo(db, "Fucina di prova", dentro=citta.id)
    fabbro = png(db, "Fabbro di prova", fucina.id)
    db.flush()
    return db.get(Oggetto, oid), fucina, fabbro, r


def test_il_valore_di_mercato_ha_una_riga_per_ogni_dato_e_il_regno_si_trova_risalendo(client, master):
    with SessionLocal() as db:
        spada, fucina, fabbro, regno = scena(client, master, db)
        assert prezzi.luogo_di(db, fabbro).id == fucina.id
        assert prezzi.regno_del_luogo(db, fucina) == regno.voce_id  # la Fucina non è del regno: lo è la città sopra
        s = prezzi.valore_di_mercato(db, spada, fucina)
        attesa = 50 * (100 - R(db, "prezzo_produce")) / 100
        assert (s.base, s.valore, s.valuta, s.al_pavimento) == (50, attesa, False, False)
        assert [r.passo for r in s.righe] == ["valore"] * 3
        assert "produce «Armi di prova»" in s.righe[1].nome and s.righe[1].effetto.endswith("%")
        assert s.righe[-1].totale == attesa
        # il ritocco del Master è una riga in più, e le percentuali si sommano fra loro (D17)
        r = prezzi.valore_di_mercato(db, spada, fucina, ritocco=prezzi.Ritocco("aumenta", 15, "fiera delle armi"))
        assert r.valore == 50 * (100 - R(db, "prezzo_produce") + 15) / 100
        assert any("fiera delle armi" in x.nome for x in r.righe)
        with pytest.raises(prezzi.PrezzoNonValido):
            prezzi.Ritocco("aumenta", 15, "  ")  # un ritocco dice il suo motivo
        db.rollback()


def test_il_regno_che_cerca_alza_il_valore_e_l_oggetto_nominato_vale_come_la_categoria(client, master):
    with SessionLocal() as db:
        spada, fucina, _, regno = scena(client, master, db, verso="cerca")
        assert prezzi.valore_di_mercato(db, spada, fucina).valore == 50 * (100 + R(db, "prezzo_cerca")) / 100
        # produce l'oggetto e cerca la categoria: una riga per verso
        regni.imposta_mercato(db, regno.voce_id, voci=[
            {"verso": "produce", "oggetto_id": spada.voce_id},
            {"verso": "cerca", "categoria_id": next(iter(prezzi._categorie(db, spada)))}])
        s = prezzi.valore_di_mercato(db, spada, fucina)
        assert s.valore == 50 * (100 - R(db, "prezzo_produce") + R(db, "prezzo_cerca")) / 100
        db.rollback()


def test_se_manca_un_dato_la_riga_non_c_e(client, master):
    with SessionLocal() as db:
        spada, fucina, fabbro, _ = scena(client, master, db, verso=None)
        # il regno non produce e non cerca: resta la base
        s = prezzi.valore_di_mercato(db, spada, fucina)
        assert s.valore == 50 and len(s.righe) == 1
        # nessun luogo, o un luogo che non porta a nessun regno: lo stesso
        assert prezzi.valore_di_mercato(db, spada, None).valore == 50
        isolato = luogo(db, "Capanna di prova")
        assert prezzi.regno_del_luogo(db, isolato) is None
        assert len(prezzi.valore_di_mercato(db, spada, isolato).righe) == 1
        # senza un valore, né scritto né dalla rarità, non c'è un prezzo stimato (D6)
        sasso = oggetti.crea(db, "Sasso senza valore di prova")
        assert prezzi.valore_di_mercato(db, sasso, fucina) is None
        # un PG e un PNG senza casa non hanno un luogo: lo scrive il Master
        assert prezzi.luogo_di(db, db.get(Character, KELVIN)) is None
        assert prezzi.luogo_di(db, png(db, "Viandante di prova")) is None
        # dove si trova adesso viene prima di dove vive (D508)
        fabbro.si_trova_id = isolato.id
        assert prezzi.luogo_di(db, fabbro).id == isolato.id
        db.rollback()


def test_una_moneta_non_passa_dal_valore_di_mercato(client, master):
    with SessionLocal() as db:
        _, fucina, _, regno = scena(client, master, db)
        corona = oggetti.per_nome(db, "Corona")
        regni.imposta_mercato(db, regno.voce_id, voci=[{"verso": "cerca", "oggetto_id": corona.voce_id}])
        s = prezzi.valore_di_mercato(db, corona, fucina,
                                     ritocco=prezzi.Ritocco("aumenta", 50, "non vale per le monete"))
        assert s.valuta and s.valore == s.base == frazione(corona.valore) and len(s.righe) == 1
        db.rollback()


def test_il_prezzo_non_scende_mai_sotto_il_pavimento(client, master):
    with SessionLocal() as db:
        spada, fucina, _, _ = scena(client, master, db)
        pavimento = 50 * R(db, "prezzo_pavimento") / 100
        for ritocco in (prezzi.Ritocco("aumenta", -500, "sconti sommati"), prezzi.Ritocco("imposta", 0, "regalo"),
                        prezzi.Ritocco("somma", -1000, "sotto zero")):
            s = prezzi.valore_di_mercato(db, spada, fucina, ritocco=ritocco)
            assert s.valore == s.pavimento == pavimento > 0 and s.al_pavimento
            assert s.righe[-1].passo == "mercato" and s.righe[-1].totale == pavimento
        db.rollback()


def test_lo_scarto_e_il_commercio_dell_una_meno_quello_dell_altro_mai_sotto_il_minimo(client, master):
    """Gli esempi 1, 2 e 3 di A011, con il valore di mercato a 47,50 (produce −20%, ritocco +15%)."""
    with SessionLocal() as db:
        spada, fucina, fabbro, _ = scena(client, master, db)
        kelvin = db.get(Character, KELVIN)
        base, minimo = R(db, "commercio_margine_base"), R(db, "commercio_scarto_minimo")
        valore = prezzi.valore_di_mercato(db, spada, fucina, ritocco=prezzi.Ritocco("aumenta", 15, "prezzi alti")).valore
        assert valore == 50 * (100 - R(db, "prezzo_produce") + 15) / 100
        # nessuno ha il Commercio: il margine di base, e chi agisce non toglie nulla
        s = prezzi.scarto(db, kelvin, fabbro)
        assert (s.margine, s.margine_di_base, s.bravura, s.valore, s.al_minimo) == (base, True, None, base, False)
        # esempio 1: Kelvin ha Commercio 10 e compra; esempio 2: rivende subito allo stesso fabbro
        commercio(db, kelvin, 10)
        s = prezzi.scarto(db, kelvin, fabbro)
        assert s.valore == base - 10 and not s.al_minimo and s.bravura == 10
        compra, vende = s.compra(valore), s.vende(valore)
        assert compra == valore * (100 + base - 10) / 100 and vende == valore * (100 - (base - 10)) / 100
        assert (compra, vende) == (Fraction("52.25"), Fraction("42.75"))  # con i valori di partenza: A011
        assert compra - vende == 2 * valore * s.valore / 100 > 0
        # il fabbro ha il suo Commercio: è il suo margine, al posto di quello di base
        commercio(db, fabbro, 30)
        assert prezzi.scarto(db, kelvin, fabbro).margine == 30
        assert prezzi.scarto(db, kelvin, fabbro).valore == 20
        # esempio 3: Mirela è più brava del fabbro: lo scarto si ferma al minimo, e il giro resta in perdita
        mirela = png(db, "Mirela di prova")
        commercio(db, mirela, 40)
        s = prezzi.scarto(db, mirela, fabbro)
        assert s.valore == s.minimo == minimo and s.al_minimo
        assert s.compra(valore) > valore > s.vende(valore)
        assert s.compra(valore) - s.vende(valore) == 2 * valore * minimo / 100
        db.rollback()


def test_il_commercio_lo_cambiano_i_modificatori_come_ogni_statistica(client, master):
    from conftest import dai_abilita
    with SessionLocal() as db:
        sid = commercio(db, db.get(Character, KELVIN), 10)
        db.commit()
    dai_abilita(client, master, KELVIN, "Mercante astuto di prova", tipo="passiva",
                modificatori=[{"tipo": "somma", "valore": 5, "bersaglio_tipo": "statistica", "statistica_id": sid}])
    with SessionLocal() as db:
        assert prezzi.commercio(db, db.get(Character, KELVIN)) == 15
