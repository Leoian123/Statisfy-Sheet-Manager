"""L'offerta come pezzo (D500): chi offre (un PG o un PNG) propone a qualcuno (un PG o un PNG) ciò che dà e ciò che
chiede in cambio, e facoltativamente una missione da prendere. Il destinatario accetta (tutto passa insieme, tutto o
niente) o rifiuta; chi la fa la ritira.

- **Chi decide.** Per un PG il suo giocatore; per un PNG il Master (il PNG non ha un giocatore). Il Master può tutto.
- **Gli oggetti** si indicano per definizione e quantità. All'accettazione si prendono le copie di quella definizione
  dalla borsa di chi le dà (prima quelle non indossate); un PNG può dare dal catalogo (`dal_catalogo`, solo il
  Master), come «Dai». Le monete sono oggetti (D161): pagare è chiedere Corona ×4.
- **La missione** (solo il Master, a un PG): accettando, il PG la prende (nasce la sua partecipazione, D244).
- **I doni** (D554, solo il Master, a un PG): voci del catalogo che non sono oggetti (una razza, un titolo, un talento,
  uno status…), date accettando con il `dai` del loro tipo (`richieste_catalogo.dai_voce`), come le ricompense di una
  missione. Tutto o niente: se un dono non si può dare (la razza è già quella), l'offerta non si accetta.
- **Rimanda** (D554): il destinatario ci pensa; l'offerta resta aperta, con l'ora in cui è stata rimandata.
La condivisione di una partecipazione fra giocatori resta `missione_offerta` (D267)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import portatore as PT
from . import missioni as MS
from . import oggetti, registro
from .accesso import e_suo, ids_suoi
from . import catalogo
from . import richieste_catalogo as RC
from .models import Character, Missione, Offerta, OffertaDono, OffertaVoce, Oggetto, OggettoIstanza, User, Voce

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


class DonoIn(BaseModel):
    """D554: una voce del catalogo che non è un oggetto (razza, titolo, talento, status…), per id; `durata_s` per
    uno status (vuota = la durata suggerita)."""
    model_config = ConfigDict(extra="forbid")
    voce_id: int
    durata_s: int | None = Field(None, ge=1)


class OffertaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    da: ParteIn
    a: ParteIn
    voci: list[VoceIn] = Field(default_factory=list, max_length=VOCI_MAX)
    doni: list[DonoIn] = Field(default_factory=list, max_length=VOCI_MAX)
    missione_id: int | None = None
    nota: str = Field("", max_length=NOTA_MAX)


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


def _copie(db: Session, x: PT.Portatore, oggetto_id: int) -> list[OggettoIstanza]:
    return list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == PT.corpo(x).portatore_id,
                                                        OggettoIstanza.oggetto_id == oggetto_id)
                           .order_by(OggettoIstanza.alternativa.is_not(None), OggettoIstanza.id)))


def _ha(db: Session, x: PT.Portatore, oggetto_id: int) -> int:
    return sum(i.quantita for i in _copie(db, x, oggetto_id))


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
    _controlla_doni(db, user, a, dati.doni)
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
            if v.lato != "dai" or isinstance(da, Character) or user.role != "master":
                raise OffertaNonValida("Dal catalogo dà solo un PNG, a nome del Master.")
        elif v.lato == "dai" and _ha(db, da, v.oggetto_id) < v.quantita:
            raise OffertaNonValida(f"{_nome(da)} non ha {v.quantita} × «{_nome_oggetto(db, v.oggetto_id)}».")
    o = Offerta(da_portatore_id=da.portatore_id, a_portatore_id=a.portatore_id,
                missione_id=m.id if m else None, nota=dati.nota.strip(), stato=APERTA, autore_id=user.id,
                creata_at=_ora())
    db.add(o)
    db.flush()
    for v in dati.voci:
        db.add(OffertaVoce(offerta_id=o.id, lato=v.lato, oggetto_id=v.oggetto_id, quantita=v.quantita,
                           dal_catalogo=v.dal_catalogo))
    for d in dati.doni:
        db.add(OffertaDono(offerta_id=o.id, voce_id=d.voce_id, durata_s=d.durata_s))
    db.flush()
    return o


def _controlla_doni(db: Session, user: User, a: PT.Portatore, doni: list[DonoIn]) -> None:
    """D554: i doni li offre il Master, a un PG; ogni voce c'è, non è archiviata, si dà a un personaggio e non è un
    oggetto (gli oggetti sono le voci con la quantità). La durata solo per un tipo che dura."""
    if not doni:
        return
    if user.role != "master":
        raise OffertaNonPermessa("Una razza, un titolo o un'altra voce del catalogo la offre il Master.")
    if not isinstance(a, Character):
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


def _passa(db: Session, chi: PT.Portatore, verso: PT.Portatore, v: OffertaVoce, note: list[str],
           causa: registro.Causa) -> None:
    verso = PT.corpo(verso)  # D590: offre e riceve una personalità, gli oggetti sono del corpo
    if v.dal_catalogo:
        oggetti.dai(db, verso, v.oggetto_id, v.quantita, note=note, causa=causa)
        return
    resta = v.quantita
    copie = _copie(db, chi, v.oggetto_id)
    if sum(i.quantita for i in copie) < resta:
        raise OffertaNonValida(f"{_nome(chi)} non ha {v.quantita} × «{_nome_oggetto(db, v.oggetto_id)}».")
    for ist in copie:
        if resta <= 0:
            break
        q = min(resta, ist.quantita)
        oggetti.sposta(db, ist.id, verso, q if q < ist.quantita else None, note=note, causa=causa)
        resta -= q


def decidi(db: Session, user: User, o: Offerta, esito: str) -> list[str]:
    """Accetta, rifiuta o rimanda (chi decide per il destinatario), ritira (chi decide per chi offre). Rimandata,
    l'offerta resta aperta (D554). Accettando, ciò che
    chi offre dà passa al destinatario e ciò che chiede passa a chi offre, e la missione si apre per il PG: tutto o
    niente (chi chiama annulla la transazione all'errore). Ritorna le note degli oggetti."""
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
        righe = voci(db, o)
        # D609: l'offerta accettata è uno scambio avvenuto; i suoi movimenti lo indicano (luogo non detto, D6)
        avvenuto = registro.apri_scambio(db, eseguito_da=user.id) if righe else None
        causa = registro.Causa("offerta", offerta_id=o.id, autore_id=user.id,
                               scambio_id=avvenuto.id if avvenuto is not None else None)
        for v in righe:
            if v.lato == "dai":
                _passa(db, da, a, v, note, causa)
            else:
                _passa(db, a, da, v, note, causa)
        for d in doni(db, o):  # D554: con il `dai` del tipo di voce; un errore annulla tutto (chi chiama)
            try:
                with registro.per(db, causa):
                    note += RC.dai_voce(db, a, d.voce_id, durata_s=d.durata_s, applicata_da=user.id)
            except Exception as e:  # noqa: BLE001  ogni modulo ha i suoi errori: l'offerta non si accetta
                raise OffertaNonValida(f"«{_nome_voce(db, d.voce_id)}» non si dà a {_nome(a)}: {e}") from None
        if o.missione_id is not None:
            m = db.get(Missione, o.missione_id)
            p = MS.apri(db, m, MS.TitolareIn(tipo="pg", id=a.id))
            o.partecipazione_id = p.id
    o.stato = {"accetta": "accettata", "rifiuta": "rifiutata", "ritira": "ritirata"}[esito]
    o.decisa_at = _ora()
    db.flush()
    return note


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


def out(db: Session, user: User, o: Offerta) -> dict:
    da, a = da_di(db, o), a_di(db, o)
    righe = []
    for v in voci(db, o):
        ogg = db.get(Oggetto, v.oggetto_id)
        valore = oggetti.derivati(ogg)["valori"]["valore"] if ogg is not None else None
        righe.append({"id": v.id, "lato": v.lato, "oggetto_id": v.oggetto_id, "nome": _nome_oggetto(db, v.oggetto_id),
                      "quantita": v.quantita, "dal_catalogo": v.dal_catalogo, "valore": valore})
    m = db.get(Missione, o.missione_id) if o.missione_id is not None else None
    aperta = o.stato == APERTA
    regali = []
    for d in doni(db, o):
        tipo = db.scalar(select(Voce.tipo).where(Voce.id == d.voce_id)) or ""
        regali.append({"id": d.id, "voce_id": d.voce_id, "nome": _nome_voce(db, d.voce_id), "durata_s": d.durata_s,
                       "tipo": tipo, "tipo_nome": catalogo.NOMI_TIPI_VOCE.get(tipo, tipo)})
    return {"id": o.id, "da": _parte_out(da), "a": _parte_out(a), "voci": righe, "doni": regali,
            "rimandata_at": o.rimandata_at,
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
