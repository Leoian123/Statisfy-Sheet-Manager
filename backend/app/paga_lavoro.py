"""**Pagare chi aiuta in un lavoro** (D656, D720): le monete passano davvero, e il costo dell'opera le conta.

Paga chi ha aperto il lavoro, quando vuole finché il Master non ha confermato; incassa chi ne fa, o ne ha fatto, un pezzo, oppure
nessuno del gioco (il mondo). È uno scambio come gli altri (D605, D615), con i suoi movimenti legati al lavoro: quanto si è pagato
lo rilegge `lavoro.pagamenti`, e un pagamento annullato non conta. Se il lavoro va male la paga resta a chi l'ha avuta.
Nessuna funzione qui fa `commit`."""
from __future__ import annotations

from sqlalchemy.orm import Session

from . import dopo_scambio, lavoro as LV, portatore as PT, presenti, registro, valute
from .models import Character, Lavoro, Scambio, Voce
from .portatore import Portatore


class RestoDaConfermare(ValueError):
    """Chi incassa non ha tutto il resto: chi paga conferma o rinuncia (D615)."""


def paga(db: Session, lavoro: Lavoro, a: Portatore | None, importo: float, *, resto_ok: bool = False,
         utente: int | None = None, note: list[str] | None = None) -> Scambio:
    if lavoro.stato not in (LV.IN_CORSO, LV.DA_CONFERMARE):
        raise LV.LavoroNonValido("Il lavoro è chiuso: la paga non entrerebbe più nel suo costo.")
    if a is not None and a.portatore_id not in {x.portatore_id for x in LV.aiutanti(db, lavoro)}:
        raise LV.LavoroNonValido(f"{a.name} non ha lavorato a questo progetto.")
    da = LV.di_chi(db, lavoro)
    nome_a = a.name if a is not None else "qualcuno fuori dal gioco"
    try:
        piano = valute.anteprima(db, da, a, importo)
        if piano.motivo is not None:
            raise LV.LavoroNonValido(piano.motivo)
        if piano.serve_conferma and not resto_ok:
            raise RestoDaConfermare(f"{nome_a} non ha tutte le monete per il resto: {valute.testo(piano.resto_mancante)} "
                                    "in più resterebbero a chi incassa.")
        # ciò che esce davvero dalla borsa: il dovuto e il resto che nessuno rende
        uscito = float(piano.dovuto + piano.resto_mancante)
        corpo = lambda p: PT.corpo(p).portatore_id if p is not None else None  # noqa: E731
        ora = next((presenti.presente(db, p) for p in (da, a) if isinstance(p, Character)), None)
        with db.begin_nested(), registro.all_ora(db, ora):
            s = registro.apri_scambio(
                db, eseguito_da=utente, agisce=corpo(da), controparte=corpo(a), prezzo=uscito,
                righe=[{"passo": "pagamento", "oggetto_id": None, "effetto": valute.testo(piano.dovuto), "totale": uscito,
                        "testo": f"Lavoro «{db.get(Voce, lavoro.progetto_id).nome}»: {da.name} paga {nome_a}"}])
            valute.paga(db, da, a, importo, causa=registro.Causa("scambio", scambio_id=s.id, autore_id=utente, lavoro_id=lavoro.id),
                        resto_mancante_accettato=resto_ok)
            dopo_scambio.concludi(db, s)  # D610, D611
    except valute.PagamentoNonValido as ex:
        raise LV.LavoroNonValido(str(ex)) from None
    if note is not None:
        note.append(f"{da.name} ha pagato {nome_a}: {valute.testo(uscito)} corone.")
    return s
