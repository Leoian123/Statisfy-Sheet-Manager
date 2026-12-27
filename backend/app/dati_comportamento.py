"""Il dato di un comportamento di un'abilità passiva (D121): tabella `abilita_dato`. È il solo modulo che la legge e la
scrive.

**Dove sta il dato.** Ciò che determina **cosa fa** un'abilità sta sull'abilità: «Resistenza al Fuoco» e «Resistenza al
Gelo» sono due abilità distinte del catalogo, e si comportano allo stesso modo qualunque fonte le conceda. Ciò che
determina **come arriva** (grado, vincolo, limite di consegne, intensità) sta sulla concessione.

**Il dato è una lista**, per id, con almeno un elemento: una resistenza o una vulnerabilità a uno o più tipi di danno
(vale la derivazione: resistere al Veleno è resistere anche al «Veleno forte»); «Statistica modificata» su una o più
statistiche (una statistica del catalogo, per id, o una derivata, per chiave del vocabolario chiuso di app/rules.py).
Per la resistenza c'è in più il valore esplicito «ogni tipo di danno» (`tipi_danno.OGNI`), che comprende anche i tipi
creati in futuro: si sceglie apposta, non è mai il valore predefinito.

**Il dato è obbligatorio.** Un comportamento che chiede un dato non si salva senza (`valida`). Resta lecita la voce
abbozzata: un'abilità con il solo nome e nessun comportamento. Un comportamento senza il suo dato (una passiva scritta
prima di D121) **non agisce** (`per_motore` non lo dà al motore, `di_stat_mod` non dà righe), e `senza_dato` le elenca.
Al posto della scelta provvisoria 2413 («vale per ogni tipo», «non fa nulla») non c'è nessun comportamento implicito.

**Danno a turno e danno riflesso (D127, D128)** chiedono il tipo del danno che infliggono: **un tipo solo**
(`UN_SOLO`, l'eccezione di D127 a «il dato è una lista»: un danno ha sempre un tipo solo), scelto apposta fra i tipi
di danno, «puro» compreso. Mai «ogni tipo di danno», mai un valore predefinito.

**Immunità (D4, D41)** chiede uno o più status del catalogo, per id: chi possiede l'abilità non li riceve, né i loro
derivati, e non subisce il loro danno (il danno di uno status che infligge un danno suo). La derivazione la decidono
le funzioni di sempre: `status.e_un` per lo status, `tipi_danno.coperto` (D121) per il danno.

**Portata (D192)** chiede una o più abilità del catalogo, per id: le abilità indicate raggiungono chi possiede la
passiva ovunque si trovi, anche quando non è insieme a chi le usa (vale la derivazione: indicare «Invoca» comprende
le sue specializzazioni).

**Provocazione e legame** chiedono chi ha provocato o chi ha creato il legame: è il combattente che ha applicato uno
status, un dato che solo l'istanza di uno status ha. Un'abilità non lo può dire: una passiva con quei comportamenti
non si salva, e il messaggio lo spiega (uno status applicato da un'azione lo descrive).

**Percepire e celare (D354, D372)** chiedono uno o più campi della visione (`models._CAMPI_VISIONE`, "" = il
portatore in sé, cioè ogni suo campo), ognuno con il suo grado (0 nulla … 4 intero): {"campo", "grado"}. Un campo
compare una volta sola. Che cosa ne fa la visione lo dice app/visione.py.

Gli status non passano di qui: tengono i loro dati sull'istanza (D113), come prima.
"""
from __future__ import annotations

from typing import Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, derivate, rules
from . import tipi_danno as TD
from . import anello_commercio
from .models import _CAMPI_VISIONE, _GRADI_VISIONE, Abilita, AbilitaDato, Statistica, Status, Voce, VoceFlag

