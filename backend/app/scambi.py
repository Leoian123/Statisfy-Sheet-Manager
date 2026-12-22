"""**Lo scambio: anteprima ed esecuzione** (D605, D606, D609, D616–D619; tappa 3 del motore economico, D613).

L'`Offerta` (D500) resta la proposta fra due parti. Un'offerta **al prezzo** non scrive le monete: dice che cosa chi
offre dà e che cosa riceve, e il conguaglio lo calcola il programma (D619). Accettarla è eseguire lo scambio.

- **Chi agisce** è chi offre; **la controparte** è il destinatario. Ciò che chi agisce riceve lo compra (valore di
  mercato × (1 + scarto)), ciò che dà lo vende (× (1 − scarto)); la differenza è il **conguaglio**, arrotondato una
  volta sola alla moneta più piccola, a sfavore di chi agisce (D605, D615).
- **Il luogo** è quello della controparte (`prezzi.luogo_di`), o quello scritto dal Master sull'offerta. Chi propone
  non lo sceglie mai (D605).
- **Le monete.** Se paga chi agisce, le monete scritte dal lato «dai» sono quelle che sceglie (D615); se paga la
  controparte, le sceglie accettando. Vuoto = la proposta del programma.
- **`anteprima`** non scrive nulla: le righe del prezzo, il pagamento (`valute.anteprima`) e ciò che impedisce.
- **`esegui`** rifà l'anteprima. Se il prezzo è cambiato oltre la tolleranza (la regola `scambio_tolleranza`)
  rispetto a quello visto, chiede un'anteprima nuova (`PrezzoCambiato`). La prima scrittura è il cambio di stato
  condizionale dell'offerta: di due esecuzioni ne passa una. Poi oggetti e monete si muovono dentro un punto di
  salvataggio, con la causa «scambio», e lo `scambio` del registro porta il luogo e le righe del prezzo.
- **Un oggetto senza valore non ha un prezzo stimato** (D6): l'offerta al prezzo non si fa, e le parti scrivono il
  prezzo loro, con l'offerta di sempre.
- **Il resto che manca** (D615) lo conferma chi decide per chi paga (D616).
- **L'ora** dello scambio è il presente di chi agisce (D617: `ora_dello_scambio`).

Annullare uno scambio, il cambio di valuta, il mercato (D607): le tappe dopo.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from sqlalchemy import update
from sqlalchemy.orm import Session

from . import offerte as OF
from . import oggetti, presenti, prezzi, regole, registro, valute
from . import portatore as PT
from .models import Character, Offerta, Oggetto, Possedimento, User
from .valute import frazione, testo


class ScambioNonValido(OF.OffertaNonValida):
    pass


class PrezzoCambiato(ScambioNonValido, OF.OffertaInConflitto):
    """Il prezzo non è più quello visto, oltre la tolleranza: serve un'anteprima nuova."""

    def __init__(self, messaggio: str, anteprima: "Anteprima"):
        super().__init__(messaggio)
        self.anteprima = anteprima


class RestoDaConfermare(ScambioNonValido, OF.OffertaInConflitto):
    """Chi incassa non ha le monete per tutto il resto: lo conferma chi decide per chi paga (D615, D616)."""

    def __init__(self, messaggio: str, anteprima: "Anteprima"):
        super().__init__(messaggio)
        self.anteprima = anteprima


@dataclass(frozen=True)
class VoceProposta:
    lato: str  # «dai» o «chiedi», di chi agisce
    oggetto_id: int
    quantita: int
    dal_catalogo: bool = False


@dataclass(frozen=True)
class Proposta:
    """Che cosa si scambia: chi agisce (`da`), la controparte (`a`), le voci, e ciò che ha scritto il Master (il
    luogo, il ritocco)."""
    da: PT.Portatore
    a: PT.Portatore
    voci: tuple[VoceProposta, ...]
    luogo: Possedimento | None = None
    ritocco: prezzi.Ritocco | None = None


@dataclass
class Anteprima:
    """Che cosa succederebbe eseguendo. `prezzo` è il conguaglio nella moneta di conto, prima dell'arrotondamento:
    più di zero = paga chi agisce, meno di zero = paga la controparte; vuoto = non c'è un prezzo stimato.
    `impedisce` vuoto = si può; `senza_prezzo` = ciò che impedisce è della proposta e non delle borse."""
    proposta: Proposta
    luogo: Possedimento | None
    luogo_scritto: bool
    scarto: prezzi.Scarto
    voci: list[dict] = field(default_factory=list)
    righe: list[dict] = field(default_factory=list)
    prezzo: Fraction | None = None
    paga: PT.Portatore | None = None
    incassa: PT.Portatore | None = None
    piano: valute.Piano | None = None
    monete: dict[int, int] | None = None  # quelle scelte da chi paga
    impedisce: list[str] = field(default_factory=list)
    senza_prezzo: bool = False
    prezzo_visto: Fraction | None = None
    cambiato: bool = False

    @property
    def si_puo(self) -> bool:
        return not self.impedisce and not self.cambiato

    @property
    def serve_conferma(self) -> bool:
        return self.piano is not None and self.piano.serve_conferma


