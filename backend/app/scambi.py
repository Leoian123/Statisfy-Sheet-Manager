"""**Lo scambio: anteprima ed esecuzione** (D605, D606, D609, D616–D619; tappa 3 del motore economico, D613).

L'`Offerta` (D500) resta la proposta fra due parti. Un'offerta **al prezzo** non scrive le monete: dice che cosa chi
offre dà e che cosa riceve, e il conguaglio lo calcola il programma (D619). Accettarla è eseguire lo scambio.

- **Chi agisce** è chi offre; **la controparte** è il destinatario. Ciò che chi agisce riceve lo compra (valore di
  mercato × (1 + scarto)), ciò che dà lo vende (× (1 − scarto)); la differenza è il **conguaglio**, arrotondato una
  volta sola alla moneta più piccola, a sfavore di chi agisce (D605, D615).
- **Il luogo** è quello della controparte (`prezzi.luogo_di`), o quello scritto dal Master sull'offerta. Chi propone
  non lo sceglie mai (D605).
- **Le monete.** Se paga chi agisce, le monete scritte dal lato «dai» sono quelle che sceglie (D615); se paga la
  controparte, le sceglie accettando. Vuoto = la proposta del programma. Le monete con cui si paga non hanno scarto.
- **Il cambio di valuta** (D605, tappa 4) è uno scambio in cui la merce è una moneta: una moneta chiesta si compra,
  una moneta data si vende quando il conguaglio non lo deve chi agisce, con lo scarto come ogni merce. In uno scambio
  ogni moneta vale il cambio del regno del luogo (`prezzi.cambio_del_luogo`), pagata o cambiata che sia.
- **`anteprima`** non scrive nulla: le righe del prezzo, il pagamento (`valute.anteprima`) e ciò che impedisce.
- **`esegui`** rifà l'anteprima. Se il prezzo è cambiato oltre la tolleranza (la regola `scambio_tolleranza`)
  rispetto a quello visto, chiede un'anteprima nuova (`PrezzoCambiato`). La prima scrittura è il cambio di stato
  condizionale dell'offerta: di due esecuzioni ne passa una. Poi oggetti e monete si muovono dentro un punto di
  salvataggio, con la causa «scambio», e lo `scambio` del registro porta il luogo e le righe del prezzo.
- **Un oggetto senza valore non ha un prezzo stimato** (D6): l'offerta al prezzo non si fa, e le parti scrivono il
  prezzo loro, con l'offerta di sempre.
- **Il resto che manca** (D615) lo conferma chi decide per chi paga (D616).
- **L'ora** dello scambio è il presente di chi agisce (D617: `ora_dello_scambio`).

- **Annullare** (D609, D620, D621; `annulla`): solo l'ultimo scambio di quel luogo e di quegli oggetti; i movimenti
  si rifanno all'indietro, tutto o niente, e l'annullamento è uno scambio che dice quale annulla (D623).
- **Il registro** (`registro_per`): il Master vede tutto, ciascuno i suoi scambi (D609).

Il mercato (D607, tappa 6; app/mercato.py): il prezzo di un ordine è la media lungo la pendenza, e uno scambio
eseguito preme sul mercato del suo luogo; annullarlo toglie la sua pressione.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import offerte as OF
from . import al_posto, dopo_scambio, mercato, oggetti, presenti, prezzi, regole, registro, valute
from . import portatore as PT
from .models import Character, Lavoro, Movimento, Offerta, Oggetto, OggettoIstanza, Possedimento, Scambio, User
from .offerte import VoceProposta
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
    cambio: dict[int, Fraction] = field(default_factory=dict)  # il valore delle monete nel luogo (D605)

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


def proposta_di(db: Session, o: Offerta, copie=()) -> Proposta:
    """La proposta di un'offerta che c'è; `copie` = quelle che la controparte sceglie di dare (D683): il prezzo è il loro."""
    return Proposta(OF.da_di(db, o), OF.a_di(db, o), OF.voci_scelte(db, o, copie),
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
              prezzo_visto=None, legge: User | None = None) -> Anteprima:
    """**Che cosa succederebbe eseguendo `pr`**, senza scrivere nulla: le righe del prezzo, il pagamento e ciò che
    impedisce. `monete` sono quelle scelte dalla controparte, se paga lei ({oggetto_id: quante}); `prezzo_visto` è il
    conguaglio di un'anteprima di prima: `cambiato` dice se quello di adesso se ne scosta oltre la tolleranza. `legge` = chi la
    legge: se gli mancano le copie comuni ma ha opere che valgono lo stesso, glielo si dice (D683), solo per chi decide."""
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
    cambio = prezzi.cambio_del_luogo(db, luogo)  # D605: nel luogo le monete valgono il cambio del suo regno
    an.cambio = cambio
    del_valore: list[dict] = []
    dello_scarto: list[dict] = []
    totale = Fraction(0)
    mie: dict[int, int] = {}
    date: list[tuple[VoceProposta, dict]] = []  # le monete che chi agisce dà: pagamento o merce, si sa dopo
    corso: dict = {}  # D607: quanto le voci già contate di questo scambio hanno premuto sul mercato

    def merce(v: VoceProposta, riga: dict) -> None:
        """Una voce che si compra o si vende: il suo valore di mercato, lo scarto, e se chi la dà la ha."""
        nonlocal totale
        o = db.get(Oggetto, v.oggetto_id)
        nome = riga["nome"]
        compra = v.lato == "chiedi"
        if v.oggetto_id in solo_doni:  # D721: è dell'oggetto, non delle borse
            an.impedisce.append(al_posto.non_si_vende(db, v.oggetto_id))
            an.senza_prezzo = True
            return
        # D607: il prezzo di un ordine è la media lungo la pendenza del mercato; `corso` tiene il conto fra le voci
        st = prezzi.valore_di_mercato(db, o, luogo, ritocco=pr.ritocco, quantita=v.quantita, compra=compra,
                                      corso=corso)
        if st is None:
            an.impedisce.append(f"«{nome}» non ha un valore, né scritto né dalla rarità: non c'è un prezzo stimato. "
                                "Il prezzo lo scrivete voi, con un'offerta non al prezzo (D6).")
            an.senza_prezzo = True
            return
        uno = sc.compra(st.valore) if compra else sc.vende(st.valore)
        tot = uno * v.quantita
        totale += tot if compra else -tot
        riga.update(valore_di_mercato=float(st.valore), prezzo=float(uno), totale=float(tot))
        del_valore.extend({"passo": r.passo, "oggetto_id": v.oggetto_id, "testo": r.nome, "effetto": r.effetto,
                           "totale": r.totale} for r in st.righe)
        dello_scarto.append({
            "passo": prezzi.SCARTO, "oggetto_id": v.oggetto_id,
            "testo": f"{'Chi agisce compra' if compra else 'Chi agisce vende'} «{nome}»: {testo(st.valore)} "
                     f"{'+' if compra else '−'} {testo(sc.valore)}%" + (f", × {v.quantita}" if v.quantita > 1 else ""),
            "effetto": ("+" if compra else "−") + testo(sc.valore) + "%", "totale": tot})
        # ciò che si muove c'è? (non è della proposta: le borse cambiano)
        chi = a if compra else da
        if not v.dal_catalogo and oggetti.quante(db, chi, v.oggetto_id) < v.quantita:
            aiuto = al_posto.suggerimento(db, chi, v.oggetto_id) if legge and not v.copie and OF._decide(legge, chi) else ""
            an.impedisce.append(f"{chi.name} non ha {v.quantita} × «{nome}».{aiuto}")
        elif not v.dal_catalogo and not v.copie and (lega := al_posto.vieta_cessione(db, chi, v.oggetto_id, v.quantita)):
            an.impedisce.append(lega)  # D722; una copia scelta la rifiuta `al_posto.prendi`
        elif not v.dal_catalogo:  # D721: le copie scelte, o quelle comuni
            ferme = al_posto.trattenute(db, [oggetti.istanza(db, c.istanza_id) for c in v.copie])
            if perche := al_posto.non_si_vende(db, v.oggetto_id) if ferme else \
                    al_posto.vieta_vendita(db, chi, v.oggetto_id, v.quantita) if not v.copie else None:
                an.impedisce.append(perche)

    qualita = al_posto.qualita(db, {v.oggetto_id for v in pr.voci})
    solo_doni = al_posto.solo_doni(db, {v.oggetto_id for v in pr.voci})
    for v in pr.voci:
        o = db.get(Oggetto, v.oggetto_id)
        nome = o.voce.nome
        riga = {"lato": v.lato, "oggetto_id": v.oggetto_id, "nome": nome, "qualita": qualita.get(v.oggetto_id),
                "quantita": v.quantita,
                "dal_catalogo": v.dal_catalogo, "moneta": v.oggetto_id in valuta, "pagamento": False,
                "valore_di_mercato": None, "prezzo": None, "totale": None}
        an.voci.append(riga)
        if v.oggetto_id in valuta and v.dal_catalogo:
            an.impedisce.append(f"«{nome}» è una moneta: in un'offerta al prezzo le monete non nascono dal catalogo.")
            an.senza_prezzo = True
        elif v.oggetto_id in valuta and v.lato == "dai":
            date.append((v, riga))
        else:
            merce(v, riga)  # anche una moneta chiesta: è la merce di un cambio di valuta (D605)
    # Le monete che chi agisce dà. Se, senza contarle, il conguaglio lo deve lui, sono quelle con cui paga (D615):
    # non hanno scarto. Altrimenti sono merce come il resto: le vende, ed è un cambio di valuta (D605).
    if totale > 0:
        for v, riga in date:
            mie[v.oggetto_id] = mie.get(v.oggetto_id, 0) + v.quantita
            riga["pagamento"] = True
    else:
        for v, riga in date:
            merce(v, riga)
    an.righe = del_valore + [{"passo": r.passo, "oggetto_id": None, "testo": r.nome, "effetto": r.effetto,
                              "totale": None} for r in sc.righe] + dello_scarto
    if an.senza_prezzo:
        return an
    an.prezzo = totale
    if prezzo_visto is not None:
        an.prezzo_visto = frazione(prezzo_visto)
        an.cambiato = _cambiato(db, an.prezzo_visto, totale)
    if totale == 0:
        an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None, "testo": "Alla pari: nessun conguaglio",
                         "effetto": "", "totale": Fraction(0)})
        return an
    paga_chi_agisce = totale > 0
    an.paga, an.incassa = (da, a) if paga_chi_agisce else (a, da)
    an.monete = (mie or None) if paga_chi_agisce else (dict(monete) if monete else None)
    an.righe.append({"passo": prezzi.PAGAMENTO, "oggetto_id": None,
                     "testo": f"Conguaglio: paga {'chi agisce' if paga_chi_agisce else 'la controparte'}",
                     "effetto": "", "totale": abs(totale)})
    try:
        piano = valute.anteprima(db, an.paga, an.incassa, abs(totale), monete=an.monete,
                                 agisce=valute.PAGA if paga_chi_agisce else valute.INCASSA, cambio=cambio)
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
           resto_mancante_accettato: bool = False, copie=()) -> tuple[list[str], Anteprima]:
    """**Esegue lo scambio di un'offerta al prezzo aperta**, tutto o niente. Chi chiama ha già controllato che `user`
    decide per il destinatario (`offerte.decidi`). `prezzo_visto` è il conguaglio dell'anteprima che chi accetta ha
    visto (vuoto = non lo controlla); il prezzo si confronta sempre con quello visto da chi ha offerto
    (`Offerta.prezzo_visto`). `monete` e `resto_mancante_accettato` valgono per chi accetta, se è lui che paga; se
    paga chi ha offerto valgono le monete e la conferma scritte sull'offerta (D616). `copie` = quelle che chi accetta
    sceglie di dare (D683): si pagano per ciò che sono, quindi se il prezzo cambia oltre la tolleranza chi ha offerto deve
    vederlo e lo scambio non parte. Ritorna le note e l'anteprima eseguita."""
    if not o.al_prezzo:
        raise ScambioNonValido("L'offerta non è al prezzo.")
    pr = proposta_di(db, o, copie)
    an = anteprima(db, pr, monete=monete, prezzo_visto=o.prezzo_visto, legge=user)
    if an.cambiato and {v.oggetto_id for v in pr.voci} != {v.oggetto_id for v in OF.voci(db, o)}:
        raise PrezzoCambiato(f"Con le copie scelte il conguaglio è {testo(abs(an.prezzo))}, e {pr.da.name} non ha visto "
                             "questo prezzo. Per dare quell'opera fai tu una proposta con l'opera: così la vede prima.", an)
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
        # D610: il registro scrive il valore di mercato che l'anteprima ha appena detto (le monete: il cambio)
        al_mercato = {**an.cambio, **{r["oggetto_id"]: r["valore_di_mercato"] for r in an.voci
                                      if r["valore_di_mercato"] is not None}}
        with registro.all_ora(db, ora_dello_scambio(db, pr.da, pr.a)), registro.al_mercato(db, al_mercato):
            avvenuto = registro.apri_scambio(
                db, possedimento_id=an.luogo.id if an.luogo is not None else None, eseguito_da=user.id,
                offerta_id=o.id, agisce=pr.da.portatore_id, controparte=pr.a.portatore_id, prezzo=float(an.prezzo),
                scarto=float(an.scarto.valore), righe=an.righe)
            causa = registro.Causa("scambio", offerta_id=o.id, autore_id=user.id, scambio_id=avvenuto.id)
            pagate = {r["oggetto_id"] for r in an.voci if r["pagamento"]}
            for v in pr.voci:
                if v.lato == "dai" and v.oggetto_id in pagate:
                    continue  # le monete con cui chi agisce paga le muove il pagamento
                if v.lato == "dai":
                    OF._passa(db, pr.da, pr.a, v, note, causa, True)
                else:
                    OF._passa(db, pr.a, pr.da, v, note, causa, True)
            if an.piano is not None and an.piano.dovuto:
                try:
                    # le monete sono quelle dell'anteprima: la merce appena passata non entra nel pagamento
                    valute.paga(db, an.paga, an.incassa, abs(an.prezzo), causa=causa, monete=dict(an.piano.monete),
                                agisce=valute.PAGA if an.paga is pr.da else valute.INCASSA,
                                resto_mancante_accettato=confermato, note=note, cambio=an.cambio)
                except valute.PagamentoNonValido as e:
                    raise ScambioNonValido(str(e)) from None
            mercato.conta(db, avvenuto)  # D607: ciò che si è comprato e venduto preme sul mercato del luogo
        dopo_scambio.concludi(db, avvenuto)  # D610, D611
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
    an = anteprima(db, pr, legge=user)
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
        "righe": [{**r, "passo_nome": prezzi.NOMI_PASSI[r["passo"]],
                   "totale": float(r["totale"]) if r["totale"] is not None else None} for r in an.righe],
        "prezzo": float(an.prezzo) if an.prezzo is not None else None,
        "paga": _parte(an.paga), "incassa": _parte(an.incassa), "pagamento": pagamento,
        "impedisce": list(an.impedisce), "senza_prezzo": an.senza_prezzo,
        "prezzo_visto": float(an.prezzo_visto) if an.prezzo_visto is not None else None,
        "cambiato": an.cambiato, "si_puo": an.si_puo}