TIPO_DANNO = "tipo_danno"
STATISTICA = "statistica"
STATUS = "status"
ABILITA = "abilita"  # D192: la portata indica le abilità del catalogo che raggiungono chi la possiede
VISIONE = "visione"  # D372: percepire e celare indicano un campo della visione con il suo grado
GRADI_VISIONE = _GRADI_VISIONE
NOMI_CAMPI_VISIONE = {"": "tutto", "vita": "vita", "risorse": "risorse", "statistiche": "statistiche",
                      "livello": "livello", "difese": "difese", "status": "status", "abilita": "abilità",
                      "legame": "legame del pet", "routine": "routine"}
# Il dato che ogni comportamento chiede. None = un dato che solo l'istanza di uno status ha (chi l'ha applicato).
RICHIESTI: dict[str, str | None] = {"resistenza": TIPO_DANNO, "vulnerabilita": TIPO_DANNO, "stat_mod": STATISTICA,
                                    "tick_danno": TIPO_DANNO, "riflesso": TIPO_DANNO, "immunita": STATUS,
                                    "portata": ABILITA, "percepire": VISIONE, "celare": VISIONE,
                                    "provocazione": None, "legame": None}
# D127: i comportamenti che infliggono un danno chiedono un tipo solo (un danno ha sempre un tipo solo)
UN_SOLO = TD.FLAG_DANNO
# Solo la resistenza ha il valore esplicito «ogni tipo di danno» (D121)
CON_OGNI_TIPO = ("resistenza",)
MAX_ELEMENTI = 30
SOLO_ISTANZA = ("«{nome}» chiede chi ha applicato l'effetto: lo sa solo l'istanza di uno status, applicata da "
                "un'azione. Un'abilità passiva non lo può dire (D121): descrivilo con uno status.")


class DatoNonValido(ValueError):
    pass


def _nome_flag(f: str) -> str:
    return catalogo.FLAGS.get(f, f)


def _tipi(db: Session) -> dict:
    from . import status  # import locale: status usa i servizi che usano questo modulo
    return status.tipi_danno(db)


def _elemento(db: Session, comportamento: str, e, tipi: dict) -> dict:
    """Un elemento della lista, controllato, nella forma delle colonne. In ingresso: {"tipo_danno": riferimento o
    "*"}, {"statistica_id": id}, {"derivata": chiave} oppure {"status_id": id}."""
    tipo = RICHIESTI[comportamento]
    chiavi = 2 if tipo == VISIONE else 1  # D372: il campo e il suo grado
    if not isinstance(e, Mapping) or len([k for k in e if e.get(k) is not None and k != "nome"]) != chiavi:
        raise DatoNonValido(f"«{_nome_flag(comportamento)}»: ogni elemento indica una cosa sola.")
    if tipo == TIPO_DANNO:
        rif = e.get("tipo_danno")
        if not isinstance(rif, str) or not rif:
            raise DatoNonValido(f"«{_nome_flag(comportamento)}» chiede uno o più tipi di danno.")
        if rif == TD.OGNI:
            if comportamento not in CON_OGNI_TIPO:
                raise DatoNonValido(f"«ogni tipo di danno» vale solo per la resistenza, non per "
                                    f"«{_nome_flag(comportamento)}».")
            return {"ogni_tipo": True}
        if rif not in tipi["tipi"]:
            raise DatoNonValido(f"«{rif}» non è un tipo di danno: indicane uno per riferimento (un tipo di sistema o "
                                "`voce:<id>`).")
        sistema, voce = TD.a_colonne(rif)
        return {"tipo_danno_sistema": sistema, "tipo_danno_voce_id": voce}
    if tipo == ABILITA:  # D192: le abilità che raggiungono chi possiede la portata, per id
        aid = e.get("abilita_id")
        if isinstance(aid, bool) or not isinstance(aid, int) or db.get(Abilita, aid) is None:
            raise DatoNonValido(f"«{_nome_flag(comportamento)}» chiede una o più abilità del catalogo, per id.")
        return {"abilita_indicata_id": aid}
    if tipo == VISIONE:  # D372: un campo della visione con il suo grado
        campo, g = e.get("campo"), e.get("grado")
        if not isinstance(campo, str) or campo not in _CAMPI_VISIONE or isinstance(g, bool) or not isinstance(g, int) \
                or not 0 <= g < len(GRADI_VISIONE):
            raise DatoNonValido(f"«{_nome_flag(comportamento)}» chiede uno o più campi della visione ("
                                f"{', '.join(repr(c) for c in _CAMPI_VISIONE)}), ognuno con un grado da 0 a "
                                f"{len(GRADI_VISIONE) - 1}.")
        return {"campo_visione": campo, "grado_visione": g}
    if tipo == STATUS:
        sid = e.get("status_id")
        if isinstance(sid, bool) or not isinstance(sid, int) or db.get(Status, sid) is None:
            raise DatoNonValido(f"«{_nome_flag(comportamento)}» chiede uno o più status del catalogo, per id.")
        return {"status_id": sid}
    sid, der = e.get("statistica_id"), e.get("derivata")
    if sid is not None:
        if isinstance(sid, bool) or not isinstance(sid, int) or db.get(Statistica, sid) is None:
            raise DatoNonValido("La statistica indicata non è nel catalogo.")
        return {"statistica_id": sid}
    if isinstance(der, str) and der in rules.derivate_vocabolario():
        return {"derivata": der}
    raise DatoNonValido(f"«{_nome_flag(comportamento)}» chiede una o più statistiche (del catalogo, per id, o un "
                        "valore derivato).")


