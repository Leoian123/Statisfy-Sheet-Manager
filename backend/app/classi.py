"""Le classi (passo 11 della migrazione a entità, docs/migrazione/SCHEMA.md §3.7 e §4.5b; D6, D18, D59, D83).

È **il solo modulo che legge e scrive `classe` e `pg_classe`**.

- **La classe del catalogo** (`classe`): voce (nome, descrizione, altri nomi), `parent_id` (la classe di cui è la
  specializzazione: un albero, come skill e status), `rarita` (chiave del vocabolario chiuso; vuota = non ancora
  definita) e `scelta_creazione` (si può scegliere creando un personaggio). Sono proprietà della definizione:
  dicono come la classe si mostra e si propone nel catalogo. L'equipaggiamento iniziale è una concessione di oggetti
  come le altre (D170, revisione 0050): si consegna quando si riceve la classe.
- **Ciò che succede a chi la possiede** sono solo le sue righe di `concessione` (app/concessioni.py): abilità e
  status, **vincolate** o no (D80). Una classe non ha modificatori suoi (D82: un bonus è una passiva concessa) **né
  flag di comportamento** (D83: «Incantatore» è una passiva del catalogo, che porta il flag e che la classe concede;
  il programma chiede se il personaggio possiede un'abilità con quel flag, mai che classe ha).
- **Le classi di un personaggio** (`pg_classe`): l'elenco di quelle che ha acquisito, ognuna con il livello a cui
  l'ha ottenuta; **la classe attuale è l'ultima**. `dai` e `togli` sono le due sole scritture. Il portatore è un PG o
  un PNG (D282, come talenti e devozione); un esemplare di creatura non ha classi.
- **Che cosa dà una classe (D79, D80).** Acquisendola si riceve solo ciò che **quella** classe concede:
  - le sue concessioni **non vincolate** vengono consegnate, e restano per sempre (anche cambiando classe);
  - le sue concessioni **vincolate**, e quelle vincolate delle sue madri (una specializzazione le eredita: «un
    Berserker è ancora un Guerriero»), valgono finché la classe **attuale** è lei o una sua specializzazione.
    Passando a un altro albero smettono di valere, senza cancellarsi: tornano se il personaggio torna.
  - le concessioni non vincolate della madre **non** si ereditano: chi salta la madre non le riceve.
- **Il testo scritto prima** (`characters.classe`) non si è convertito (D59) e non c'è più (D107): finché il Master
  non dà una classe del catalogo, la scheda resta senza.

Il nome di una classe diventa una classe in un punto solo, `per_nome` (ciò che arriva scritto: la Forgia, una
richiesta); dentro il programma una classe si indica sempre con il suo id.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import copy
import re
import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import catalogo, concessioni, memo, possesso, rules
from . import statistiche_fonte as SF
from .models import Character, Classe, Npc, PgClasse, Voce

Portatore = Character | Npc
COLONNA = {Character: "pg_id", Npc: "npc_id"}  # D282: anche un PNG ha classi

_MANCA = object()  # in `modifica`: campo non indicato

SENZA_FLAG = catalogo.SENZA_FLAG  # D83: il messaggio per chi manda dei flag a una classe


class ClasseNonValida(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise ClasseNonValida(str(e)) from None


def _id(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _colonna(p: Any):
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        raise ClasseNonValida("Solo un personaggio o un PNG ha classi.")
    return getattr(PgClasse, col)


def _chiave(r: PgClasse) -> tuple[type, int]:
    """Il portatore di una riga, come (modello, id)."""
    return (Character, r.pg_id) if r.pg_id is not None else (Npc, r.npc_id)


def per_id(db: Session, classe_id) -> Classe | None:
    return db.get(Classe, classe_id) if _id(classe_id) else None


def _esiste(db: Session, classe_id) -> Classe:
    k = per_id(db, classe_id)
    if k is None:
        raise ClasseNonValida("Classe non trovata.")
    return k


def per_nome(db: Session, nome) -> Classe | None:
    """La classe con quel nome o con quell'altro nome: il punto in cui un nome scritto diventa una classe."""
    v = catalogo.trova(db, "classe", str(nome or "")) if str(nome or "").strip() else None
    return db.get(Classe, v.id) if v is not None else None


def _rarita(db: Session, v) -> int | None:
    """La rarità: l'**id** di una rarità del catalogo (D464); alla soglia anche la chiave o il nome
    (`riferimenti.rarita`). Vuota = non ancora definita (D6)."""
    from . import riferimenti  # import locale: il traduttore dei riferimenti dipende dal catalogo
    try:
        return riferimenti.rarita(db, v)
    except riferimenti.RiferimentoNonValido as e:
        raise ClasseNonValida(str(e)) from None


# ---------------------------------------------------------------- l'albero

def _genitori(db: Session) -> dict[int, int | None]:
    return memo.di_catalogo(db, "classi.genitori", lambda: dict(db.execute(select(Classe.voce_id, Classe.parent_id)).all()))


def antenate(db: Session, classe_id: int, genitori: Mapping[int, int | None] | None = None) -> list[int]:
    """La catena dalla classe alla radice: [la classe, sua madre, …]."""
    g = genitori if genitori is not None else _genitori(db)
    out: list[int] = []
    cur: int | None = classe_id
    while cur is not None and cur in g and cur not in out:
        out.append(cur)
        cur = g[cur]
    return out


