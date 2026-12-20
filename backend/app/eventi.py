"""**Gli eventi del calendario** (D383; studio del calendario, passo 3). Un evento è un innesco con l'azione «evento»
(app/inneschi.py): un testo, quando (una volta o ogni tanto), una durata facoltativa; di un PG, di
un'organizzazione o **del mondo** (senza proprietario). Quando l'orologio ci passa sopra non succede niente: è solo
una voce del calendario (genere «evento»), salvo che il Master chieda di essere avvisato (`avvisa`: allora scattato è
un avviso, e registrato va nella storia dei regni se è di un'organizzazione). Chi lo sa lo dice la visione (D382): il
PG i suoi eventi, tutti quelli pubblici (`pubblico`), il resto finché il Master non lo rivela.

- **Il Master** crea e cambia gli eventi da `/api/inneschi` (azione «evento», proprietario anche `{tipo: mondo}`).
- **Il giocatore** scrive gli eventi personali dei suoi PG (`crea_personale`, `modifica_personale`,
  `elimina_personale`): eventi del PG, che non avvisano il Master.
- **La richiesta di un evento** (`proponi`, decisione «evento», D13): il giocatore propone un evento del mondo; se il
  Master lo accetta nasce del mondo e il PG che l'ha proposto lo sa (`_esegui_proposta`).

**Un evento che dura concede** (D385; studio del calendario, passo 5, C9). Un ciclo (la luna piena, la notte, le
stagioni magiche, un'eclissi) è un evento che ricorre e dura. **Mentre dura** l'evento è una fonte di concessioni
(app/concessioni.py, tipo di fonte `evento`, colonna `concessione.innesco_id`): concede ciò che il Master gli scrive
(uno status, un'abilità), sempre vincolato, a chi dice il suo proprietario: del mondo **tutti** i PG e i PNG, di
un'organizzazione **i suoi membri**, di un PG **lui** (gli esemplari di creature non ricevono concessioni: il motore
delle concessioni conosce PG e PNG). Nessuna riga si scrive quando l'orologio si muove: chi detiene la fonte si
calcola dall'ora della campagna (`dura_a`), nei due versi; gli status concessi si leggono da sé, le abilità hanno
un'istanza che la reazione all'orologio riallinea quando un evento comincia o smette di durare (`_all_orologio`), e
così fanno il cambio e la rimozione dell'evento (`inneschi.modifica`, `inneschi.elimina`) e un membro che entra o esce
da un'organizzazione (`membri_cambiati`).
Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from sqlalchemy import select

from . import accesso, decisioni
from . import concessioni as CN
from . import inneschi as IN
from . import portatore as PT
from .mech import CD_SECONDI
from .models import Character, CreaturaIstanza, Innesco, Npc, Regno, Ticket, User

AZIONE = "evento"
TIPO_DECISIONE = "evento"
DURATA_MAX = 100 * CD_SECONDI["anni"]  # cento anni di gioco


# ---------------------------------------------------------------- l'azione «evento»

def _valida(db: Session, i: Innesco) -> None:
    if i.durata_s is not None and i.durata_s > DURATA_MAX:
        raise IN.InnescoNonValido("Un evento dura al massimo cento anni di gioco.")


def _avviso(db: Session, i: Innesco, n: int) -> str:
    pt, pid = IN.proprietario(i)
    return f"{IN.nome_entita(db, pt, pid)}: {i.testo or 'un evento'}{IN.volte(n)}."


def _registra(db: Session, i: Innesco, n: int, nota: str) -> dict:
    """Registrato (solo se avvisa), va nella storia dei regni se è di un'organizzazione (D301), come un avviso."""
    if i.regno_id is not None or i.vassallaggio_id is not None:
        from . import regni  # import locale: i regni usano gli inneschi
        regni.storia_innesco(db, i, n, nota, None)
    return {}


def _extra(db: Session, i: Innesco, n: int) -> dict:
    """D385: ciò che l'evento concede mentre dura, nella risposta dell'innesco."""
    return {"concessioni": CN.di_esterna(db, fonte(db, i)), "dura": dura_a(i, IN._adesso(db))}


def _chi_tocca(db: Session, i: Innesco) -> list:
    return toccati(db, i) if i.id in CN.esterne_che_concedono(db, TIPO_FONTE) else []