def valida(db: Session, flags: Iterable[str], dati: Mapping | None) -> list[dict]:
    """**Il dato dei comportamenti di un'abilità**, controllato: `flags` = i comportamenti che l'abilità avrà,
    `dati` = {comportamento: [elemento, …]}. Ogni comportamento che chiede un dato ne ha almeno uno; nessun dato per
    un comportamento che non c'è o che non ne chiede. Ritorna le righe da scrivere (senza `abilita_id`)."""
    dati = dict(dati or {})
    if not all(isinstance(k, str) for k in dati):
        raise DatoNonValido("Dati: {comportamento: [elemento, …]}.")
    flags = list(flags or ())
    tipi = None
    righe: list[dict] = []
    for f in flags:
        if f not in RICHIESTI:
            continue
        if RICHIESTI[f] is None:
            raise DatoNonValido(SOLO_ISTANZA.format(nome=_nome_flag(f)))
        lista = dati.get(f)
        if not isinstance(lista, (list, tuple)) or not lista:
            cosa = ("il tipo del danno che infligge" if f in UN_SOLO else "uno o più tipi di danno") \
                if RICHIESTI[f] == TIPO_DANNO else "uno o più status" if RICHIESTI[f] == STATUS \
                else "una o più abilità" if RICHIESTI[f] == ABILITA \
                else "uno o più campi della visione, con il grado" if RICHIESTI[f] == VISIONE \
                else "una o più statistiche"
            raise DatoNonValido(f"«{_nome_flag(f)}» chiede {cosa}: sceglili insieme al comportamento (D121).")
        if len(lista) > MAX_ELEMENTI:
            raise DatoNonValido(f"«{_nome_flag(f)}»: al più {MAX_ELEMENTI} elementi.")
        tipi = tipi if tipi is not None else _tipi(db)
        visti = []
        for e in lista:
            col = _elemento(db, f, e, tipi)
            if col not in visti:
                visti.append(col)
        if RICHIESTI[f] == VISIONE and len({c["campo_visione"] for c in visti}) < len(visti):
            raise DatoNonValido(f"«{_nome_flag(f)}»: ogni campo della visione una volta sola, con un grado solo.")
        if f in UN_SOLO and len(visti) > 1:
            raise DatoNonValido(f"«{_nome_flag(f)}» chiede un tipo di danno solo: un danno ha sempre un tipo solo "
                                "(D127).")
        if any(c.get("ogni_tipo") for c in visti) and len(visti) > 1:
            raise DatoNonValido("«Ogni tipo di danno» comprende già tutti i tipi: non va insieme ad altri.")
        righe += [{"comportamento": f, **c} for c in visti]
    for f in dati:
        if f not in flags:
            raise DatoNonValido(f"Un dato per «{_nome_flag(f)}», che l'abilità non ha fra i suoi comportamenti.")
        if f not in RICHIESTI:
            raise DatoNonValido(f"«{_nome_flag(f)}» non chiede un dato.")
    return righe