def discendenti(db: Session, classe_id: int, genitori: Mapping[int, int | None] | None = None) -> list[int]:
    """La classe e tutte le sue specializzazioni, a qualsiasi profondità."""
    g = genitori if genitori is not None else _genitori(db)
    return [k for k in g if classe_id in antenate(db, k, g)]


def _madre(db: Session, k: Classe | None, parent_id) -> int | None:
    """La madre indicata, controllata: esiste, non è la classe stessa né una sua specializzazione (niente cicli)."""
    if parent_id is None:
        return None
    m = per_id(db, parent_id)
    if m is None:
        raise ClasseNonValida("La classe madre non è nel catalogo.")
    if k is not None and k.voce_id in antenate(db, m.voce_id):
        raise ClasseNonValida(f"«{m.voce.nome}» è «{k.voce.nome}» o una sua specializzazione: una classe non può "
                              "derivare da se stessa.")
    return m.voce_id


# ---------------------------------------------------------------- il catalogo

# D486: come una classe si presenta a chi la sceglie. Le icone sono un vocabolario chiuso perché il programma le
# disegna (frontend: components/IconaClasse.tsx); il resto è testo libero del Master, vuoto = non ancora scritto.
ICONE = ("scudo", "pugnale", "sole", "stella", "libro", "fiamma", "foglia", "teschio", "arco", "pugno")
ASPETTO = {"ruolo": 40, "atmosfera": 200, "adatto_a": 200, "colore": 7, "icona": 20}
_ETICHETTE = {"ruolo": "Ruolo", "atmosfera": "Frase d'atmosfera", "adatto_a": "Adatto a", "colore": "Colore",
              "icona": "Icona"}
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


def _aspetto(campo: str, v) -> str:
    """Valida un campo di come la classe si presenta (D486): None o vuoto = non ancora scritto."""
    if v is None:
        return ""
    if not isinstance(v, str):
        raise ClasseNonValida(f"«{_ETICHETTE[campo]}» è un testo.")
    v = " ".join(v.split())
    if len(v) > ASPETTO[campo]:
        raise ClasseNonValida(f"«{_ETICHETTE[campo]}» è lungo al massimo {ASPETTO[campo]} caratteri.")
    if campo == "colore" and v and not _HEX.fullmatch(v):
        raise ClasseNonValida("Il colore si scrive #rrggbb (per esempio #c99a2e).")
    if campo == "icona" and v and v not in ICONE:
        raise ClasseNonValida(f"Icona sconosciuta: «{v}». Le icone sono: {', '.join(ICONE)}.")
    return v.lower() if campo == "colore" else v


def _creazione(v) -> bool:
    if not isinstance(v, bool):
        raise ClasseNonValida("«Si sceglie alla creazione» è sì oppure no.")
    return v


def _possessori(db: Session) -> dict[int, list[dict]]:
    """{classe_id: [{tipo: "pg" | "png", id, nome}]}, dal primo che l'ha avuta (D282: anche i PNG)."""
    righe = []
    for modello, col, tipo in ((Character, PgClasse.pg_id, "pg"), (Npc, PgClasse.npc_id, "png")):
        righe += [(rid, kid, tipo, pid, nome) for rid, kid, pid, nome in db.execute(
            select(PgClasse.id, PgClasse.classe_id, modello.id, modello.name).join(modello, modello.id == col))]
    out: dict[int, list[dict]] = {}
    for _, kid, tipo, pid, nome in sorted(righe):
        out.setdefault(kid, []).append({"tipo": tipo, "id": pid, "nome": nome})
    return out


def definizioni(db: Session) -> list[dict]:
    """Le classi del catalogo in ordine alfabetico, archiviate comprese: [{id, nome, descrizione, parent_id, madre
    (nome), rarita (chiave), rarita_nome, scelta_creazione, alias, stato, abbozzo, archiviata,
    statistiche (le statistiche che dà, D113 §3), concessioni, ereditati {concessioni, statistiche} (ciò che viene
    dalle madri: le sole righe **vincolate**, D80), possessori [{id, nome}]}]. Nessun flag e nessun modificatore: una
    classe dà le sue statistiche e concede (D82, D83, D113)."""
    tutte = sorted(db.scalars(select(Classe)), key=lambda k: k.voce.nome_norm)
    per_id_ = {k.voce_id: k for k in tutte}
    ids = list(per_id_)
    g = {k.voce_id: k.parent_id for k in tutte}
    alias = catalogo.alias_di(db, ids)
    conc, chi = concessioni.di_fonti(db, ids), _possessori(db)
    stat = SF.di_fonti(db, ids)
    out = []
    for k in tutte:
        madri = antenate(db, k.voce_id, g)[1:]
        out.append({
            "id": k.voce_id, "nome": k.voce.nome, "descrizione": k.voce.descrizione or "", "parent_id": k.parent_id,
            "madre": per_id_[k.parent_id].voce.nome if k.parent_id in per_id_ else None,
            "rarita": k.rarita, "rarita_id": k.rarita_id, "rarita_nome": rules.rarita_nome(k.rarita),
            "scelta_creazione": bool(k.scelta_creazione), "alias": alias.get(k.voce_id, []),
            **{c: getattr(k, c) or "" for c in ASPETTO},
            "stato": k.voce.stato, "abbozzo": k.voce.stato == "abbozzo", "archiviata": k.voce.stato == "archiviata",
            "statistiche": stat.get(k.voce_id, []),
            "concessioni": conc.get(k.voce_id, []),
            "ereditati": {"concessioni": [r for m in madri for r in conc.get(m, []) if r["vincolata"]],
                          "statistiche": [r for m in madri for r in stat.get(m, []) if r["vincolata"]]},
            "possessori": chi.get(k.voce_id, [])})
    return out