IN.nuova_azione(IN.Azione(AZIONE, ("mondo", "organizzazione", "pg"), ("durata_s",), _valida, _avviso, _registra,
                          _extra, avvisa=False, genere="evento", chi_tocca=_chi_tocca))


# ---------------------------------------------------------------- l'evento come fonte (D385)

TIPO_FONTE = "evento"


def dura_a(i: Innesco, ora: int) -> bool:
    """**L'evento dura all'ora `ora`?** Una volta comincia a `prossima_ora` (le ricorrenze ogni `ogni_s`) e dura
    `durata_s`; senza durata non dura mai (è un istante). Le ricorrenze sono quelle del calendario, da `prossima_ora`
    in avanti; per un evento che avvisa anche quella appena prima (registrarlo sposta `prossima_ora` oltre adesso, ma
    la volta registrata dura ancora). Un evento fermo non dura, tranne uno che non ricorre e avvisa: registrato si
    ferma, ma la sua volta dura ancora."""
    d = i.durata_s or 0
    if d <= 0:
        return False
    p = int(i.prossima_ora)
    if not i.ogni_s:
        return (bool(i.attivo) or bool(i.avvisa)) and p <= ora < p + d
    if not i.attivo:
        return False
    k = (int(ora) - p) // int(i.ogni_s)
    if k < (-1 if i.avvisa else 0):
        return False
    return ora < p + k * int(i.ogni_s) + d


def _eventi_che_concedono(db: Session) -> list[Innesco]:
    ids = CN.esterne_che_concedono(db, TIPO_FONTE)
    if not ids:  # quasi sempre: nessun evento concede nulla
        return []
    return list(db.scalars(select(Innesco).where(Innesco.id.in_(ids), Innesco.azione == AZIONE).order_by(Innesco.id)))


def _del_mondo(i: Innesco) -> bool:
    return i.pg_id is None and i.regno_id is None and i.vassallaggio_id is None


def estende_ai_pet(db: Session, pg) -> bool:
    """**Il PG estende ai suoi pet ciò che gli eventi gli concedono?** (D386) Sì se possiede un'abilità passiva con il
    comportamento «estende ai pet», da qualunque fonte (D112), senza condizione d'uso (vale solo durante un'azione)."""
    from . import abilita as AB, catalogo, pg_abilita as PA  # import locale: si leggono solo qui
    if not isinstance(pg, Character) or pg.id is None:
        return False
    flags = catalogo.flag_di(db, {r.abilita_id for r in PA._righe(db, pg)})
    return any(catalogo.ESTENDE_AI_PET in f and AB.per_id(db, a) is not None and AB.per_id(db, a).vale_usando_id is None
               for a, f in flags.items())


def _pet(db: Session, pg) -> list:
    """I pet vivi del PG che sono con lui (non affidati a una stalla, D376), se estende loro gli eventi (D386)."""
    from . import famigli  # import locale: i famigli usano molti moduli
    if not estende_ai_pet(db, pg):
        return []
    return [e for e in famigli.con_padrone(db, pg) if e.viva]


def _con_pet(db: Session, chi: list) -> list:
    """Loro e i pet a cui i PG fra loro estendono gli eventi, una volta sola (un pet può essere membro in proprio)."""
    pet = [e for x in chi if isinstance(x, Character) for e in _pet(db, x)]
    return list(dict.fromkeys([*chi, *pet]))


def _tocca(db: Session, i: Innesco, p) -> bool:
    """L'evento tocca il portatore? Del mondo tutti (anche gli esemplari vivi, D386); di un'organizzazione i suoi
    membri; di un PG lui. Un pet vivo e con il padrone è toccato da ciò che tocca il padrone, se il padrone ha la
    passiva che lo estende (D386)."""
    if isinstance(p, CreaturaIstanza):
        if not p.viva:
            return False
        if _del_mondo(i):
            return True
        from . import famigli  # import locale: i famigli usano molti moduli
        pid = famigli.padrone_id(db, p)
        pg = db.get(Character, pid) if pid is not None and p.stalla_id is None else None
        return pg is not None and _tocca(db, i, pg) and estende_ai_pet(db, pg)
    if i.pg_id is not None:
        return isinstance(p, Character) and p.id == i.pg_id
    if i.regno_id is not None:
        from . import organizzazioni as OR  # import locale: le organizzazioni usano molti moduli
        chi = PT.tutte(p) if isinstance(p, Npc) else [p]  # D590: anche con un'altra personalità
        return any(o.voce_id == i.regno_id for x in chi for o in OR.di(db, x, archiviate=False))
    return i.vassallaggio_id is None