def imposta(db: Session, abilita_id: int, righe: Iterable[Mapping]) -> None:
    """Il dato dei comportamenti dell'abilità diventa esattamente `righe` (già controllate da `valida`)."""
    for r in list(db.scalars(select(AbilitaDato).where(AbilitaDato.abilita_id == abilita_id))):
        db.delete(r)
    db.flush()
    for r in righe:
        db.add(AbilitaDato(abilita_id=abilita_id, comportamento=r["comportamento"],
                           ogni_tipo=bool(r.get("ogni_tipo")), tipo_danno_sistema=r.get("tipo_danno_sistema"),
                           tipo_danno_voce_id=r.get("tipo_danno_voce_id"), statistica_id=r.get("statistica_id"),
                           derivata_id=derivate.id_di(db, r.get("derivata")), status_id=r.get("status_id"),
                           abilita_indicata_id=r.get("abilita_indicata_id"), campo_visione=r.get("campo_visione"),
                           grado_visione=r.get("grado_visione")))
    db.flush()


def toccano(oggetti: Iterable, comportamento: str) -> bool:
    """Fra gli oggetti di una sessione (nuovi, cambiati o tolti) c'è il dato di quel comportamento, o il suo flag su una
    voce? Lo chiede chi osserva i cambiamenti del catalogo (D203: un'immunità che comincia a valere)."""
    return any((isinstance(o, AbilitaDato) and o.comportamento == comportamento)
               or (isinstance(o, VoceFlag) and o.flag == comportamento) for o in oggetti)


def _uscita(r: AbilitaDato) -> dict:
    """Un elemento come lo legge chi lo usa: `tipo_danno` (riferimento o `*`), oppure `statistica_id` / `derivata`."""
    if r.ogni_tipo:
        return {"tipo_danno": TD.OGNI}
    rif = TD.da_colonne(r.tipo_danno_sistema, r.tipo_danno_voce_id)
    if rif is not None:
        return {"tipo_danno": rif}
    if r.statistica_id is not None:
        return {"statistica_id": r.statistica_id}
    if r.status_id is not None:
        return {"status_id": r.status_id}
    if r.abilita_indicata_id is not None:
        return {"abilita_id": r.abilita_indicata_id}
    if r.campo_visione is not None:
        return {"campo": r.campo_visione, "grado": r.grado_visione}
    return {"derivata": r.derivata}


def di(db: Session, abilita_ids: Iterable[int] | None = None) -> dict[int, dict[str, list[dict]]]:
    """{id dell'abilità: {comportamento: [elemento, …]}} (`_uscita`). Chi non ha dati non compare."""
    q = select(AbilitaDato).order_by(AbilitaDato.abilita_id, AbilitaDato.id)
    if abilita_ids is not None:
        ids = sorted({i for i in abilita_ids if i is not None})
        if not ids:
            return {}
        q = q.where(AbilitaDato.abilita_id.in_(ids))
    out: dict[int, dict[str, list[dict]]] = {}
    for r in db.scalars(q):
        out.setdefault(r.abilita_id, {}).setdefault(r.comportamento, []).append(_uscita(r))
    return out