# ---------------------------------------------------------------- annullare (D609, D620, D621, D623)

@dataclass(frozen=True)
class Annullabile:
    """Se uno scambio si può annullare adesso. `motivo` vuoto = si può. `vecchio` = non è più l'ultimo di quel luogo
    e di quegli oggetti: si propone lo scambio contrario, al prezzo di oggi (D609)."""
    motivo: str | None = None
    vecchio: bool = False
    permesso: bool = True  # falso = lo scambio si potrebbe annullare, ma non da chi lo chiede (D620)

    @property
    def si_puo(self) -> bool:
        return self.motivo is None


def _coppie(mm: list[Movimento]) -> set[tuple[int, int]]:
    """Gli oggetti nelle borse che uno scambio ha toccato: {(portatore_id, oggetto_id)}."""
    return {(p, m.oggetto_id) for m in mm for p in (m.da_portatore_id, m.a_portatore_id) if p is not None}


def annullabile(db: Session, user: User, s: Scambio) -> Annullabile:
    """**Si può annullare `s`?** (D609, D620, D621) Solo l'ultimo scambio di quel luogo e di quegli oggetti: nessuno
    scambio dopo di lui in quel luogo, e nessun movimento dopo i suoi su quegli oggetti in quelle borse (gli scambi
    annullati e i loro annullamenti non contano: insieme non hanno mosso nulla). Le monete sono oggetti come gli
    altri (D112). Non scrive nulla."""
    if s.annulla_scambio_id is not None:
        return Annullabile("È un annullamento: non si annulla. Si rifà lo scambio.")
    if db.scalar(select(Scambio.id).where(Scambio.annulla_scambio_id == s.id)) is not None:
        return Annullabile("È già stato annullato.")
    if s.innesco_id is not None:
        return Annullabile("È il pagamento di una scadenza: non si annulla da qui. Si fa lo scambio contrario.")
    mm = registro.movimenti_di(db, s.id)
    if not mm:
        return Annullabile("Non ha mosso nulla.")
    lav = db.get(Lavoro, mm[0].lavoro_id) if mm[0].lavoro_id is not None else None
    if lav is not None and lav.stato not in ("in_corso", "da_confermare"):  # D720
        return Annullabile("È la paga di un lavoro ormai chiuso: è già nel suo costo.")
    o = db.get(Offerta, s.offerta_id) if s.offerta_id is not None else None
    if o is not None and (o.missione_id is not None or OF.doni(db, o)):
        return Annullabile("L'offerta dava anche una missione o una voce del catalogo: si annullano solo gli scambi "
                           "di oggetti e monete (D621). Ciò che serve lo disfa il Master, a mano.")
    da, a = PT.entita(db, s.agisce_portatore_id), PT.entita(db, s.controparte_portatore_id)
    if da is None or a is None:
        return Annullabile("Una delle parti non c'è più.")
    fuori = registro.fuori_conto(db)
    if s.possedimento_id is not None:
        dopo = [x for x in db.scalars(select(Scambio.id).where(Scambio.id > s.id,
                                                              Scambio.possedimento_id == s.possedimento_id))
                if x not in fuori]
        if dopo:
            luogo = db.get(Possedimento, s.possedimento_id)
            return Annullabile(f"Non è più l'ultimo scambio a {luogo.nome}: dopo ce n'è stato un altro.", True)
    coppie = _coppie(mm)
    q = select(Movimento).where(Movimento.id > mm[-1].id, Movimento.oggetto_id.in_({o for _, o in coppie}),
                                or_(Movimento.da_portatore_id.in_({p for p, _ in coppie}),
                                    Movimento.a_portatore_id.in_({p for p, _ in coppie}))).order_by(Movimento.id)
    for m in db.scalars(q):
        if m.scambio_id in fuori:
            continue
        chi = next((p for p in (m.da_portatore_id, m.a_portatore_id) if (p, m.oggetto_id) in coppie), None)
        if chi is not None:
            return Annullabile(f"Dopo lo scambio «{OF._nome_oggetto(db, m.oggetto_id)}» è stato mosso ancora nella "
                               f"borsa di {PT.entita(db, chi).name}: non è più l'ultimo.", True)
    if not (OF._decide(user, da) and OF._decide(user, a)):
        return Annullabile("Lo annulla chi decide per tutte e due le parti, o il Master (D620).", permesso=False)
    return Annullabile()


