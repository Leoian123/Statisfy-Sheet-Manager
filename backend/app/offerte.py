"""L'offerta come pezzo (D500): chi offre (un PG o un PNG) propone a qualcuno (un PG o un PNG) ciò che dà e ciò che
chiede in cambio, e facoltativamente una missione da prendere. Il destinatario accetta (tutto passa insieme, tutto o
niente) o rifiuta; chi la fa la ritira.

- **Chi decide.** Per un PG il suo giocatore; per un PNG il Master (il PNG non ha un giocatore). Il Master può tutto.
- **Gli oggetti** si indicano per definizione e quantità. All'accettazione si prendono le copie di quella definizione
  dalla borsa di chi le dà (prima quelle non indossate); un PNG può dare dal catalogo (`dal_catalogo`, solo il
  Master), come «Dai», sia quando offre sia quando è a lui che si chiede. Le monete sono oggetti (D161): pagare è chiedere Corona ×4.
- **Un'opera al posto della sua base** (D683): chi accetta può scegliere quali copie dà per ciò che gli è chiesto, anche
  opere nate da quell'oggetto (app/al_posto.py). Senza una scelta partono solo le copie comuni.
- **La missione** (solo il Master, a un PG): accettando, il PG la prende (nasce la sua partecipazione, D244).
- **I doni** (D554, solo il Master, a un PG): voci del catalogo che non sono oggetti (una razza, un titolo, un talento,
  uno status…), date accettando con il `dai` del loro tipo (`richieste_catalogo.dai_voce`), come le ricompense di una
  missione. Tutto o niente: se un dono non si può dare (la razza è già quella), l'offerta non si accetta.
- **Le ricette** (D691): chi sa una ricetta la mette fra i doni di un'offerta, a un PG o a un PNG, e continua a saperla; non
  serve il Master. Se quando si accetta non la sa più, o chi la riceve la sa già, l'offerta non si accetta.
- **Ciò che si dona e non si vende** (D721) passa solo se chi lo dà non riceve nulla: né oggetti né doni.
- **Ciò che lega chi lo ha** (D722) non passa nemmeno in dono.
- **Rimanda** (D554): il destinatario ci pensa; l'offerta resta aperta, con l'ora in cui è stata rimandata.
- **Al prezzo** (D619): l'offerta non scrive le monete; il conguaglio lo calcola il programma, e accettarla è eseguire
  lo scambio (app/scambi.py). Solo oggetti: niente doni né missione.
La condivisione di una partecipazione fra giocatori resta `missione_offerta` (D267)."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import portatore as PT
from . import missioni as MS
from . import al_posto, conoscenza as CO, materiali as MT, oggetti, registro
from .accesso import e_suo, ids_suoi
from . import catalogo
from . import richieste_catalogo as RC
from . import calcolo, dopo_scambio, prezzi
from .models import (Character, Missione, Movimento, Offerta, OffertaDono, OffertaVoce, Oggetto, Opera, Possedimento,
                     User, Voce)

NOTA_MAX = 300
VOCI_MAX = 20
APERTA = "aperta"
# gli esiti di una decisione: i primi tre sono del destinatario (D554: anche «rimanda»), «ritira» di chi offre
ESITI = ("accetta", "rifiuta", "rimanda", "ritira")


class OffertaNonValida(ValueError):
    pass


class OffertaNonTrovata(LookupError):
    pass


class OffertaNonPermessa(PermissionError):
    pass


class OffertaInConflitto(OffertaNonValida):
    """D619: l'offerta al prezzo non si esegue com'è (il prezzo è cambiato, il resto va confermato): si guarda
    un'anteprima nuova."""


class ParteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura"]
    id: int


class VoceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lato: Literal["dai", "chiedi"]
    oggetto_id: int
    quantita: int = Field(1, ge=1, le=oggetti.QUANTITA_MAX)
    dal_catalogo: bool = False


class CopiaSceltaIn(al_posto.CopiaIn):
    """D683: una copia che chi accetta dà per una voce chiesta (l'id della voce dell'offerta)."""
    voce_id: int