def _tratti(db: Session, k: Classe, concessioni_, bonus, creata_da: int | None = None,
            statistiche: Any = _MANCA) -> list[str]:
    """Ciò che la fonte dà: **le statistiche che dà** (`statistiche`, tutte: D113 §3, app/statistiche_fonte.py), le
    righe di `concessione` (`concessioni_`, tutte) e i **bonus** scritti nell'editor (D82: per ognuno nasce la passiva
    che porta i modificatori e la concessione che la dà)."""
    note: list[str] = []
    try:
        if statistiche is not _MANCA:
            note += SF.imposta(db, k.voce, statistiche or [])
        if concessioni_ is not _MANCA:
            note += concessioni.imposta(db, k.voce, concessioni_ or [], applicata_da=creata_da)
        if bonus is not _MANCA and bonus:
            note += concessioni.aggiungi_bonus(db, k.voce, bonus, creata_da=creata_da)
    except (concessioni.ConcessioneNonValida, SF.StatisticheNonValide) as e:
        raise ClasseNonValida(str(e)) from None
    return note


def crea(db: Session, nome: str, *, descrizione: str | None = None, parent_id: int | None = None,
         rarita: str | None = None, scelta_creazione: bool = False, alias: Iterable[str] = (),
         concessioni: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA,
         creata_da: int | None = None, stato: str = "definita", ruolo=None, atmosfera=None, adatto_a=None,
         colore=None, icona=None) -> Classe:
    """Nuova classe del catalogo (voce + classe). Bastano id e nome (D6): il resto può arrivare dopo."""
    rarita, madre = _rarita(db, rarita), _madre(db, None, parent_id)
    scelta = _creazione(scelta_creazione)
    aspetto = {c: _aspetto(c, v) for c, v in (("ruolo", ruolo), ("atmosfera", atmosfera), ("adatto_a", adatto_a),
                                              ("colore", colore), ("icona", icona))}
    voce = _voce(catalogo.crea, db, "classe", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato=stato)
    k = Classe(voce_id=voce.id, parent_id=madre, rarita_id=rarita, scelta_creazione=scelta, voce=voce, **aspetto)
    db.add(k)
    db.flush()
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    _tratti(db, k, concessioni, bonus, creata_da, statistiche)
    return k


def trova_o_crea(db: Session, nome: str, *, creata_da: int | None = None) -> tuple[Classe, bool]:
    """La classe con quel nome (o altro nome); se non c'è nasce come **abbozzo**, con un solo gesto (D6: il Master
    scrive «Monaco» nella classe di un PG, la voce nasce e viene assegnata). Ritorna (classe, nata adesso)."""
    k = per_nome(db, nome)
    if k is not None:
        return k, False
    return crea(db, nome, creata_da=creata_da, stato="abbozzo"), True


def modifica(db: Session, classe_id: int, *, nome=_MANCA, descrizione=_MANCA, parent_id=_MANCA, rarita=_MANCA,
             scelta_creazione: Any = _MANCA, alias=_MANCA, concessioni: Any = _MANCA, bonus: Any = _MANCA,
             statistiche: Any = _MANCA, creata_da: int | None = None, ruolo: Any = _MANCA, atmosfera: Any = _MANCA,
             adatto_a: Any = _MANCA, colore: Any = _MANCA, icona: Any = _MANCA) -> tuple[Classe, list[str]]:
    """Cambia una classe: chi la possiede la indica per id e la segue subito (D6). Cambiano solo i campi indicati.
    Cambiare la madre sposta la classe (e le sue specializzazioni) sotto un'altra: i tratti ereditati cambiano per
    chi la possiede. Ritorna la classe e le note per il Master."""
    k = _esiste(db, classe_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, k.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, k.voce, descrizione)
    if rarita is not _MANCA:
        k.rarita_id = _rarita(db, rarita)
    if scelta_creazione is not _MANCA:
        k.scelta_creazione = _creazione(scelta_creazione)
    for c, v in (("ruolo", ruolo), ("atmosfera", atmosfera), ("adatto_a", adatto_a), ("colore", colore),
                 ("icona", icona)):
        if v is not _MANCA:
            setattr(k, c, _aspetto(c, v))
    spostata = False
    if parent_id is not _MANCA:
        madre = _madre(db, k, parent_id)
        spostata = madre != k.parent_id
        k.parent_id = madre
        db.flush()
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, k.voce, alias or ())
    note = _tratti(db, k, concessioni, bonus, creata_da, statistiche)
    if spostata:  # le concessioni vincolate ereditate cambiano per chi ha come attuale la classe o una sua specializzazione
        for c in _vincolati(db, k.voce_id):
            note += _allinea(db, c)
    catalogo.definisci(db, k.voce)
    db.flush()
    return k, note