def annulla(db: Session, user: User, s: Scambio) -> tuple[Scambio, list[str]]:
    """**Annulla uno scambio**: i suoi movimenti si rifanno all'indietro, dall'ultimo al primo, tutto o niente. Il
    registro è di sole aggiunte: l'annullamento è uno scambio nuovo che dice quale annulla, con i suoi movimenti
    (causa «scambio»), e la riga annullata non si tocca (D263, D623). La prima scrittura è lo scambio nuovo: di due
    annullamenti ne passa uno (il vincolo di unicità). Ritorna l'annullamento e le note degli oggetti."""
    esito = annullabile(db, user, s)
    if not esito.si_puo:
        if not esito.permesso:
            raise OF.OffertaNonPermessa(esito.motivo)
        raise ScambioNonValido(esito.motivo)
    da, a = PT.entita(db, s.agisce_portatore_id), PT.entita(db, s.controparte_portatore_id)
    note: list[str] = []
    try:
        with db.begin_nested():
            with registro.all_ora(db, ora_dello_scambio(db, da, a)):
                nuovo = registro.apri_scambio(db, possedimento_id=s.possedimento_id, eseguito_da=user.id,
                                              offerta_id=s.offerta_id, agisce=s.agisce_portatore_id,
                                              controparte=s.controparte_portatore_id, annulla=s.id)
                causa = registro.Causa("scambio", offerta_id=s.offerta_id, autore_id=user.id, scambio_id=nuovo.id)
                for m in reversed(registro.movimenti_di(db, s.id)):
                    prima, poi = PT.entita(db, m.da_portatore_id), PT.entita(db, m.a_portatore_id)
                    if prima is not None and poi is not None:
                        oggetti.sposta_quantita(db, poi, prima, m.oggetto_id, m.quantita, causa=causa, note=note)
                    elif poi is not None:  # era nato dal mondo: ci torna
                        oggetti.togli_quantita(db, poi, m.oggetto_id, m.quantita, causa=causa, note=note)
                    elif prima is not None:  # era tornato al mondo: rinasce
                        oggetti.dai(db, PT.corpo(prima), m.oggetto_id, m.quantita, causa=causa, note=note)
            mercato.ricostruisci_per(db, s)  # D607: annullato, lo scambio non preme più sul mercato
            dopo_scambio.concludi(db, nuovo)  # D610, D611: anche un annullamento è uno scambio che si conclude
    except IntegrityError:
        raise ScambioNonValido("È già stato annullato.") from None
    except oggetti.OggettoNonValido as e:
        raise ScambioNonValido(f"Non si può rifare all'indietro: {e}") from None
    note.insert(0, f"Scambio annullato: fra {da.name} e {a.name} tutto è tornato com'era.")
    return nuovo, note