def _detenute(db: Session, p) -> list[dict]:
    """Gli eventi che il portatore detiene adesso come fonti: quelli che lo toccano e durano adesso."""
    if not isinstance(p, (Character, Npc, CreaturaIstanza)) or p.id is None:
        return []
    eventi = _eventi_che_concedono(db)
    if not eventi:
        return []
    adesso = IN._adesso(db)
    return [{"voce_id": None, "esterna": ("innesco_id", i.id), "tipo": TIPO_FONTE, "nome": i.testo or "un evento",
             "acquisito_at": ""} for i in eventi if dura_a(i, adesso) and _tocca(db, i, p)]


def toccati(db: Session, i: Innesco) -> list:
    """Chi l'evento tocca, che duri o no: di un PG lui, di un'organizzazione i membri (PG e PNG), del mondo tutti, con
    gli esemplari vivi (D386). Di un PG o di un'organizzazione anche i pet con il padrone, se lui li estende (D386)."""
    if i.pg_id is not None:
        pg = db.get(Character, i.pg_id)
        base = [pg] if pg is not None else []
    elif i.regno_id is not None:
        from . import organizzazioni as OR  # import locale: le organizzazioni usano molti moduli
        r = db.get(Regno, i.regno_id)
        base = list(dict.fromkeys(PT.corpo(p) for p in OR.membri(db, r))) if r is not None else []
    else:
        return (list(db.scalars(select(Character).order_by(Character.id)))
                + list(db.scalars(select(Npc).where(Npc.corpo_id.is_(None)).order_by(Npc.id)))
                + list(db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.viva.is_(True))
                                  .order_by(CreaturaIstanza.id))))
    return _con_pet(db, base)


def detentori(db: Session, iid: int) -> list:
    """Per chi le concessioni dell'evento valgono adesso (vuoto se non dura)."""
    i = db.get(Innesco, iid)
    if i is None or i.azione != AZIONE or not dura_a(i, IN._adesso(db)):
        return []
    return toccati(db, i)


def _nome_fonte(db: Session, iid: int) -> str:
    i = db.get(Innesco, iid)
    return (i.testo or "un evento") if i is not None else "un evento"


CN.registra_fonte(TIPO_FONTE, _detenute, detentori, colonna="innesco_id", nome=_nome_fonte, solo_vincolate=True,
                  vincolata_proposta=True)


def fonte(db: Session, i: Innesco) -> CN.FonteEsterna:
    return CN.fonte_esterna(db, TIPO_FONTE, i.id)


class ConcessioniIn(BaseModel):
    """Ciò che un evento concede mentre dura (D385): le righe come per ogni fonte (`concessioni`, l'elenco intero) e/o
    dei bonus da cui nascono le passive (`bonus`). Sempre vincolate."""
    model_config = ConfigDict(extra="forbid")
    concessioni: list[CN.RigaIn] | None = Field(None, max_length=CN.MAX_RIGHE)
    bonus: list[CN.BonusIn] | None = Field(None, max_length=CN.MAX_BONUS)


def imposta_concessioni(db: Session, iid, dati: ConcessioniIn, applicata_da: int | None = None) -> list[str]:
    """**Ciò che l'evento concede mentre dura** (D385), con il meccanismo di ogni fonte: chi lo detiene adesso le
    riceve subito. Ritorna le note."""
    i = IN.innesco(db, iid)
    if i.azione != AZIONE:
        raise IN.InnescoNonValido("Concede solo un evento.")
    f = fonte(db, i)
    note: list[str] = []
    try:
        if dati.concessioni is not None:
            note += CN.imposta(db, f, CN.righe_di(dati.concessioni), applicata_da=applicata_da)
        if dati.bonus:
            note += CN.aggiungi_bonus(db, f, CN.bonus_di(dati.bonus), creata_da=applicata_da)
    except CN.ConcessioneNonValida as e:
        raise IN.InnescoNonValido(str(e)) from None
    return note


