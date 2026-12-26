"""**I pagamenti che scattano sull'orologio, e la cassa** (D612, D624–D627; tappa 5 del motore economico, D613).

Una paga, la rata di un debito, un tributo, un affitto sono **lo stesso pezzo con dati diversi** (D112): un innesco
(app/inneschi.py) con l'azione «pagamento». I dati: chi paga e chi incassa, che cosa (monete per un importo nella
moneta di conto, o un oggetto), quanto per volta (`quantita`), ogni quanto (`ogni_s`), quanto resta in tutto
(`residuo`: vuoto = senza fine). Nessun ramo dipende da che cosa il Master lo chiama.

- **Le parti** sono un portatore (PG, PNG, esemplare), un luogo o il mondo. Un luogo è **la sua cassa**, cioè la borsa
  del suo tesoriere (`tesoriere`): l'amministratore del luogo, o chi siede nel seggio che lo amministra (D626). Il
  tesoriere si legge quando si paga: se cambia, il pagamento lo segue. Un luogo senza tesoriere non ha cassa.
  «Nessuno» è il mondo (D605): ciò che paga nasce, ciò che incassa sparisce.
- **Scattato è un avviso** (D612): il Master lo registra (`inneschi.registra`) e le monete passano, una volta per
  scatto, in **uno scambio solo** (causa «scambio», una riga del prezzo che dice che cos'era). La registrazione porta
  la prossima ora oltre adesso: lo stesso scatto non si paga due volte.
- **Chi non può pagare** (D624): si pagano le rate intere che riesce a pagare; per il resto nulla si muove e nasce una
  **richiesta** al Master (tipo `pagamento`, D13) con quanto manca e perché. **La richiesta aperta è l'arretrato**:
  accettata paga adesso, accettata modificata paga un altro importo, rifiutata è condonata. Nessun interesse.
- **Un'opera al posto della sua base** (D683): se si paga in oggetti, passano solo le copie comuni; accettando
  l'arretrato il Master può indicare le copie scelte da chi paga (`copie`, app/al_posto.py).
- **Il resto che manca** (D615, D616): alla registrazione nessuno lo conferma. Il pagamento non avviene e va nella
  richiesta; il Master la accetta dicendo che il resto mancante va bene (`resto_mancante_accettato`).
- **Il residuo** (D625): ogni pagamento lo abbassa di ciò che è passato; a zero la scadenza è finita e le sue
  richieste aperte si chiudono da sole (D153). Una rata non pagata non lo abbassa. Un pagamento che non ricorre ha
  per residuo il suo importo.
- **L'ora** (D617): il presente del PG che paga; se chi paga non è un PG, quello del PG che incassa; senza PG, l'ora
  del mondo. A quell'ora la scadenza scatta e a quell'ora si scrive lo scambio.

Le viste per chi legge (`scadenza_out`, `elenco_per`) sono qui; le rotte in app/routers/economia.py.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import al_posto, catalogo, decisioni, dopo_scambio, oggetti, presenti, prezzi, registro, tempo, valute
from . import inneschi as IN
from . import portatore as PT
from .models import Character, Innesco, Possedimento, Scambio, Seggio, Ticket, User

AZIONE = "pagamento"
TIPO_DECISIONE = "pagamento"
TipoParte = Literal[*IN.PARTI]
# quante volte si prova a pagare meno rate, quando tutte insieme non riescono
TENTATIVI = 50
# lo stato di una scadenza per chi legge: si calcola, non si scrive
STATI = {"attiva": "Attiva", "ferma": "Ferma", "finita": "Finita"}


class NonPagato(ValueError):
    """Il pagamento non può avvenire adesso: il motivo è da leggere."""


# ---------------------------------------------------------------- le parti e la cassa

def tesoriere(db: Session, luogo: Possedimento) -> PT.Portatore | None:
    """**Chi tiene la cassa di un luogo** (D612, D626): il suo amministratore, o chi siede nel seggio che lo
    amministra. Vuoto = il luogo non ha una cassa."""
    pid = luogo.amm_portatore_id
    if pid is None and luogo.amm_seggio_id is not None:
        s = db.get(Seggio, luogo.amm_seggio_id)
        pid = s.portatore_id if s is not None else None
    return PT.entita(db, pid)


@dataclass(frozen=True)
class Lato:
    """Una parte di un pagamento, com'è adesso: `chi` ha la borsa (vuoto = il mondo, o un luogo senza cassa);
    `luogo` = il luogo di cui è la cassa."""
    chi: PT.Portatore | None = None
    luogo: Possedimento | None = None

    @property
    def mondo(self) -> bool:
        return self.chi is None and self.luogo is None

    @property
    def senza_cassa(self) -> bool:
        return self.chi is None and self.luogo is not None

    @property
    def nome(self) -> str:
        if self.luogo is not None:
            return f"la cassa di {self.luogo.nome}"
        return self.chi.name if self.chi is not None else "il mondo"


def _lato(db: Session, tipo: str | None, ident: int | None) -> Lato:
    if tipo == IN.LUOGO:
        luogo = db.get(Possedimento, ident)
        if luogo is None:
            raise NonPagato("Il luogo non c'è più.")
        return Lato(tesoriere(db, luogo), luogo)
    if tipo is None:
        return Lato()
    chi = PT.prendi(db, tipo, ident)
    if chi is None:
        raise NonPagato("Una delle parti non c'è più.")
    return Lato(chi)


def lati(db: Session, i: Innesco) -> tuple[Lato, Lato]:
    """Chi paga e chi incassa una scadenza, adesso."""
    return _lato(db, *IN.parte(db, i, "da")), _lato(db, *IN.parte(db, i, "a"))


def _ora(db: Session, da: Lato, a: Lato) -> int | None:
    """D617: il presente del PG che paga, altrimenti di quello che incassa; senza PG vuoto (l'ora del mondo)."""
    for x in (da.chi, a.chi):
        if isinstance(x, Character):
            return presenti.presente(db, x)
    return None


def _adesso(db: Session, i: Innesco) -> int | None:
    try:
        return _ora(db, *lati(db, i))
    except NonPagato:
        return None


# ---------------------------------------------------------------- i conti

def _cosa(db: Session, oggetto_id: int | None) -> str:
    """In che cosa si paga, da leggere: l'oggetto, o la moneta di conto."""
    oid = oggetto_id if oggetto_id is not None else oggetti.moneta_di_conto(db)
    return (catalogo.nome(db, oid) or "") if oid is not None else ""


def _quanto(db: Session, importo: Fraction, oggetto_id: int | None) -> str:
    return " ".join(x for x in (valute.testo(importo), f"«{_cosa(db, oggetto_id)}»" if oggetto_id is not None
                                else _cosa(db, None)) if x)


def dovuto(i: Innesco, scatti: int) -> Fraction:
    """Quanto si deve per `scatti` scatti: la rata per ogni scatto, mai più del residuo (D625)."""
    tot = valute.frazione(i.quantita or 0) * scatti
    return tot if i.residuo is None else min(tot, valute.frazione(i.residuo))


def rate(i: Innesco, scatti: int) -> int:
    """Quante rate si devono per `scatti` scatti: una per scatto, ma non più di quelle che il residuo contiene (D625);
    l'ultima può essere più piccola."""
    rata = valute.frazione(i.quantita or 0)
    if i.residuo is None or rata <= 0:
        return scatti
    return min(scatti, math.ceil(valute.frazione(i.residuo) / rata))


def _puo(db: Session, da: Lato, oggetto_id: int | None) -> Fraction | None:
    """Quanto chi paga ha di ciò in cui si paga; vuoto = senza limite (il mondo)."""
    if da.mondo:
        return None
    if da.chi is None:
        return Fraction(0)
    if oggetto_id is not None:
        return Fraction(oggetti.quante(db, PT.corpo(da.chi), oggetto_id))
    return valute.ricchezza(db, da.chi).valute or Fraction(0)


def _esegui(db: Session, importo: Fraction, da: Lato, a: Lato, oggetto_id: int | None, *, testo: str,
            innesco_id: int | None = None, ticket_id: int | None = None, resto_ok: bool = False,
            copie: list[al_posto.CopiaIn] = (), aiuta: bool = False) -> Scambio:
    """**Il pagamento**: `importo` passa da chi paga a chi incassa, tutto o niente, in uno scambio. `NonPagato` con il
    motivo se non può avvenire, e allora nulla si è mosso. `copie` = quelle scelte per chi paga (D683); con `aiuta` il
    motivo dice se ha opere da scegliere (lo legge solo il Master: nella richiesta lo leggerebbe anche chi incassa)."""
    for x in (da, a):
        if x.senza_cassa:
            raise NonPagato(f"{x.luogo.nome} non ha un tesoriere: non ha una cassa (D612).")
    if da.mondo and a.mondo:
        raise NonPagato("Un pagamento ha almeno una parte: chi paga o chi incassa.")
    if da.chi is not None and a.chi is not None and PT.corpo(da.chi).portatore_id == PT.corpo(a.chi).portatore_id:
        raise NonPagato(f"Chi paga e chi incassa sono la stessa borsa ({da.chi.name}).")
    if copie and (oggetto_id is None or da.chi is None):
        raise NonPagato("Le copie si scelgono solo quando un personaggio paga con un oggetto.")
    if oggetto_id is not None:
        if importo.denominator != 1:
            raise NonPagato("Le copie di un oggetto si contano con numeri interi.")
        ha = _puo(db, da, oggetto_id)
        if ha is not None and ha < importo and not copie:
            raise NonPagato(f"{da.chi.name} non ha abbastanza: ha {valute.testo(ha)} × «{_cosa(db, oggetto_id)}», "
                            f"ne servono {valute.testo(importo)}."
                            + (al_posto.suggerimento(db, da.chi, oggetto_id) if aiuta else ""))
    else:
        try:
            piano = valute.anteprima(db, da.chi, a.chi, importo)
        except valute.PagamentoNonValido as e:
            raise NonPagato(str(e)) from None
        if piano.motivo is not None:
            raise NonPagato(piano.motivo)
        if piano.serve_conferma and not resto_ok:
            raise NonPagato(f"{a.nome} non ha le monete per il resto: {valute.testo(piano.resto_mancante)} "
                            "resterebbero a chi incassa. Serve la conferma di chi decide per chi paga (D616).")
    autore = decisioni.master_che_agisce(db)
    luogo = a.luogo or da.luogo
    pid = lambda x: PT.corpo(x.chi).portatore_id if x.chi is not None else None  # noqa: E731
    try:
        # D610: una copia vale quanto sul mercato del luogo; le monete quanto le conta il pagamento, la definizione
        valuta = {o.voce_id for o in oggetti.oggetti_valuta(db)}
        passa = {i.oggetto_id for i, _ in al_posto.scelte(db, da.chi, oggetto_id, int(importo), copie)} if copie else set()
        merce = sorted(({oggetto_id} - {None} | passa) - valuta)
        with db.begin_nested(), registro.all_ora(db, _ora(db, da, a)), \
                registro.al_mercato(db, prezzi.valori_nel(db, luogo, merce)):
            s = registro.apri_scambio(
                db, possedimento_id=luogo.id if luogo is not None else None, eseguito_da=autore, agisce=pid(da),
                controparte=pid(a), prezzo=float(importo) if oggetto_id is None else None, innesco_id=innesco_id,
                righe=[{"passo": "pagamento", "oggetto_id": oggetto_id, "testo": testo,
                        "effetto": _quanto(db, importo, oggetto_id),
                        "totale": float(importo) if oggetto_id is None else None}])
            causa = registro.Causa("scambio", scambio_id=s.id, autore_id=autore, ticket_id=ticket_id)
            if oggetto_id is None:
                valute.paga(db, da.chi, a.chi, importo, causa=causa, resto_mancante_accettato=resto_ok)
            elif da.chi is None:
                oggetti.dai(db, PT.corpo(a.chi), oggetto_id, int(importo), causa=causa)
            elif a.chi is None:
                al_posto.togli(db, da.chi, oggetto_id, int(importo), copie, causa=causa)
            else:
                al_posto.sposta(db, da.chi, a.chi, oggetto_id, int(importo), copie, causa=causa)
            dopo_scambio.concludi(db, s)  # D610, D611
    except (valute.PagamentoNonValido, oggetti.OggettoNonValido) as e:
        raise NonPagato(str(e)) from None
    return s


def _testo(db: Session, i: Innesco, da: Lato, a: Lato, scatti: int = 1) -> str:
    return f"{i.testo or 'Pagamento'}{IN.volte(scatti)}: {da.nome} paga a {a.nome}"


# ---------------------------------------------------------------- le richieste: l'arretrato (D624)

class ParteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: TipoParte
    id: int


class ContenutoPagamento(BaseModel):
    """Un pagamento che non è avvenuto (D624): chi paga e chi incassa (vuoto = il mondo), che cosa (`oggetto_id`
    vuoto = monete), quanto manca, la scadenza da cui viene e perché non è avvenuto. Chi decide può confermare il
    resto che manca (D616) e, se si paga in oggetti, indicare le copie scelte da chi paga, anche opere (D683)."""
    model_config = ConfigDict(extra="forbid")
    innesco_id: int | None = None
    da: ParteIn | None = None
    a: ParteIn | None = None
    oggetto_id: int | None = None
    importo: float = Field(gt=0, le=IN.VALORE_MAX)
    resto_mancante_accettato: bool = False
    copie: list[al_posto.CopiaIn] = Field(default_factory=list, max_length=al_posto.SCELTE_MAX)
    testo: str = Field("", max_length=IN.TESTO_MAX)
    motivo: str = Field("", max_length=600)


def richieste_aperte(db: Session, innesco_id: int | None = None) -> list[Ticket]:
    """Le richieste di pagamento in attesa (di una scadenza, o di tutte): sono gli arretrati."""
    q = select(Ticket).where(Ticket.decisione_tipo == TIPO_DECISIONE, Ticket.status.in_(decisioni.APERTE))
    return [t for t in db.scalars(q.order_by(Ticket.id))
            if innesco_id is None or (t.contenuto or {}).get("innesco_id") == innesco_id]


def _primo_master(db: Session) -> int:
    """D151: la richiesta che il programma apre è del Master che ha agito, altrimenti del primo Master."""
    return decisioni.master_che_agisce(db) or db.scalar(select(User.id).where(User.role == "master")
                                                         .order_by(User.id))


def _richiesta(db: Session, i: Innesco, manca: Fraction, motivo: str, da: Lato, a: Lato) -> Ticket:
    def parte(lato: str) -> dict | None:
        t, x = IN.parte(db, i, lato)
        return {"tipo": t, "id": x} if t else None
    pg = next((x.chi for x in (da, a) if isinstance(x.chi, Character)), None)
    quanto = _quanto(db, manca, i.oggetto_id)
    return decisioni.proponi(
        db, TIPO_DECISIONE,
        {"innesco_id": i.id, "da": parte("da"), "a": parte("a"), "oggetto_id": i.oggetto_id, "importo": float(manca),
         "testo": i.testo, "motivo": motivo[:600]},
        autore_tipo="sistema", autore_id=_primo_master(db),
        titolo=f"Non pagato: {da.nome} deve {quanto} a {a.nome}",
        testo=(f"{i.testo or 'Un pagamento'}: {da.nome} deve {quanto} a {a.nome} e il pagamento non è avvenuto.\n"
               f"Perché: {motivo}\n"
               "Accettando, il pagamento avviene adesso; accettando con modifiche scrivi un altro importo o confermi "
               "il resto che manca; rifiutando, il dovuto è condonato. Intanto il gioco prosegue."),
        char_id=pg.id if pg is not None else None, destinatario_id=pg.owner_id if pg is not None else None)


def _chiesto(t: Ticket) -> Fraction:
    return valute.frazione((t.contenuto or {}).get("importo") or 0)


def _scoperto(db: Session, i: Innesco) -> Fraction | None:
    """**Ciò che del residuo nessuna richiesta aperta chiede già** (D638): un arretrato è residuo che aspetta il
    Master, e uno scatto nuovo non lo chiede una seconda volta. Vuoto = il pagamento non ha un residuo."""
    if i.residuo is None:
        return None
    return max(Fraction(0), valute.frazione(i.residuo) - sum(map(_chiesto, richieste_aperte(db, i.id)), Fraction(0)))


def _abbassa(db: Session, i: Innesco, pagato: Fraction, *, salvo: Ticket | None = None) -> None:
    """D625: ciò che è passato abbassa il residuo; a zero la scadenza è finita e i suoi arretrati si chiudono da soli
    (D153: il loro motivo non c'è più). Prima di zero si chiudono, dal più vecchio, quelli che insieme chiederebbero più
    di ciò che resta (D638)."""
    if i.residuo is None or pagato <= 0:
        return
    resta = max(Fraction(0), valute.frazione(i.residuo) - pagato)
    i.residuo = float(resta)
    if resta == 0:
        i.attivo = False
    aperte = [t for t in richieste_aperte(db, i.id) if salvo is None or t.id != salvo.id]
    chiesto = sum(map(_chiesto, aperte), Fraction(0))
    for t in aperte:
        if chiesto <= resta:
            break
        chiesto -= _chiesto(t)
        decisioni.ritira(db, t, "La scadenza è stata saldata per intero: non resta nulla da pagare." if resta == 0 else
                         "Un pagamento venuto dopo ha già abbassato il debito: ciò che resta è meno degli arretrati.")


def _esegui_richiesta(db: Session, tk: Ticket, c: ContenutoPagamento) -> dict:
    """Il Master accetta l'arretrato: il pagamento avviene adesso, con le borse di adesso. Se non può, la richiesta
    resta aperta e nulla cambia (D195)."""
    i = db.get(Innesco, c.innesco_id) if c.innesco_id is not None else None
    importo = valute.frazione(c.importo)
    if i is not None and i.residuo is not None:
        if i.residuo <= 0:
            raise decisioni.DecisioneNonValida("La scadenza è già saldata: questa richiesta si rifiuta.")
        importo = min(importo, valute.frazione(i.residuo))
    try:
        da = _lato(db, c.da.tipo if c.da else None, c.da.id if c.da else None)
        a = _lato(db, c.a.tipo if c.a else None, c.a.id if c.a else None)
        s = _esegui(db, importo, da, a, c.oggetto_id, testo=f"{c.testo or 'Pagamento'} (arretrato): {da.nome} paga "
                                                             f"a {a.nome}",
                    innesco_id=i.id if i is not None else None, ticket_id=tk.id,
                    resto_ok=c.resto_mancante_accettato, copie=c.copie, aiuta=True)
    except NonPagato as e:
        raise decisioni.DecisioneNonValida(f"Il pagamento non può avvenire: {e}") from None
    if i is not None:
        _abbassa(db, i, importo, salvo=tk)
    return {"pagato": float(importo), "scambio_id": s.id}


def opere_per(db: Session, tk: Ticket) -> list[dict]:
    """Le opere che chi paga può dare al posto dell'oggetto dovuto (D683), per il Master che decide la richiesta; vuoto
    se si paga in monete o dal mondo."""
    c = ContenutoPagamento.model_validate(tk.contenuto or {})
    if c.oggetto_id is None or c.da is None:
        return []
    try:
        chi = _lato(db, c.da.tipo, c.da.id).chi
    except NonPagato:
        return []
    return al_posto.proponibili(db, chi, c.oggetto_id) if chi is not None else []


decisioni.registra(TIPO_DECISIONE, ContenutoPagamento, _esegui_richiesta)


# ---------------------------------------------------------------- l'azione «pagamento» (D612)

def _valida(db: Session, i: Innesco) -> None:
    q = i.quantita
    if isinstance(q, bool) or not isinstance(q, (int, float)) or q <= 0 or q > IN.VALORE_MAX:
        raise IN.InnescoNonValido("Un pagamento dice quanto per volta: un numero maggiore di zero.")
    if i.oggetto_id is not None and float(q) != int(q):
        raise IN.InnescoNonValido("Le copie di un oggetto si contano con numeri interi.")
    da, a = IN.parte(db, i, "da"), IN.parte(db, i, "a")
    if da == (None, None) and a == (None, None):
        raise IN.InnescoNonValido("Un pagamento ha almeno una parte: chi paga o chi incassa (vuoto = il mondo).")
    if da == a:
        raise IN.InnescoNonValido("Un pagamento va a qualcun altro.")
    r = i.residuo
    if r is not None and (isinstance(r, bool) or not isinstance(r, (int, float)) or r < 0 or r > IN.VALORE_MAX):
        raise IN.InnescoNonValido("Il residuo è un numero non negativo (vuoto = senza fine).")
    if i.ogni_s is None and r is None:
        i.residuo = float(q)  # un pagamento che non ricorre deve il suo importo, una volta


def riepilogo(db: Session, i: Innesco, scatti: int) -> dict:
    """Che cosa si deve per `scatti` scatti, da leggere."""
    tot = dovuto(i, scatti)
    return {"per_volta": float(i.quantita or 0), "scatti": scatti, "totale": float(tot)}


def _avviso(db: Session, i: Innesco, n: int) -> str:
    try:
        da, a = lati(db, i)
    except NonPagato as e:
        return f"{i.testo or 'Pagamento'}: {e}"
    t = f"{da.nome} deve {_quanto(db, dovuto(i, n), i.oggetto_id)} a {a.nome}{IN.volte(rate(i, n))}."
    return f"{t[0].upper()}{t[1:]} {i.testo}".strip()


def _registra(db: Session, i: Innesco, n: int, nota: str) -> dict:
    """**Il Master registra la scadenza scattata** (D612): passa ciò che si deve per gli `n` scatti. Se tutto insieme
    non riesce, passano le rate intere che chi paga riesce a pagare; ciò che manca diventa una richiesta (D624)."""
    da, a = lati(db, i)
    tot, rata = dovuto(i, n), valute.frazione(i.quantita)
    conto = riepilogo(db, i, n)  # prima di pagare: dopo, il residuo è già sceso
    pagato, motivo, scambio = Fraction(0), "", None
    if tot > 0:
        try:
            scambio = _esegui(db, tot, da, a, i.oggetto_id, testo=_testo(db, i, da, a, rate(i, n)), innesco_id=i.id)
            pagato = tot
        except NonPagato as e:
            motivo = str(e)
            ha = _puo(db, da, i.oggetto_id)
            k = min(n, math.ceil(tot / rata)) - 1  # meno rate di quelle dovute: mai più del dovuto
            k = k if ha is None else min(k, int(ha // rata))
            for k in range(k, max(0, k - TENTATIVI), -1):
                try:
                    scambio = _esegui(db, rata * k, da, a, i.oggetto_id, testo=_testo(db, i, da, a, k),
                                      innesco_id=i.id)
                    pagato = rata * k
                    break
                except NonPagato:
                    continue
    manca = tot - pagato
    _abbassa(db, i, pagato)
    resta = _scoperto(db, i)  # D638: solo ciò che nessun arretrato chiede già
    nuovo = manca if resta is None else min(manca, resta)
    tk = _richiesta(db, i, nuovo, motivo, da, a) if nuovo > 0 else None
    return {"pagamento": {**conto, "pagato": float(pagato), "manca": float(manca),
                          "motivo": motivo or None, "scambio_id": scambio.id if scambio is not None else None,
                          "richiesta_id": tk.id if tk is not None else None}}


IN.nuova_azione(IN.Azione(AZIONE, ("mondo",), ("quantita", "da", "a", "oggetto_id", "residuo"), _valida, _avviso,
                          _registra, adesso=_adesso))


# ---------------------------------------------------------------- per chi legge: la vista Scadenze

def _parte_out(db: Session, x: Lato) -> dict:
    chi = {"tipo": PT.tipo_di(x.chi), "id": x.chi.id, "nome": x.chi.name} if x.chi is not None else None
    if x.luogo is not None:
        return {"tipo": IN.LUOGO, "id": x.luogo.id, "nome": x.luogo.nome, "tesoriere": chi}
    return {**chi, "tesoriere": None} if chi is not None else {"tipo": "mondo", "id": None, "nome": "Il mondo",
                                                                 "tesoriere": None}


def tocca(db: Session, i: Innesco) -> set[int]:
    """I portatori che una scadenza tocca adesso (`portatore_id`): chi paga, chi incassa, i tesorieri."""
    try:
        return {PT.corpo(x.chi).portatore_id for x in lati(db, i) if x.chi is not None}
    except NonPagato:
        return set()


def stato(i: Innesco) -> str:
    return "finita" if i.residuo is not None and i.residuo <= 0 else "attiva" if i.attivo else "ferma"


def scadenza_out(db: Session, i: Innesco) -> dict:
    """Una scadenza da leggere: chi, a chi, quanto, ogni quanto, la prossima, quante volte è scattata e quanto si deve
    adesso, gli arretrati (le richieste aperte) e quanto è già passato."""
    adesso = IN.adesso_di(db, i)
    da, a = lati(db, i)
    n = IN.scattato(db, i, adesso)
    arretrati = [{"richiesta_id": t.id, "importo": float((t.contenuto or {}).get("importo") or 0),
                  "motivo": (t.contenuto or {}).get("motivo") or "", "at": t.created_at}
                 for t in richieste_aperte(db, i.id)]
    conto = oggetti.moneta_di_conto(db)
    st = stato(i)
    pagato = None
    if i.oggetto_id is None:
        pagato = float(sum((valute.frazione(p) for p in db.scalars(
            select(Scambio.prezzo).where(Scambio.innesco_id == i.id, Scambio.prezzo.is_not(None)))), Fraction(0)))
    return {"id": i.id, "testo": i.testo, "da": _parte_out(db, da), "a": _parte_out(db, a),
            "oggetto": {"id": i.oggetto_id, "nome": _cosa(db, i.oggetto_id)} if i.oggetto_id is not None else None,
            "moneta": {"id": conto, "nome": _cosa(db, None)} if conto is not None else None,
            "quantita": float(i.quantita), "residuo": i.residuo, "ogni_s": i.ogni_s, "prossima_ora": i.prossima_ora,
            "calendario": tempo.calendario(db, i.prossima_ora), "ora_gioco": adesso,
            "secondi_rimasti": IN.rimasti(i.prossima_ora, adesso) if i.attivo else None,
            "attivo": bool(i.attivo), "stato": st, "stato_nome": STATI[st],
            "scattato": n, "dovuto": float(dovuto(i, n)) if n else None,
            "avviso": IN.testo_avviso(db, i, n) if n else None,
            "arretrati": arretrati, "arretrato": sum(x["importo"] for x in arretrati), "pagato": pagato}


def scadenza(db: Session, iid: int) -> Innesco:
    i = db.get(Innesco, iid)
    if i is None or i.azione != AZIONE:
        raise IN.InnescoNonValido("Scadenza non trovata.")
    return i


def elenco_per(db: Session, portatori: set[int] | None = None) -> list[Innesco]:
    """Le scadenze, per prossima ora; `portatori` = solo quelle che toccano quei portatori (i PG di un giocatore: chi
    paga, chi incassa, o il tesoriere della cassa); vuoto = tutte, per il Master."""
    tutte = IN.elenco(db, azione=AZIONE)
    return tutte if portatori is None else [i for i in tutte if tocca(db, i) & portatori]


def png_di(db: Session, voci: list[dict]) -> list:
    """I PNG nominati dalle scadenze (D508: i loro nomi si mostrano come li conosce chi legge)."""
    ids = {p["id"] for v in voci for x in (v["da"], v["a"]) for p in (x, x.get("tesoriere"))
           if p is not None and p["tipo"] == "npc"}
    return [n for n in (PT.prendi(db, "npc", i) for i in sorted(ids)) if n is not None]