def _allinea(db: Session, c: Portatore) -> list[str]:
    return concessioni.allinea(db, c)  # qui e non in `modifica`, dove `concessioni` è il nome di un parametro


def archivia(db: Session, classe_id: int, archiviata: bool = True) -> Classe:
    """Una classe archiviata non si propone più; chi la possiede la conserva, con ciò che concede."""
    k = _esiste(db, classe_id)
    catalogo.imposta_stato(db, k.voce, archiviata)
    return k


def per_editor(db: Session) -> dict:
    """Ciò che serve all'editor delle classi oltre all'elenco: la scala delle rarità e ciò che si concede."""
    return {"rarita": rules.rarita_vocabolario(), "concedibili": concessioni.per_editor(db), "icone": list(ICONE),
            "statistiche_catalogo": SF.per_editor(db)}


def per_creazione(db: Session) -> list[dict]:
    """Le classi che si possono scegliere creando un personaggio (`scelta_creazione`, non archiviate), in ordine
    alfabetico: [{id, nome, descrizione, ruolo, atmosfera, adatto_a, colore, icona (D486: come si presenta),
    equip [nomi degli oggetti che concede: l'equipaggiamento iniziale, D170], concede [testi]}]. `equip` e `concede`
    dicono anche ciò che ogni PG riceve nascendo, con qualunque classe (le dotazioni, D527). Le legge chiunque abbia
    un account."""
    from . import fonti_mondo  # import locale: è una fonte come le classi
    comune = fonti_mondo.concesse_alla_nascita(db)
    out = []
    for d in definizioni(db):
        if d["scelta_creazione"] and not d["archiviata"]:
            out.append({"id": d["id"], "nome": d["nome"], "descrizione": d["descrizione"],
                        **{c: d[c] for c in ASPETTO},
                        "equip": [x["oggetto"] for x in [*d["concessioni"], *comune] if x["oggetto_tipo"] == "oggetto"],
                        "concede": [*(s["testo"] for s in d["statistiche"]),
                                    *(x["testo"] for x in [*d["concessioni"], *comune])]})
    return out


def di_creazione(db: Session, classe_id) -> Classe | None:
    """La classe con quell'id, se si può scegliere alla creazione."""
    k = per_id(db, classe_id)
    if k is None or k.voce.stato == "archiviata" or not k.scelta_creazione:
        return None
    return k


def nomi(db: Session, *, archiviate: bool = False) -> list[str]:
    """I nomi delle classi del catalogo, per gli elenchi da cui si sceglie."""
    return [k.voce.nome for k in sorted(db.scalars(select(Classe)), key=lambda k: k.voce.nome_norm)
            if archiviate or k.voce.stato != "archiviata"]


def nomi_presi(db: Session) -> list[str]:
    """I nomi già usati nel catalogo delle classi (nomi e altri nomi, archiviate comprese): la Forgia li controlla
    prima di salvare, perché due classi non hanno lo stesso nome."""
    return [n for d in definizioni(db) for n in (d["nome"], *d["alias"])]


def da_forgia(db: Session, voce_libreria: Mapping, *, creata_da: int | None = None) -> tuple[Classe, list[str]]:
    """La classe del catalogo che nasce da una classe della Forgia (D6). Dalla bozza vengono il nome, la descrizione
    (focus, come si sblocca, chi la insegna, livello minimo) e la **classe di provenienza**: il wizard la sceglie per
    nome, e qui (con `per_nome`) diventa la madre, per id.
    D357: solo il nome è obbligatorio. L'**abilità iniziale** (`abilita_id`) e l'**equipaggiamento** (`equip`:
    [{oggetto_id, qty}]) diventano concessioni della classe, per id (la proposta di «vincolata» è quella delle classi;
    un oggetto si consegna una volta, D170); il tipo «base» la rende sceglibile alla creazione (`scelta_creazione`).
    Ciò che non ha un pezzo (tipo avanzata o di produzione, focus, sblocco, chi la insegna, livello minimo,
    statistiche chiave, percorso dei talenti) e il testo delle bozze di prima (abilità e oggetti scritti) va nella
    descrizione. Ritorna (classe, note)."""
    d = voce_libreria
    parti = [str(d.get("focus") or "").strip()]
    if d.get("type") in ("avanzata", "produzione"):
        parti.append(f"Tipo: {rules.CLASS_LABEL[d['type']]}")
    if str(d.get("unlock") or "").strip() and d.get("type") != "base":
        parti.append(f"Come si sblocca: {str(d['unlock']).strip()}")
    if str(d.get("teacher") or "").strip():
        parti.append(f"Chi la insegna: {str(d['teacher']).strip()}")
    if d.get("minLevel"):
        parti.append(f"Livello minimo: {d['minLevel']}")
    if d.get("keyStats"):
        parti.append(f"Statistiche chiave: {', '.join(map(str, d['keyStats']))}")
    sk = d.get("skill") if isinstance(d.get("skill"), Mapping) else None
    if sk and str(sk.get("name") or "").strip():
        parti.append(f"Abilità iniziale (testo): {sk['name']}" + (f" — {d['skill_text']}" if d.get("skill_text") else ""))
    vecchi = [e for e in d.get("equip_testo") or [] if isinstance(e, Mapping)]
    vecchi += [e for e in d.get("equip") or [] if isinstance(e, Mapping) and e.get("oggetto_id") is None and e.get("name")]
    if vecchi:
        parti.append("Equipaggiamento (testo): " + ", ".join(
            f"{e['name']} ({e['note']})" if e.get("note") else str(e["name"]) for e in vecchi))
    tal = {k: v for k, v in (d.get("talents") or {}).items() if str(v or "").strip()} if isinstance(d.get("talents"), Mapping) else {}
    if tal:
        parti.append("Percorso dei talenti: " + "; ".join(f"livello {k}: {str(v).strip()}" for k, v in tal.items()))
    righe = []
    if isinstance(d.get("abilita_id"), int):
        righe.append({"oggetto_id": d["abilita_id"]})
    for e in d.get("equip") or []:
        if isinstance(e, Mapping) and isinstance(e.get("oggetto_id"), int):
            righe.append({"oggetto_id": e["oggetto_id"], "vincolata": False,
                          "parametri": {"quantita": e["qty"]} if isinstance(e.get("qty"), int) and e["qty"] > 1 else None})
    note, madre = [], None
    if d.get("from"):
        madre = per_nome(db, d["from"])
        if madre is None:
            note.append(f"La classe di provenienza «{d['from']}» non è nel catalogo: la classe nasce senza madre.")
    k = crea(db, str(d.get("name") or ""), descrizione="\n".join(p for p in parti if p) or None,
             parent_id=madre.voce_id if madre is not None else None, scelta_creazione=d.get("type") == "base",
             concessioni=righe if righe else _MANCA, creata_da=creata_da)
    return k, note