def con_nomi(dati: Mapping[str, list], tipi: Mapping, statistiche: Mapping[int, str],
             status_nomi: Mapping[int, str] | None = None,
             abilita_nomi: Mapping[int, str] | None = None) -> dict[str, list[dict]]:
    """Gli elementi con il nome da mostrare (`nome`), per l'editor."""
    def nome(e):
        if "tipo_danno" in e:
            return "ogni tipo di danno" if e["tipo_danno"] == TD.OGNI else TD.nome(tipi, e["tipo_danno"])
        if e.get("status_id") is not None:
            return (status_nomi or {}).get(e["status_id"], f"status {e['status_id']}")
        if e.get("abilita_id") is not None:
            return (abilita_nomi or {}).get(e["abilita_id"], f"abilità {e['abilita_id']}")
        if "campo" in e:
            return f"{NOMI_CAMPI_VISIONE.get(e['campo'], e['campo'])} · {GRADI_VISIONE[int(e['grado'])]}"
        if e.get("statistica_id") is not None:
            return statistiche.get(e["statistica_id"], f"statistica {e['statistica_id']}")
        return (rules.derivate_vocabolario().get(e.get("derivata")) or {}).get("label") or str(e.get("derivata"))
    return {f: [{**e, "nome": nome(e)} for e in lista] for f, lista in dati.items()}


def attivi(flags: Iterable[str], dati: Mapping[str, list]) -> list[str]:
    """I comportamenti che agiscono davvero: quelli che non chiedono un dato, e quelli che lo chiedono e lo hanno
    (D121: senza il dato un comportamento non agisce)."""
    return [f for f in flags if f not in RICHIESTI or (RICHIESTI[f] is not None and dati.get(f))]


def per_motore(dati: Mapping[str, list]) -> dict[str, list]:
    """Il dato nella forma che il motore legge (engine.py, `come_status`): {comportamento: [riferimento del tipo di
    danno o `*`]} per resistenza e vulnerabilità; {comportamento: [{statistica_id} o {derivata}]} per le statistiche."""
    out: dict[str, list] = {}
    for f, lista in dati.items():
        if RICHIESTI.get(f) == TIPO_DANNO:
            out[f] = [e["tipo_danno"] for e in lista if e.get("tipo_danno")]
        elif RICHIESTI.get(f) == STATUS:  # D4, D41: l'immunità, gli status per id
            out[f] = [int(e["status_id"]) for e in lista if e.get("status_id") is not None]
        elif RICHIESTI.get(f) == ABILITA:  # D192: la portata, le abilità per id
            out[f] = [int(e["abilita_id"]) for e in lista if e.get("abilita_id") is not None]
        else:
            out[f] = [dict(e) for e in lista]
    return out


def senza_dato(db: Session) -> list[dict]:
    """**L'elenco per l'autore** (D121, «Migrazione»): le abilità con un comportamento che chiede un dato e non ce l'ha.
    [{id, nome, comportamento}]. Non si completano: non agiscono finché il Master non sceglie il dato."""
    righe = db.execute(select(Voce.id, Voce.nome, VoceFlag.flag).join(VoceFlag, VoceFlag.voce_id == Voce.id)
                       .join(Abilita, Abilita.voce_id == Voce.id).where(VoceFlag.flag.in_(list(RICHIESTI)))
                       .order_by(Voce.id, VoceFlag.flag)).all()
    con = set(db.execute(select(AbilitaDato.abilita_id, AbilitaDato.comportamento)).all())
    return [{"id": i, "nome": n, "comportamento": f} for i, n, f in righe if (i, f) not in con]


def abilita_su(db: Session, derivata: str) -> set[int]:
    """Le abilità che indicano quella derivata fra i loro dati, per id."""
    did = derivate.id_di(db, derivata)
    return set(db.scalars(select(AbilitaDato.abilita_id).where(AbilitaDato.derivata_id == did))) if did is not None else set()


# D611: i legami che app/anello_commercio.py segue
anello_commercio.registra(anello_commercio.FLAG_MODIFICA, lambda db: [
    (r.abilita_id, r.statistica_id, r.derivata) for r in db.scalars(
        select(AbilitaDato).where(AbilitaDato.comportamento == anello_commercio.FLAG_MODIFICA))])
