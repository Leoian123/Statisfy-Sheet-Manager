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
  **D446**: la bozza ha le sue parti (`_parti`: sfere, livello, rischio, colpire, azione, durata, ogni gruppo di effetti
  e il suo bersaglio, etichette, interazioni, aggiunte), ciascuna con le opzioni fra le fonti e il valore di partenza
  più favorevole (livello e rischio: il più alto); il giocatore sceglie parte per parte (`scelte`), solo fra i valori
  delle fonti. Le fonti sono al più `fonti_massime`: la regola `fusione_fonti_base` (2) o il flag `fusione_ampia`.
- **Il visto** (D403, `registra_lancio`): chi vede lanciare un incantesimo ne tiene ciò che ha potuto vedere — gli
  effetti, e solo le sfere che riconosce (quelle che ha studiato); chi lancia deve esistere per lui (visione D354).
  Imitare è una bozza che parte da un visto: le sfere che il PG non conosce entrano al grado 0 (overcast).
- **Consolidare** (D404): un uso improvvisato diventa permanente con la pratica (una richiesta `incantesimo` con
  `uso_id`: Grado I, 1%, come oggi) oppure subito, scrivendolo in uno **slot libero di un grimorio** (`scrivi`): gli
  slot sono un numero della definizione dell'oggetto (`oggetto.slot_incantesimi`), gli slot pieni indicano
  l'incantesimo per id (`slot_grimorio`).
  **D447**: scrivere nel grimorio è una richiesta al Master (origine «grimorio», con la copia), come la creazione di
  un incantesimo descritto a parole (`proponi_dal_grimorio`): accettata, lo slot si riempie
  (`richieste_abilita._esegui_incantesimo`). Uno slot è tenuto finché la richiesta è in attesa.
- **Stesso nome, altra idea** (D405): una proposta o una scrittura con il nome di un incantesimo del catalogo ma con
  sfere o effetti diversi crea una variante collegata (`abilita.variante_di_id`), mai una sostituzione
  (`richieste_abilita.diversa`, `nome_variante`).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import portatore as PT
from . import abilita as AB
from . import forge, rules, visione
from .errors import testo
from . import mech as MECH
from . import pg_abilita as PA
from . import richieste_abilita as RA
from . import sfere as SF
from . import status_copia as SC
from . import tipi_danno as TD
from . import uso as USO
from .models import (Character, CreaturaIstanza, IncantesimoVisto, Npc, Oggetto, OggettoIstanza, PgAbilita,
                     SlotGrimorio, UsoAbilita, User)

# della meccanica vista restano gli effetti e la loro forma; ciò che non si vede (quanto costa, la ricarica, il
# rischio, gli usi, ciò che serve conoscere) no (D403)
_NON_VISTI = ("costi", "cooldown", "rischio", "usi", "fusione")
MAX_FONTI = 20  # il tetto tecnico della lunghezza (D446: il limite vero è `fonti_massime`)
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


TUTTE = "tutte"  # D446: il valore di una parte che unisce ciò che hanno tutte le fonti (sfere, etichette, aggiunte)
FONTI_TECNICHE = 20  # solo un tetto tecnico (la lunghezza della richiesta): il limite vero è la regola e la capacità
FLAG_FUSIONE_AMPIA = "fusione_ampia"  # D446: la capacità di fondere più fonti della regola (catalogo.FLAGS)
# D446: l'ordine di «più favorevole» per chi lancia (scelte tecniche 5462–5464): l'azione che costa meno, la forma
# che prende più bersagli, la portata più lunga
_AZIONE_RANGO = {"libera": 0, "bonus": 1, "principale": 2, "reazione": 3}
_FORMA_RANGO = {"singolo": 0, "catena": 1, "casuale": 2, "area": 3, "tutti": 4}
_PORTATA_RANGO = {"mischia": 0, "distanza": 1, "a_vista": 2}
_DURATA_RANGO = {"istantaneo": 0, "canalizzato": 1, "turni": 1, "mantenuto": 2}