@dataclass(frozen=True)
class VoceProposta:
    """Una voce di ciò che passa: di chi offre (`lato`), che cosa e quante, e le copie scelte da chi le dà."""
    lato: str  # «dai» o «chiedi», di chi offre
    oggetto_id: int
    quantita: int
    dal_catalogo: bool = False
    copie: tuple[al_posto.CopiaIn, ...] = ()


class DonoIn(BaseModel):
    """D554: una voce del catalogo che non è un oggetto (razza, titolo, talento, status…), per id; `durata_s` per
    uno status (vuota = la durata suggerita). `sapere` (D724) = la voce è un materiale, e si dà ciò che se ne sa."""
    model_config = ConfigDict(extra="forbid")
    voce_id: int
    durata_s: int | None = Field(None, ge=1)
    sapere: bool = False


class RitoccoIn(BaseModel):
    """D605: il ritocco del Master al valore di mercato, con il suo motivo."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal[*calcolo.TIPI] = "aumenta"
    valore: float
    motivo: str = Field(min_length=1, max_length=200)


class OffertaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    da: ParteIn
    a: ParteIn
    voci: list[VoceIn] = Field(default_factory=list, max_length=VOCI_MAX)
    doni: list[DonoIn] = Field(default_factory=list, max_length=VOCI_MAX)
    missione_id: int | None = None
    nota: str = Field("", max_length=NOTA_MAX)
    # D619: l'offerta al prezzo. Il luogo e il ritocco li scrive solo il Master; `prezzo_visto` è il conguaglio
    # dell'anteprima che chi offre ha visto (vuoto = quello di adesso); la conferma del resto vale se paga chi offre.
    al_prezzo: bool = False
    luogo_id: int | None = None
    ritocco: RitoccoIn | None = None
    prezzo_visto: float | None = None
    resto_mancante_accettato: bool = False


_SCAMBI: dict = {}  # ciò che fa uno scambio al prezzo: lo dice app/scambi.py, che sta sopra (D619)


def registra_scambi(esegui, anteprima, proposta_da, ora_dello_scambio) -> None:
    """Le offerte stanno sotto gli scambi e non li importano: `scambi` si registra qui, come gli oggetti nel registro
    (`registro.registra_valore`)."""
    _SCAMBI.update(esegui=esegui, anteprima=anteprima, proposta_da=proposta_da, ora=ora_dello_scambio)


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _parte(db: Session, p: ParteIn) -> PT.Portatore:
    x = PT.prendi(db, p.tipo, p.id)
    if x is None:
        raise OffertaNonTrovata("Personaggio non trovato." if p.tipo == "pg" else f"{PT.NOMI[p.tipo]} non trovato.")
    return x


def _decide(user: User, x: PT.Portatore) -> bool:
    """Chi decide per una parte: il giocatore del PG; per un PNG il Master. Il Master decide per tutti."""
    return user.role == "master" or (isinstance(x, Character) and e_suo(user, x))


def _ha(db: Session, x: PT.Portatore, oggetto_id: int) -> int:
    return oggetti.quante(db, x, oggetto_id)


def _nome_oggetto(db: Session, oggetto_id: int) -> str:
    return db.scalar(select(Voce.nome).where(Voce.id == oggetto_id)) or "?"


def _nome_voce(db: Session, voce_id: int) -> str:
    return db.scalar(select(Voce.nome).where(Voce.id == voce_id)) or "?"


def _nome(x: PT.Portatore) -> str:
    return x.name


def crea(db: Session, user: User, dati: OffertaIn) -> Offerta:
    da, a = _parte(db, dati.da), _parte(db, dati.a)
    if not _decide(user, da):
        raise OffertaNonPermessa("Offri solo a nome dei tuoi personaggi; per un PNG offre il Master.")
    if dati.da == dati.a:
        raise OffertaNonValida("Un'offerta va a qualcun altro.")
    if not dati.voci and not dati.doni and dati.missione_id is None:
        raise OffertaNonValida("Un'offerta dà o chiede qualcosa, o propone una missione.")
    if not dati.al_prezzo and (dati.luogo_id is not None or dati.ritocco is not None or dati.prezzo_visto is not None
                               or dati.resto_mancante_accettato):
        raise OffertaNonValida("Luogo, ritocco e prezzo visto valgono solo per un'offerta al prezzo.")
    visto = None
    if dati.al_prezzo:
        an = _SCAMBI["anteprima"](db, _SCAMBI["proposta_da"](db, user, dati), prezzo_visto=dati.prezzo_visto)
        if an.senza_prezzo:
            raise OffertaNonValida(" ".join(an.impedisce))
        if an.cambiato:
            raise OffertaInConflitto("Il prezzo è cambiato dall'anteprima: guardala di nuovo.")
        visto = round(float(an.prezzo), 6)
    _controlla_doni(db, user, da, a, dati.doni)
    m = None
    if dati.missione_id is not None:
        if user.role != "master":
            raise OffertaNonPermessa("Una missione la offre il Master (a nome di un PNG o di un PG).")
        if not isinstance(a, Character):
            raise OffertaNonValida("Una missione si offre a un PG.")
        m = db.get(Missione, dati.missione_id)
        if m is None:
            raise OffertaNonTrovata("Missione non trovata.")
    visti: set[tuple[str, int, bool]] = set()
    for v in dati.voci:
        if db.get(Oggetto, v.oggetto_id) is None:
            raise OffertaNonTrovata(f"L'oggetto {v.oggetto_id} non è nel catalogo.")
        chiave = (v.lato, v.oggetto_id, v.dal_catalogo)
        if chiave in visti:
            raise OffertaNonValida(f"«{_nome_oggetto(db, v.oggetto_id)}» compare due volte dallo stesso lato.")
        visti.add(chiave)
        if v.dal_catalogo:
            # chi dà è chi offre (lato «dai») o il destinatario (lato «chiedi»): dal catalogo dà solo un PNG
            if isinstance(da if v.lato == "dai" else a, Character) or user.role != "master":
                raise OffertaNonValida("Dal catalogo dà solo un PNG, a nome del Master.")
        if _in_cambio(v.lato, dati.voci, dati.doni, dati.al_prezzo):
            # di chi offre si guardano le copie; dell'altro solo l'oggetto: le sue copie le guarda chi accetta
            if al_posto.solo_doni(db, [v.oggetto_id]):
                raise OffertaNonValida(al_posto.non_si_vende(db, v.oggetto_id))
            if v.lato == "dai" and not v.dal_catalogo and (no := al_posto.vieta_vendita(db, da, v.oggetto_id, v.quantita)):
                raise OffertaNonValida(no)
        if v.lato == "dai" and not v.dal_catalogo and (no := al_posto.vieta_cessione(db, da, v.oggetto_id, v.quantita)):
            raise OffertaNonValida(no)  # D722: nemmeno in dono
        if v.lato == "dai" and not v.dal_catalogo and _ha(db, da, v.oggetto_id) < v.quantita:
            raise OffertaNonValida(al_posto.manca(db, da, v.oggetto_id, v.quantita))
    o = Offerta(da_portatore_id=da.portatore_id, a_portatore_id=a.portatore_id,
                missione_id=m.id if m else None, nota=dati.nota.strip(), stato=APERTA, autore_id=user.id,
                creata_at=_ora(), al_prezzo=dati.al_prezzo, possedimento_id=dati.luogo_id,
                ritocco_tipo=dati.ritocco.tipo if dati.ritocco else None,
                ritocco_valore=dati.ritocco.valore if dati.ritocco else None,
                ritocco_motivo=dati.ritocco.motivo.strip() if dati.ritocco else None,
                prezzo_visto=visto, resto_mancante_accettato=dati.resto_mancante_accettato)
    db.add(o)
    db.flush()
    for v in dati.voci:
        db.add(OffertaVoce(offerta_id=o.id, lato=v.lato, oggetto_id=v.oggetto_id, quantita=v.quantita,
                           dal_catalogo=v.dal_catalogo))
    for d in dati.doni:
        db.add(OffertaDono(offerta_id=o.id, voce_id=d.voce_id, durata_s=d.durata_s, sapere=d.sapere))
    db.flush()
    return o


def _e_ricetta(v: Voce | None) -> bool:
    """D691: un progetto fra i doni è la sua ricetta, che chi offre insegna."""
    return v is not None and v.tipo == "progetto"


def _insegna_ricetta(db: Session, da: PT.Portatore, a: PT.Portatore, v: Voce) -> str:
    if v.stato == "archiviata" or not CO.ha_ricetta(db, da, v.id):
        raise OffertaNonValida(f"{_nome(da)} non può più insegnare la ricetta «{v.nome}».")
    if CO.ha_ricetta(db, a, v.id):
        raise OffertaNonValida(f"{_nome(a)} sa già la ricetta «{v.nome}».")
    CO.impara_progetto(db, a, v.id, CO.RICETTA, da=da)
    return f"{_nome(a)} ha imparato la ricetta «{v.nome}»."


def _dice_un_materiale(db: Session, da: PT.Portatore, a: PT.Portatore, v: Voce) -> str:
    """D724: chi accetta legge di quel materiale ciò che ne legge chi offre, che lo sa ancora."""
    sa = CO.righe_a_parte(db, da)
    if v.id not in sa:
        raise OffertaNonValida(f"{_nome(da)} non sa più che cosa porta «{v.nome}».")
    prima, nuove = CO.impara_materiale(db, a, v.id, a_parte=sa[v.id], da=da)
    if not prima and not nuove:
        raise OffertaNonValida(f"{_nome(a)} sa già che cosa porta «{v.nome}».")
    legge = MT.lette(MT.di(db, [v.id]).get(v.id, []), sa[v.id])
    return f"{_nome(a)} ora sa che cosa porta «{v.nome}»: {', '.join(r['testo'] for r in legge)}."


def _controlla_doni(db: Session, user: User, da: PT.Portatore, a: PT.Portatore, doni: list[DonoIn]) -> None:
    """D554: i doni li offre il Master, a un PG; ogni voce c'è, non è archiviata, si dà a un personaggio e non è un
    oggetto (gli oggetti sono le voci con la quantità). La durata solo per un tipo che dura. D691, D724: una ricetta, o ciò che si
    sa di un materiale, la offre chi la sa, a chiunque."""
    ricette = {d.voce_id for d in doni if not d.sapere and _e_ricetta(db.get(Voce, d.voce_id)) and CO.ha_ricetta(db, da, d.voce_id)}
    if any(d.sapere for d in doni):
        letti = CO.righe_a_parte(db, da)
        for d in (d for d in doni if d.sapere):
            # un materiale che non porta niente di ciò che chi offre legge: dirlo qui è dirgli solo ciò che vede già
            if not MT.lette(MT.di(db, [d.voce_id]).get(d.voce_id, []) if d.voce_id in letti else [], letti.get(d.voce_id, ())):
                raise OffertaNonValida(f"{_nome(da)} non sa che cosa porta «{_nome_voce(db, d.voce_id)}».")
            ricette.add(d.voce_id)
    altri = [d for d in doni if d.voce_id not in ricette]
    if altri and user.role != "master":
        raise OffertaNonPermessa("Si offrono solo le ricette e i materiali che si conoscono; una razza, un titolo o un'altra voce del catalogo "
                                 "la offre il Master.")
    if altri and not isinstance(a, Character):
        raise OffertaNonValida("Una voce del catalogo si offre a un PG.")
    visti: set[int] = set()
    for d in doni:
        v = db.get(Voce, d.voce_id)
        if v is None:
            raise OffertaNonTrovata(f"La voce {d.voce_id} non è nel catalogo.")
        if d.voce_id in visti:
            raise OffertaNonValida(f"«{v.nome}» compare due volte.")
        visti.add(d.voce_id)
        if v.stato == "archiviata":
            raise OffertaNonValida(f"«{v.nome}» è archiviata.")
        if d.voce_id in ricette:
            if d.durata_s is not None:
                raise OffertaNonValida(f"«{v.nome}» non dura un tempo: togli la durata.")
            continue
        if _e_ricetta(v):
            raise OffertaNonValida(f"{_nome(da)} non sa la ricetta «{v.nome}».")
        if RC.a_quantita(v.tipo):
            raise OffertaNonValida(f"«{v.nome}» è un oggetto: si offre fra gli oggetti, con la quantità.")
        if not RC.si_da(v.tipo):
            raise OffertaNonValida(f"«{v.nome}» non si dà a un personaggio.")
        if d.durata_s is not None and not RC.a_durata(v.tipo):
            raise OffertaNonValida(f"«{v.nome}» non dura un tempo: togli la durata.")


def doni(db: Session, o: Offerta) -> list[OffertaDono]:
    return list(db.scalars(select(OffertaDono).where(OffertaDono.offerta_id == o.id).order_by(OffertaDono.id)))


def offerta(db: Session, oid: int) -> Offerta:
    o = db.get(Offerta, oid)
    if o is None:
        raise OffertaNonTrovata("Offerta non trovata.")
    return o


def da_di(db: Session, o: Offerta) -> PT.Portatore:
    return PT.entita(db, o.da_portatore_id)


def a_di(db: Session, o: Offerta) -> PT.Portatore:
    return PT.entita(db, o.a_portatore_id)


def voci(db: Session, o: Offerta) -> list[OffertaVoce]:
    return list(db.scalars(select(OffertaVoce).where(OffertaVoce.offerta_id == o.id).order_by(OffertaVoce.id)))


def voci_scelte(db: Session, o: Offerta, copie: Sequence[CopiaSceltaIn] = ()) -> tuple[VoceProposta, ...]:
    """**Che cosa passa davvero** (D683): le voci dell'offerta, con le copie scelte da chi accetta al posto di quelle
    chieste. Ogni riga dice l'oggetto che passa, così prezzo, valore e registro sono i suoi. Le scelte si controllano qui,
    prima di muovere qualcosa."""
    righe, per = voci(db, o), {}
    for c in copie:
        per.setdefault(c.voce_id, []).append(c)
    if set(per) - {v.id for v in righe if v.lato == "chiedi" and not v.dal_catalogo}:
        raise OffertaNonValida("Le copie si scelgono solo per ciò che l'offerta chiede a chi accetta.")
    out: dict[tuple, VoceProposta] = {}

    def metti(v: OffertaVoce, oggetto_id: int, n: int, scelta: tuple = ()) -> None:
        k = (v.lato, oggetto_id, bool(v.dal_catalogo))
        x = out.get(k) or VoceProposta(v.lato, oggetto_id, 0, bool(v.dal_catalogo))
        out[k] = replace(x, quantita=x.quantita + n, copie=x.copie + scelta)

    a = a_di(db, o)
    for v in righe:
        prese = al_posto.scelte(db, a, v.oggetto_id, v.quantita, per.get(v.id, ()))
        for ist, q in prese:
            metti(v, ist.oggetto_id, q, (al_posto.CopiaIn(istanza_id=ist.id, quantita=q),))
        if (resta := v.quantita - sum(q for _, q in prese)) > 0:
            metti(v, v.oggetto_id, resta)
    return tuple(out.values())


def _in_cambio(lato: str, righe, regali, al_prezzo: bool) -> bool:
    """Chi dà le cose di quel lato riceve qualcosa in cambio (D721)? La missione non conta: non è una cosa che passa di mano."""
    if al_prezzo:
        return True
    if lato == "dai":
        return any(v.lato == "chiedi" for v in righe)
    return any(v.lato == "dai" for v in righe) or bool(regali)


def _passa(db: Session, chi: PT.Portatore, verso: PT.Portatore, v: VoceProposta, note: list[str],
           causa: registro.Causa, vende: bool) -> None:
    verso = PT.corpo(verso)  # D590: offre e riceve una personalità, gli oggetti sono del corpo
    if v.dal_catalogo:
        if vende and al_posto.solo_doni(db, [v.oggetto_id]):
            raise OffertaNonValida(al_posto.non_si_vende(db, v.oggetto_id))
        oggetti.dai(db, verso, v.oggetto_id, v.quantita, note=note, causa=causa)
        return
    # chi accetta legge il messaggio: le opere di chi offre non gliele si dicono
    al_posto.sposta(db, chi, verso, v.oggetto_id, v.quantita, v.copie, note=note, causa=causa, aiuta=v.lato == "chiedi",
                    vende=vende)


def decidi(db: Session, user: User, o: Offerta, esito: str, *, prezzo_visto: float | None = None,
           monete: dict[int, int] | None = None, resto_mancante_accettato: bool = False,
           copie: Sequence[CopiaSceltaIn] = ()) -> list[str]:
    """Accetta, rifiuta o rimanda (chi decide per il destinatario), ritira (chi decide per chi offre). Rimandata,
    l'offerta resta aperta (D554). Accettando, ciò che
    chi offre dà passa al destinatario e ciò che chiede passa a chi offre, e la missione si apre per il PG: tutto o
    niente (chi chiama annulla la transazione all'errore). Ritorna le note degli oggetti.
    Un'offerta al prezzo accettata si esegue (D619: `scambi.esegui`, a cui vanno prezzo, monete e resto). `copie` = le
    copie che chi accetta ha scelto di dare (D683); vuoto = le comuni."""
    if esito not in ESITI:
        raise OffertaNonValida(f"L'esito è uno fra {', '.join(ESITI)}.")
    if o.stato != APERTA:
        raise OffertaNonValida(f"L'offerta è già {o.stato}.")
    da, a = da_di(db, o), a_di(db, o)
    chi = a if esito in ("accetta", "rifiuta", "rimanda") else da
    if not _decide(user, chi):
        raise OffertaNonPermessa("Non decidi tu per questa offerta." if isinstance(chi, Character)
                                 else "Per un PNG o un esemplare decide il Master.")
    note: list[str] = []
    if esito == "rimanda":
        o.rimandata_at = _ora()
        db.flush()
        return [f"{_nome(a)} ci pensa: l'offerta resta aperta."]
    if esito == "accetta":
        if o.al_prezzo:
            return _SCAMBI["esegui"](db, user, o, prezzo_visto=prezzo_visto, monete=monete,
                                     resto_mancante_accettato=resto_mancante_accettato, copie=copie)[0]
        with registro.all_ora(db, _SCAMBI["ora"](db, da, a)):  # D617: l'ora è il presente di chi agisce
            _accetta(db, user, o, da, a, note, copie)
    o.stato = {"accetta": "accettata", "rifiuta": "rifiutata", "ritira": "ritirata"}[esito]
    o.decisa_at = _ora()
    db.flush()
    return note


def _accetta(db: Session, user: User, o: Offerta, da: PT.Portatore, a: PT.Portatore, note: list[str],
             copie: Sequence[CopiaSceltaIn] = ()) -> None:
    """Ciò che un'offerta non al prezzo muove quando viene accettata."""
    righe = voci_scelte(db, o, copie)
    # D609: l'offerta accettata è uno scambio avvenuto; i suoi movimenti lo indicano (luogo non detto, D6)
    avvenuto = (registro.apri_scambio(db, eseguito_da=user.id, offerta_id=o.id, agisce=da.portatore_id,
                                      controparte=a.portatore_id) if righe else None)
    causa = registro.Causa("offerta", offerta_id=o.id, autore_id=user.id,
                           scambio_id=avvenuto.id if avvenuto is not None else None)
    luogo = prezzi.luogo_di(db, a) or prezzi.luogo_di(db, da)  # solo per dire quanto valeva ciò che si muove (D610)
    with registro.al_mercato(db, prezzi.valori_nel(db, luogo, [v.oggetto_id for v in righe])):
        regali = doni(db, o)
        for v in righe:
            chi, verso = (da, a) if v.lato == "dai" else (a, da)
            _passa(db, chi, verso, v, note, causa, _in_cambio(v.lato, righe, regali, False))
    for d in doni(db, o):  # D691: la ricetta la insegna chi offre. D554: il resto con il `dai` del tipo di voce; un errore annulla tutto (chi chiama)
        v = db.get(Voce, d.voce_id)
        if d.sapere or _e_ricetta(v):
            note.append((_dice_un_materiale if d.sapere else _insegna_ricetta)(db, da, a, v))
            continue
        try:
            with registro.per(db, causa):
                note += RC.dai_voce(db, a, d.voce_id, durata_s=d.durata_s, applicata_da=user.id)
        except Exception as e:  # noqa: BLE001  ogni modulo ha i suoi errori: l'offerta non si accetta
            raise OffertaNonValida(f"«{_nome_voce(db, d.voce_id)}» non si dà a {_nome(a)}: {e}") from None
    if o.missione_id is not None:
        m = db.get(Missione, o.missione_id)
        p = MS.apri(db, m, MS.TitolareIn(tipo="pg", id=a.id))
        o.partecipazione_id = p.id
    if avvenuto is not None:
        dopo_scambio.concludi(db, avvenuto)  # D610, D611


def _ritira_della_missione(db: Session, m: Missione, pg_ids: list[int], ora: str) -> int:
    """D558: chi ha chiuso la missione non la trova più offerta. L'offerta si ritira intera (tutto o niente, D500)."""
    righe = list(db.scalars(select(Offerta).where(Offerta.missione_id == m.id, Offerta.a_pg_id.in_(pg_ids),
                                                  Offerta.stato == APERTA)))
    for o in righe:
        o.stato, o.decisa_at = "ritirata", ora
    return len(righe)


MS.ALTRE_OFFERTE.append(_ritira_della_missione)


def _parte_out(x: PT.Portatore) -> dict:
    return {"tipo": PT.tipo_di(x), "id": x.id, "nome": x.name}


def _luogo_out(db: Session, o: Offerta) -> dict | None:
    """Il luogo scritto dal Master sull'offerta (D605); vuoto = quello della controparte."""
    p = db.get(Possedimento, o.possedimento_id) if o.possedimento_id is not None else None
    return {"id": p.id, "nome": p.nome} if p is not None else None


def date_al_posto(db: Session, o: Offerta) -> dict[int, list[dict]]:
    """{id della base: le opere che chi ha accettato ha dato al suo posto [{oggetto_id, nome, qualita, quantita}]}, dai
    movimenti dell'offerta (D683)."""
    chieste = {v.oggetto_id for v in voci(db, o) if v.lato == "chiedi"}
    righe = db.execute(select(Opera.base_id, Movimento.oggetto_id, Movimento.quantita)
                       .join(Opera, Opera.oggetto_id == Movimento.oggetto_id)
                       .where(Movimento.offerta_id == o.id, Movimento.a_portatore_id == PT.corpo(da_di(db, o)).portatore_id,
                              Opera.base_id.in_(chieste), Movimento.oggetto_id.not_in(chieste))
                       .order_by(Movimento.id)).all() if chieste else []
    # ciò che chi offre aveva dato e un annullamento gli ha ridato non è una scelta di chi ha accettato
    suoi = {v.oggetto_id for v in voci(db, o) if v.lato == "dai"}
    righe = [r for r in righe if r[1] not in suoi]
    q, fuori = al_posto.qualita(db, {x for _, x, _ in righe}), {}
    for base, x, n in righe:
        fuori.setdefault(base, []).append({"oggetto_id": x, "nome": _nome_oggetto(db, x), "qualita": q.get(x),
                                           "quantita": n})
    return fuori


def out(db: Session, user: User, o: Offerta) -> dict:
    da, a = da_di(db, o), a_di(db, o)
    righe, sue = [], voci(db, o)
    qualita = al_posto.qualita(db, {v.oggetto_id for v in sue})
    sceglie = o.stato == APERTA and _decide(user, a)  # D683: le opere le vede solo chi le può dare
    date = date_al_posto(db, o) if o.stato == "accettata" else {}
    for v in sue:
        ogg = db.get(Oggetto, v.oggetto_id)
        valore = oggetti.derivati(ogg)["valori"]["valore"] if ogg is not None else None
        righe.append({"id": v.id, "lato": v.lato, "oggetto_id": v.oggetto_id, "nome": _nome_oggetto(db, v.oggetto_id),
                      "quantita": v.quantita, "dal_catalogo": v.dal_catalogo, "valore": valore,
                      "qualita": qualita.get(v.oggetto_id), "opere": [], "comuni": None,
                      "date_al_posto": date.get(v.oggetto_id, []) if v.lato == "chiedi" else []})
        if sceglie and v.lato == "chiedi" and not v.dal_catalogo:
            righe[-1]["opere"] = al_posto.proponibili(db, a, v.oggetto_id)
            righe[-1]["comuni"] = _ha(db, a, v.oggetto_id)
    m = db.get(Missione, o.missione_id) if o.missione_id is not None else None
    aperta = o.stato == APERTA
    regali = []
    for d in doni(db, o):
        tipo = db.scalar(select(Voce.tipo).where(Voce.id == d.voce_id)) or ""
        regali.append({"id": d.id, "voce_id": d.voce_id, "nome": _nome_voce(db, d.voce_id), "durata_s": d.durata_s, "sapere": bool(d.sapere),
                       "tipo": tipo, "tipo_nome": "Che cosa porta" if d.sapere else CO.NOMI_COME[CO.RICETTA] if tipo == "progetto"
                       else catalogo.NOMI_TIPI_VOCE.get(tipo, tipo)})
    return {"id": o.id, "da": _parte_out(da), "a": _parte_out(a), "voci": righe, "doni": regali,
            "rimandata_at": o.rimandata_at, "al_prezzo": bool(o.al_prezzo), "luogo": _luogo_out(db, o),
            "ritocco": ({"tipo": o.ritocco_tipo, "valore": o.ritocco_valore, "motivo": o.ritocco_motivo}
                        if o.ritocco_tipo is not None else None),
            "prezzo_visto": o.prezzo_visto, "resto_mancante_accettato": bool(o.resto_mancante_accettato),
            "missione": {"id": m.id, "titolo": m.titolo} if m else None, "nota": o.nota, "stato": o.stato,
            "creata_at": o.creata_at, "decisa_at": o.decisa_at, "partecipazione_id": o.partecipazione_id,
            "puoi": {"decidere": aperta and _decide(user, a), "ritirare": aperta and _decide(user, da)}}


def elenco(db: Session, user: User, pg_id: int | None = None, stato: str | None = None, limite: int = 50) -> list[Offerta]:
    """Il Master le vede tutte; il giocatore quelle fatte o ricevute dai suoi PG."""
    q = select(Offerta).order_by(Offerta.id.desc()).limit(limite)
    if user.role != "master":
        suoi = ids_suoi(db, user)
        q = q.where(or_(Offerta.da_pg_id.in_(suoi), Offerta.a_pg_id.in_(suoi)))
    if pg_id is not None:
        q = q.where(or_(Offerta.da_pg_id == pg_id, Offerta.a_pg_id == pg_id))
    if stato:
        q = q.where(Offerta.stato == stato)
    return list(db.scalars(q))


ERRORI = (OffertaNonValida, OffertaNonTrovata, OffertaNonPermessa, oggetti.OggettoNonValido, MS.MissioneNonValida,
          MS.MissioneNonTrovata, MS.MissioneInConflitto)