# ---------------------------------------------------------------- la proposta

def _ritocco(tipo, valore, motivo) -> prezzi.Ritocco | None:
    if tipo is None:
        return None
    try:
        return prezzi.Ritocco(tipo, valore, motivo or "")
    except prezzi.PrezzoNonValido as e:
        raise ScambioNonValido(str(e)) from None


def proposta_di(db: Session, o: Offerta) -> Proposta:
    """La proposta di un'offerta che c'è."""
    return Proposta(OF.da_di(db, o), OF.a_di(db, o),
                    tuple(VoceProposta(v.lato, v.oggetto_id, v.quantita, v.dal_catalogo) for v in OF.voci(db, o)),
                    db.get(Possedimento, o.possedimento_id) if o.possedimento_id is not None else None,
                    _ritocco(o.ritocco_tipo, o.ritocco_valore, o.ritocco_motivo))


def proposta_da(db: Session, user: User, dati: "OF.OffertaIn") -> Proposta:
    """La proposta di un'offerta che non c'è ancora, per vederne il prezzo prima di farla. Il luogo e il ritocco li
    scrive solo il Master (D605)."""
    da, a = OF._parte(db, dati.da), OF._parte(db, dati.a)
    if not OF._decide(user, da):
        raise OF.OffertaNonPermessa("Offri solo a nome dei tuoi personaggi; per un PNG offre il Master.")
    if dati.da == dati.a:
        raise OF.OffertaNonValida("Un'offerta va a qualcun altro.")
    if (dati.luogo_id is not None or dati.ritocco is not None) and user.role != "master":
        raise OF.OffertaNonPermessa("Il luogo e il ritocco di uno scambio li scrive il Master.")
    if dati.doni or dati.missione_id is not None:
        raise ScambioNonValido("Un'offerta al prezzo scambia solo oggetti: doni e missioni vanno in un'offerta a parte.")
    luogo = None
    if dati.luogo_id is not None:
        luogo = db.get(Possedimento, dati.luogo_id)
        if luogo is None:
            raise OF.OffertaNonTrovata("Luogo non trovato.")
    r = dati.ritocco
    for v in dati.voci:
        if db.get(Oggetto, v.oggetto_id) is None:
            raise OF.OffertaNonTrovata(f"L'oggetto {v.oggetto_id} non è nel catalogo.")
    return Proposta(da, a, tuple(VoceProposta(v.lato, v.oggetto_id, v.quantita, v.dal_catalogo) for v in dati.voci),
                    luogo, _ritocco(r.tipo, r.valore, r.motivo) if r is not None else None)


# ---------------------------------------------------------------- l'anteprima

def _cambiato(db: Session, visto: Fraction, adesso: Fraction) -> bool:
    """Il prezzo di adesso si scosta da quello visto più della tolleranza (una percentuale del prezzo visto)."""
    return abs(adesso - visto) > abs(visto) * frazione(regole.valore(db, "scambio_tolleranza")) / 100


def _monete(db: Session, monete: dict[int, int]) -> str:
    return ", ".join(f"{n} × «{OF._nome_oggetto(db, o)}»" for o, n in monete.items()) or "nulla"