def fonti_massime(db: Session, p) -> int:
    """**Quante fonti fonde il portatore** (D446): la regola `fusione_fonti_base` (2), oppure di più con la capacità
    concessa da una fonte (il flag `fusione_ampia` su un'abilità che possiede, come il frazionamento, D437). Il valore
    del flag, se è un numero, dice quante; vuoto vuol dire senza limite (resta il tetto tecnico). Con più abilità che
    lo portano vale la più ampia."""
    from . import catalogo
    from . import regole as RG
    base = max(1, int(RG.valore(db, RG.FUSIONE_FONTI_BASE)))
    ids = {r.abilita_id for r in PA._righe(db, p)} if getattr(p, "id", None) is not None else set()
    flags = catalogo.flag_di(db, ids)
    con = [vid for vid, fl in flags.items() if FLAG_FUSIONE_AMPIA in fl]
    if not con:
        return min(base, FONTI_TECNICHE)
    from .models import VoceFlag
    valori = list(db.scalars(select(VoceFlag.valore).where(VoceFlag.voce_id.in_(con),
                                                            VoceFlag.flag == FLAG_FUSIONE_AMPIA)))
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in valori):
        return FONTI_TECNICHE
    return min(FONTI_TECNICHE, max(base, *(int(v) for v in valori)))


def _num(x) -> float:
    return rules.num(x) if x is not None else 0.0


def _chiave_effetto(e: Mapping) -> str:
    return str(((e or {}).get("azione") or {}).get("op") or "effetto")


def _ampiezza(b: Mapping | None) -> tuple:
    """Quanto un bersaglio arriva lontano: la forma, quanti, il raggio, la portata (D446: il più favorevole)."""
    b = b or {}
    return (_FORMA_RANGO.get(b.get("forma") or "singolo", 0), _num(b.get("n", 1)), _num(b.get("raggio")),
            _PORTATA_RANGO.get(b.get("portata") or "distanza", 1))


def _durata_rango(d: Mapping | None) -> tuple:
    d = d or {}
    return (_DURATA_RANGO.get(d.get("tipo") or "istantaneo", 0), _num(d.get("turni")))


def _testo_bersaglio(b: Mapping | None) -> str:
    b = b or {}
    forma = MECH.SHAPES.get(b.get("forma") or "singolo", b.get("forma") or "")
    lato = MECH.SIDES.get(b.get("lato") or "nemico", b.get("lato") or "")
    n = int(_num(b.get("n", 1)) or 1)
    raggio = _num(b.get("raggio"))
    return (f"{lato} · {forma}" + (f" fino a {n}" if n > 1 else "") + (f" · {rules.fmt_dec(raggio)} m" if raggio else "")
            + f" · {MECH.REACH.get(b.get('portata') or 'distanza', '')}")


def _testo_durata(d: Mapping | None) -> str:
    d = d or {}
    t = MECH.DURATIONS.get(d.get("tipo") or "istantaneo", d.get("tipo") or "")
    n = int(_num(d.get("turni")))
    return t.replace("N ", f"{n} ") if n else t


def _sorgenti(db: Session, p, fonti: list[int], visti: list[int]) -> list[dict]:
    """Le fonti della fusione, nell'ordine: [{indice, tipo, id, nome, descrizione, sfere, mech, livello}]. Le
    fonti sono incantesimi che il PG conosce (con il loro livello), i visti sono suoi (senza livello, D403)."""
    out: list[dict] = []
    for aid in fonti:
        a = AB.per_id(db, aid)
        if a is None or a.sottotipo != "incantesimo" or PA.conosce(db, p, aid) is None:
            raise ImprovvisatoNonValido(f"{p.name} non conosce l'incantesimo da fondere (id {aid}).")
        out.append({"tipo": "fonte", "id": aid, "nome": a.voce.nome, "descrizione": a.voce.descrizione or "",
                    "sfere": [r.sfera_id for r in a.sfere], "mech": dict(a.mech or {}), "livello": a.livello_lancio})
    for vid in visti:
        v = _visto_di(db, p, vid)
        out.append({"tipo": "visto", "id": vid, "nome": v.nome, "descrizione": v.descrizione or "",
                    "sfere": list(v.sfere or []), "mech": dict(v.mech or {}), "livello": None})
    for i, x in enumerate(out):
        x["indice"] = i
    return out