def _all_orologio(db: Session, ora: int, prima: int) -> None:
    """**L'orologio si è mosso** (D385, nei due versi): un evento che concede e comincia o smette di durare riallinea
    chi tocca (le abilità concesse hanno un'istanza; gli status si leggono da sé)."""
    for i in _eventi_che_concedono(db):
        if dura_a(i, ora) != dura_a(i, prima):
            IN._riallinea(db, toccati(db, i))


def membri_cambiati(db: Session, chi: list) -> None:
    """Questi portatori sono entrati in un'organizzazione o ne sono usciti: ciò che gli eventi delle organizzazioni
    concedono comincia o smette di valere per loro (e per i loro pet, se lo estendono: D386)."""
    if chi and any(i.regno_id is not None for i in _eventi_che_concedono(db)):
        IN._riallinea(db, _con_pet(db, list(dict.fromkeys(PT.corpo(p) for p in chi))))


def esemplare_cambiato(db: Session, e) -> None:
    """**L'esemplare è nato, è morto o tornato in vita, è stato legato, sciolto, affidato o reclamato** (D386): ciò che
    gli eventi concedono comincia o smette di valere per lui."""
    if isinstance(e, CreaturaIstanza) and e.id is not None and _eventi_che_concedono(db):
        IN._riallinea(db, [e])


def _seguaci(db: Session, p) -> list:
    """Dopo che le abilità di un PG si sono riallineate (`concessioni.allinea`): i suoi pet, se qualche evento concede
    qualcosa (la passiva che li estende può essere appena arrivata o andata via, D386)."""
    from . import famigli  # import locale: i famigli usano molti moduli
    if not isinstance(p, Character) or not _eventi_che_concedono(db):
        return []
    return [e for e in famigli.con_padrone(db, p) if e.viva]


CN.registra_seguaci(_seguaci)


def _abilita_cambiate(db: Session, p, ids: set[int]) -> None:
    """Il Master ha dato o tolto a mano abilità a un PG: se fra loro c'è una passiva «estende ai pet», i suoi pet
    ricevono o perdono ciò che gli eventi gli concedono (D386)."""
    from . import catalogo, famigli  # import locale: si leggono solo qui
    if not isinstance(p, Character) or not ids or not _eventi_che_concedono(db):
        return
    if any(catalogo.ESTENDE_AI_PET in f for f in catalogo.flag_di(db, ids).values()):
        IN._riallinea(db, [e for e in famigli.con_padrone(db, p) if e.viva])


def _registra_abilita() -> None:
    from . import pg_abilita as PA  # import locale: pg_abilita usa molti moduli
    PA.quando_cambiano(_abilita_cambiate)


_registra_abilita()


def _registra_tempo() -> None:
    from . import tempo
    if not any(n == "eventi" for n, _ in tempo.OROLOGIO):
        tempo.registra_orologio("eventi", _all_orologio, prima=True)


_registra_tempo()


# ---------------------------------------------------------------- gli eventi personali del giocatore

class NonPermesso(Exception):
    """Il PG o l'evento non è di chi chiede (404)."""


def crea_personale(db: Session, pg: Character, *, testo: str, prossima_ora=None, tra_s=None, ogni_s=None,
                   durata_s=None) -> Innesco:
    """Un evento personale del PG: suo, non avvisa il Master, non pubblico."""
    if not " ".join(str(testo or "").split()):
        raise IN.InnescoNonValido("Un evento ha un testo.")
    return IN.crea(db, azione=AZIONE, proprietario={"tipo": "pg", "id": pg.id}, testo=testo, prossima_ora=prossima_ora,
                   tra_s=tra_s, ogni_s=ogni_s, durata_s=durata_s, avvisa=False, pubblico=False)


def personale(db: Session, user: User, iid) -> Innesco:
    """Un evento di un PG di chi chiede (il Master: di un PG qualunque); altrimenti `NonPermesso`."""
    i = accesso.per_id(db, Innesco, iid)
    pg = db.get(Character, i.pg_id) if i is not None and i.pg_id is not None else None
    if i is None or i.azione != AZIONE or pg is None or not accesso.vede(user, pg):
        raise NonPermesso()
    return i


def modifica_personale(db: Session, user: User, iid, **campi) -> Innesco:
    """Il testo, quando, ogni quanto, quanto dura (i campi inviati). Chi lo possiede, se avvisa e se è pubblico no."""
    i = personale(db, user, iid)
    if "testo" in campi and not " ".join(str(campi["testo"] or "").split()):
        raise IN.InnescoNonValido("Un evento ha un testo.")
    ammessi = {k: v for k, v in campi.items() if k in ("testo", "prossima_ora", "ogni_s", "durata_s")}
    return IN.modifica(db, i.id, **ammessi)