def anteprima(db: Session, pr: Proposta, *, monete: dict[int, int] | None = None,
              prezzo_visto=None) -> Anteprima:
    """**Che cosa succederebbe eseguendo `pr`**, senza scrivere nulla: le righe del prezzo, il pagamento e ciò che
    impedisce. `monete` sono quelle scelte dalla controparte, se paga lei ({oggetto_id: quante}); `prezzo_visto` è il
    conguaglio di un'anteprima di prima: `cambiato` dice se quello di adesso se ne scosta oltre la tolleranza."""
    da, a = pr.da, pr.a
    scritto = pr.luogo is not None
    luogo = pr.luogo if scritto else prezzi.luogo_di(db, a)
    sc = prezzi.scarto(db, da, a)
    an = Anteprima(pr, luogo, scritto, sc)
    if not pr.voci:
        an.impedisce.append("Uno scambio dà o riceve qualcosa.")
        an.senza_prezzo = True
        return an
    valuta = {o.voce_id for o in oggetti.oggetti_valuta(db)}
    del_valore: list[dict] = []
    dello_scarto: list[dict] = []
    totale = Fraction(0)
    mie: dict[int, int] = {}
    for v in pr.voci:
        o = db.get(Oggetto, v.oggetto_id)
        nome = o.voce.nome
        riga = {"lato": v.lato, "oggetto_id": v.oggetto_id, "nome": nome, "quantita": v.quantita,
                "dal_catalogo": v.dal_catalogo, "moneta": v.oggetto_id in valuta, "valore_di_mercato": None,
                "prezzo": None, "totale": None}
        an.voci.append(riga)
        if v.oggetto_id in valuta:
            # le monete non passano dal valore di mercato: dal lato «dai» sono quelle con cui chi agisce paga
            if v.lato == "dai" and not v.dal_catalogo:
                mie[v.oggetto_id] = mie.get(v.oggetto_id, 0) + v.quantita
            else:
                an.impedisce.append(f"«{nome}» è una moneta: in un'offerta al prezzo le monete da ricevere le "
                                    "calcola il prezzo, e non nascono dal catalogo.")
                an.senza_prezzo = True
            continue
        st = prezzi.valore_di_mercato(db, o, luogo, ritocco=pr.ritocco)
        if st is None:
            an.impedisce.append(f"«{nome}» non ha un valore, né scritto né dalla rarità: non c'è un prezzo stimato. "
                                "Il prezzo lo scrivete voi, con un'offerta non al prezzo (D6).")
            an.senza_prezzo = True
            continue
        compra = v.lato == "chiedi"
        uno = sc.compra(st.valore) if compra else sc.vende(st.valore)
        tot = uno * v.quantita
        totale += tot if compra else -tot
        riga.update(valore_di_mercato=float(st.valore), prezzo=float(uno), totale=float(tot))
        del_valore += [{"passo": r.passo, "oggetto_id": v.oggetto_id, "testo": r.nome, "effetto": r.effetto,
                        "totale": r.totale} for r in st.righe]
        dello_scarto.append({
            "passo": prezzi.SCARTO, "oggetto_id": v.oggetto_id,
            "testo": f"{'Chi agisce compra' if compra else 'Chi agisce vende'} «{nome}»: {testo(st.valore)} "
                     f"{'+' if compra else '−'} {testo(sc.valore)}%" + (f", × {v.quantita}" if v.quantita > 1 else ""),
            "effetto": ("+" if compra else "−") + testo(sc.valore) + "%", "totale": tot})
        # ciò che si muove c'è? (non è della proposta: le borse cambiano)
        chi = a if compra else da
        if not v.dal_catalogo and oggetti.quante(db, chi, v.oggetto_id) < v.quantita:
            an.impedisce.append(f"{chi.name} non ha {v.quantita} × «{nome}».")
    an.righe = del_valore + [{"passo": r.passo, "oggetto_id": None, "testo": r.nome, "effetto": r.effetto,
                              "totale": None} for r in sc.righe] + dello_scarto
    if an.senza_prezzo:
        return an
    an.prezzo = totale
    if prezzo_visto is not None:
        an.prezzo_visto = frazione(prezzo_visto)
        an.cambiato = _cambiato(db, an.prezzo_visto, totale)
    if totale == 0:
        if mie:
            an.impedisce.append("Lo scambio è alla pari: togli le monete.")
            an.senza_prezzo = True
        an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None, "testo": "Alla pari: nessun conguaglio",
                         "effetto": "", "totale": Fraction(0)})
        return an
    paga_chi_agisce = totale > 0
    an.paga, an.incassa = (da, a) if paga_chi_agisce else (a, da)
    if not paga_chi_agisce and mie:
        an.impedisce.append(f"Il conguaglio lo paga {a.name}, non {da.name}: togli le monete.")
        an.senza_prezzo = True
        return an
    an.monete = (mie or None) if paga_chi_agisce else (dict(monete) if monete else None)
    an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None,
                     "testo": f"Conguaglio: paga {'chi agisce' if paga_chi_agisce else 'la controparte'}",
                     "effetto": "", "totale": abs(totale)})
    try:
        piano = valute.anteprima(db, an.paga, an.incassa, abs(totale), monete=an.monete,
                                 agisce=valute.PAGA if paga_chi_agisce else valute.INCASSA)
    except valute.PagamentoNonValido as e:
        an.impedisce.append(str(e))
        return an
    an.piano = piano
    if piano.dovuto is not None:
        an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None,
                         "testo": f"Arrotondato alla moneta più piccola ({testo(piano.unita)}), a sfavore di chi agisce",
                         "effetto": "", "totale": piano.dovuto})
    if piano.motivo is not None:
        an.impedisce.append(piano.motivo)
        return an
    if piano.monete:
        an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None,
                         "testo": ("Monete proposte: " if piano.proposta else "Monete scelte: ")
                         + _monete(db, piano.monete), "effetto": "", "totale": None})
    if piano.resto_dovuto > 0:
        an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None, "testo": "Resto: " + _monete(db, piano.resto),
                         "effetto": "", "totale": piano.resto_dovuto})
    if piano.resto_mancante > 0:
        an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None,
                         "testo": "Resto che manca: resta a chi incassa, se chi paga conferma (D615)", "effetto": "",
                         "totale": piano.resto_mancante})
    return an