def _parti(db: Session, tab: dict, src: list[dict]) -> list[dict]:
    """**Le parti componibili della fusione** (D446) dallo schema delle meccaniche, ognuna con le sue opzioni (solo
    valori delle fonti) e il suo valore di partenza, il più favorevole: [{chiave, nome, opzioni [{valore, testo}],
    default}]. `valore` è l'indice della fonte, oppure «tutte» dove la parte si unisce (sfere, gli effetti dello
    stesso tipo, etichette, interazioni e aggiunte: l'unione di D402). Il bersaglio di un gruppo di effetti vale per
    tutti gli effetti del gruppo. Livello e rischio partono dal più alto (il massimale, l'autore 05/12)."""
    nomi_sfera = {d["id"]: d["name"] for d in SF.definizioni(db)}
    parti: list[dict] = []

    def parte(chiave, nome, opzioni, default):
        if opzioni:
            parti.append({"chiave": chiave, "nome": nome, "opzioni": opzioni, "default": default})

    def con_tutte(chiave, nome, valori: list[tuple[int, list]], testo):
        piene = [(i, v) for i, v in valori if v]
        if not piene:
            return
        opz = ([{"valore": TUTTE, "testo": "Tutte le fonti: " + testo(list(dict.fromkeys(x for _, v in piene for x in v)))}]
               if len(piene) > 1 else [])
        opz += [{"valore": i, "testo": f"{src[i]['nome']}: {testo(v)}"} for i, v in piene]
        parte(chiave, nome, opz, opz[0]["valore"])

    con_tutte("sfere", "Sfere", [(x["indice"], x["sfere"]) for x in src],
              lambda v: ", ".join(nomi_sfera.get(s, "?") for s in v))
    livelli = [(x["indice"], x["livello"]) for x in src if x["livello"]]
    if livelli:
        parte("livello", "Livello richiesto", [{"valore": i, "testo": f"{src[i]['nome']}: livello {L}"} for i, L in livelli],
              max(livelli, key=lambda t: t[1])[0])
    rischi = [(x["indice"], _num(x["mech"].get("rischio"))) for x in src]
    parte("rischio", "Rischio", [{"valore": i, "testo": f"{src[i]['nome']}: {rules.fmt_dec(r)}%"} for i, r in rischi],
          max(rischi, key=lambda t: t[1])[0])
    colpire = [(x["indice"], bool(x["mech"].get("tiro_colpire", True))) for x in src]
    parte("colpire", "Colpire", [{"valore": i, "testo": f"{src[i]['nome']}: " + ("tira per colpire" if c else "colpisce sempre")}
                                 for i, c in colpire], min(colpire, key=lambda t: t[1])[0])
    azioni = [(x["indice"], x["mech"].get("azione") or "principale", x["mech"].get("timing") or "mio_turno") for x in src]
    parte("azione", "Azione", [{"valore": i, "testo": f"{src[i]['nome']}: {MECH.ACTIONS.get(a, a)} · {MECH.TIMINGS.get(t, t)}"}
                               for i, a, t in azioni], min(azioni, key=lambda t: _AZIONE_RANGO.get(t[1], 9))[0])
    durate = [(x["indice"], x["mech"].get("durata") or {}) for x in src]
    parte("durata", "Durata", [{"valore": i, "testo": f"{src[i]['nome']}: {_testo_durata(d)}"} for i, d in durate],
          max(durate, key=lambda t: _durata_rango(t[1]))[0])
    gruppi = _gruppi_effetti(src)
    for k, membri in gruppi.items():
        etichetta = MECH.OPS.get(k.split("#")[0], k.split("#")[0])
        etichetta = etichetta if isinstance(etichetta, str) else k.split("#")[0]
        n = k.split("#")[1] if "#" in k else ""
        nome = f"Effetto: {etichetta}" + (f" ({int(n) + 1}°)" if n and n != "0" else "")
        descr = lambda e: AB.descrivi(tab, {"tipo": "incantesimo", "effetti": [e]}) or etichetta
        opz = ([{"valore": TUTTE, "testo": "Tutte le fonti: " + " · ".join(descr(e) for _, e in membri)}]
               if len(membri) > 1 else [])
        opz += [{"valore": i, "testo": f"{src[i]['nome']}: {descr(e)}"} for i, e in membri]
        parte(f"effetto:{k}", nome, opz, opz[0]["valore"])
        parte(f"bersaglio:{k}", f"Bersaglio di «{etichetta}»" + (f" ({int(n) + 1}°)" if n and n != "0" else ""),
              [{"valore": i, "testo": f"{src[i]['nome']}: {_testo_bersaglio(e.get('bersaglio'))}"} for i, e in membri],
              max(membri, key=lambda t: _ampiezza(t[1].get("bersaglio")))[0])
    rif_sfere = {TD.rif_voce(s) for x in src for s in x["sfere"]}
    nomi_et = lambda v: ", ".join((AB.mech_con_nomi(tab, {"tipo": "incantesimo", "etichette": v}) or {}).get("etichette") or v)
    con_tutte("etichette", "Etichette", [(x["indice"], [t for t in x["mech"].get("etichette") or [] if t not in rif_sfere])
                                         for x in src], nomi_et)
    con_tutte("interazioni", "Interazioni", [(x["indice"], list(x["mech"].get("interazioni") or [])) for x in src],
              lambda v: f"{len(v)} interazion{'e' if len(v) == 1 else 'i'}")
    con_tutte("rider", "Aggiunte", [(x["indice"], list(x["mech"].get("rider") or [])) for x in src],
              lambda v: f"{len(v)} aggiunt{'a' if len(v) == 1 else 'e'}")
    return parti