# ---------------------------------------------------------------- le classi di un personaggio

def _righe(db: Session, p: Portatore) -> list[PgClasse]:
    return list(db.scalars(select(PgClasse).where(_colonna(p) == p.id).order_by(PgClasse.id)))


def possiede(db: Session, c: Portatore, classe_id: int) -> PgClasse | None:
    return db.scalar(select(PgClasse).where(_colonna(c) == c.id, PgClasse.classe_id == classe_id))


def attuale(db: Session, c: Portatore) -> Classe | None:
    """La classe attuale del portatore: l'ultima acquisita (D18). None se non ne ha."""
    kid = db.scalar(select(PgClasse.classe_id).where(_colonna(c) == c.id).order_by(PgClasse.id.desc()).limit(1))
    return db.get(Classe, kid) if kid is not None else None


def nome_attuale(db: Session, c: Portatore) -> str:
    """Il nome della classe attuale, letto adesso dal catalogo; vuoto se il portatore non ha classi."""
    if c.id is None:
        return ""
    if isinstance(c, Character):
        return nomi_attuali(db).get(c.id, "")
    k = attuale(db, c)
    return k.voce.nome if k is not None else ""


def nomi_attuali(db: Session) -> dict[int, str]:
    """{id del PG: nome della sua classe attuale}, in una sola lettura per sessione finché nessuno scrive
    (app/memo.py, D3950): serve agli elenchi di personaggi e a `nome_attuale`. Solo i PG (le righe dei PNG, D282,
    hanno un altro id)."""
    return memo.di_sessione(db, "classi.nomi_attuali", lambda: _nomi_attuali(db))


def _nomi_attuali(db: Session) -> dict[int, str]:
    out: dict[int, str] = {}
    for pid, nome in db.execute(select(PgClasse.pg_id, Voce.nome).join(Voce, Voce.id == PgClasse.classe_id)
                                .where(PgClasse.pg_id.is_not(None)).order_by(PgClasse.id)):
        out[pid] = nome  # l'ultima vince
    return out


def di(db: Session, c: Portatore) -> list[dict]:
    """Le classi che il personaggio ha acquisito, dalla prima, come le mostra la scheda: [{id (dell'acquisizione),
    classe_id, nome, descrizione, parent_id, madre, rarita, rarita_nome, archiviata, livello_ottenuta, acquisita_at,
    attuale, statistiche, concessioni}]. Le concessioni e le statistiche (D113 §3) sono le sue e le **vincolate**
    delle sue madri (`ereditata`); ognuna dice se **vale adesso** (`vale`): una non vincolata sempre, perché è stata
    consegnata; una vincolata solo se la classe attuale è quella che la concede o una sua specializzazione (D80)."""
    righe = _righe(db, c) if c.id is not None else []
    if not righe:
        return []
    g = _genitori(db)
    catene = {r.classe_id: antenate(db, r.classe_id, g) for r in righe}
    ids = {a for cat in catene.values() for a in cat}
    conc = concessioni.di_fonti(db, ids)
    stat = SF.di_fonti(db, ids)
    attuali = set(catene[righe[-1].classe_id])  # la classe attuale e le sue madri: le sole che vincolano
    out = []
    for r in righe:
        k = db.get(Classe, r.classe_id)
        madre = db.get(Classe, k.parent_id) if k.parent_id is not None else None
        cat = catene[r.classe_id]
        out.append({"id": r.id, "classe_id": k.voce_id, "nome": k.voce.nome, "descrizione": k.voce.descrizione or "",
                    "parent_id": k.parent_id, "madre": madre.voce.nome if madre is not None else None,
                    "rarita": k.rarita, "rarita_id": k.rarita_id, "rarita_nome": rules.rarita_nome(k.rarita),
                    "archiviata": k.voce.stato == "archiviata", "livello_ottenuta": r.livello_ottenuta,
                    "acquisita_at": r.acquisita_at, "attuale": r is righe[-1],
                    "statistiche": [{**x, "ereditata": a != k.voce_id, "vale": not x["vincolata"] or a in attuali}
                                    for a in cat for x in stat.get(a, []) if a == k.voce_id or x["vincolata"]],
                    "concessioni": [{**x, "ereditata": a != k.voce_id, "vale": not x["vincolata"] or a in attuali}
                                    for a in cat for x in conc.get(a, []) if a == k.voce_id or x["vincolata"]]})
    return out