# ---------------------------------------------------------------- l'ora

def ora_dello_scambio(db: Session, agisce: PT.Portatore, controparte: PT.Portatore) -> int | None:
    """**L'ora di uno scambio** (D617): il presente del PG che agisce; se chi agisce non è un PG, quello del PG
    controparte; senza PG, l'ora del mondo (`None`: la scrive il registro)."""
    for p in (agisce, controparte):
        if isinstance(p, Character):
            return presenti.presente(db, p)
    return None


# ---------------------------------------------------------------- l'esecuzione

def esegui(db: Session, user: User, o: Offerta, *, prezzo_visto=None, monete: dict[int, int] | None = None,
           resto_mancante_accettato: bool = False) -> tuple[list[str], Anteprima]:
    """**Esegue lo scambio di un'offerta al prezzo aperta**, tutto o niente. Chi chiama ha già controllato che `user`
    decide per il destinatario (`offerte.decidi`). `prezzo_visto` è il conguaglio dell'anteprima che chi accetta ha
    visto (vuoto = non lo controlla); il prezzo si confronta sempre con quello visto da chi ha offerto
    (`Offerta.prezzo_visto`). `monete` e `resto_mancante_accettato` valgono per chi accetta, se è lui che paga; se
    paga chi ha offerto valgono le monete e la conferma scritte sull'offerta (D616). Ritorna le note e l'anteprima
    eseguita."""
    if not o.al_prezzo:
        raise ScambioNonValido("L'offerta non è al prezzo.")
    pr = proposta_di(db, o)
    an = anteprima(db, pr, monete=monete, prezzo_visto=o.prezzo_visto)
    if an.impedisce:
        raise ScambioNonValido(" ".join(an.impedisce))
    if an.cambiato or (prezzo_visto is not None and _cambiato(db, frazione(prezzo_visto), an.prezzo)):
        raise PrezzoCambiato(f"Il prezzo è cambiato: ora il conguaglio è {testo(abs(an.prezzo))}. "
                             "Serve un'anteprima nuova.", an)
    confermato = False
    if an.piano is not None:
        if an.paga is pr.da:
            confermato = bool(o.resto_mancante_accettato) or (resto_mancante_accettato and OF._decide(user, pr.da))
        else:
            confermato = bool(resto_mancante_accettato)
        if an.piano.serve_conferma and not confermato:
            raise RestoDaConfermare(
                f"{an.incassa.name} non ha le monete per tutto il resto: {testo(an.piano.resto_mancante)} "
                f"resterebbero a lui. Lo conferma chi decide per {an.paga.name} (D616).", an)
    note: list[str] = []
    with db.begin_nested():
        # la prima scrittura: di due esecuzioni ne passa una sola
        fatto = db.execute(update(Offerta).where(Offerta.id == o.id, Offerta.stato == OF.APERTA)
                           .values(stato="accettata", decisa_at=OF._ora())
                           .execution_options(synchronize_session=False)).rowcount
        if fatto != 1:
            raise ScambioNonValido("L'offerta è già stata decisa.")
        with registro.all_ora(db, ora_dello_scambio(db, pr.da, pr.a)):
            avvenuto = registro.apri_scambio(
                db, possedimento_id=an.luogo.id if an.luogo is not None else None, eseguito_da=user.id,
                offerta_id=o.id, agisce=pr.da.portatore_id, controparte=pr.a.portatore_id, prezzo=float(an.prezzo),
                scarto=float(an.scarto.valore), righe=an.righe)
            causa = registro.Causa("scambio", offerta_id=o.id, autore_id=user.id, scambio_id=avvenuto.id)
            valuta = {x.voce_id for x in oggetti.oggetti_valuta(db)}
            for v in OF.voci(db, o):
                if v.oggetto_id in valuta:
                    continue  # le monete le muove il pagamento
                if v.lato == "dai":
                    OF._passa(db, pr.da, pr.a, v, note, causa)
                else:
                    OF._passa(db, pr.a, pr.da, v, note, causa)
            if an.piano is not None and an.piano.dovuto:
                try:
                    valute.paga(db, an.paga, an.incassa, abs(an.prezzo), causa=causa, monete=an.monete,
                                agisce=valute.PAGA if an.paga is pr.da else valute.INCASSA,
                                resto_mancante_accettato=confermato, note=note)
                except valute.PagamentoNonValido as e:
                    raise ScambioNonValido(str(e)) from None
    db.refresh(o)
    if an.piano is not None and an.piano.dovuto:
        note.insert(0, f"Scambio eseguito: {an.paga.name} paga {testo(an.piano.dovuto)} a {an.incassa.name}.")
    else:
        note.insert(0, "Scambio eseguito alla pari.")
    return note, an