def _gruppi_effetti(src: list[dict]) -> dict[str, list[tuple[int, dict]]]:
    """Gli effetti delle fonti raggruppati per tipo (l'operazione dell'azione; il secondo dello stesso tipo in una fonte
    è «op#1»), nell'ordine in cui compaiono: {chiave: [(indice della fonte, effetto)]}."""
    gruppi: dict[str, list[tuple[int, dict]]] = {}
    for x in src:
        visti: dict[str, int] = {}
        for e in x["mech"].get("effetti") or []:
            op = _chiave_effetto(e)
            n = visti.get(op, 0)
            visti[op] = n + 1
            gruppi.setdefault(op if n == 0 else f"{op}#{n}", []).append((x["indice"], e))
    return dict(list(gruppi.items())[:MECH.MAX_EFFECTS])


def _scelte_valide(parti: list[dict], scelte: Mapping | None) -> dict:
    """D446: ogni scelta deve essere una delle opzioni della sua parte (un valore delle fonti, mai un dato inventato).
    Le parti non scelte prendono il valore di partenza."""
    per = {x["chiave"]: x for x in parti}
    out = {k: x["default"] for k, x in per.items()}
    for k, v in dict(scelte or {}).items():
        x = per.get(k)
        if x is None:
            raise ImprovvisatoNonValido(f"La fusione non ha la parte «{k}»: le parti sono quelle delle fonti.")
        if isinstance(v, bool) or not any(o["valore"] == v for o in x["opzioni"]):
            raise ImprovvisatoNonValido(f"«{x['nome']}»: si sceglie solo fra i valori delle fonti "
                                        f"({', '.join(str(o['valore']) for o in x['opzioni'])}).")
        out[k] = v
    return out


