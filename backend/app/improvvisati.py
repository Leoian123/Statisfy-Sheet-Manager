"""**Gli incantesimi improvvisati** (D401–D405, revisione 0099): usare senza una definizione, fondere ciò che si
conosce, imitare ciò che si è visto, consolidare dopo.

Il canone (statisfy/Magic.txt, «Improvvisare e consolidare»): un incantesimo improvvisato si compone sul momento e
non diventa una skill; si consolida scrivendolo in uno slot del grimorio (subito) o con la pratica (Grado I, 1%).

- **La definizione in linea** (`Definizione`, D401): nome, descrizione, sfere per id, livello richiesto (lo giudica
  il Master), meccanica (lo stesso schema di ogni abilità, `mech.Mech`, canonica: `abilita.mech_da_nomi`), e da dove
  viene (`fonti`: gli incantesimi conosciuti fusi, D402; `visti`: ciò che si è visto e si imita, D403). Il costo in
  Mana, se la meccanica non ne porta uno, è quello delle regole al livello richiesto (`rules.spell_cost`, come la
  Forgia): il motore lo paga sul grado (D395). Il lancio passa dalle stesse funzioni di ogni lancio: il paradigma delle
  sfere (`uso.paradigma_improvvisato`), il motore (scarto, costo sul grado, backlash, tetto dell'effetto, visione) e
  lo storico (`uso.registra_improvvisato`): **nessuna abilità nasce**.
- **La fusione** (D402, `bozza`): da due o più incantesimi che il PG conosce (e dai suoi visti) nasce la bozza di una
  definizione con l'unione delle sfere e degli effetti; il livello lo conferma o lo decide il Master. La bozza si usa
  come improvvisato o si propone come incantesimo permanente (`proponi`).
- **Il visto** (D403, `registra_lancio`): chi vede lanciare un incantesimo ne tiene ciò che ha potuto vedere — gli
  effetti, e solo le sfere che riconosce (quelle che ha studiato); chi lancia deve esistere per lui (visione D354).
  Imitare è una bozza che parte da un visto: le sfere che il PG non conosce entrano al grado 0 (overcast).
- **Consolidare** (D404): un uso improvvisato diventa permanente con la pratica (una richiesta `incantesimo` con
  `uso_id`: Grado I, 1%, come oggi) oppure subito, scrivendolo in uno **slot libero di un grimorio** (`scrivi`): gli
  slot sono un numero della definizione dell'oggetto (`oggetto.slot_incantesimi`), gli slot pieni indicano
  l'incantesimo per id (`slot_grimorio`).
- **Stesso nome, altra idea** (D405): una proposta o una scrittura con il nome di un incantesimo del catalogo ma con
  sfere o effetti diversi crea una variante collegata (`abilita.variante_di_id`), mai una sostituzione
  (`richieste_abilita.diversa`, `nome_variante`).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import forge, rules, visione
from .errors import testo
from . import mech as MECH
from . import pg_abilita as PA
from . import richieste_abilita as RA
from . import sfere as SF
from . import tipi_danno as TD
from . import uso as USO
from .models import (Character, CreaturaIstanza, IncantesimoVisto, Npc, Oggetto, OggettoIstanza, PgAbilita,
                     SlotGrimorio, UsoAbilita, User)

# della meccanica vista restano gli effetti e la loro forma; ciò che non si vede (quanto costa, la ricarica, il
# rischio, gli usi, ciò che serve conoscere) no (D403)
_NON_VISTI = ("costi", "cooldown", "rischio", "usi", "fusione")
MAX_FONTI = 6
# prova «Regole» del 05/12, B7: un visto può non avere sfere riconosciute; la definizione ne chiede almeno una
SCEGLI_UNA_SFERA = ("Scegli almeno una sfera per l'incantesimo: una sfera che il personaggio non ha studiato vale "
                    "grado 0 (overcast).")


class ImprovvisatoNonValido(ValueError):
    """La definizione o la richiesta non va (422)."""


class NonPermesso(ImprovvisatoNonValido):
    """Chi chiede non può farlo (403)."""


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Definizione(BaseModel):
    """**La definizione in linea di un incantesimo improvvisato** (D401). Le sfere per id; la meccanica come ogni
    meccanica (i nomi diventano riferimenti in `valida`); `fonti` (D402) gli incantesimi conosciuti da cui nasce, per
    id; `visti` (D403) i visti da cui nasce, per id."""
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=2, max_length=120)
    descrizione: str = Field("", max_length=4000)
    sfere: list[int] = Field(min_length=1, max_length=20)
    livello_lancio: int = Field(ge=1)  # fino alla regola `magia_livello_massimo` (D410), controllata in `valida`
    mech: dict[str, Any]
    fonti: list[int] = Field(default_factory=list, max_length=MAX_FONTI)
    visti: list[int] = Field(default_factory=list, max_length=MAX_FONTI)


def valida(db: Session, raw: Mapping | None, p=None) -> dict:
    """La definizione **canonica**, pronta per il paradigma e il motore: sfere del catalogo e distinte, meccanica
    valida con almeno un effetto (tipo incantesimo, riferimenti per id), il costo in Mana delle regole al livello
    richiesto se la meccanica non ne ha uno (come la Forgia: ×1,5 se combina più sfere). Con `p`: le fonti sono
    incantesimi che conosce, i visti sono suoi."""
    try:
        d = Definizione.model_validate(dict(raw or {}))
    except ValidationError as ex:
        e = ex.errors()[0]
        if tuple(e.get("loc") or ()) == ("sfere",) and e.get("type") == "too_short":
            raise ImprovvisatoNonValido(SCEGLI_UNA_SFERA) from None  # prova «Regole» del 05/12, B7
        raise ImprovvisatoNonValido(f"Improvvisato: {'.'.join(str(x) for x in e['loc'])}: {testo(e)}.") from None
    if d.livello_lancio > rules.spell_max_level():
        raise ImprovvisatoNonValido(f"Improvvisato: il livello richiesto va da 1 a {rules.spell_max_level()} "
                                    "(la regola «Magia: livello di lancio massimo»).")
    if len(set(d.sfere)) != len(d.sfere):
        raise ImprovvisatoNonValido("Ogni sfera una sola volta.")
    for sid in d.sfere:
        if SF.per_id(db, sid) is None:
            raise ImprovvisatoNonValido("Una sfera dell'incantesimo non è nel catalogo.")
    grezza = {**d.mech, "tipo": "incantesimo"}
    m, errori = MECH.parse(grezza)
    if m is None or errori:
        raise ImprovvisatoNonValido("Meccanica: " + (errori or ["non valida."])[0])
    if not m.effetti:
        raise ImprovvisatoNonValido("Aggiungi almeno un effetto alla meccanica.")
    combo = len(d.sfere) > 1
    # T1 del 05/12: costo e ricarica dalle stesse regole di un incantesimo del catalogo del suo livello (la Forgia),
    # se la meccanica non li scrive. Il tempo di lancio non lo applica nessun lancio, né del catalogo né improvvisato
    # (domanda Q4 della prova)
    finale = forge.mech_final({"mech": grezza}, "incantesimo", rules.spell_cost(d.livello_lancio, combo), "MP",
                              rules.spell_cd(d.livello_lancio))
    try:
        mech = AB.mech_da_nomi(db, finale or grezza, "incantesimo")
    except AB.AbilitaNonValida as ex:
        raise ImprovvisatoNonValido(str(ex)) from None
    if p is not None:
        for aid in d.fonti:
            a = AB.per_id(db, aid)
            if a is None or a.sottotipo != "incantesimo" or PA.conosce(db, p, aid) is None:
                raise ImprovvisatoNonValido(f"{p.name if hasattr(p, 'name') else 'Chi lancia'} non conosce "
                                            f"l'incantesimo da fondere (id {aid}).")
        for vid in d.visti:
            v = db.get(IncantesimoVisto, vid)
            if v is None or not isinstance(p, Character) or v.pg_id != p.id:
                raise ImprovvisatoNonValido(f"Il visto {vid} non è di chi lancia.")
    return {"nome": d.nome.strip(), "descrizione": d.descrizione.strip(), "sfere": list(d.sfere),
            "livello_lancio": d.livello_lancio, "mech": mech, "fonti": list(d.fonti), "visti": list(d.visti)}


def puo_applicare(user: User) -> None:
    """**Il livello richiesto lo giudica il Master** (Magic.txt, D401): applica un improvvisato solo il Master, che
    con quel gesto lo conferma; il giocatore ne vede la stima. Vedi le domande aperte."""
    if user.role != "master":
        raise NonPermesso("Il livello richiesto lo giudica il Master: chiedigli di lanciare l'improvvisato "
                          "(tu ne vedi la stima).")


def prepara(db: Session, p, raw: Mapping, nodi: Iterable[int] | None, chiave: str,
            cb: dict | None = None, *, grado_lancio: int | None = None) -> tuple[dict, dict, dict]:
    """Ciò che serve per lanciare un improvvisato (D401): (la definizione canonica, il paradigma verificato, l'abilità
    come il motore la riceve con la chiave `chiave`). Gli errori di paradigma diventano `ImprovvisatoNonValido`.
    `cb` = il combattente di chi lancia: riceve la ricarica che resta all'idea (T1 del 05/12,
    `uso.ricarica_improvvisata`), così il motore la blocca come quella di ogni abilità."""
    d = valida(db, raw, p)
    try:
        par = USO.paradigma_improvvisato(db, p, d, list(nodi or []), grado_lancio)
        ab = USO.abilita_improvvisata(db, p, d, chiave, par)
    except USO.UsoNonValido as ex:
        raise ImprovvisatoNonValido(str(ex)) from None
    if cb is not None:
        ku, resto, lunga = USO.ricarica_improvvisata(db, p, d)
        if resto > 0:
            cb.setdefault("ricarica_lunga" if lunga else "cooldown", {})[ku] = resto
    return d, par, ab


# ---------------------------------------------------------------- la fusione e l'imitazione (D402, D403)

def _visto_di(db: Session, p, vid: int) -> IncantesimoVisto:
    v = db.get(IncantesimoVisto, vid)
    if v is None or not isinstance(p, Character) or v.pg_id != p.id:
        raise ImprovvisatoNonValido(f"Il visto {vid} non è di questo personaggio.")
    return v


def bozza(db: Session, p, fonti: Iterable[int] = (), visti: Iterable[int] = ()) -> dict:
    """**La bozza di un incantesimo da ciò che il PG conosce e ha visto** (D402, D403): l'unione delle sfere (di un
    visto solo quelle che riconosce) e degli effetti, nell'ordine delle fonti; il resto della meccanica (azione,
    durata, bersagli) viene dalla prima, «colpisce sempre» solo se tutte colpiscono sempre, il rischio è il più alto.
    Costi e ricarica non passano: si rifanno dal livello. **Il livello** proposto è il più alto fra quelli degli
    incantesimi fusi (vuoto se non se ne conosce nessuno): lo conferma o lo decide il Master. Non scrive nulla."""
    fonti, visti = list(dict.fromkeys(fonti)), list(dict.fromkeys(visti))
    if not fonti and not visti:
        raise ImprovvisatoNonValido("Scegli almeno un incantesimo che conosci o uno che hai visto.")
    if len(fonti) + len(visti) > MAX_FONTI:
        raise ImprovvisatoNonValido(f"Al massimo {MAX_FONTI} fonti.")
    tab = AB.tabella(db)
    pezzi: list[dict] = []  # {nome, descrizione, sfere, mech, livello}
    for aid in fonti:
        a = AB.per_id(db, aid)
        if a is None or a.sottotipo != "incantesimo" or PA.conosce(db, p, aid) is None:
            raise ImprovvisatoNonValido(f"{p.name} non conosce l'incantesimo da fondere (id {aid}).")
        pezzi.append({"nome": a.voce.nome, "descrizione": a.voce.descrizione or "",
                      "sfere": [r.sfera_id for r in a.sfere], "mech": dict(a.mech or {}), "livello": a.livello_lancio})
    for vid in visti:
        v = _visto_di(db, p, vid)
        pezzi.append({"nome": v.nome, "descrizione": v.descrizione or "", "sfere": list(v.sfere or []),
                      "mech": dict(v.mech or {}), "livello": None})
    sfere = list(dict.fromkeys(s for x in pezzi for s in x["sfere"]))
    rif_sfere = {TD.rif_voce(s) for x in pezzi for s in x["sfere"]}
    primo = dict(pezzi[0]["mech"])
    effetti = [e for x in pezzi for e in (x["mech"].get("effetti") or [])][:MECH.MAX_EFFECTS]
    etichette = list(dict.fromkeys(t for x in pezzi for t in (x["mech"].get("etichette") or []) if t not in rif_sfere))
    mech = {k: v for k, v in primo.items() if k not in _NON_VISTI}
    mech.update(tipo="incantesimo", effetti=effetti, etichette=etichette[:12],
                tiro_colpire=any(x["mech"].get("tiro_colpire", True) for x in pezzi),
                rischio=max(rules.num(x["mech"].get("rischio")) for x in pezzi))
    livelli = [x["livello"] for x in pezzi if x["livello"]]
    nome = " + ".join(x["nome"] for x in pezzi)[:120] if len(pezzi) > 1 else pezzi[0]["nome"]
    return {"nome": nome, "descrizione": "\n".join(x["descrizione"] for x in pezzi if x["descrizione"])[:4000],
            "sfere": sfere, "livello_lancio": max(livelli) if livelli else None,
            "mech": mech, "mech_nomi": AB.mech_con_nomi(tab, mech, per_id=True), "mech_testo": AB.descrivi(tab, mech),
            "fonti": fonti, "visti": visti, "livello_da_confermare": True,
            # prova «Regole» del 05/12, B7: da un visto senza sfere riconosciute la bozza non ne ha; lo dice
            **({"avviso": SCEGLI_UNA_SFERA} if not sfere else {})}


# ---------------------------------------------------------------- i visti (D403)

def _sfere_riconosciute(db: Session, pg: Character, sfere: Iterable[int]) -> list[int]:
    """Le sfere che il PG riconosce: quelle di cui conosce la conoscenza (le ha studiate, D3)."""
    out = []
    for sid in sfere:
        k = AB.conoscenza_della_sfera(db, sid)
        if k is not None and PA.conosce(db, pg, k.voce_id) is not None:
            out.append(sid)
    return out


def _senza_rif(x: Any, rif: set[str]) -> Any:
    """La parte di meccanica senza i riferimenti in `rif`: una chiave che vale uno di loro si toglie, una lista li perde."""
    if isinstance(x, Mapping):
        return {k: _senza_rif(v, rif) for k, v in x.items() if not (isinstance(v, str) and v in rif)}
    if isinstance(x, list):
        return [_senza_rif(v, rif) for v in x if not (isinstance(v, str) and v in rif)]
    return x


def _mech_vista(mech: Mapping, sfere: Iterable[int], riconosciute: Iterable[int] = ()) -> dict:
    """Ciò che della meccanica si vede: senza costi, ricarica, rischio, usi, fusione; senza le sfere fra le etichette.
    **D440 (l'autore, 05/12, aggiorna D403)**: una sfera che il PG non riconosce resta nascosta anche dove la
    meccanica la tradirebbe, come il tipo di danno di un effetto (la chiave si toglie)."""
    rif = {TD.rif_voce(s) for s in sfere}
    ignote = rif - {TD.rif_voce(s) for s in riconosciute}
    m = {k: v for k, v in dict(mech or {}).items() if k not in _NON_VISTI}
    m["etichette"] = [t for t in m.get("etichette") or [] if t not in rif]
    return _senza_rif(m, ignote) if ignote else m


def registra_lancio(db: Session, state: Mapping, attore: str, ab: Mapping, osservatori: Iterable[str], *,
                    uso_id: int | None = None, scontro_id: int | None = None) -> list[IncantesimoVisto]:
    """**Chi vede lanciare un incantesimo ne tiene ciò che ha visto** (D403): per ogni combattente fra gli
    `osservatori` che è un PG (non chi lancia) e per cui chi lancia esiste (visione, D354: il grado del portatore in
    sé), una riga con il nome, gli effetti visti e le sole sfere che riconosce. Solo gli incantesimi (del catalogo o
    improvvisati). Ritorna le righe nuove."""
    from . import status as ST
    from . import status_istanze as SI
    m = ab.get("mech") or {}
    if m.get("tipo") != "incantesimo":
        return []
    combattenti = state.get("combattenti") or {}
    cb = combattenti.get(attore) or {}
    caster = SI.portatore(db, ST.portatore_di(cb)) if ST.portatore_di(cb) else None
    if ab.get("abilita_id") is not None:
        a = AB.per_id(db, ab["abilita_id"])
        sfere = [r.sfera_id for r in a.sfere] if a is not None else []
    else:
        sfere = list(ab.get("sfere_ids") or [])  # un improvvisato (D401): le sfere della sua definizione
    chi = {"nome": cb.get("nome") or ""}
    if caster is not None:
        chi.update(tipo={Character: "pg", Npc: "npc", CreaturaIstanza: "creatura"}[type(caster)], id=caster.id)
    tab = AB.tabella(db)
    out = []
    for cid in dict.fromkeys(osservatori):
        if cid == attore:
            continue
        oss = combattenti.get(cid) or {}
        if not oss.get("vivo", True) or rules.num(oss.get("hp", 1)) <= 0:
            continue  # D440: chi è a terra non riceve visti
        p = SI.portatore(db, ST.portatore_di(oss)) if ST.portatore_di(oss) else None
        if not isinstance(p, Character) or (caster is not None and caster is p):
            continue
        if caster is not None and type(caster) in (Character, Npc, CreaturaIstanza) \
                and visione.grado(db, p, caster) < visione.ESISTE:
            continue  # per lui chi lancia non esiste: non ha visto nulla
        riconosciute = _sfere_riconosciute(db, p, sfere)
        mech = _mech_vista(m, sfere, riconosciute)
        v = IncantesimoVisto(pg_id=p.id, at=_ora(), scontro_id=scontro_id, uso_id=uso_id,
                             abilita_id=ab.get("abilita_id"), chi=chi, nome=str(ab.get("nome") or "")[:120],
                             descrizione=AB.descrivi(tab, mech) or None, mech=mech, sfere=riconosciute)
        db.add(v)
        out.append(v)
    db.flush()
    return out


def visto_out(db: Session, v: IncantesimoVisto) -> dict:
    return {"id": v.id, "at": v.at, "pg_id": v.pg_id, "scontro_id": v.scontro_id, "uso_id": v.uso_id,
            "abilita_id": v.abilita_id, "chi": v.chi or {}, "nome": v.nome, "descrizione": v.descrizione or "",
            "sfere": [{"id": s, "nome": SF.per_id(db, s).voce.nome if SF.per_id(db, s) else "?"} for s in v.sfere or []]}


def visti_di(db: Session, pg: Character, limite: int = 100) -> list[dict]:
    righe = db.scalars(select(IncantesimoVisto).where(IncantesimoVisto.pg_id == pg.id)
                       .order_by(IncantesimoVisto.id.desc()).limit(max(1, min(500, limite))))
    return [visto_out(db, v) for v in righe]


# ---------------------------------------------------------------- proporre (D402, D403, D404, D405)

def contenuto(db: Session, pg: Character, d: Mapping, *, origine: str = "pratica", uso_id: int | None = None) -> dict:
    """Il contenuto di una richiesta `incantesimo` (app/richieste_abilita.ContenutoIncantesimo) da una definizione
    improvvisata già valida: le sfere per id, il livello, la meccanica con costo e ricarica delle regole (come la
    Forgia), ciò che resta per la libreria della Forgia con l'origine (Pratica), e l'uso da cui nasce."""
    L, combo = int(d["livello_lancio"]), len(d["sfere"]) > 1
    costo, cd = rules.spell_cost(L, combo), rules.spell_cd(L)
    mech = forge.mech_final({"mech": d["mech"]}, "incantesimo", costo, "MP", cd) or d["mech"]
    return {"nome": d["nome"], "descrizione": d.get("descrizione") or "",
            "sfere": [{"sfera_id": s} for s in d["sfere"]], "livello_lancio": L, "mech": mech, "pg_id": pg.id,
            "forgia": {"origine": origine, "combo": combo, "livello": L, "costo": costo,
                       "turni": rules.cast_turns(L, combo), "ricarica": cd},
            **({"uso_id": uso_id} if uso_id is not None else {})}


def _pg_di(db: Session, user: User, pg_id) -> Character:
    pg = db.get(Character, pg_id) if isinstance(pg_id, int) else None
    if pg is None or (user.role != "master" and pg.owner_id != user.id):
        raise NonPermesso("Personaggio non trovato.")
    return pg


def proponi(db: Session, user: User, pg_id: int, raw: Mapping, motivazione: str = ""):
    """**Una definizione improvvisata (una fusione, un'imitazione) proposta come incantesimo permanente** (D402,
    D403): la richiesta `incantesimo` di sempre, con l'origine Pratica. Stesso nome di un incantesimo del catalogo con
    sfere o effetti diversi: accettando nasce una variante collegata (D405)."""
    pg = _pg_di(db, user, pg_id)
    d = valida(db, raw, pg)
    return RA.proponi_incantesimo(db, user, contenuto(db, pg, d), motivazione)


def _uso_improvvisato(db: Session, user: User, uso_id: int) -> tuple[UsoAbilita, Character]:
    u = USO.uso(db, uso_id)
    if u is None or not u.definizione or not USO.e_improvvisato(u):
        raise ImprovvisatoNonValido("Non è un uso improvvisato.")
    pg = db.get(Character, u.pg_id) if u.pg_id is not None else None
    if pg is None:
        raise ImprovvisatoNonValido("Si consolida l'improvvisato di un personaggio giocante.")
    if user.role != "master" and pg.owner_id != user.id:
        raise NonPermesso("Uso non trovato.")
    return u, pg


def consolida_con_pratica(db: Session, user: User, uso_id: int, motivazione: str = ""):
    """**Consolidare con la pratica** (D404): dall'uso improvvisato nasce la proposta dell'incantesimo (Grado I,
    1%, quando il Master accetta), con l'uso citato."""
    u, pg = _uso_improvvisato(db, user, uso_id)
    d = valida(db, u.definizione)
    return RA.proponi_incantesimo(db, user, contenuto(db, pg, d, uso_id=u.id), motivazione)


# ---------------------------------------------------------------- il grimorio (D404)

def _slot_di(o: Oggetto | None) -> int:
    return int(o.slot_incantesimi or 0) if o is not None else 0


def scelte_di(db: Session, p: Character) -> dict:
    """Ciò fra cui il PG sceglie per improvvisare: le sfere del catalogo non archiviate (`studiata` = ne conosce la
    conoscenza: le altre valgono grado 0) e gli incantesimi che conosce, da fondere (D402)."""
    sfere = [{"id": d["id"], "codice": d["key"], "nome": d["name"],
              "studiata": bool(_sfere_riconosciute(db, p, [d["id"]]))}
             for d in SF.definizioni(db) if not d["archiviata"]]
    noti = {}
    for r in db.scalars(select(PgAbilita).where(getattr(PgAbilita, PA.COLONNE_ISTANZA[type(p)]) == p.id)):
        a = AB.per_id(db, r.abilita_id)
        if a is not None and a.sottotipo == "incantesimo" and a.voce_id not in noti:
            noti[a.voce_id] = {"id": a.voce_id, "nome": a.voce.nome, "livello_lancio": a.livello_lancio}
    return {"sfere": sfere, "incantesimi": sorted(noti.values(), key=lambda x: x["nome"].lower())}


def grimori_di(db: Session, p) -> list[dict]:
    """Le copie che il portatore ha di un oggetto con slot per gli incantesimi: [{oggetto_istanza_id, oggetto_id,
    nome, slot, liberi, scritti [{abilita_id, nome, uso_id, scritto_at}]}]."""
    col = getattr(OggettoIstanza, PA.COLONNE_ISTANZA[type(p)])
    out = []
    for ist in db.scalars(select(OggettoIstanza).join(Oggetto, Oggetto.voce_id == OggettoIstanza.oggetto_id)
                          .where(col == p.id, Oggetto.slot_incantesimi.is_not(None)).order_by(OggettoIstanza.id)):
        scritti = list(db.scalars(select(SlotGrimorio).where(SlotGrimorio.oggetto_istanza_id == ist.id)
                                  .order_by(SlotGrimorio.id)))
        n = _slot_di(ist.oggetto)
        out.append({"oggetto_istanza_id": ist.id, "oggetto_id": ist.oggetto_id, "nome": ist.oggetto.voce.nome,
                    "slot": n, "liberi": max(0, n - len(scritti)),
                    "scritti": [{"abilita_id": s.abilita_id,
                                 "nome": (AB.per_id(db, s.abilita_id).voce.nome if AB.per_id(db, s.abilita_id) else ""),
                                 "uso_id": s.uso_id, "scritto_at": s.scritto_at} for s in scritti]})
    return out


def scrivi(db: Session, user: User, uso_id: int, oggetto_istanza_id: int) -> dict:
    """**Consolidare subito, scrivendo in uno slot libero di un grimorio** (D404): l'incantesimo nasce nel catalogo
    dalla definizione dell'uso improvvisato (o vale quello che c'è con lo stesso nome, le stesse sfere e gli stessi
    effetti, D1; con sfere o effetti diversi nasce una variante collegata, D405) e il PG lo impara al Grado I, 1%
    (come la pratica: cambia il quando, non il grado). Lo slot pieno indica l'incantesimo per id. La copia del
    grimorio deve essere del PG che ha improvvisato e avere uno slot libero."""
    u, pg = _uso_improvvisato(db, user, uso_id)
    ist = db.get(OggettoIstanza, oggetto_istanza_id) if isinstance(oggetto_istanza_id, int) else None
    if ist is None or ist.pg_id != pg.id:
        raise ImprovvisatoNonValido(f"{pg.name} non ha questa copia.")
    n = _slot_di(ist.oggetto)
    if n <= 0:
        raise ImprovvisatoNonValido(f"«{ist.oggetto.voce.nome}» non ha slot per gli incantesimi.")
    pieni = db.scalar(select(func.count()).select_from(SlotGrimorio)
                      .where(SlotGrimorio.oggetto_istanza_id == ist.id)) or 0
    if pieni >= n:
        raise ImprovvisatoNonValido(f"«{ist.oggetto.voce.nome}» non ha più slot liberi ({n} su {n} scritti).")
    d = valida(db, u.definizione)
    c = contenuto(db, pg, d, origine="grimorio", uso_id=u.id)
    gia = AB.per_nome(db, "incantesimo", d["nome"])
    variante = gia is not None and RA.diversa(gia, d["sfere"], c["mech"])
    try:
        if gia is not None and not variante:
            a = gia
        else:
            a = AB.crea(db, "incantesimo", RA.nome_variante(db, d["nome"], pg) if variante else d["nome"],
                        descrizione=d["descrizione"], mech=c["mech"], sfere=d["sfere"], livello_lancio=d["livello_lancio"],
                        creata_da=user.id, variante_di_id=gia.voce_id if variante else None)
        if PA.conosce(db, pg, a.voce_id) is not None:
            raise ImprovvisatoNonValido(f"{pg.name} conosce già «{a.voce.nome}».")
        r = PA.dai(db, pg, a.voce_id, pct=RA.PCT_INCANTESIMO)
    except (AB.AbilitaNonValida, PA.IstanzaNonValida) as ex:
        raise ImprovvisatoNonValido(str(ex)) from None
    db.add(SlotGrimorio(oggetto_istanza_id=ist.id, abilita_id=a.voce_id, uso_id=u.id, scritto_at=_ora()))
    db.flush()
    return {"abilita_id": a.voce_id, "nome": a.voce.nome, "istanza_id": r.id, "definizione_creata": a is not gia,
            **({"variante_di_id": gia.voce_id} if variante else {}), "grimorio": oggetto_istanza_id}