def dai(db: Session, c: Portatore, classe_id: int, *, livello: int | None = None,
        applicata_da: int | None = None) -> tuple[PgClasse, list[str]]:
    """**Dà** al personaggio una classe del catalogo: si aggiunge in fondo all'elenco e diventa la sua classe attuale.
    `livello` = il livello a cui l'ha ottenuta (senza: quello che ha adesso). Le concessioni non vincolate **di
    questa classe** gli vengono consegnate adesso; da questo momento valgono le vincolate sue e delle sue madri, e
    smettono di valere quelle vincolate dell'albero che ha lasciato (D80). Ritorna l'acquisizione e le note."""
    k = _esiste(db, classe_id)
    nome = k.voce.nome
    col = _colonna(c)

    def riga() -> PgClasse:
        liv = (c.level or 1) if livello is None else livello
        if not _id(liv) or not 1 <= liv <= 1_000_000:
            raise ClasseNonValida("Il livello a cui la classe è stata ottenuta è un numero intero, da 1 in su.")
        return PgClasse(classe_id=k.voce_id, livello_ottenuta=liv, acquisita_at=_ora(), **{col.key: c.id})
    # due richieste insieme: la seconda la ferma `UNIQUE(pg_id, classe_id)` (app/possesso.py)
    return possesso.dai(db, c, k.voce, gia_posseduta=lambda: possiede(db, c, k.voce_id), nuova_riga=riga,
                        errore=ClasseNonValida, applicata_da=applicata_da,
                        archiviata=f"«{nome}» è archiviata: riportala nel catalogo prima di darla a qualcuno.",
                        gia=f"{c.name} ha già la classe «{nome}».")


def indossa_la_dotazione(db: Session, c: Portatore, classe_id: int) -> list[str]:
    """**D485: la dotazione di partenza della classe nasce indossata**, non in borsa. Gli oggetti che la classe
    consegna (le sue concessioni non vincolate di oggetti) e che il personaggio ha in borsa si indossano, ognuno nella
    prima alternativa di slot tutta libera (`oggetti.indossa_se_libero`): così valgono subito i modificatori di quando
    è indossato (D455). Ciò che non ha slot (il kit comune, le monete) resta in borsa; nulla si toglie di dosso.
    Ritorna le note."""
    from . import oggetti as OG  # import locale: gli oggetti usano le classi come fonte
    from .models import OggettoIstanza
    ids = [c["oggetto_id"] for c in concessioni.di_fonti(db, [classe_id]).get(classe_id, [])
           if c["oggetto_tipo"] == "oggetto" and not c["vincolata"]]
    note: list[str] = []
    col = OG._colonna(c)
    for oid in dict.fromkeys(ids):
        for ist in db.scalars(select(OggettoIstanza).where(col == c.id, OggettoIstanza.oggetto_id == oid,
                                                           OggettoIstanza.alternativa.is_(None))
                              .order_by(OggettoIstanza.id)):
            OG.indossa_se_libero(db, ist, note=note)
    db.flush()
    return note


def imposta_livello(db: Session, c: Portatore, classe_id: int, livello: int) -> PgClasse:
    """Corregge il livello a cui il personaggio ha ottenuto quella classe."""
    r = possiede(db, c, classe_id)
    if r is None:
        raise ClasseNonValida(f"{c.name} non ha questa classe.")
    if not _id(livello) or not 1 <= livello <= 1_000_000:
        raise ClasseNonValida("Il livello a cui la classe è stata ottenuta è un numero intero, da 1 in su.")
    r.livello_ottenuta = livello
    db.flush()
    return r


def togli(db: Session, c: Portatore, classe_id: int) -> list[str]:
    """**Toglie** la classe dall'elenco del personaggio (una correzione del Master): l'attuale torna la precedente, e
    le concessioni vincolate si ricalcolano. Ciò che gli era stato consegnato resta."""
    return possesso.togli(db, c, possiede(db, c, classe_id), errore=ClasseNonValida,
                          non_posseduta=f"{c.name} non ha questa classe.")


def _fonti(db: Session, quando: dict[int, str]) -> list[dict]:
    nomi_ = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(quando))).all()) if quando else {}
    return [{"voce_id": vid, "tipo": "classe", "nome": nomi_.get(vid, ""), "acquisito_at": at} for vid, at in quando.items()]