def rivedi(db: Session, user: User, o: Offerta, *, resto_mancante_accettato: bool | None = None) -> Anteprima:
    """**Chi ha offerto rivede il prezzo**: il conguaglio di adesso diventa quello visto, e può confermare il resto
    che manca (D616). Così un'offerta il cui prezzo è cambiato torna eseguibile."""
    if not o.al_prezzo:
        raise ScambioNonValido("L'offerta non è al prezzo.")
    if o.stato != OF.APERTA:
        raise ScambioNonValido(f"L'offerta è già {o.stato}.")
    pr = proposta_di(db, o)
    if not OF._decide(user, pr.da):
        raise OF.OffertaNonPermessa("Il prezzo lo rivede chi ha fatto l'offerta.")
    an = anteprima(db, pr)
    if an.senza_prezzo:
        raise ScambioNonValido(" ".join(an.impedisce))
    o.prezzo_visto = round(float(an.prezzo), 6)
    if resto_mancante_accettato is not None:
        o.resto_mancante_accettato = bool(resto_mancante_accettato)
    db.flush()
    an.prezzo_visto = frazione(o.prezzo_visto)
    return an


# ---------------------------------------------------------------- per chi legge

def _parte(p: PT.Portatore | None) -> dict | None:
    return OF._parte_out(p) if p is not None else None


def out(db: Session, an: Anteprima) -> dict:
    """L'anteprima da mandare a chi la chiede."""
    sc, p = an.scarto, an.piano
    pagamento = None
    if p is not None:
        pagamento = {
            "dovuto": float(p.dovuto) if p.dovuto is not None else None,
            "unita": float(p.unita) if p.unita is not None else None,
            "monete": [{"oggetto_id": i, "nome": OF._nome_oggetto(db, i), "quantita": n} for i, n in p.monete.items()],
            "proposta": p.proposta,
            "resto": [{"oggetto_id": i, "nome": OF._nome_oggetto(db, i), "quantita": n} for i, n in p.resto.items()],
            "resto_dovuto": float(p.resto_dovuto), "resto_mancante": float(p.resto_mancante),
            "serve_conferma": p.serve_conferma}
    return {
        "agisce": _parte(an.proposta.da), "controparte": _parte(an.proposta.a),
        "luogo": {"id": an.luogo.id, "nome": an.luogo.nome} if an.luogo is not None else None,
        "luogo_scritto": an.luogo_scritto,
        "scarto": {"valore": float(sc.valore), "margine": float(sc.margine), "margine_di_base": sc.margine_di_base,
                   "bravura": float(sc.bravura) if sc.bravura is not None else None, "minimo": float(sc.minimo),
                   "al_minimo": sc.al_minimo},
        "voci": an.voci,
        "righe": [{**r, "totale": float(r["totale"]) if r["totale"] is not None else None} for r in an.righe],
        "prezzo": float(an.prezzo) if an.prezzo is not None else None,
        "paga": _parte(an.paga), "incassa": _parte(an.incassa), "pagamento": pagamento,
        "impedisce": list(an.impedisce), "senza_prezzo": an.senza_prezzo,
        "prezzo_visto": float(an.prezzo_visto) if an.prezzo_visto is not None else None,
        "cambiato": an.cambiato, "si_puo": an.si_puo}


OF.registra_scambi(esegui, anteprima, proposta_da, ora_dello_scambio)  # le offerte stanno sotto e non importano qui