def contrario(db: Session, s: Scambio) -> dict | None:
    """**Lo scambio contrario** a uno che non si annulla più (D609): la stessa parte che aveva agito, con ciò che
    aveva ricevuto dal lato «dai» e ciò che aveva dato dal lato «chiedi», da proporre al prezzo di oggi. Se aveva ricevuto
    un'opera al posto di ciò che aveva chiesto, è l'opera che torna (D683). Le monete del pagamento non ci sono: le
    ricalcola il prezzo. Vuoto se la proposta di allora non c'è più."""
    o = db.get(Offerta, s.offerta_id) if s.offerta_id is not None else None
    da, a = PT.entita(db, s.agisce_portatore_id), PT.entita(db, s.controparte_portatore_id)
    if o is None or da is None or a is None:
        return None
    valuta = {x.voce_id for x in oggetti.oggetti_valuta(db)}
    righe = OF.voci(db, o)
    merce = ([v for v in righe if v.oggetto_id not in valuta] or [v for v in righe if v.lato == "chiedi"]
             or righe)
    if not merce:
        return None
    date = OF.date_al_posto(db, o)
    cose = [("chiedi" if v.lato == "dai" else "dai", v.oggetto_id, n) for v in merce
            if (n := v.quantita - sum(x["quantita"] for x in date.get(v.oggetto_id, []) if v.lato == "chiedi")) > 0]
    cose += [("dai", x["oggetto_id"], x["quantita"]) for xs in date.values() for x in xs]
    return {"da": OF._parte_out(da), "a": OF._parte_out(a), "luogo_id": s.possedimento_id,
            "voci": [{"lato": lato, "oggetto_id": x, "nome": OF._nome_oggetto(db, x), "quantita": n}
                     for lato, x, n in cose]}