def _detenute(db: Session, p: Any) -> list[dict]:
    """Le classi che un portatore ha **acquisito** (D79), come fonti: [{voce_id, tipo, nome, acquisito_at}]. Senza
    le madri: una classe consegna solo ciò che lei concede (D80). Un PG o un PNG (D282)."""
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        return []
    return _fonti(db, dict(db.execute(select(PgClasse.classe_id, PgClasse.acquisita_at)
                                      .where(getattr(PgClasse, col) == p.id).order_by(PgClasse.id)).all()))


def _vincolanti(db: Session, p: Any) -> list[dict]:
    """Le classi le cui concessioni **vincolate** valgono adesso (D80): la classe attuale e le sue madri. Una classe
    acquisita di un altro albero non vincola più; se il personaggio ci torna, vincola di nuovo."""
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        return []
    ultima = db.execute(select(PgClasse.classe_id, PgClasse.acquisita_at).where(getattr(PgClasse, col) == p.id)
                        .order_by(PgClasse.id.desc()).limit(1)).first()
    if ultima is None:
        return []
    return _fonti(db, {a: ultima[1] for a in antenate(db, ultima[0])})


def _detentori(db: Session, classe_id: int) -> list[Portatore]:
    """Chi ha acquisito proprio quella classe: a loro si consegnano le sue concessioni non vincolate (PG e PNG)."""
    pg = list(db.scalars(select(Character).join(PgClasse, PgClasse.pg_id == Character.id)
                         .where(PgClasse.classe_id == classe_id).order_by(Character.id)).unique())
    png = list(db.scalars(select(Npc).join(PgClasse, PgClasse.npc_id == Npc.id)
                          .where(PgClasse.classe_id == classe_id).order_by(Npc.id)).unique())
    return pg + png


def _vincolati(db: Session, classe_id: int) -> list[Portatore]:
    """Chi ha come classe **attuale** quella classe o una sua specializzazione: per loro valgono le sue vincolate."""
    ids = set(discendenti(db, classe_id))
    if not ids:
        return []
    ultime: dict[tuple[type, int], int] = {}
    for r in db.scalars(select(PgClasse).order_by(PgClasse.id)):
        ultime[_chiave(r)] = r.classe_id  # l'ultima vince
    chi = sorted((k for k, kid in ultime.items() if kid in ids), key=lambda k: (k[0] is Npc, k[1]))
    return [c for c in (db.get(m, i) for m, i in chi) if c is not None]


# Le classi sono fonti di concessioni, come i titoli (app/concessioni.py). Il solo caso in cui «detenere» e
# «essere vincolati» sono due cose diverse: si detengono tutte le classi acquisite, vincola solo l'attuale (D80).
concessioni.registra_fonte("classe", _detenute, _detentori, vincolanti=_vincolanti, vincolati=_vincolati)


# ---------------------------------------------------------------- valori di partenza

def _descrizione_seed(k: Mapping) -> str:
    return (f"Abilità iniziale: {k['skill']} ({k['cost']}, ricarica {k['cooldown']} "
            f"{'turno' if k['cooldown'] == 1 else 'turni'}): {k['skill_text']}.")


# Le quattro classi che il programma offriva alla creazione (`rules.CLASSES`) sono i dati iniziali del catalogo (D6):
# non sono più l'autorità su cosa esiste. Ognuna si può scegliere alla creazione e concede il suo equipaggiamento
# iniziale come oggetti del catalogo (D170: le stesse definizioni che la revisione 0050 scrive nei DB esistenti,
# `oggetti.da_equip_di_prima`); l'abilità iniziale è scritta nella descrizione. Per il Mago (D397) è anche nel catalogo:
# «Dardo arcano» e la conoscenza di Vis, concessi al grado I (`assicura_mago`, revisione 0098); per Guerriero, Ladro e
# Chierico (D407) «Attacco Possente», «Colpo Furtivo» e «Cura Minore» (`assicura_partenza`, revisione 0100). «Mago» è la sola che il programma di prima riconosceva come classe di
# incantatori: **concede la passiva «Incantatore»** (`concede_incantatore`; D83), non vincolata come ogni concessione
# che non dichiara altro (D80); la vincola l'ultimo passo del seed (D527, revisione 0131). Gli stessi valori li scrivono le revisioni 0020 (le classi, allora con i flag) e
# 0026 (la passiva, la concessione e `scelta_creazione`) nei DB esistenti: contratto provato da un test.
# D486: come le quattro classi di partenza si presentano a chi crea un personaggio (le scrive anche la revisione 0110
# nei DB esistenti, se vuote)
ASPETTO_SEED = {
    "guerriero": {"ruolo": "Prima linea", "atmosfera": "Non indietreggia davanti alle sfide.",
                  "adatto_a": "chi vuole stare davanti e reggere l'urto per tutti", "colore": "#9c3b32",
                  "icona": "scudo"},
    "ladro": {"ruolo": "Danni furtivi", "atmosfera": "Colpisce duro quando nessuno lo nota.",
              "adatto_a": "chi preferisce l'agguato al duello", "colore": "#3f5a46", "icona": "pugnale"},
    "chierico": {"ruolo": "Cura e supporto", "atmosfera": "Più è forte la luce, più sono lunghe le ombre.",
                 "adatto_a": "chi vuole restare in piedi e tenere in piedi gli altri", "colore": "#c99a2e",
                 "icona": "sole"},
    "mago": {"ruolo": "Magia a distanza", "atmosfera": "La magia è complessa, anche per un cupcake.",
             "adatto_a": "chi vuole capire come funziona il mondo, prima di piegarlo", "colore": "#3d5fa8",
             "icona": "stella"},
}
SEED = [{"nome": k["name"], "descrizione": _descrizione_seed(k), "scelta_creazione": True,
         "concede_incantatore": k["id"] == "mago",
         "equip_iniziale": copy.deepcopy(k["equip"]), "aspetto": ASPETTO_SEED[k["id"]]} for k in rules.CLASSES]