def elimina_personale(db: Session, user: User, iid) -> None:
    IN.elimina(db, personale(db, user, iid).id)


def miei(db: Session, user: User) -> list[Innesco]:
    """Gli eventi dei PG di chi chiede."""
    ids = {c.id for c in accesso.suoi_pg(db, user)}
    return [i for i in IN.elenco(db, azione=AZIONE) if i.pg_id in ids]


# ---------------------------------------------------------------- la richiesta di un evento del mondo (D13, D383)

class ContenutoEvento(BaseModel):
    """L'evento del mondo che un giocatore propone con un suo PG: il testo, quando (un'ora dell'orologio), ogni quanto,
    quanto dura, se è pubblico. Il Master lo accetta (anche ritoccato) o lo rifiuta."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    testo: str = Field(min_length=1, max_length=IN.TESTO_MAX)
    prossima_ora: int = Field(ge=0)
    ogni_s: int | None = Field(None, ge=1)
    durata_s: int | None = Field(None, ge=1, le=DURATA_MAX)
    pubblico: bool = False


def proponi(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    """Una richiesta di decisione «evento». `contenuto` può dire `tra_s` invece di `prossima_ora`: fra quanti secondi
    da adesso (si fissa qui, non quando il Master decide)."""
    contenuto = dict(contenuto)
    tra = contenuto.pop("tra_s", None)
    if contenuto.get("prossima_ora") is None:
        if tra is None:
            raise decisioni.DecisioneNonValida("Quando: un'ora dell'orologio o fra quanti secondi.")
        if isinstance(tra, bool) or not isinstance(tra, int) or tra < 0:
            raise decisioni.DecisioneNonValida("Fra quanti secondi: un intero non negativo.")
        contenuto["prossima_ora"] = IN._adesso(db) + tra
    try:
        c = ContenutoEvento.model_validate(contenuto)
    except ValidationError as e:
        dove = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'contenuto'}: {x['msg']}" for x in e.errors()[:5])
        raise decisioni.DecisioneNonValida(f"Contenuto non valido: {dove}.") from None
    pg = db.get(Character, c.pg_id)
    if pg is None or not accesso.vede(user, pg):
        raise NonPermesso()
    testo_evento = " ".join(c.testo.split())
    if not testo_evento:
        raise decisioni.DecisioneNonValida("Un evento ha un testo.")
    from . import calendari
    quando = calendari.leggi(db, c.prossima_ora)["testo"]
    testo = (f"{pg.name} propone un evento del mondo: «{testo_evento}», {quando}."
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nSe accetti l'evento nasce del mondo e " + pg.name + " lo sa"
             + (" (pubblico: lo sanno tutti)." if c.pubblico else "; gli altri finché non lo riveli."))
    return decisioni.proponi(db, TIPO_DECISIONE, {**c.model_dump(mode="json"), "testo": testo_evento},
                             autore_tipo="master" if user.role == "master" else "giocatore", autore_id=user.id,
                             titolo=f"Evento: {testo_evento} ({pg.name})", testo=testo[:5000], char_id=pg.id,
                             destinatario_id=pg.owner_id if user.role == "master" else None)


def _esegui_proposta(db: Session, _tk: Ticket, c: ContenutoEvento) -> dict:
    from . import visione as V  # import locale: la visione legge gli inneschi
    try:
        i = IN.crea(db, azione=AZIONE, proprietario={"tipo": IN.MONDO}, testo=c.testo, prossima_ora=c.prossima_ora,
                    ogni_s=c.ogni_s, durata_s=c.durata_s, pubblico=c.pubblico, avvisa=False)
    except IN.InnescoNonValido as e:
        raise decisioni.DecisioneNonValida(str(e)) from None
    pg = db.get(Character, c.pg_id)
    if pg is not None:
        V.rivela(db, pg, i, "", V.ESATTO, nota="Ha proposto l'evento (D383).")
    return {"innesco_id": i.id, "testo": i.testo, "pg_id": c.pg_id}


decisioni.registra(TIPO_DECISIONE, ContenutoEvento, _esegui_proposta)