# ---------------------------------------------------------------- il registro per chi legge (D609)

def _movimento_out(db: Session, m: Movimento) -> dict:
    da, a = PT.entita(db, m.da_portatore_id), PT.entita(db, m.a_portatore_id)
    return {"id": m.id, "oggetto_id": m.oggetto_id, "nome": OF._nome_oggetto(db, m.oggetto_id),
            "quantita": m.quantita, "da": _parte(da), "a": _parte(a), "valore": m.valore, "causa": m.causa,
            "causa_nome": registro.NOMI_CAUSE[m.causa], "scambio_id": m.scambio_id, "ora_gioco": m.ora_gioco,
            "at": m.at}


def scambio_out(db: Session, user: User, s: Scambio) -> dict:
    """Uno scambio del registro: chi, dove, quando, per quale causa, a quale valore, i movimenti, le righe del
    prezzo, e se chi legge lo può annullare adesso (con il motivo, quando non può)."""
    mm = registro.movimenti_di(db, s.id)
    esito = annullabile(db, user, s)
    luogo = db.get(Possedimento, s.possedimento_id) if s.possedimento_id is not None else None
    causa = mm[0].causa if mm else "scambio"
    valori = [m.valore * m.quantita for m in mm if m.valore is not None]
    return {"id": s.id, "at": s.at, "ora_gioco": s.ora_gioco, "offerta_id": s.offerta_id, "innesco_id": s.innesco_id,
            "agisce": _parte(PT.entita(db, s.agisce_portatore_id)),
            "controparte": _parte(PT.entita(db, s.controparte_portatore_id)),
            "luogo": {"id": luogo.id, "nome": luogo.nome} if luogo is not None else None,
            "causa": causa, "causa_nome": registro.NOMI_CAUSE[causa],
            "prezzo": s.prezzo, "scarto": s.scarto,
            "valore": sum(valori) if valori else None,
            "senza_valore": sum(m.quantita for m in mm if m.valore is None),
            "movimenti": [_movimento_out(db, m) for m in mm],
            "righe": [{"passo": r.passo, "passo_nome": prezzi.NOMI_PASSI[r.passo], "oggetto_id": r.oggetto_id,
                       "testo": r.testo, "effetto": r.effetto, "totale": r.totale}
                      for r in registro.righe_di(db, s.id)],
            "annulla_scambio_id": s.annulla_scambio_id,
            "annullato_da": db.scalar(select(Scambio.id).where(Scambio.annulla_scambio_id == s.id)),
            "annulla": {"si_puo": esito.si_puo, "motivo": esito.motivo,
                        "contrario": contrario(db, s) if esito.vecchio else None}}