def assicura_seed(db: Session) -> list[Classe]:
    """Per i DB ricreati da zero (sviluppo e test): le classi di partenza. Una che esiste già si lascia com'è."""
    out = []
    for s in SEED:
        if per_nome(db, s["nome"]) is None:
            from . import oggetti  # import locale: gli oggetti sono una fonte come le classi
            concede = [{"oggetto_id": AB.assicura_incantatore(db).voce_id, "vincolata": False}] if s["concede_incantatore"] else []
            concede += [{"oggetto_id": oggetti.da_equip_di_prima(db, x)[0].voce_id, "vincolata": False}
                        for x in s["equip_iniziale"]]
            out.append(crea(db, s["nome"], descrizione=s["descrizione"], scelta_creazione=s["scelta_creazione"],
                            concessioni=concede, **s["aspetto"]))
    return out


def assicura_grimorio(db: Session) -> dict:
    """D397, D404: «Grimorio Basilare» con i suoi 2 slot per gli incantesimi, su un DB che non li ha (dopo le classi):
    lo stesso seme della revisione 0099. D447: e la sua rarità Epica, il seme della revisione 0104. Ritorna {grimorio,
    rarita}."""
    db.flush()
    ids = _revisione("0099_improvvisati.py").semina(db.connection())
    ids.update(_revisione("0104_blocco2_05_12.py").semina(db.connection()))
    memo.dimentica(db)
    return ids


def assicura_regole_magia(db: Session) -> dict:
    """D418: i flag «costo e ricarica dalla regola» degli incantesimi, su un DB che non li ha: lo stesso seme della
    revisione 0102. Nel seed dei DB nuovi viene per ultimo. Ritorna {costo, ricarica} (quanti seguono la regola)."""
    db.flush()
    n = _revisione("0102_prove_al_tavolo.py").semina(db.connection())
    memo.dimentica(db)
    return n


def _revisione(nome: str):
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / nome
    spec = importlib.util.spec_from_file_location("statisfy_revisione_" + nome[:4], percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _revisione_0098():
    """La revisione che porta il seme del Mago e del nucleo magico (D397, D398): un dato solo per i DB nuovi e quelli
    migrati, come il backlash (app/backlash.py)."""
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0098_mago_nucleo_esemplari.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0098", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_mago(db: Session) -> dict:
    """D397, D398: l'incantesimo «Dardo arcano», le concessioni della classe «Mago» (la conoscenza di Vis e il Dardo,
    al grado I, non vincolate) e la skill «Nucleo magico» con il suo flag, su un DB che non li ha (dopo le classi): lo
    stesso seme della revisione 0098. Ritorna {dardo, nucleo} (id)."""
    db.flush()
    ids = _revisione_0098().semina(db.connection())
    memo.dimentica(db)
    return ids


def assicura_dotazione(db: Session) -> dict:
    """D455–D459: l'attiva «Colpo d'arma» e il danno base delle armi delle classi, ciò che protezioni e armi danno
    mentre sono indossate, il kit comune delle classi di partenza, le monete a caso e i drop rari delle creature della
    Valle, su un DB che non li ha: lo stesso seme della revisione 0105. Nel seed dei DB nuovi viene per ultimo: i PG di
    esempio, nati prima, non ricevono il kit, come in un DB migrato."""
    db.flush()
    ids = _revisione("0105_blocco3_oggetti.py").semina(db.connection())
    memo.dimentica(db)
    return ids


def assicura_risposte_10_12(db: Session) -> dict:
    """D521: +2 Difesa magica delle Vesti di Stoffa, «Focus divino» del Simbolo Sacro (potenza dei miracoli), il buono
    della locanda (× 3 nel kit delle classi di partenza) e il valore di un oggetto per rarità dove è vuoto, su un DB
    che non li ha: lo stesso seme della revisione 0130. Nel seed dei DB nuovi viene per ultimo, come nei DB migrati."""
    db.flush()
    ids = _revisione("0130_risposte_10_dicembre.py").semina(db.connection())
    memo.dimentica(db)
    return ids


def assicura_partenza(db: Session) -> dict:
    """D407: le abilità iniziali di Guerriero, Ladro e Chierico (concesse al grado I, non vincolate, come il Mago) e il
    bestiario della Valle con ciò che lascia, su un DB che non li ha: lo stesso seme della revisione 0100. Nel seed
    dei DB nuovi viene dopo i PG di esempio; chi ha già la classe riceve l'abilità come in un DB migrato.
    Ritorna {abilita: {nome: id}, specie: {nome: id}}."""
    db.flush()
    ids = _revisione("0100_tavolo_serata.py").semina(db.connection())
    memo.dimentica(db)
    return ids