def bozza(db: Session, p, fonti: Iterable[int] = (), visti: Iterable[int] = (), scelte: Mapping | None = None) -> dict:
    """**La bozza di un incantesimo dalle sue fonti** (D402, D403; **D446**, l'autore 05/12): le fonti sono incantesimi
    che il PG conosce e visti suoi, al più quante dice `fonti_massime` (la regola, o la capacità concessa). Ogni parte
    componibile (le sfere, ogni effetto e il suo bersaglio, la durata, l'azione, il livello, il rischio, le etichette,
    colpire, le interazioni e le aggiunte) parte dal valore più favorevole fra le fonti (livello e rischio: il più
    alto; sfere, effetti dello stesso tipo, etichette e aggiunte: tutte, l'unione di D402); `scelte` = {parte: indice della fonte, o «tutte» dove si unisce} sceglie da quale fonte prenderla, e ogni
    scelta si controlla sulle fonti (`_scelte_valide`). Costi e ricarica non passano: si rifanno dal livello. Il
    livello lo conferma o lo decide il Master. Non scrive nulla."""
    fonti, visti = list(dict.fromkeys(fonti)), list(dict.fromkeys(visti))
    if not fonti and not visti:
        raise ImprovvisatoNonValido("Scegli almeno un incantesimo che conosci o uno che hai visto.")
    massimo = fonti_massime(db, p)
    if len(fonti) + len(visti) > massimo:
        raise ImprovvisatoNonValido(f"{p.name} fonde al massimo {massimo} fonti (la regola «Fusione: fonti di base»); "
                                    "di più solo con una capacità che lo conceda.")
    tab = AB.tabella(db)
    src = _sorgenti(db, p, fonti, visti)
    parti = _parti(db, tab, src)
    sc = _scelte_valide(parti, scelte)
    for x in parti:
        x["scelta"] = sc[x["chiave"]]

    def da(chiave, campo, vuoto=None):
        v = sc.get(chiave)
        return src[v]["mech"].get(campo, vuoto) if isinstance(v, int) else vuoto

    def unione(chiave, valori):
        v = sc.get(chiave)
        if v is None:
            return []
        if v == TUTTE:
            return [y for x in src for y in valori(x)]
        return list(valori(src[v]))

    sfere = list(dict.fromkeys(unione("sfere", lambda x: x["sfere"])))
    rif_sfere = {TD.rif_voce(s) for x in src for s in x["sfere"]}
    effetti = []
    for k, membri in _gruppi_effetti(src).items():
        i_eff = sc.get(f"effetto:{k}")
        b = next((e2.get("bersaglio") for i, e2 in membri if i == sc.get(f"bersaglio:{k}")), None)
        for i, e in membri:
            if i_eff == TUTTE or i == i_eff:
                effetti.append({**e, **({"bersaglio": b} if b is not None else {})})
    primo = src[0]["mech"]
    mech = {k: v for k, v in primo.items() if k not in _NON_VISTI}
    mech.update(tipo="incantesimo", effetti=effetti[:MECH.MAX_EFFECTS],
                etichette=list(dict.fromkeys(t for t in unione("etichette", lambda x: x["mech"].get("etichette") or [])
                                             if t not in rif_sfere))[:12],
                interazioni=unione("interazioni", lambda x: x["mech"].get("interazioni") or [])[:6],
                rider=unione("rider", lambda x: x["mech"].get("rider") or [])[:6],
                tiro_colpire=bool(da("colpire", "tiro_colpire", True)),
                rischio=_num(da("rischio", "rischio", 0)),
                azione=da("azione", "azione", primo.get("azione") or "principale"),
                timing=da("azione", "timing", primo.get("timing") or "mio_turno"),
                durata=da("durata", "durata", primo.get("durata") or {"tipo": "istantaneo"}) or {"tipo": "istantaneo"})
    for k in ("interazioni", "rider"):
        if not mech[k]:
            mech.pop(k)
    livello = src[sc["livello"]]["livello"] if isinstance(sc.get("livello"), int) else None
    nome = " + ".join(x["nome"] for x in src)[:120] if len(src) > 1 else src[0]["nome"]
    return {"nome": nome, "descrizione": "\n".join(x["descrizione"] for x in src if x["descrizione"])[:4000],
            "sfere": sfere, "livello_lancio": livello,
            "mech": mech, "mech_testo": AB.descrivi(tab, mech),
            "fonti": fonti, "visti": visti, "livello_da_confermare": True,
            "sorgenti": [{k: x[k] for k in ("indice", "tipo", "id", "nome", "livello")} for x in src],
            "parti": parti, "scelte": sc, "fonti_massime": massimo,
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
        chi.update(tipo=PT.tipo_di(caster), id=caster.id)
    tab = AB.tabella(db)
    out = []
    for cid in dict.fromkeys(osservatori):
        if cid == attore:
            continue
        oss = combattenti.get(cid) or {}
        if not oss.get("vivo", True) or rules.num(oss.get("hp", 1)) <= 0:
            continue  # D440: chi è inerme non riceve visti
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
    d = valida(db, USO.definizione_di(u))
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
    for r in db.scalars(select(PgAbilita).where(PgAbilita.portatore_id == p.portatore_id)):
        a = AB.per_id(db, r.abilita_id)
        if a is not None and a.sottotipo == "incantesimo" and a.voce_id not in noti:
            noti[a.voce_id] = {"id": a.voce_id, "nome": a.voce.nome, "livello_lancio": a.livello_lancio}
    return {"sfere": sfere, "incantesimi": sorted(noti.values(), key=lambda x: x["nome"].lower())}


def grimori_di(db: Session, p) -> list[dict]:
    """Le copie che il portatore ha di un oggetto con slot per gli incantesimi: [{oggetto_istanza_id, oggetto_id,
    nome, slot, liberi, in_attesa, scritti [{abilita_id, nome, uso_id, scritto_at}]}]. `liberi` non conta gli slot
    tenuti dalle richieste in attesa (D447)."""
    out, rotti = [], SC.rotte(db, p.portatore_id)
    for ist in db.scalars(select(OggettoIstanza).join(Oggetto, Oggetto.voce_id == OggettoIstanza.oggetto_id)
                          .where(OggettoIstanza.portatore_id == p.portatore_id,
                                 Oggetto.slot_incantesimi.is_not(None)).order_by(OggettoIstanza.id)):
        if ist.id in rotti:
            continue  # D716: finché non lo si aggiusta non dà niente
        scritti = list(db.scalars(select(SlotGrimorio).where(SlotGrimorio.oggetto_istanza_id == ist.id)
                                  .order_by(SlotGrimorio.id)))
        n = _slot_di(ist.oggetto)
        attesa = RA.in_attesa_sul_grimorio(db, ist.id)  # D447: le richieste in attesa tengono il loro slot
        out.append({"oggetto_istanza_id": ist.id, "oggetto_id": ist.oggetto_id, "nome": ist.oggetto.voce.nome,
                    "slot": n, "liberi": max(0, n - len(scritti) - attesa), "in_attesa": attesa,
                    "scritti": [{"abilita_id": s.abilita_id,
                                 "nome": (AB.per_id(db, s.abilita_id).voce.nome if AB.per_id(db, s.abilita_id) else ""),
                                 "uso_id": s.uso_id, "scritto_at": s.scritto_at} for s in scritti]})
    return out


def _copia_del_grimorio(db: Session, pg: Character, oggetto_istanza_id) -> OggettoIstanza:
    ist = db.get(OggettoIstanza, oggetto_istanza_id) if isinstance(oggetto_istanza_id, int) else None
    if ist is None or ist.pg_id != pg.id:
        raise ImprovvisatoNonValido(f"{pg.name} non ha questa copia.")
    if _slot_di(ist.oggetto) <= 0:
        raise ImprovvisatoNonValido(f"«{ist.oggetto.voce.nome}» non ha slot per gli incantesimi.")
    if ist.id in SC.rotte(db, ist.portatore_id):
        raise ImprovvisatoNonValido(f"«{ist.oggetto.voce.nome}» si è rotto: prima va aggiustato (D716).")
    return ist


def proponi_dal_grimorio(db: Session, user: User, pg_id: int, oggetto_istanza_id: int, descrizione: str,
                         nome: str = "", motivazione: str = ""):
    """**Il grimorio insegna a creare un incantesimo** (D447, l'autore 05/12; rivede D404): il giocatore descrive a
    parole l'incantesimo che vuole; nasce una richiesta `incantesimo` con l'origine «grimorio» (la copia, per id) e le
    sue parole, senza sfere né meccanica. Il Master lo contestualizza accettando «con modifiche» (sfere, meccanica,
    livello richiesto), cercando di accontentarlo; accettata, il PG lo conosce al Grado I, 1%, e lo slot si riempie.
    Lo slot è tenuto mentre si decide."""
    pg = _pg_di(db, user, pg_id)
    ist = _copia_del_grimorio(db, pg, oggetto_istanza_id)
    parole = (descrizione or "").strip()
    if len(parole) < 3:
        raise ImprovvisatoNonValido("Descrivi a parole l'incantesimo che vuoi scrivere nel grimorio.")
    titolo = (nome or "").strip() or f"Incantesimo di {pg.name}"
    return RA.proponi_incantesimo(db, user, {"nome": titolo[:120], "descrizione": parole[:4000], "sfere": [],
                                             "pg_id": pg.id, "oggetto_istanza_id": ist.id}, motivazione)


def scrivi(db: Session, user: User, uso_id: int, oggetto_istanza_id: int, motivazione: str = ""):
    """**Consolidare un improvvisato in uno slot del grimorio** (D404, rivista da D447): passa dalla stessa richiesta
    del grimorio, con la definizione dell'uso già scritta (il Master la conferma o la corregge). Accettata,
    l'incantesimo nasce nel catalogo (stesso nome e stessa idea: quello che c'è, D1; idea diversa: la variante, D405),
    il PG lo conosce al Grado I, 1%, e lo slot pieno lo indica per id. La copia deve essere del PG che ha
    improvvisato e avere uno slot libero (anche dalle richieste in attesa)."""
    u, pg = _uso_improvvisato(db, user, uso_id)
    ist = _copia_del_grimorio(db, pg, oggetto_istanza_id)
    d = valida(db, USO.definizione_di(u))
    c = contenuto(db, pg, d, origine="grimorio", uso_id=u.id)
    return RA.proponi_incantesimo(db, user, {**c, "oggetto_istanza_id": ist.id}, motivazione)


# ---------- D543: l'improvvisato del giocatore è una richiesta al Master ----------

TIPO_DECISIONE = "improvvisato"


class ContenutoImprovvisato(BaseModel):
    """Il contenuto della richiesta `improvvisato` (D543): tutto ciò che serve per lanciarlo, per id. Due luoghi:
    - **nello scontro**: `scontro_id`, `combattente_id` e `bersagli` (le chiavi nello stato);
    - **nel gesto**, fuori dagli scontri: `chi` ({tipo, id} di chi lancia) e `bersagli_gesto` (le entità del gesto,
      app/gesto.py: per id, oppure un bersaglio «a voce» descritto).
    `definizione` è la definizione in linea di D401 (`Definizione`): il Master, accettandola modificata, ne cambia il
    livello richiesto; l'esecutore la rivalida al lancio."""
    model_config = ConfigDict(extra="forbid")
    scontro_id: int | None = None
    combattente_id: str | None = Field(None, min_length=1, max_length=40)
    chi: dict[str, Any] | None = None
    pg_id: int | None = None
    definizione: dict[str, Any]
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    bersagli_gesto: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    nodi: list[int] = Field(default_factory=list, max_length=50)
    grado_lancio: int | None = Field(None, ge=1, le=10000)
    stordire: bool = False

    @model_validator(mode="after")
    def _un_luogo(self):
        scontro = self.scontro_id is not None and self.combattente_id is not None
        gesto = self.chi is not None
        if scontro == gesto:
            raise ValueError("Indica lo scontro e il combattente, oppure chi lancia nel gesto.")
        return self