def registro_per(db: Session, user: User, portatori: set[int] | None = None, *, limite: int = 60) -> dict:
    """**Il registro per chi legge** (D609): gli ultimi scambi e gli ultimi movimenti fuori da uno scambio (ciò che
    il Master ha dato a mano, un bottino, un consumo), dal più recente. `portatori` = solo ciò che tocca quei
    portatori (i PG di un giocatore); vuoto = tutto, per il Master."""
    qs, qm = select(Scambio), select(Movimento).where(Movimento.scambio_id.is_(None))
    if portatori is not None:
        qs = qs.where(or_(Scambio.agisce_portatore_id.in_(portatori), Scambio.controparte_portatore_id.in_(portatori)))
        qm = qm.where(or_(Movimento.da_portatore_id.in_(portatori), Movimento.a_portatore_id.in_(portatori)))
    return {"scambi": [scambio_out(db, user, s) for s in db.scalars(qs.order_by(Scambio.id.desc()).limit(limite))],
            "movimenti": [_movimento_out(db, m) for m in db.scalars(qm.order_by(Movimento.id.desc()).limit(limite))]}


def ricchezza_out(db: Session, p: PT.Portatore) -> dict:
    """La ricchezza di un portatore da mostrare nella borsa (D610): il valore di ciò che ha e delle sole monete, e
    quante copie non hanno un valore e non contano (D6)."""
    r = valute.ricchezza(db, p)
    conto = oggetti.moneta_di_conto(db)
    return {"totale": float(r.totale) if r.totale is not None else None,
            "valute": float(r.valute) if r.valute is not None else None,
            "senza_valore": r.senza_valore, "valute_senza_valore": r.valute_senza_valore,
            "moneta": {"id": conto, "nome": OF._nome_oggetto(db, conto)} if conto is not None else None}


def merce_di(db: Session, p: PT.Portatore, *, tutto: bool) -> list[dict]:
    """**Ciò che un portatore può dare in uno scambio**, per definizione: [{oggetto_id, nome, qualita, quantita, moneta}].
    `tutto` = anche ciò che indossa (per chi decide per lui); altrimenti solo ciò che ha nella borsa (D622: di un
    PNG il giocatore vede la borsa, non ciò che indossa)."""
    valuta = {x.voce_id for x in oggetti.oggetti_valuta(db)}
    conta: dict[int, int] = {}
    for i in db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == PT.corpo(p).portatore_id)):
        if tutto or i.alternativa is None:
            conta[i.oggetto_id] = conta.get(i.oggetto_id, 0) + i.quantita
    qualita = al_posto.qualita(db, conta)
    out = [{"oggetto_id": o, "nome": OF._nome_oggetto(db, o), "qualita": qualita.get(o), "quantita": n,
            "moneta": o in valuta}
           for o, n in conta.items()]
    return sorted(out, key=lambda x: (x["moneta"], x["nome"].lower()))


OF.registra_scambi(esegui, anteprima, proposta_da, ora_dello_scambio)  # le offerte stanno sotto e non importano qui
