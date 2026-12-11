"""**I regni** (D289–D308; scelte tecniche 4000–4099). Il solo modulo che legge e scrive le tabelle dei regni; le rotte
stanno in `routers/regni.py` (`/api/regni`). Un nucleo senza schermate: le schermate sono il passo 2.

- **Il regno** (D289) è una voce del catalogo composta di pezzi per id: forma di governo, culti (dei con la loro
  quota: il maggioritario emerge dalla quota più alta, D314), moneta (un oggetto) o baratto (una scelta, D311; né
  l'una né l'altro = non definita, cioè la moneta di conto della campagna, D323), popoli (razza e quota), mercato (oggetti o categorie che
  produce e cerca) e cambi fra monete (D299), relazioni con gli altri regni (D296), seggi (D297). Non si cancella: si
  archivia (D304).
- **I pezzi** sono voci del catalogo (`PEZZI`): forme di governo (con i modificatori che fanno a un dominio, D290),
  tipi di possedimento (con l'emergenza e la portata, D294), tipi di relazione, leggi di successione (i flag
  `rieleggibile` e `candidati_elettori`, D300), misure (abitanti, produzione…: i numeri di un possedimento, D295),
  piani (dove sta un possedimento sulla mappa).
- **Il possedimento** (D293, D295, D307) è la stessa entità per tutti: un titolare fra un PG, un PNG e un regno, un
  amministratore facoltativo, un contenitore, i suoi numeri, la sua posizione con la storia. Senza titolare (o con un
  regno archiviato) è terra di nessuno (D304).
- **Il dominio** (D292, D293, D294) è una funzione sola (`dominio`): i possedimenti di un titolare più quelli dei suoi
  vassalli lungo la catena, le statistiche come somma dei loro numeri più i modificatori dei pezzi del titolare, le
  province emerse. La stessa per un barone e per un impero.
- **I seggi** (D297, D300, D301): sedere è possedere il titolo del seggio (`titoli.dai`); il mandato è un'ora
  sull'orologio; alla scadenza, alla morte di chi siede o al seggio rimasto vuoto c'è un avviso con la proposta di
  successione (elettori e candidati secondo la legge); il Master decide chi siede (`insedia`), anche usurpando. Le
  **facoltà** sono un dato del seggio (D322, `FACOLTA`): estendere una missione al regno la ha solo chi siede in un
  seggio che la ha (`con_facolta`).
- **Gli inneschi** (D302, D306, D358): ricorrenze di un regno e contratti di vassallaggio; scattati sono avvisi che
  il Master registra. Sono gli inneschi unici di app/inneschi.py (tabella `innesco`, rotta `/api/inneschi`): qui il
  tipo di azione «dovuto» (il contratto), la storia che una registrazione scrive e la vista che li filtra.
- **La cittadinanza** (D298) e il regno di partenza (D291) di un PG sono regni per id (`characters`).
- **D489 (revisione 0113): l'accesso alla creazione e la carta del regno.** `accesso` (`ACCESSI`) dice se chi crea
  un PG può partire dal regno: aperto, consigliato (in evidenza), chiuso (si vede con il `motivo`), nascosto (un posto
  «????» senza nome né carta). La carta (`CARTA`: stile, atmosfera, adatto a, colore, icona) è il gemello dell'aspetto
  delle classi (D486). `di_partenza` dà a un giocatore i regni come li vede alla creazione; `sceglibile_alla_creazione`
  è il controllo di `POST /api/characters`. Risposte del 7 dicembre (revisione 0114): un regno nascosto resta «????»
  anche fuori dalla creazione per chi non ne conosce l'esistenza; conoscerlo è la visione (il regno è un suo dato
  narrativo; `parte_del_regno` dice chi ne è parte). `ignoti_a` dà i nascosti che i PG non conoscono, `maschera` li
  toglie da una risposta per il giocatore.
- **D329–D332 (revisione 0070): il regno è un'organizzazione** (app/organizzazioni.py) il cui tipo dà la
  cittadinanza. I pezzi di questo modulo (seggi, possedimenti, relazioni, inneschi, storia, dominio) valgono per ogni
  organizzazione: `regno(db, id)` le accetta tutte. Solo gli **elenchi** dei regni (`tutti`, la partenza, i pubblici,
  la Forgia) e la cittadinanza scelgono le organizzazioni il cui tipo ha il pezzo `cittadinanza`; un regno nuovo
  (`crea`) è del primo tipo che lo ha (scelta 4203).
"""
from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from . import catalogo, inneschi, memo, tempo, titoli
from . import organizzazioni as OR
from .accesso import per_id
from .png import archivio
from .models import ACCESSI_REGNO as ACCESSI
from .models import (CategoriaOggetto, Character, Dio, Innesco, Missione, MisuraModificatore, Npc,
                     Oggetto, Possedimento, PossedimentoMisura, PossedimentoPosizione, Razza, Regno, RegnoCambio,
                     RegnoCulto, RegnoEvento, RegnoMercato, RegnoPopolo, RegnoRelazione, Reputazione, Seggio,
                     SeggioElettore,
                     Titolo, TipoPossedimento, Vassallaggio, Voce)


class RegnoNonValido(ValueError):
    """Il rifiuto di un'operazione sui regni. Le parole che finiscono con «non trovato.» / «non trovata.» sono un 404
    (app/rotte.errore), le altre un 422; `Conflitto` è un 409."""


class Conflitto(RegnoNonValido):
    pass


# I pezzi del catalogo che compongono un regno e i suoi possedimenti (tipo di voce → come si chiama)
PEZZI = {"forma_governo": "forma di governo", "tipo_possedimento": "tipo di possedimento",
         "tipo_relazione": "tipo di relazione", "legge_successione": "legge di successione", "misura": "misura",
         "piano": "piano"}
FLAG_LEGGE = catalogo.FLAG_PER_TIPO["legge_successione"]  # D300
TITOLARI = {"pg": Character, "npc": Npc, "regno": Regno}  # chi tiene un possedimento o è vassallo (D293)
AMMINISTRATORI = {"pg": Character, "npc": Npc, "seggio": Seggio}  # D307
OCCUPANTI = {"pg": Character, "npc": Npc}  # chi siede in un seggio (D297)
NOME_MAX, TESTO_MAX, NOTA_MAX = 120, 4000, 500
# D489: l'accesso alla creazione (ACCESSI, dai modelli) e la carta del regno, gemella dell'aspetto delle classi (D486):
# {campo: lunghezza massima}. `motivo` è il perché di un regno chiuso
CARTA = {"stile": 40, "atmosfera": 200, "adatto_a": 200, "colore": 7, "icona": 20}
MOTIVO_MAX = 200
SCEGLIBILI = ("aperto", "consigliato")
_ETICHETTE_CARTA = {"stile": "Stile di gioco", "atmosfera": "Frase d'atmosfera", "adatto_a": "Adatto a",
                    "colore": "Colore", "icona": "Icona", "motivo": "Motivo"}
# D322: le facoltà di un seggio (codice → che cosa permette a chi vi siede). Un elenco chiuso perché a ogni codice
# corrisponde un comportamento del programma (scelta 10); quali seggi le hanno è un dato del seggio, che sceglie il Master
ESTENDE_MISSIONI = "estende_missioni"
FACOLTA = {ESTENDE_MISSIONI: "Estende una missione al regno (D274): la offre al regno e decide le offerte al regno."}


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _adesso(db: Session) -> int:
    return tempo.ora_di_gioco(db)


def _testo(valore, massimo: int, cosa: str) -> str:
    t = str(valore or "").strip()
    if len(t) > massimo:
        raise RegnoNonValido(f"{cosa}: massimo {massimo} caratteri.")
    return t


def _nome(valore, cosa: str = "Il nome") -> str:
    n = " ".join(str(valore or "").split())
    if not n or len(n) > NOME_MAX:
        raise RegnoNonValido(f"{cosa} va da 1 a {NOME_MAX} caratteri.")
    return n


def _voce_catalogo(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as ex:
        raise RegnoNonValido(str(ex)) from None


# ---------------------------------------------------------------- lettura di base

def regno(db: Session, rid) -> Regno:
    r = per_id(db, Regno, rid)
    if r is None:
        raise RegnoNonValido("Regno non trovato.")
    return r


def _pezzo(db: Session, vid, tipo: str, *, vuoto: bool = True, nuovo: bool = False) -> Voce | None:
    """La voce `vid` del tipo di pezzo indicato (None se vuota e ammessa). Un pezzo archiviato non si sceglie di
    nuovo (`nuovo`)."""
    if vid is None and vuoto:
        return None
    v = per_id(db, Voce, vid)
    if v is None or v.tipo != tipo:
        trovato = "trovata" if tipo in ("forma_governo", "legge_successione", "misura") else "trovato"
        raise RegnoNonValido(f"{PEZZI.get(tipo, tipo).capitalize()} non {trovato}.")
    if nuovo and v.stato == "archiviata":
        raise RegnoNonValido(f"«{v.nome}» è archiviata: riportala nel catalogo prima di sceglierla.")
    return v


def _breve(v: Voce | None) -> dict | None:
    return {"id": v.id, "nome": v.nome} if v is not None else None


def _voce_breve(db: Session, vid) -> dict | None:
    n = catalogo.nome(db, vid)
    return {"id": vid, "nome": n} if n is not None else None


def nome_regno(db: Session, rid) -> str:
    """Il nome di una voce del catalogo per id (un regno, una misura, una razza, una moneta…); "" se non c'è."""
    return catalogo.nome(db, rid) or ""


def regno_breve(db: Session, rid) -> dict | None:
    """{id, nome, archiviato} di un regno, o None: come la scheda di un PG mostra partenza e cittadinanza. Letto una
    volta per sessione finché nessuno scrive il catalogo (app/memo.py, scelta 4452): un elenco di PG lo chiede per
    ognuno."""
    if rid is None:
        return None

    def calcola() -> dict | None:
        r = db.get(Regno, rid)
        return {"id": r.voce_id, "nome": r.voce.nome, "archiviato": r.voce.stato == "archiviata"} if r else None
    return memo.di_catalogo(db, ("regni.breve", rid), calcola)


def archiviato(r: Regno) -> bool:
    return r.voce.stato == "archiviata"


# ---------------------------------------------------------------- chi: titolari, amministratori, occupanti

def _nome_entita(db: Session, tipo: str, x: Any) -> str:
    if tipo in ("pg", "npc"):
        return x.name
    if tipo == "regno":
        return x.voce.nome
    if tipo == "seggio":
        return f"{x.nome} ({nome_regno(db, x.regno_id)})"
    return ""


def entita_api(db: Session, tipo: str | None, x: Any) -> dict | None:
    """{tipo, id, nome} di un titolare, un amministratore o un occupante; None se non c'è."""
    if tipo is None or x is None:
        return None
    return {"tipo": tipo, "id": x.voce_id if tipo == "regno" else x.id, "nome": _nome_entita(db, tipo, x)}


def risolvi(db: Session, chiave: dict | None, ammessi: dict, cosa: str) -> tuple[str, Any] | None:
    """{tipo, id} → (tipo, entità); None per un vuoto. Un tipo non ammesso è un 422, un'entità che non c'è un 404."""
    if chiave is None:
        return None
    tipo, eid = chiave.get("tipo"), chiave.get("id")
    if tipo not in ammessi:
        raise RegnoNonValido(f"{cosa}: un tipo fra {', '.join(ammessi)}.")
    x = per_id(db, ammessi[tipo], eid)
    if x is None:
        raise RegnoNonValido(f"{cosa} non trovato.")
    return tipo, x


def _id_di(tipo: str, x: Any) -> int:
    return x.voce_id if tipo == "regno" else x.id


def _entita(db: Session, tipo: str, eid: int) -> Any:
    """Il PG, il PNG, il regno o il seggio con quell'id (None se non c'è), letto una volta per sessione finché nessuno
    scrive (app/memo.py, scelta 4104): la sessione tiene le entità solo finché qualcuno le usa, e un elenco le
    rileggeva (un PG con le sue statistiche e risorse) a ogni riga che le nomina."""
    modello = {**TITOLARI, **AMMINISTRATORI}[tipo]
    return memo.di_sessione(db, ("regni.entita", tipo, eid), lambda: db.get(modello, eid), copia=False)


def _da_colonne(db: Session, righe: dict) -> tuple[str, Any] | tuple[None, None]:
    """La prima colonna piena di {tipo: id} → (tipo, entità)."""
    for tipo, eid in righe.items():
        if eid is not None:
            return tipo, _entita(db, tipo, eid)
    return None, None


def titolare_di(db: Session, p: Possedimento) -> tuple[str, Any] | tuple[None, None]:
    return _da_colonne(db, {"pg": p.pg_id, "npc": p.npc_id, "regno": p.regno_id})


def amministratore_di(db: Session, p: Possedimento) -> tuple[str, Any] | tuple[None, None]:
    return _da_colonne(db, {"pg": p.amm_pg_id, "npc": p.amm_npc_id, "seggio": p.amm_seggio_id})


def terra_di_nessuno(db: Session, p: Possedimento) -> bool:
    """D304: nessun titolare, o un regno archiviato (sparito): il possedimento si può conquistare."""
    if p.pg_id is None and p.npc_id is None and p.regno_id is None:
        return True
    return p.regno_id is not None and archiviato(db.get(Regno, p.regno_id))


# ---------------------------------------------------------------- i pezzi del catalogo

def _tipi(db: Session) -> dict[int, TipoPossedimento]:
    """I tipi di possedimento per id, in ordine di id, letti una volta per sessione finché nessuno scrive (scelta
    4104). Nessuno li modifica da qui: chi li cambia li legge con `_tipo_possedimento`."""
    return memo.di_catalogo(db, "regni.tipi", lambda: {t.voce_id: t for t in db.scalars(
        select(TipoPossedimento).order_by(TipoPossedimento.voce_id))}, copia=False)


def _tipo_possedimento(db: Session, vid) -> TipoPossedimento:
    t = per_id(db, TipoPossedimento, vid)
    if t is None:
        raise RegnoNonValido("Tipo di possedimento non trovato.")
    return t


def pezzi(db: Session) -> dict:
    """I pezzi del catalogo, per tipo: {tipo: [{id, nome, descrizione, archiviato, …}]}. Il tipo di possedimento ha
    `emerge_da_id`, `emerge_soglia`, `portata`; la legge di successione i suoi `flag`; ogni pezzo i `modificatori` che
    fa a un dominio (la forma di governo e i tipi di possedimento, D527)."""
    voci = list(db.scalars(select(Voce).where(Voce.tipo.in_(PEZZI)).order_by(Voce.tipo, Voce.nome_norm)))
    ids = [v.id for v in voci]
    flag = catalogo.flag_di(db, ids)
    tipi = {t.voce_id: t for t in db.scalars(select(TipoPossedimento))}
    mods: dict[int, list] = {}
    for m in db.scalars(select(MisuraModificatore).order_by(MisuraModificatore.id)):
        mods.setdefault(m.fonte_id, []).append(_mod_api(db, m))
    out: dict[str, list] = {t: [] for t in PEZZI}
    for v in voci:
        x = {"id": v.id, "nome": v.nome, "descrizione": v.descrizione or "", "archiviato": v.stato == "archiviata",
             "modificatori": mods.get(v.id, [])}
        if v.tipo == "tipo_possedimento" and v.id in tipi:
            t = tipi[v.id]
            x.update(emerge_da_id=t.emerge_da_id, emerge_soglia=t.emerge_soglia, portata=t.portata)
        if v.tipo == "legge_successione":
            x["flag"] = [f for f in flag.get(v.id, []) if f in FLAG_LEGGE]
        out[v.tipo].append(x)
    return out


def _mod_api(db: Session, m: MisuraModificatore) -> dict:
    return {"id": m.id, "misura_id": m.misura_id, "misura": nome_regno(db, m.misura_id), "tipo": m.tipo,
            "valore": m.valore}


def crea_pezzo(db: Session, tipo: str, nome: str, descrizione: str | None = None, *,
               creata_da: int | None = None) -> Voce:
    """Un pezzo nuovo del catalogo (D289: ogni pezzo un'entità per id)."""
    if tipo not in PEZZI:
        raise RegnoNonValido(f"Tipo di pezzo sconosciuto: {tipo}.")
    v = _voce_catalogo(catalogo.crea, db, tipo, nome, descrizione=_testo(descrizione, TESTO_MAX, "La descrizione") or None,
                       creata_da=creata_da, stato="definita")
    if tipo == "tipo_possedimento":
        db.add(TipoPossedimento(voce_id=v.id))
        db.flush()
    return v


def modifica_pezzo(db: Session, vid, **campi) -> Voce:
    """Cambia un pezzo: `nome`, `descrizione`, `archiviato`; per un tipo di possedimento `emerge_da_id` con
    `emerge_soglia` (D294: insieme, o nessuno dei due) e `portata`; per una legge di successione i `flag`; per ogni
    pezzo i `modificatori` [{misura_id, tipo (somma, aumenta), valore}] (l'elenco intero)."""
    v = per_id(db, Voce, vid)
    if v is None or v.tipo not in PEZZI:
        raise RegnoNonValido("Pezzo non trovato.")
    if "nome" in campi:
        _voce_catalogo(catalogo.rinomina, db, v, campi["nome"])
    if "descrizione" in campi:
        catalogo.descrivi(db, v, _testo(campi["descrizione"], TESTO_MAX, "La descrizione"))
    if "archiviato" in campi:
        _voce_catalogo(catalogo.imposta_stato, db, v, bool(campi["archiviato"]))
    if v.tipo == "tipo_possedimento":
        t = _tipo_possedimento(db, v.id)
        if "emerge_da_id" in campi or "emerge_soglia" in campi:
            da, soglia = campi.get("emerge_da_id", t.emerge_da_id), campi.get("emerge_soglia", t.emerge_soglia)
            if (da is None) != (soglia is None):
                raise RegnoNonValido("Un tipo emerge da un altro con una soglia: tutti e due, o nessuno.")
            if da is not None:
                if da == t.voce_id:
                    raise RegnoNonValido("Un tipo non emerge da se stesso.")
                _tipo_possedimento(db, da)
                if not isinstance(soglia, int) or soglia < 1:
                    raise RegnoNonValido("La soglia è un numero intero di almeno 1.")
            t.emerge_da_id, t.emerge_soglia = da, soglia
        if "portata" in campi:
            t.portata = _non_negativo(campi["portata"], "La portata")
    elif any(k in campi for k in ("emerge_da_id", "emerge_soglia", "portata")):
        raise RegnoNonValido("Emergenza e portata sono di un tipo di possedimento.")
    if "flag" in campi:
        if v.tipo != "legge_successione":
            raise RegnoNonValido("I flag di successione sono di una legge di successione.")
        _voce_catalogo(catalogo.imposta_flags, db, v, campi["flag"] or [], FLAG_LEGGE)
    if "modificatori" in campi:
        imposta_modificatori(db, v.id, campi["modificatori"] or [])
    db.flush()
    return v


def _non_negativo(x, cosa: str) -> float | None:
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x < 0:
        raise RegnoNonValido(f"{cosa} è un numero non negativo.")
    return float(x)


def imposta_modificatori(db: Session, fonte_id: int, righe: list[dict]) -> None:
    """Ciò che la fonte fa alle statistiche di un dominio (D290): l'elenco intero."""
    nuove, viste = [], set()
    for r in righe:
        misura = _pezzo(db, r.get("misura_id"), "misura", vuoto=False)
        tipo, valore = r.get("tipo"), r.get("valore")
        if tipo not in ("somma", "aumenta"):
            raise RegnoNonValido("Un modificatore somma o aumenta (in percentuale).")
        if isinstance(valore, bool) or not isinstance(valore, (int, float)):
            raise RegnoNonValido("Il valore di un modificatore è un numero.")
        if (misura.id, tipo) in viste:
            raise RegnoNonValido(f"«{misura.nome}» ha già un modificatore «{tipo}».")
        viste.add((misura.id, tipo))
        nuove.append(MisuraModificatore(fonte_id=fonte_id, misura_id=misura.id, tipo=tipo, valore=float(valore)))
    db.execute(delete(MisuraModificatore).where(MisuraModificatore.fonte_id == fonte_id))
    db.add_all(nuove)
    db.flush()


# ---------------------------------------------------------------- il regno

def _carta(campo: str, v) -> str:
    """Valida un campo della carta del regno o il motivo (D489), come `classi._aspetto` (D486): None o vuoto = non
    ancora scritto, spazi ridotti, lunghezza massima, colore #rrggbb, icona del vocabolario delle classi."""
    from .classi import ICONE  # import locale: le classi non servono al resto dei regni
    if v is None:
        return ""
    if not isinstance(v, str):
        raise RegnoNonValido(f"«{_ETICHETTE_CARTA[campo]}» è un testo.")
    v = " ".join(v.split())
    massimo = MOTIVO_MAX if campo == "motivo" else CARTA[campo]
    if len(v) > massimo:
        raise RegnoNonValido(f"«{_ETICHETTE_CARTA[campo]}» è lungo al massimo {massimo} caratteri.")
    if campo == "colore" and v and not (len(v) == 7 and v[0] == "#"
                                        and all(ch in "0123456789abcdefABCDEF" for ch in v[1:])):
        raise RegnoNonValido("Il colore si scrive #rrggbb (per esempio #3d5fa8).")
    if campo == "icona" and v and v not in ICONE:
        raise RegnoNonValido(f"Icona sconosciuta: «{v}». Le icone sono: {', '.join(ICONE)}.")
    return v.lower() if campo == "colore" else v


def _accesso(v) -> str:
    if v not in ACCESSI:
        raise RegnoNonValido(f"L'accesso alla creazione è uno fra: {', '.join(ACCESSI)}.")
    return v


def _imposta_carta(r: Regno, campi: dict) -> None:
    """L'accesso, il motivo e la carta (D489): solo i campi indicati."""
    if "accesso" in campi:
        r.accesso = _accesso(campi["accesso"])
    for c in ("motivo", *CARTA):
        if c in campi:
            setattr(r, c, _carta(c, campi[c]))


def carta_api(r: Regno) -> dict:
    """L'accesso alla creazione, il motivo e la carta del regno (D489)."""
    return {"accesso": r.accesso or "aperto", "motivo": r.motivo or "", **{c: getattr(r, c) or "" for c in CARTA}}


def tipo_regno(db: Session) -> int:
    """Il tipo di un regno nuovo creato con le rotte dei regni: il primo tipo che dà la cittadinanza (scelta 4203)."""
    tid = OR.primo_tipo_con(db, OR.CITTADINANZA)
    if tid is None:
        raise RegnoNonValido("Nessun tipo di organizzazione dà la cittadinanza: creane uno prima di creare un regno.")
    return tid


def crea(db: Session, nome: str, *, descrizione: str | None = None, opportunita: str = "", chiave: str | None = None,
         creata_da: int | None = None, **carta) -> Regno:
    """Un regno nuovo (D289): una voce del catalogo, senza pezzi (si compongono dopo), del tipo dei regni (D329).
    `carta`: l'accesso alla creazione, il motivo e i campi della carta (D489), facoltativi."""
    estranei = set(carta) - {"accesso", "motivo", *CARTA}
    if estranei:
        raise RegnoNonValido(f"Campo sconosciuto: {', '.join(sorted(estranei))}.")
    v = _voce_catalogo(catalogo.crea, db, "regno", nome,
                       descrizione=_testo(descrizione, TESTO_MAX, "La descrizione") or None, creata_da=creata_da,
                       stato="definita")
    r = Regno(voce_id=v.id, voce=v, tipo_id=tipo_regno(db), opportunita=_testo(opportunita, TESTO_MAX, "Le opportunità"),
              chiave=_chiave(db, chiave, None))
    _imposta_carta(r, {k: v for k, v in carta.items() if v is not None})
    db.add(r)
    db.flush()
    return r


def _chiave(db: Session, chiave, r: Regno | None) -> str | None:
    if chiave is None or str(chiave).strip() == "":
        return None
    k = str(chiave).strip()
    if len(k) > 40 or not all(ch.isalnum() or ch in "_-" for ch in k):
        raise RegnoNonValido("La chiave per il generatore è fatta di lettere, cifre, «_» e «-» (al più 40).")
    altro = db.scalar(select(Regno).where(Regno.chiave == k))
    if altro is not None and (r is None or altro.voce_id != r.voce_id):
        raise RegnoNonValido(f"La chiave «{k}» è già di {altro.voce.nome}.")
    return k


def modifica(db: Session, rid, **campi) -> Regno:
    """Cambia un regno: identità (`nome`, `descrizione`, `opportunita`, `chiave`, `archiviato`, D304), l'accesso alla
    creazione, il motivo e la carta (D489: null o vuoto = non scritto; l'accesso non è mai vuoto) e pezzi
    (`forma_governo_id`, `moneta_id`: vuoti = nessuno; `baratto`, D311: una moneta e il baratto si escludono, e
    scegliere l'uno toglie l'altro; né l'una né l'altro = non definita, la moneta di conto, D323). I culti hanno la loro
    rotta (`imposta_culti`, D314)."""
    r = regno(db, rid)
    if "nome" in campi:
        _voce_catalogo(catalogo.rinomina, db, r.voce, campi["nome"])
    if "descrizione" in campi:
        catalogo.descrivi(db, r.voce, _testo(campi["descrizione"], TESTO_MAX, "La descrizione"))
    if "opportunita" in campi:
        r.opportunita = _testo(campi["opportunita"], TESTO_MAX, "Le opportunità")
    if "chiave" in campi:
        r.chiave = _chiave(db, campi["chiave"], r)
    _imposta_carta(r, campi)
    if "forma_governo_id" in campi:
        v = _pezzo(db, campi["forma_governo_id"], "forma_governo", nuovo=True)
        r.forma_governo_id = v.id if v else None
    if campi.get("moneta_id") is not None and campi.get("baratto"):
        raise RegnoNonValido("Un regno che baratta non ha una moneta (D311): scegli l'una o l'altro.")
    if "moneta_id" in campi:
        if campi["moneta_id"] is not None and per_id(db, Oggetto, campi["moneta_id"]) is None:
            raise RegnoNonValido("Moneta non trovata.")
        if campi["moneta_id"] is not None:
            _valuta(db, campi["moneta_id"])
        r.moneta_id = campi["moneta_id"]
        if r.moneta_id is not None:
            r.baratto = False
    if campi.get("baratto") is not None:
        r.baratto = bool(campi["baratto"])
        if r.baratto:
            r.moneta_id = None
    if campi.get("archiviato") is not None:
        # un regno è un'organizzazione: archiviarlo passa dalle sue regole (D304, D359), che riallineano l'esclusiva
        # dei membri e gli status mantenuti, come dalla scheda dell'organizzazione e dal cambio in blocco
        try:
            OR.modifica(db, r.voce_id, archiviata=bool(campi["archiviato"]))
        except OR.Conflitto as ex:
            raise Conflitto(str(ex)) from None
        except OR.OrganizzazioneNonValida as ex:
            raise RegnoNonValido(str(ex)) from None
    db.flush()
    return r


def imposta_popoli(db: Session, rid, righe: list[dict]) -> Regno:
    """I popoli del regno (D289): [{razza_id, quota}], l'elenco intero. Le quote sono su cento abitanti e la loro
    somma non supera cento (il resto non è detto)."""
    r = regno(db, rid)
    nuove, viste = [], set()
    for x in righe:
        if per_id(db, Razza, x.get("razza_id")) is None:
            raise RegnoNonValido("Razza non trovata.")
        q = x.get("quota")
        if isinstance(q, bool) or not isinstance(q, int) or not 1 <= q <= 100:
            raise RegnoNonValido("La quota di un popolo è un intero da 1 a 100.")
        if x["razza_id"] in viste:
            raise RegnoNonValido("Una razza compare una volta sola fra i popoli.")
        viste.add(x["razza_id"])
        nuove.append(RegnoPopolo(regno_id=r.voce_id, razza_id=x["razza_id"], quota=q))
    if sum(p.quota for p in nuove) > 100:
        raise RegnoNonValido("Le quote dei popoli sommano al più 100.")
    db.execute(delete(RegnoPopolo).where(RegnoPopolo.regno_id == r.voce_id))
    db.add_all(nuove)
    db.flush()
    return r


def imposta_culti(db: Session, rid, righe: list[dict]) -> Regno:
    """I culti del regno (D314): [{dio_id, quota}], l'elenco intero, come i popoli. Le quote sono su cento abitanti e
    la loro somma non supera cento; il maggioritario è quello con la quota più alta (`culto_maggioritario`)."""
    r = regno(db, rid)
    nuove, visti = [], set()
    for x in righe:
        if per_id(db, Dio, x.get("dio_id")) is None:
            raise RegnoNonValido("Dio non trovato.")
        q = x.get("quota")
        if isinstance(q, bool) or not isinstance(q, int) or not 1 <= q <= 100:
            raise RegnoNonValido("La quota di un culto è un intero da 1 a 100.")
        if x["dio_id"] in visti:
            raise RegnoNonValido("Un dio compare una volta sola fra i culti.")
        visti.add(x["dio_id"])
        nuove.append(RegnoCulto(regno_id=r.voce_id, dio_id=x["dio_id"], quota=q))
    if sum(c.quota for c in nuove) > 100:
        raise RegnoNonValido("Le quote dei culti sommano al più 100.")
    db.execute(delete(RegnoCulto).where(RegnoCulto.regno_id == r.voce_id))
    db.add_all(nuove)
    db.flush()
    return r


def _valuta(db: Session, oid) -> None:
    """D325: la moneta di un regno e quelle dei cambi sono oggetti della categoria delle valute (Valori e sotto)."""
    from .oggetti import OggettoNonValido, assicura_valuta  # import locale: gli oggetti non servono al resto dei regni
    try:
        assicura_valuta(db, oid)
    except OggettoNonValido as e:
        raise RegnoNonValido(str(e)) from None


def imposta_mercato(db: Session, rid, voci: list[dict] | None = None, cambi: list[dict] | None = None) -> Regno:
    """Il mercato del regno (D299): `voci` [{verso (produce, cerca), oggetto_id o categoria_id, nota}] e `cambi`
    [{moneta_id, in_moneta_id, tasso}], ognuno l'elenco intero se indicato. La simulazione è un contratto."""
    r = regno(db, rid)
    if voci is not None:
        nuove, viste = [], set()
        for x in voci:
            if x.get("verso") not in ("produce", "cerca"):
                raise RegnoNonValido("Una voce del mercato si produce o si cerca.")
            og, cat = x.get("oggetto_id"), x.get("categoria_id")
            if (og is None) == (cat is None):
                raise RegnoNonValido("Una voce del mercato è un oggetto oppure una categoria.")
            if og is not None and per_id(db, Oggetto, og) is None:
                raise RegnoNonValido("Oggetto non trovato.")
            if cat is not None and per_id(db, CategoriaOggetto, cat) is None:
                raise RegnoNonValido("Categoria non trovata.")
            k = (x["verso"], og, cat)
            if k in viste:
                raise RegnoNonValido("Una voce del mercato compare una volta sola per verso.")
            viste.add(k)
            nuove.append(RegnoMercato(regno_id=r.voce_id, verso=x["verso"], oggetto_id=og, categoria_id=cat,
                                      nota=_testo(x.get("nota"), 300, "La nota")))
        db.execute(delete(RegnoMercato).where(RegnoMercato.regno_id == r.voce_id))
        db.add_all(nuove)
    if cambi is not None:
        nuovi, visti = [], set()
        for x in cambi:
            a, b, t = x.get("moneta_id"), x.get("in_moneta_id"), x.get("tasso")
            if per_id(db, Oggetto, a) is None or per_id(db, Oggetto, b) is None:
                raise RegnoNonValido("Moneta non trovata.")
            _valuta(db, a)
            _valuta(db, b)
            if a == b:
                raise RegnoNonValido("Un cambio è fra due monete diverse.")
            if isinstance(t, bool) or not isinstance(t, (int, float)) or t <= 0:
                raise RegnoNonValido("Il tasso di cambio è un numero maggiore di zero.")
            if (a, b) in visti:
                raise RegnoNonValido("Un cambio compare una volta sola.")
            visti.add((a, b))
            nuovi.append(RegnoCambio(regno_id=r.voce_id, moneta_id=a, in_moneta_id=b, tasso=float(t)))
        db.execute(delete(RegnoCambio).where(RegnoCambio.regno_id == r.voce_id))
        db.add_all(nuovi)
    db.flush()
    return r


def riscala_cambi(db: Session, vecchia: int, nuova: int, fattore: float) -> list[str]:
    """D323: la moneta di conto passa da `vecchia` a `nuova`, che valeva `fattore` della vecchia. I cambi espressi
    nella vecchia (`in_moneta_id`) si esprimono nella nuova, con lo stesso valore relativo: «X vale t vecchie» diventa
    «X vale t/fattore nuove», e «la nuova vale t vecchie» diventa «la vecchia vale 1/t nuove». Gli altri cambi sono un
    rapporto fra due monete che non dipende dalla moneta di conto: restano. Se il regno ha già il cambio nella nuova,
    resta quello (il riscalato si toglie, con una nota). Lo chiama solo `oggetti.imposta_moneta_di_conto`."""
    note: list[str] = []
    righe = list(db.scalars(select(RegnoCambio).where(RegnoCambio.in_moneta_id == vecchia).order_by(RegnoCambio.id)))
    for c in righe:
        if c.moneta_id == nuova:
            da, tasso = vecchia, 1 / c.tasso
        else:
            da, tasso = c.moneta_id, c.tasso / fattore
        gia = db.scalar(select(RegnoCambio).where(RegnoCambio.regno_id == c.regno_id, RegnoCambio.moneta_id == da,
                                                  RegnoCambio.in_moneta_id == nuova, RegnoCambio.id != c.id))
        if gia is not None:
            note.append(f"{nome_regno(db, c.regno_id)}: il cambio di «{nome_regno(db, da)}» nella moneta di conto "
                        "c'era già e resta quello.")
            db.delete(c)
            continue
        c.moneta_id, c.in_moneta_id, c.tasso = da, nuova, tasso
    db.flush()
    return note


def _capitale(db: Session, rid: int) -> Possedimento | None:
    return db.scalar(select(Possedimento).where(Possedimento.regno_id == rid, Possedimento.capitale.is_(True))
                     .order_by(Possedimento.id))


def _popoli(db: Session, rid: int) -> list[dict]:
    return [{"razza_id": p.razza_id, "nome": nome_regno(db, p.razza_id), "quota": p.quota}
            for p in db.scalars(select(RegnoPopolo).where(RegnoPopolo.regno_id == rid)
                                .order_by(RegnoPopolo.quota.desc(), RegnoPopolo.id))]


def _culti(db: Session, rid: int) -> list[dict]:
    return [{"dio_id": c.dio_id, "nome": nome_regno(db, c.dio_id), "quota": c.quota}
            for c in db.scalars(select(RegnoCulto).where(RegnoCulto.regno_id == rid)
                                .order_by(RegnoCulto.quota.desc(), RegnoCulto.id))]


def culto_maggioritario(culti: list[dict]) -> dict | None:
    """D314: il culto con la quota più alta ({id, nome}); None se il regno non ha culti o se i primi sono pari (con
    due culti alla pari nessuno è maggioritario)."""
    if not culti or (len(culti) > 1 and culti[1]["quota"] == culti[0]["quota"]):
        return None
    return {"id": culti[0]["dio_id"], "nome": culti[0]["nome"]}


def moneta_api(db: Session, r: Regno) -> dict:
    """D311, D323: la moneta del regno, il baratto (una scelta) o, se nessuna delle due è definita, la moneta di conto
    della campagna (oggi la corona di Valeria; `oggetti.moneta_di_conto`, per id). {moneta: {id, nome} o None
    (baratto, o nessuna moneta di conto), baratto, moneta_definita}."""
    from .oggetti import moneta_di_conto  # import locale: gli oggetti non servono al resto dei regni
    if r.baratto:
        return {"moneta": None, "baratto": True, "moneta_definita": True}
    if r.moneta_id is not None:
        return {"moneta": _voce_breve(db, r.moneta_id), "baratto": False, "moneta_definita": True}
    return {"moneta": _voce_breve(db, moneta_di_conto(db)), "baratto": False, "moneta_definita": False}


def _relazioni(db: Session, rid: int, *, lettore=None, storia: bool = True) -> list[dict]:
    """Le relazioni del regno. Con `lettore` (la visione di chi guarda, D373) solo quelle che conosce: pubbliche, o
    rivelate dal Master a lui o a una sua organizzazione (e non negate); senza, tutte (il Master)."""
    q = select(RegnoRelazione).where(or_(RegnoRelazione.regno_id == rid, RegnoRelazione.altro_id == rid))
    if not storia:
        q = q.where(RegnoRelazione.all_ora.is_(None))
    out = []
    for x in db.scalars(q.order_by(RegnoRelazione.dall_ora, RegnoRelazione.id)):
        if lettore is not None and not lettore.conosce(x):
            continue
        altro = x.altro_id if x.regno_id == rid else x.regno_id
        out.append(relazione_api(db, x, altro=altro, master=lettore is None))
    return out


def relazione_api(db: Session, x: RegnoRelazione, *, altro: int | None = None, master: bool = True) -> dict:
    d = {"id": x.id, "regno": regno_breve(db, x.regno_id), "altro": regno_breve(db, altro or x.altro_id),
         "tipo": _voce_breve(db, x.tipo_id), "dall_ora": x.dall_ora, "all_ora": x.all_ora,
         "in_corso": x.all_ora is None}
    if master:
        d.update(pubblica=bool(x.pubblica), vista=bool(x.vista), nota=x.nota)
    return d


def regno_api(db: Session, r: Regno) -> dict:
    """Il regno per il Master: identità e pezzi, seggi e relazioni (con la storia)."""
    rid = r.voce_id
    cap = _capitale(db, rid)
    culti = _culti(db, rid)
    return {
        "id": rid, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "", "opportunita": r.opportunita,
        "chiave": r.chiave, "archiviato": archiviato(r), "alias": catalogo.alias_di(db, [rid]).get(rid, []),
        **carta_api(r),
        "forma_governo": _voce_breve(db, r.forma_governo_id), "culto": culto_maggioritario(culti), "culti": culti,
        **moneta_api(db, r),
        "capitale": {"id": cap.id, "nome": cap.nome} if cap else None,
        "popoli": _popoli(db, rid),
        "mercato": [{"id": m.id, "verso": m.verso, "oggetto_id": m.oggetto_id, "categoria_id": m.categoria_id,
                     "nome": nome_regno(db, m.oggetto_id or m.categoria_id), "nota": m.nota}
                    for m in db.scalars(select(RegnoMercato).where(RegnoMercato.regno_id == rid)
                                        .order_by(RegnoMercato.verso, RegnoMercato.id))],
        "cambi": [{"id": c.id, "moneta_id": c.moneta_id, "moneta": nome_regno(db, c.moneta_id),
                   "in_moneta_id": c.in_moneta_id, "in_moneta": nome_regno(db, c.in_moneta_id), "tasso": c.tasso}
                  for c in db.scalars(select(RegnoCambio).where(RegnoCambio.regno_id == rid).order_by(RegnoCambio.id))],
        "relazioni": _relazioni(db, rid),
        "seggi": [seggio_api(db, s) for s in seggi_di(db, rid)],
    }


def dettaglio(db: Session, rid) -> dict:
    """Il regno con i suoi possedimenti, il suo dominio (D292), i suoi inneschi e la sua storia."""
    r = regno(db, rid)
    return {**regno_api(db, r),
            "possedimenti": _possedimenti_api(db, list(db.scalars(
                select(Possedimento).where(Possedimento.regno_id == r.voce_id).order_by(Possedimento.nome)))),
            "dominio": dominio_api(db, "regno", r.voce_id),
            "vassallaggi": vassallaggi_di(db, "regno", r.voce_id),
            "inneschi": [inneschi.api(db, i) for i in inneschi.elenco(db, regno_id=r.voce_id)],
            "storia": storia(db, regno_id=r.voce_id)}


def tutti(db: Session, *, archiviati: bool = True) -> list[Regno]:
    """I regni: le organizzazioni il cui tipo dà la cittadinanza (D298, D329), per nome."""
    return OR.tutte(db, flag=OR.CITTADINANZA, archiviate=archiviati)


def elenco(db: Session) -> list[dict]:
    return [regno_api(db, r) for r in tutti(db)]


_NASCOSTO = {"id": None, "nome": None, "descrizione": "", "opportunita": "", "accesso": "nascosto", "motivo": "",
             **{c: "" for c in CARTA}}


def di_partenza(db: Session, *, master: bool = False) -> list[dict]:
    """D291, D489: i regni della creazione (non archiviati), con le opportunità, l'accesso e la carta. Nessun bonus.
    Al giocatore un regno nascosto arriva come un posto «????»: senza id, nome, testi né carta (`_NASCOSTO`), in fondo
    all'elenco perché nemmeno la posizione nell'ordine alfabetico dica il nome. Il Master vede tutto."""
    aperti, nascosti = [], []
    for r in tutti(db, archiviati=False):
        if r.accesso == "nascosto" and not master:
            nascosti.append(dict(_NASCOSTO))
            continue
        aperti.append({"id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "",
                       "opportunita": r.opportunita, **carta_api(r)})
    return aperti + nascosti


def luogo_breve(db: Session, pid) -> dict | None:
    """{id, nome} del luogo da cui un PG è partito (D527), o None."""
    p = db.get(Possedimento, pid) if pid is not None else None
    return {"id": p.id, "nome": p.nome} if p is not None else None


def luoghi_di_partenza(db: Session) -> list[dict]:
    """D527: i possedimenti da cui il Master dice che un PG può partire: [{id, nome, descrizione, tipo}], per nome."""
    return [{"id": p.id, "nome": p.nome, "descrizione": p.descrizione, "tipo": nome_regno(db, p.tipo_id)}
            for p in db.scalars(select(Possedimento).where(Possedimento.partenza.is_(True))
                                .order_by(Possedimento.nome, Possedimento.id))]


def luogo_di_partenza(db: Session, pid) -> int:
    """D527: il luogo da cui parte un PG che nasce. Un luogo da cui non si parte risponde come uno che non c'è."""
    p = db.get(Possedimento, pid)
    if p is None or not p.partenza:
        raise RegnoNonValido("Luogo di partenza inesistente.")
    return p.id


def sceglibile_alla_creazione(db: Session, rid) -> int:
    """D489: il regno di partenza di un PG che nasce: un regno (`regno_sceglibile`) aperto o consigliato. Chiuso: il
    motivo scritto dal Master; nascosto: la stessa risposta di un regno che non c'è (il nome non si rivela)."""
    if rid is None:
        raise RegnoNonValido("Scegli il regno di partenza.")
    try:
        vid = regno_sceglibile(db, rid, "Regno di partenza")
    except RegnoNonValido:
        raise RegnoNonValido("Regno inesistente.") from None
    r = regno(db, vid)
    if r.accesso == "nascosto":
        raise RegnoNonValido("Regno inesistente.")
    if r.accesso not in SCEGLIBILI:
        motivo = f": {r.motivo.rstrip('.')}." if r.motivo else "."
        raise RegnoNonValido(f"Non si può partire da {r.voce.nome}, chiuso dal Master{motivo}")
    return vid


def nomi(db: Session) -> list[str]:
    """I nomi dei regni non archiviati (le opzioni «origine» delle bozze della Forgia, che sono testi)."""
    return [r.voce.nome for r in tutti(db, archiviati=False)]


def pubblico(db: Session, r: Regno, pg: Character | None = None, lettore=None, *,
             ignoti: dict[int, str] | None = None) -> dict:
    """**Ciò che un giocatore sa di un regno** (D308): identità, forma di governo, culto, moneta, popoli, chi siede, le
    relazioni in corso che il PG con cui guarda conosce (D373, la visione: le pubbliche e quelle che il Master gli ha
    rivelato; senza PG le pubbliche). Le statistiche del dominio, i possedimenti, il mercato e la storia sono del
    Master. D489: un regno nascosto che chi guarda non conosce è il posto «????» (`PUBBLICO_IGNOTO`); un regno
    nascosto nominato da un regno che vede (una relazione, un seggio) è «????» (`maschera`). `ignoti`: i regni
    nascosti che chi guarda non conosce, se già letti (il Master che non guarda con un PG: `{}`)."""
    from . import visione as V  # import locale: la visione legge i regni
    lettore = lettore or V.Lettore(db, pg)
    rid = r.voce_id
    ignoti = lettore.regni_ignoti() if ignoti is None else ignoti
    if rid in ignoti:
        return dict(PUBBLICO_IGNOTO)
    culti = _culti(db, rid)
    # D511: chi siede in un seggio, se è un PNG, con i nomi che conosce il PG con cui si guarda (app/png_nomi.py)
    from . import png_nomi
    nomi = png_nomi.Nomi(db, lettore.oss) if getattr(lettore, "oss", None) is not None else None
    return maschera({"id": rid, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "",
                     "opportunita": r.opportunita,
                     "forma_governo": _voce_breve(db, r.forma_governo_id), "culto": culto_maggioritario(culti),
                     "culti": culti, **moneta_api(db, r), "popoli": _popoli(db, rid),
                     "seggi": [{"id": s.id, "nome": s.nome, "occupante": _occupante_pubblico(db, s, nomi)}
                               for s in seggi_di(db, rid)],
                     "relazioni": _relazioni(db, rid, lettore=lettore, storia=False)}, ignoti)


def _occupante_pubblico(db: Session, s: Seggio, nomi=None) -> dict | None:
    """Chi siede, come lo sa il giocatore: di un PNG il nome (D511: quello che conosce, con `nomi`), non l'id."""
    tipo, x = occupante_di(db, s)
    if x is None:
        return None
    return {"tipo": tipo, "nome": nomi(x) if tipo == "npc" and nomi is not None else _nome_entita(db, tipo, x)}


def pubblici(db: Session, pg: Character | None = None, *, master: bool = False) -> list[dict]:
    """I regni come li sa chi guarda (D308). D489: i nascosti che non conosce sono posti «????» in fondo all'elenco,
    come alla creazione: nemmeno la posizione nell'ordine alfabetico dice il nome. `master` (il Master che non guarda
    con un PG): tutti, con il loro nome."""
    from . import visione as V
    lettore = V.Lettore(db, pg)
    ignoti = {} if master and pg is None else lettore.regni_ignoti()
    noti = [pubblico(db, r, lettore=lettore, ignoti=ignoti) for r in tutti(db, archiviati=False)
            if r.voce_id not in ignoti]
    return noti + [dict(PUBBLICO_IGNOTO) for r in tutti(db, archiviati=False) if r.voce_id in ignoti]


# ---------------------------------------------------------------- i regni nascosti per chi non li conosce (D489)

SEGNAPOSTO = "????"
# il posto di un regno nascosto in `pubblici`: niente id, nome, testi né dati
PUBBLICO_IGNOTO = {"id": None, "nome": SEGNAPOSTO, "nascosto": True, "descrizione": "", "opportunita": "",
                   "forma_governo": None, "culto": None, "culti": [], "moneta": None, "baratto": False,
                   "moneta_definita": False, "popoli": [], "seggi": [], "relazioni": []}


def ignoti_a(db: Session, pgs, *, master: bool = False) -> dict[int, str]:
    """{id: nome} dei regni nascosti che nessuno dei PG `pgs` conosce (D489); il Master che non guarda con un PG:
    nessuno. Senza PG: tutti i nascosti."""
    from . import visione as V  # import locale: la visione legge i regni
    if master or db.scalar(select(Regno.voce_id).where(Regno.accesso == "nascosto").limit(1)) is None:
        return {}
    pgs = [p for p in pgs or [] if p is not None]
    if not pgs:
        return V.Lettore(db, None).regni_ignoti()
    out: dict[int, str] | None = None
    for p in pgs:
        suoi = V.Lettore(db, p).regni_ignoti()
        out = dict(suoi) if out is None else {k: v for k, v in out.items() if k in suoi}
    return out or {}


def maschera(x: Any, ignoti: dict[int, str]) -> Any:
    """**D489: un'uscita per il giocatore senza i regni nascosti che non conosce.** Percorre la risposta: un oggetto
    che indica uno di quei regni (il suo id e il suo nome, come `regno_breve`, `entita_api` o un bersaglio) diventa
    `{…, id: null, nome: "????", nascosto: true}` (gli altri campi restano, vuotati se ne parlano); in ogni testo il
    nome diventa «????». Il Master non ha ignoti: la risposta resta com'è."""
    if not ignoti:
        return x
    import re
    nomi = sorted({n for n in ignoti.values() if n}, key=len, reverse=True)
    trova = re.compile("|".join(rf"(?<!\w){re.escape(n)}(?!\w)" for n in nomi)) if nomi else None

    def testo(t: str) -> str:
        return trova.sub(SEGNAPOSTO, t) if trova is not None else t

    def giro(v: Any) -> Any:
        if isinstance(v, dict):
            vid = v.get("id")
            if isinstance(vid, int) and not isinstance(vid, bool) and vid in ignoti and v.get("nome") == ignoti[vid]:
                return {**{k: giro(w) for k, w in v.items() if k not in ("id", "nome")},
                        "id": None, "nome": SEGNAPOSTO, "nascosto": True}
            return {k: giro(w) for k, w in v.items()}
        if isinstance(v, list):
            return [giro(w) for w in v]
        if isinstance(v, tuple):
            return tuple(giro(w) for w in v)
        if isinstance(v, str):
            return testo(v)
        return v
    return giro(x)


def parte_del_regno(db: Session, pg: Character, r: Regno) -> str:
    """**D489: il PG è parte del regno?** Il perché (per `visione.spiega`), "" se no: ne è cittadino, ne è partito
    (il suo regno di partenza), ha una reputazione verso il regno (D521), ne è membro, ha un
    possedimento nelle sue terre (un suo possedimento sta dentro uno del regno) o ne è vassallo (anche lungo la
    catena: i suoi possedimenti sono nel dominio del regno, D292), siede in un suo seggio.
    **D521: un PG conosce i regni a cui è legato** (quello da cui è partito, quello di cui è cittadino, quelli verso
    cui ha una reputazione), anche se il Master li ha nascosti."""
    rid = r.voce_id
    if pg.cittadinanza_id == rid:
        return "Ne è cittadino"
    if pg.regno_di_partenza_id == rid:  # risposta dell'autore del 07/12 (D521): partirne basta a conoscerlo
        return "Ne è partito"
    if db.scalar(select(Reputazione.id).where(Reputazione.pg_id == pg.id, Reputazione.regno_id == rid)
                 .limit(1)) is not None:
        return "Ha una reputazione verso il regno"
    if OR.riga_di(db, r, pg) is not None:
        return "Ne è membro"
    if db.scalar(select(Seggio.id).where(Seggio.regno_id == rid, Seggio.pg_id == pg.id).limit(1)) is not None:
        return "Siede in un suo seggio"
    for p in db.scalars(select(Possedimento).where(Possedimento.pg_id == pg.id)):
        visti: set[int] = set()
        c = db.get(Possedimento, p.contenitore_id) if p.contenitore_id else None
        while c is not None and c.id not in visti:
            if c.regno_id == rid:
                return "Ha un possedimento nelle sue terre"
            visti.add(c.id)
            c = db.get(Possedimento, c.contenitore_id) if c.contenitore_id else None
    tipo, eid, visti_v = "pg", pg.id, set()
    while (tipo, eid) not in visti_v:
        visti_v.add((tipo, eid))
        v = _signore_attuale(db, tipo, eid)
        if v is None:
            break
        tipo, x = _lato(db, v, "signore")
        if x is None:
            break
        eid = _id_di(tipo, x)
        if tipo == "regno" and eid == rid:
            return "Ne è vassallo"
    return ""


# ---------------------------------------------------------------- relazioni (D296)

def inizia_relazione(db: Session, rid, altro_id, tipo_id, *, pubblica: bool = True, nota: str = "") -> RegnoRelazione:
    """Una relazione comincia adesso sull'orologio. È un avviso finché il Master non la segna vista (D302)."""
    r, a = regno(db, rid), regno(db, altro_id)
    if r.voce_id == a.voce_id:
        raise RegnoNonValido("Una relazione è fra due regni diversi.")
    t = _pezzo(db, tipo_id, "tipo_relazione", vuoto=False, nuovo=True)
    x = RegnoRelazione(regno_id=r.voce_id, altro_id=a.voce_id, tipo_id=t.id, dall_ora=_adesso(db), pubblica=pubblica,
                       vista=False, nota=_testo(nota, NOTA_MAX, "La nota"))
    db.add(x)
    db.flush()
    return x


def _chiudi(db: Session, x: RegnoRelazione | Vassallaggio, gia: str) -> None:
    """Una riga che è presente e storia insieme (una relazione, un vassallaggio: `all_ora` vuota = in corso, scelta
    4016) finisce adesso sull'orologio, mai prima del suo inizio. Già finita è un 409 con le parole `gia`."""
    if x.all_ora is not None:
        raise Conflitto(gia)
    x.all_ora = max(_adesso(db), x.dall_ora)


def _relazione(db: Session, xid) -> RegnoRelazione:
    x = per_id(db, RegnoRelazione, xid)
    if x is None:
        raise RegnoNonValido("Relazione non trovata.")
    return x


def finisci_relazione(db: Session, xid) -> RegnoRelazione:
    """La relazione finisce adesso: resta come storia (D296), e la fine è un avviso finché il Master non la vede."""
    x = _relazione(db, xid)
    _chiudi(db, x, "La relazione è già finita.")
    x.vista = False
    db.flush()
    return x


def modifica_relazione(db: Session, xid, **campi) -> RegnoRelazione:
    """`vista` (l'avviso visto), `pubblica`, `nota`."""
    x = _relazione(db, xid)
    if "vista" in campi:
        x.vista = bool(campi["vista"])
    if "pubblica" in campi:
        x.pubblica = bool(campi["pubblica"])
    if "nota" in campi:
        x.nota = _testo(campi["nota"], NOTA_MAX, "La nota")
    db.flush()
    return x


def elimina_relazione(db: Session, xid) -> None:
    """Toglie una relazione scritta per sbaglio (la storia vera si fa finendola)."""
    db.delete(_relazione(db, xid))
    db.flush()


# ---------------------------------------------------------------- possedimenti (D293, D295, D304, D307)

def possedimento(db: Session, pid) -> Possedimento:
    p = per_id(db, Possedimento, pid)
    if p is None:
        raise RegnoNonValido("Possedimento non trovato.")
    return p


def posizione_di(db: Session, p: Possedimento) -> PossedimentoPosizione | None:
    """La posizione di adesso: la riga senza fine."""
    return db.scalar(select(PossedimentoPosizione).where(PossedimentoPosizione.possedimento_id == p.id,
                                                         PossedimentoPosizione.a_ora.is_(None))
                     .order_by(PossedimentoPosizione.da_ora.desc(), PossedimentoPosizione.id.desc()))


def _posizione_api(db: Session, x: PossedimentoPosizione | None) -> dict | None:
    if x is None:
        return None
    return {"piano": _voce_breve(db, x.piano_id), "x": x.x, "y": x.y, "da_ora": x.da_ora, "a_ora": x.a_ora}


def misure_di(db: Session, pids: list[int]) -> dict[int, dict[int, float]]:
    out: dict[int, dict[int, float]] = {}
    if pids:
        for m in db.scalars(select(PossedimentoMisura).where(PossedimentoMisura.possedimento_id.in_(pids))):
            out.setdefault(m.possedimento_id, {})[m.misura_id] = m.valore
    return out


def _posizioni_di(db: Session, pids: list[int]) -> dict[int, PossedimentoPosizione]:
    """`posizione_di` per più possedimenti in una lettura: {id: la posizione di adesso}."""
    out: dict[int, PossedimentoPosizione] = {}
    if pids:
        for x in db.scalars(select(PossedimentoPosizione).where(PossedimentoPosizione.possedimento_id.in_(pids),
                                                                PossedimentoPosizione.a_ora.is_(None))
                            .order_by(PossedimentoPosizione.da_ora.desc(), PossedimentoPosizione.id.desc())):
            out.setdefault(x.possedimento_id, x)
    return out


def possedimento_api(db: Session, p: Possedimento, *, storia_: bool = False, misure: dict | None = None,
                     posizioni: dict | None = None) -> dict:
    """Il possedimento per il Master. `misure` e `posizioni` (di `misure_di` e `_posizioni_di`) li passa chi ne
    serializza tanti, letti una volta per tutti."""
    t = _tipi(db).get(p.tipo_id) or db.get(TipoPossedimento, p.tipo_id)
    misure = misure if misure is not None else misure_di(db, [p.id])
    pos = posizioni.get(p.id) if posizioni is not None else posizione_di(db, p)
    ttipo, tit = titolare_di(db, p)
    atipo, amm = amministratore_di(db, p)
    cont = db.get(Possedimento, p.contenitore_id) if p.contenitore_id else None
    d = {"id": p.id, "nome": p.nome, "descrizione": p.descrizione, "tipo": _breve(t.voce),
         "contenitore": {"id": cont.id, "nome": cont.nome} if cont else None,
         "titolare": entita_api(db, ttipo, tit), "terra_di_nessuno": terra_di_nessuno(db, p),
         "amministratore": entita_api(db, atipo, amm), "capitale": bool(p.capitale), "partenza": bool(p.partenza),
         "portata": p.portata if p.portata is not None else t.portata, "portata_propria": p.portata,
         "misure": [{"misura_id": mid, "nome": nome_regno(db, mid), "valore": v}
                    for mid, v in sorted(misure.get(p.id, {}).items())],
         "posizione": _posizione_api(db, pos)}
    if storia_:
        d["posizioni"] = [_posizione_api(db, x) for x in db.scalars(
            select(PossedimentoPosizione).where(PossedimentoPosizione.possedimento_id == p.id)
            .order_by(PossedimentoPosizione.da_ora, PossedimentoPosizione.id))]
        d["storia"] = storia(db, possedimento_id=p.id)
        d["contiene"] = [{"id": x.id, "nome": x.nome} for x in db.scalars(
            select(Possedimento).where(Possedimento.contenitore_id == p.id).order_by(Possedimento.nome))]
        # D496: chi ci vive (i PNG che stanno in questo possedimento, per id)
        d["abitanti"] = [{"id": n.id, "nome": n.name, "ruolo": n.role} for n in db.scalars(
            select(Npc).where(Npc.possedimento_id == p.id).order_by(Npc.name, Npc.id))]
    return d


def possedimenti(db: Session, *, titolare: dict | None = None, contenitore_id: int | None = None) -> list[dict]:
    q = select(Possedimento).order_by(Possedimento.nome, Possedimento.id)
    if titolare is not None:
        tipo, x = risolvi(db, titolare, TITOLARI, "Titolare")
        q = q.where(getattr(Possedimento, f"{tipo}_id") == _id_di(tipo, x))
    if contenitore_id is not None:
        q = q.where(Possedimento.contenitore_id == contenitore_id)
    return _possedimenti_api(db, list(db.scalars(q)))


def _possedimenti_api(db: Session, righe: list[Possedimento]) -> list[dict]:
    pids = [p.id for p in righe]
    misure, posizioni = misure_di(db, pids), _posizioni_di(db, pids)
    return [possedimento_api(db, p, misure=misure, posizioni=posizioni) for p in righe]


def _imposta(p: Any, prefisso: str, tipi: dict, scelta: tuple[str, Any] | None) -> None:
    for t in tipi:
        setattr(p, f"{prefisso}{t}_id", None)
    if scelta is not None:
        setattr(p, f"{prefisso}{scelta[0]}_id", _id_di(*scelta))


def _contenitore(db: Session, p: Possedimento | None, cid) -> int | None:
    """Il contenitore, senza cicli: un possedimento non sta dentro se stesso né dentro ciò che contiene."""
    if cid is None:
        return None
    c = possedimento(db, cid)
    visti = set()
    x = c
    while x is not None:
        if p is not None and x.id == p.id:
            raise RegnoNonValido("Un possedimento non sta dentro se stesso, né dentro ciò che contiene.")
        if x.id in visti:
            break
        visti.add(x.id)
        x = db.get(Possedimento, x.contenitore_id) if x.contenitore_id else None
    return c.id


def _imposta_misure(db: Session, p: Possedimento, misure: dict) -> None:
    """{misura_id: valore}; un valore vuoto toglie quella misura. Le altre restano."""
    for k, v in (misure or {}).items():
        mid = int(k)
        _pezzo(db, mid, "misura", vuoto=False)
        riga = db.get(PossedimentoMisura, (p.id, mid))
        if v is None:
            if riga is not None:
                db.delete(riga)
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise RegnoNonValido("Il valore di una misura è un numero.")
        if riga is None:
            db.add(PossedimentoMisura(possedimento_id=p.id, misura_id=mid, valore=float(v)))
        else:
            riga.valore = float(v)
    db.flush()


def crea_possedimento(db: Session, nome: str, tipo_id, *, descrizione: str = "", contenitore_id=None,
                      titolare: dict | None = None, amministratore: dict | None = None, capitale: bool = False,
                      portata=None, misure: dict | None = None, posizione: dict | None = None,
                      partenza: bool = False) -> Possedimento:
    """Un possedimento nuovo. Con un titolare, la sua prima riga di storia dice che è passato a lui."""
    t = _tipo_possedimento(db, tipo_id)
    if t.voce.stato == "archiviata":
        raise RegnoNonValido(f"«{t.voce.nome}» è archiviato: riportalo nel catalogo prima di sceglierlo.")
    p = Possedimento(nome=_nome(nome), descrizione=_testo(descrizione, TESTO_MAX, "La descrizione"), tipo_id=t.voce_id,
                     contenitore_id=_contenitore(db, None, contenitore_id), capitale=bool(capitale),
                     partenza=bool(partenza), portata=_non_negativo(portata, "La portata"), creato_at=_ora())
    _imposta(p, "amm_", AMMINISTRATORI, risolvi(db, amministratore, AMMINISTRATORI, "Amministratore"))
    db.add(p)
    db.flush()
    _imposta_misure(db, p, misure or {})
    if posizione is not None:
        sposta(db, p.id, **posizione)
    if titolare is not None:
        passa_di_mano(db, p.id, titolare, motivo="")
    return p


def modifica_possedimento(db: Session, pid, **campi) -> Possedimento:
    """`nome`, `descrizione`, `tipo_id`, `contenitore_id`, `amministratore` (D307), `capitale`, `portata`, `misure`.
    Il titolare cambia solo con un passaggio di mano (`passa_di_mano`), che resta nella storia (D296)."""
    p = possedimento(db, pid)
    if "nome" in campi:
        p.nome = _nome(campi["nome"])
    if "descrizione" in campi:
        p.descrizione = _testo(campi["descrizione"], TESTO_MAX, "La descrizione")
    if "tipo_id" in campi:
        nuovo = _tipo_possedimento(db, campi["tipo_id"]).voce_id
        if nuovo != p.tipo_id:
            from . import fonti_mondo  # D515: chi ci vive o ci si trova riceve ciò che il tipo nuovo concede
            with fonti_mondo.cambio(db, *fonti_mondo.abitanti(db, p.id)):
                p.tipo_id = nuovo
                db.flush()
    if "contenitore_id" in campi:
        nuovo_c = _contenitore(db, p, campi["contenitore_id"])
        if nuovo_c != p.contenitore_id:
            from . import fonti_mondo  # D525: chi ci vive vive anche nei luoghi che lo contengono, e quelli cambiano
            with fonti_mondo.cambio(db, *fonti_mondo.abitanti(db, p.id)):
                p.contenitore_id = nuovo_c
                db.flush()
    if "amministratore" in campi:
        _imposta(p, "amm_", AMMINISTRATORI, risolvi(db, campi["amministratore"], AMMINISTRATORI, "Amministratore"))
    if "capitale" in campi:
        p.capitale = bool(campi["capitale"])
    if "partenza" in campi:  # D527
        p.partenza = bool(campi["partenza"])
    if "portata" in campi:
        p.portata = _non_negativo(campi["portata"], "La portata")
    db.flush()
    if "misure" in campi:
        _imposta_misure(db, p, campi["misure"] or {})
    return p



# ---------------------------------------------------------------- cambi in blocco (D495)

IN_BLOCCO_MAX = 200
CAMPI_IN_BLOCCO = {"regni": ("accesso", "motivo", "archiviato"),
                   "possedimenti": ("tipo_id", "contenitore_id", "amministratore")}


def _valore_leggibile(db: Session, campo: str, v) -> str:
    if v is None or v == "":
        return "nessuno"
    if campo == "accesso":
        return str(v).capitalize()
    if campo == "archiviato":
        return "archiviati" if v else "riportati fra i regni"
    if campo in ("tipo_id", "contenitore_id"):
        x = per_id(db, Voce, v) if campo == "tipo_id" else per_id(db, Possedimento, v)
        return x.nome if x else str(v)
    if campo == "amministratore":
        return _nome_entita(db, v["tipo"], _entita(db, v["tipo"], v["id"]))
    return str(v)


_ETICHETTE_CAMPO = {"accesso": "accesso", "motivo": "motivo", "archiviato": "", "tipo_id": "tipo",
                    "contenitore_id": "dentro", "amministratore": "amministratore"}


def in_blocco(db: Session, cosa: str, ids: list[int], campi: dict, *, nota: str = "") -> dict:
    """**Un cambio su più righe insieme** (D495): gli stessi campi a ogni regno (`cosa` = "regni") o possedimento
    ("possedimenti"), con le regole della modifica di uno solo. **Tutto o niente**: se una riga è rifiutata non
    cambia nessuna, e il rifiuto dice quale. **Un evento solo** nella storia, con le righe e i campi.
    {cambiati, evento_id}."""
    ammessi = CAMPI_IN_BLOCCO[cosa]
    ids = list(dict.fromkeys(ids))
    if not ids:
        raise RegnoNonValido("Scegli almeno una riga.")
    if len(ids) > IN_BLOCCO_MAX:
        raise RegnoNonValido(f"Al più {IN_BLOCCO_MAX} righe per volta.")
    if not campi:
        raise RegnoNonValido("Scegli che cosa cambiare.")
    fuori = sorted(set(campi) - set(ammessi))
    if fuori:
        raise RegnoNonValido(f"In blocco si cambiano solo: {', '.join(ammessi)} (non {', '.join(fuori)}).")
    applica, nome_di = ((modifica, lambda x: x.voce.nome) if cosa == "regni"
                        else (modifica_possedimento, lambda x: x.nome))
    nomi: list[str] = []
    sp = db.begin_nested()
    for i in ids:
        try:
            nomi.append(nome_di(applica(db, i, **campi)))
        except RegnoNonValido as ex:
            sp.rollback()
            raise type(ex)(f"Nessuna riga è cambiata. Riga {len(nomi) + 1} di {len(ids)}: {ex}") from None
    sp.commit()
    parti = [f"{_ETICHETTE_CAMPO[c]} {_valore_leggibile(db, c, v)}".strip() for c, v in campi.items()]
    testo = f"{len(ids)} {cosa if len(ids) > 1 else cosa[:-1] + 'o'}: {', '.join(parti)}"
    e = RegnoEvento(ora=_adesso(db), creato_at=_ora(), genere="registrazione",
                    dati={"testo": testo, "in_blocco": {"cosa": cosa, "ids": ids, "nomi": nomi, "campi": campi}},
                    nota=_testo(nota, NOTA_MAX, "La nota"))
    db.add(e)
    db.flush()
    return {"cambiati": len(ids), "evento_id": e.id, "testo": testo}

def passa_di_mano(db: Session, pid, titolare: dict | None, *, motivo: str = "") -> Possedimento:
    """**Un passaggio di mano** (D293, D296, D304): il titolare diventa quello indicato (vuoto = nessuno: terra di
    nessuno), adesso sull'orologio, con la storia (chi lo teneva, chi lo tiene, il motivo: una conquista, un'eredità).
    La capitale resta del titolare di prima: chi la prende non ne fa la sua capitale da sé."""
    p = possedimento(db, pid)
    scelta = risolvi(db, titolare, TITOLARI, "Titolare")
    da_tipo, da = titolare_di(db, p)
    if scelta is not None and da is not None and scelta[0] == da_tipo and _id_di(*scelta) == _id_di(da_tipo, da):
        raise Conflitto(f"{_nome_entita(db, da_tipo, da)} tiene già {p.nome}.")
    if scelta is not None and scelta[0] == "regno" and archiviato(scelta[1]):
        raise RegnoNonValido(f"{scelta[1].voce.nome} è archiviato: un regno sparito non prende possedimenti.")
    if da is not None:
        p.capitale = False
    _imposta(p, "", TITOLARI, scelta)
    db.add(RegnoEvento(ora=_adesso(db), creato_at=_ora(), genere="passaggio", possedimento_id=p.id,
                       regno_id=(scelta[1].voce_id if scelta and scelta[0] == "regno" else
                                 da.voce_id if da_tipo == "regno" else None),
                       da_nome=_nome_entita(db, da_tipo, da) if da is not None else "",
                       a_nome=_nome_entita(db, *scelta) if scelta is not None else "",
                       dati={"da": entita_api(db, da_tipo, da), "a": entita_api(db, *scelta) if scelta else None,
                             "possedimento": p.nome},
                       nota=_testo(motivo, NOTA_MAX, "Il motivo")))
    db.flush()
    # D481: il PG che lo lascia e quello che lo prende toccano il luogo (e il regno che entra o esce)
    regni_ = [x for t, x in ((da_tipo, da), scelta or (None, None)) if t == "regno"]
    _tocchi_tempo(db, [(da_tipo, da), scelta or (None, None)], [p, *regni_])
    return p


def _tocchi_tempo(db: Session, chi: list[tuple], entita: list) -> None:
    """D481: ogni PG fra `chi` ([(tipo, entità)]) tocca `entita` al suo presente: un contatto se un altro PG le ha già
    toccate più avanti (app/presenti.py, solo un avviso)."""
    from . import presenti  # import locale: i presenti non servono al resto dei regni
    for tipo, x in chi:
        if tipo == "pg" and x is not None:
            presenti.tocca(db, x, entita)


def sposta(db: Session, pid, *, piano_id, x, y) -> Possedimento:
    """**Il possedimento si sposta** (D295; la mappa emergente): la posizione di adesso finisce adesso e ne comincia
    una nuova (un'orda, una nave). Spostato due volte nella stessa ora, conta l'ultima."""
    p = possedimento(db, pid)
    piano = _pezzo(db, piano_id, "piano", vuoto=False, nuovo=True)
    for v, cosa in ((x, "x"), (y, "y")):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise RegnoNonValido(f"La coordinata {cosa} è un numero.")
    adesso = _adesso(db)
    ora_ = posizione_di(db, p)
    if ora_ is not None and ora_.da_ora >= adesso:
        ora_.piano_id, ora_.x, ora_.y = piano.id, float(x), float(y)
    else:
        if ora_ is not None:
            ora_.a_ora = adesso
        db.add(PossedimentoPosizione(possedimento_id=p.id, piano_id=piano.id, x=float(x), y=float(y), da_ora=adesso))
    db.flush()
    return p


def elimina_possedimento(db: Session, pid) -> None:
    """Toglie un possedimento (scritto per sbaglio): ciò che conteneva resta senza contenitore, la storia resta con il
    nome (`regno_evento.dati`). D496: i legami che lo hanno per capo li toglie la rotta (`routers/regni.py`)."""
    p = possedimento(db, pid)
    db.delete(p)
    db.flush()


# ---------------------------------------------------------------- vassallaggio (D293, D306)

def _vassallaggio(db: Session, vid) -> Vassallaggio:
    v = per_id(db, Vassallaggio, vid)
    if v is None:
        raise RegnoNonValido("Vassallaggio non trovato.")
    return v


def _lato(db: Session, v: Vassallaggio, lato: str) -> tuple[str, Any] | tuple[None, None]:
    return _da_colonne(db, {t: getattr(v, f"{lato}_{t}_id") for t in TITOLARI})


def _k(tipo: str, x: Any) -> tuple[str, int]:
    """La chiave di un titolare: (tipo, id)."""
    return tipo, _id_di(tipo, x)


def _vassalli_diretti(db: Session, tipo: str, eid: int) -> list[Vassallaggio]:
    col = getattr(Vassallaggio, f"signore_{tipo}_id")
    return list(db.scalars(select(Vassallaggio).where(col == eid, Vassallaggio.all_ora.is_(None))
                           .order_by(Vassallaggio.id)))


def _signore_attuale(db: Session, tipo: str, eid: int) -> Vassallaggio | None:
    col = getattr(Vassallaggio, f"vassallo_{tipo}_id")
    return db.scalar(select(Vassallaggio).where(col == eid, Vassallaggio.all_ora.is_(None)))


def crea_vassallaggio(db: Session, vassallo: dict, signore: dict, *, nota: str = "") -> Vassallaggio:
    """Il vassallo giura al signore, adesso. Un titolare ha un signore alla volta; la catena non torna su se stessa."""
    vt, vx = risolvi(db, vassallo, TITOLARI, "Vassallo")
    st, sx = risolvi(db, signore, TITOLARI, "Signore")
    kv, ks = _k(vt, vx), _k(st, sx)
    if kv == ks:
        raise RegnoNonValido("Nessuno è vassallo di se stesso.")
    if _signore_attuale(db, *kv) is not None:
        raise Conflitto(f"{_nome_entita(db, vt, vx)} è già vassallo di qualcuno: rompi prima quel vassallaggio.")
    # il signore non deve stare sotto il vassallo lungo la catena
    x = ks
    visti = set()
    while x is not None and x not in visti:
        visti.add(x)
        if x == kv:
            raise RegnoNonValido("La catena dei vassallaggi non torna su se stessa.")
        sopra = _signore_attuale(db, *x)
        x = _k(*_lato(db, sopra, "signore")) if sopra is not None else None
    v = Vassallaggio(dall_ora=_adesso(db), nota=_testo(nota, NOTA_MAX, "La nota"),
                     **{f"vassallo_{vt}_id": kv[1], f"signore_{st}_id": ks[1]})
    db.add(v)
    db.flush()
    return v


def rompi_vassallaggio(db: Session, vid) -> Vassallaggio:
    """Il vassallaggio si rompe adesso (D293: un confine cambia); resta come storia. I suoi inneschi si fermano."""
    v = _vassallaggio(db, vid)
    _chiudi(db, v, "Il vassallaggio è già rotto.")
    for i in inneschi.elenco(db, vassallaggio_id=v.id):
        i.attivo = False
    db.flush()
    return v


def elimina_vassallaggio(db: Session, vid) -> None:
    db.delete(_vassallaggio(db, vid))
    db.flush()


def vassallaggio_api(db: Session, v: Vassallaggio) -> dict:
    return {"id": v.id, "vassallo": entita_api(db, *_lato(db, v, "vassallo")),
            "signore": entita_api(db, *_lato(db, v, "signore")), "dall_ora": v.dall_ora, "all_ora": v.all_ora,
            "in_corso": v.all_ora is None, "nota": v.nota,
            "contratto": [inneschi.api(db, i) for i in inneschi.elenco(db, vassallaggio_id=v.id)]}


def vassallaggi_di(db: Session, tipo: str, eid: int) -> list[dict]:
    """I vassallaggi in cui il titolare è vassallo o signore, anche rotti (la storia)."""
    q = select(Vassallaggio).where(or_(getattr(Vassallaggio, f"vassallo_{tipo}_id") == eid,
                                       getattr(Vassallaggio, f"signore_{tipo}_id") == eid))
    return [vassallaggio_api(db, v) for v in db.scalars(q.order_by(Vassallaggio.dall_ora, Vassallaggio.id))]


def vassallaggi(db: Session) -> list[dict]:
    return [vassallaggio_api(db, v) for v in db.scalars(select(Vassallaggio).order_by(Vassallaggio.id))]


# ---------------------------------------------------------------- il dominio (D292, D293, D294)

def pezzi_del_titolare(db: Session, tipo: str, x: Any) -> list[int]:
    """**I pezzi di un titolare che agiscono sul suo dominio** (D290, D527): per un regno la sua forma di governo; per
    ogni titolare i tipi dei suoi possedimenti, una volta per possedimento. Non quelli dei vassalli."""
    out = [x.forma_governo_id] if tipo == "regno" and x.forma_governo_id is not None else []
    eid = x.voce_id if tipo == "regno" else x.id
    return out + list(db.scalars(select(Possedimento.tipo_id).where(getattr(Possedimento, f"{tipo}_id") == eid)
                                 .order_by(Possedimento.id)))


def dominio(db: Session, tipo: str, eid: int, *, _visti: set | None = None) -> dict:
    """**Il dominio di un titolare** (D292, D293): i suoi possedimenti più, lungo la catena, quelli dei suoi vassalli;
    le **statistiche** sono la somma dei numeri di tutti quei possedimenti, poi i modificatori dei pezzi del titolare
    (somma, poi aumento in percentuale); le **province** (D294) sono quelle con un nome (i suoi possedimenti di un tipo
    che emerge da un altro) e quelle emerse (ogni `emerge_soglia` possedimenti suoi del tipo `emerge_da`). La stessa
    funzione per un barone e per un impero.

    Ogni dominio si calcola una volta per sessione finché nessuno scrive (scelta 4105): gli avvisi e il dettaglio di
    un regno chiedevano lo stesso dominio di un vassallo più volte, risalendo ogni volta la catena. Il ricordo vale
    per chi chiede con dei titolari già visti (`_visti`, la difesa dai cicli) solo se nessuno di quelli sta nel suo
    sottoalbero: altrimenti si ricalcola come sempre."""
    visti = _visti if _visti is not None else set()
    d, nodi = memo.di_sessione(db, ("regni.dominio", tipo, eid), lambda: _dominio_nodi(db, tipo, eid))
    if not nodi.isdisjoint(visti):
        return _dominio(db, tipo, eid, visti)
    visti |= nodi
    return d


def _dominio_nodi(db: Session, tipo: str, eid: int) -> tuple[dict, frozenset]:
    """Il dominio calcolato da capo e i titolari che ha visitato (lui compreso)."""
    visti: set = set()
    d = _dominio(db, tipo, eid, visti)
    return d, frozenset(visti)


def _dominio(db: Session, tipo: str, eid: int, visti: set) -> dict:
    x = _entita(db, tipo, eid) if tipo in TITOLARI else None
    if x is None:
        raise RegnoNonValido("Titolare non trovato.")
    visti.add((tipo, eid))
    propri = list(db.scalars(select(Possedimento).where(getattr(Possedimento, f"{tipo}_id") == eid)
                             .order_by(Possedimento.nome, Possedimento.id)))
    vassalli = []
    tutti_ids = [p.id for p in propri]
    for v in _vassalli_diretti(db, tipo, eid):
        vt, vx = _lato(db, v, "vassallo")
        if vx is None or (vt, _id_di(vt, vx)) in visti:
            continue
        sub = dominio(db, vt, _id_di(vt, vx), _visti=visti)
        vassalli.append({"vassallaggio_id": v.id, **sub})
        tutti_ids += sub["_possedimenti"]
    base: dict[int, float] = {}
    for numeri in misure_di(db, tutti_ids).values():
        for mid, val in numeri.items():
            base[mid] = base.get(mid, 0.0) + val
    pezzi_suoi = pezzi_del_titolare(db, tipo, x)
    per_fonte: dict[int, list[MisuraModificatore]] = {}
    for m in db.scalars(select(MisuraModificatore).where(MisuraModificatore.fonte_id.in_(set(pezzi_suoi)))
                        .order_by(MisuraModificatore.id)):
        per_fonte.setdefault(m.fonte_id, []).append(m)
    mods = [m for fid in pezzi_suoi for m in per_fonte.get(fid, [])]  # ogni possedimento porta i suoi (D527)
    statistiche = []
    for mid in sorted(set(base) | {m.misura_id for m in mods}, key=lambda i: nome_regno(db, i)):
        suoi = [m for m in mods if m.misura_id == mid]
        somma = sum(m.valore for m in suoi if m.tipo == "somma")
        aumento = sum(m.valore for m in suoi if m.tipo == "aumenta")
        valore = (base.get(mid, 0.0) + somma) * (1 + aumento / 100)
        statistiche.append({"misura_id": mid, "nome": nome_regno(db, mid), "base": base.get(mid, 0.0),
                            "valore": round(valore, 4),
                            "modificatori": [{**_mod_api(db, m), "fonte": nome_regno(db, m.fonte_id)} for m in suoi]})
    return {"titolare": entita_api(db, tipo, x),
            "possedimenti": [{"id": p.id, "nome": p.nome, "tipo": nome_regno(db, p.tipo_id)} for p in propri],
            "vassalli": [{k: v for k, v in s.items() if k != "_possedimenti"} for s in vassalli],
            "statistiche": statistiche, "province": _province(db, propri),
            "_possedimenti": tutti_ids}


def dominio_api(db: Session, tipo: str, eid: int) -> dict:
    d = dominio(db, tipo, eid)
    d.pop("_possedimenti", None)
    return d


def _province(db: Session, propri: list[Possedimento]) -> dict:
    """D294: le province con un nome (i possedimenti di un tipo che emerge da un altro) e quelle emerse."""
    emergenti = [t for t in _tipi(db).values() if t.emerge_da_id is not None]
    con_nome = [{"id": p.id, "nome": p.nome, "tipo": nome_regno(db, p.tipo_id)} for p in propri
                if any(t.voce_id == p.tipo_id for t in emergenti)]
    emerse = []
    for t in emergenti:
        conta = sum(1 for p in propri if p.tipo_id == t.emerge_da_id)
        if conta >= t.emerge_soglia:
            emerse.append({"tipo_id": t.voce_id, "tipo": t.voce.nome, "quante": conta // t.emerge_soglia,
                           "da_tipo": nome_regno(db, t.emerge_da_id), "conta": conta, "soglia": t.emerge_soglia})
    return {"con_nome": con_nome, "emerse": emerse}


# ---------------------------------------------------------------- seggi e successione (D297, D300, D301)

def seggi_di(db: Session, rid: int) -> list[Seggio]:
    return list(db.scalars(select(Seggio).where(Seggio.regno_id == rid).order_by(Seggio.ordine, Seggio.id)))


def seggi_di_tutte(db: Session) -> list[dict]:
    """I seggi di **ogni** organizzazione (regni, associazioni, casati, party), per i menu che scelgono un seggio: chi
    amministra un possedimento (D307), chi elegge. Dal tavolo simulato del 07/12: il seggio del consiglio di un
    villaggio non si poteva scegliere come amministratore perché i menu leggevano solo i seggi dei regni."""
    return [{"id": s.id, "nome": s.nome, "regno_id": s.regno_id, "organizzazione": nome_regno(db, s.regno_id)}
            for s in db.scalars(select(Seggio).order_by(Seggio.regno_id, Seggio.ordine, Seggio.id))]


def seggio(db: Session, sid) -> Seggio:
    s = per_id(db, Seggio, sid)
    if s is None:
        raise RegnoNonValido("Seggio non trovato.")
    return s


def occupante_di(db: Session, s: Seggio) -> tuple[str, Any] | tuple[None, None]:
    return _da_colonne(db, {"pg": s.pg_id, "npc": s.npc_id})


def scadenza(s: Seggio) -> int | None:
    """L'ora in cui finisce il mandato di chi siede (D300); None a vita o con il seggio vuoto."""
    return inneschi.fine(s.insediato_ora, s.mandato_s) if (s.pg_id or s.npc_id) else None


def _elettori_righe(db: Session, s: Seggio) -> list[SeggioElettore]:
    """Chi sceglie per il seggio, in ordine di id. Le righe di tutti i seggi si leggono una volta per sessione finché
    nessuno scrive (scelta 4104): un elenco di regni chiedeva quelle di ogni seggio."""
    def calcola() -> dict[int, list[SeggioElettore]]:
        out: dict[int, list[SeggioElettore]] = {}
        for e in db.scalars(select(SeggioElettore).order_by(SeggioElettore.id)):
            out.setdefault(e.seggio_id, []).append(e)
        return out
    return list(memo.di_sessione(db, "regni.elettori", calcola, copia=False).get(s.id, []))


def _flag_legge(db: Session, legge: Voce) -> list[str]:
    """I flag di successione di una legge (D300), letti una volta per sessione finché nessuno scrive."""
    return memo.di_sessione(db, ("regni.flag_legge", legge.id),
                            lambda: [f for f in catalogo.flag_di(db, [legge.id]).get(legge.id, []) if f in FLAG_LEGGE])


def seggio_api(db: Session, s: Seggio) -> dict:
    adesso = _adesso(db)
    legge = db.get(Voce, s.legge_id) if s.legge_id else None
    fine = scadenza(s)
    return {"id": s.id, "regno_id": s.regno_id, "nome": s.nome, "descrizione": s.descrizione, "ordine": s.ordine,
            "titolo": _voce_breve(db, s.titolo_id),
            "legge": {"id": legge.id, "nome": legge.nome, "descrizione": legge.descrizione or "",
                      "flag": _flag_legge(db, legge)}
            if legge else None,
            "mandato_s": s.mandato_s, "occupante": entita_api(db, *occupante_di(db, s)),
            "insediato_ora": s.insediato_ora, "scade_ora": fine, "secondi_rimasti": inneschi.rimasti(fine, adesso),
            "calendario": tempo.calendario(db, fine) if fine is not None else None,
            "elettori": [_elettore_api(db, e) for e in _elettori_righe(db, s)], "facolta": list(s.facolta or [])}


def _elettore_api(db: Session, e: SeggioElettore) -> dict:
    if e.elettore_seggio_id is not None:
        x = db.get(Seggio, e.elettore_seggio_id)
        return {"tipo": "seggio", "id": x.id, "nome": _nome_entita(db, "seggio", x)}
    return {"tipo": "gruppo", "id": e.elettore_regno_id, "nome": nome_regno(db, e.elettore_regno_id)}


def crea_seggio(db: Session, rid, nome: str, *, descrizione: str = "", titolo_id=None, legge_id=None,
                mandato_s=None, ordine: int = 0, facolta: list[str] | None = None) -> Seggio:
    r = regno(db, rid)
    s = Seggio(regno_id=r.voce_id, nome=_nome(nome), descrizione=_testo(descrizione, TESTO_MAX, "La descrizione"),
               titolo_id=_titolo(db, titolo_id), legge_id=_legge(db, legge_id), mandato_s=_mandato(mandato_s),
               ordine=int(ordine or 0), facolta=_facolta(facolta))
    db.add(s)
    db.flush()
    return s


def _titolo(db: Session, tid) -> int | None:
    if tid is None:
        return None
    if per_id(db, Titolo, tid) is None:
        raise RegnoNonValido("Titolo non trovato.")
    return tid


def _legge(db: Session, lid) -> int | None:
    v = _pezzo(db, lid, "legge_successione", nuovo=True)
    return v.id if v else None


def _facolta(f) -> list[str]:
    """D322: le facoltà di un seggio, codici di `FACOLTA`, una volta ciascuna, nell'ordine di `FACOLTA`."""
    if f is None:
        return []
    if not isinstance(f, list) or any(not isinstance(x, str) for x in f):
        raise RegnoNonValido("Le facoltà di un seggio sono un elenco di codici.")
    ignote = [x for x in f if x not in FACOLTA]
    if ignote:
        raise RegnoNonValido(f"Facoltà sconosciuta: {', '.join(ignote)} (ci sono: {', '.join(FACOLTA)}).")
    return [x for x in FACOLTA if x in f]


def _mandato(m) -> int | None:
    if m is None:
        return None
    if isinstance(m, bool) or not isinstance(m, int) or m <= 0:
        raise RegnoNonValido("Il mandato è un numero intero di secondi maggiore di zero (vuoto = a vita).")
    return m


def modifica_seggio(db: Session, sid, *, applicata_da: int | None = None, **campi) -> tuple[Seggio, list[str]]:
    """`nome`, `descrizione`, `ordine`, `legge_id`, `mandato_s` (vuoto = a vita), `facolta` (D322, l'elenco intero),
    `titolo_id`: cambiando il titolo, chi siede perde quello di prima e riceve il nuovo (sedere è possedere il titolo
    del seggio, D297)."""
    s = seggio(db, sid)
    note: list[str] = []
    if "nome" in campi:
        s.nome = _nome(campi["nome"])
    if "descrizione" in campi:
        s.descrizione = _testo(campi["descrizione"], TESTO_MAX, "La descrizione")
    if "ordine" in campi:
        s.ordine = int(campi["ordine"] or 0)
    if "legge_id" in campi:
        s.legge_id = _legge(db, campi["legge_id"])
    if "mandato_s" in campi:
        s.mandato_s = _mandato(campi["mandato_s"])
    if "facolta" in campi:
        s.facolta = _facolta(campi["facolta"])
    if "titolo_id" in campi and campi["titolo_id"] != s.titolo_id:
        nuovo = _titolo(db, campi["titolo_id"])
        tipo, x = occupante_di(db, s)
        if x is not None:
            note += _togli_titolo(db, s, x)
        s.titolo_id = nuovo
        db.flush()
        if x is not None:
            note += _dai_titolo(db, s, x, applicata_da)
    db.flush()
    return s, note


def elimina_seggio(db: Session, sid) -> list[str]:
    """Toglie un seggio: chi vi sedeva perde il titolo del seggio."""
    s = seggio(db, sid)
    tipo, x = occupante_di(db, s)
    note = _togli_titolo(db, s, x) if x is not None else []
    db.delete(s)
    db.flush()
    return note


def imposta_elettori(db: Session, sid, righe: list[dict]) -> Seggio:
    """Chi sceglie (D300): [{tipo: seggio o gruppo, id}], l'elenco intero. «gruppo» = i membri di un'organizzazione
    di qualunque tipo (D332: un party, una gilda, la torre)."""
    s = seggio(db, sid)
    nuove, viste = [], set()
    for r in righe:
        tipo, eid = r.get("tipo"), r.get("id")
        if (tipo, eid) in viste:
            continue
        viste.add((tipo, eid))
        if tipo == "seggio":
            e = seggio(db, eid)
            if e.id == s.id:
                raise RegnoNonValido("Un seggio non elegge se stesso.")
            nuove.append(SeggioElettore(seggio_id=s.id, elettore_seggio_id=e.id))
        elif tipo == "gruppo":
            if per_id(db, Regno, eid) is None:
                raise RegnoNonValido("Gruppo non trovato.")
            nuove.append(SeggioElettore(seggio_id=s.id, elettore_regno_id=eid))
        else:
            raise RegnoNonValido("Un elettore è un seggio o un gruppo.")
    db.execute(delete(SeggioElettore).where(SeggioElettore.seggio_id == s.id))
    db.add_all(nuove)
    db.flush()
    return s


def _siede_altrove(db: Session, s: Seggio, x: Any) -> bool:
    """Chi siede in `s` siede anche in un altro seggio con lo stesso titolo (due torri di Valheim)."""
    col = Seggio.pg_id if isinstance(x, Character) else Seggio.npc_id
    return db.scalar(select(func.count()).select_from(Seggio).where(
        col == x.id, Seggio.titolo_id == s.titolo_id, Seggio.id != s.id)) > 0


def _togli_titolo(db: Session, s: Seggio, x: Any) -> list[str]:
    if s.titolo_id is None or titoli.possiede(db, x, s.titolo_id) is None or _siede_altrove(db, s, x):
        return []
    return titoli.togli(db, x, s.titolo_id)


def _dai_titolo(db: Session, s: Seggio, x: Any, applicata_da: int | None) -> list[str]:
    if s.titolo_id is None or titoli.possiede(db, x, s.titolo_id) is not None:
        return []
    try:
        return titoli.dai(db, x, s.titolo_id, applicata_da=applicata_da)[1]
    except titoli.TitoloNonValido as ex:
        raise RegnoNonValido(str(ex)) from None


def insedia(db: Session, sid, occupante: dict | None, *, motivo: str = "",
            applicata_da: int | None = None) -> tuple[Seggio, list[str]]:
    """**Il Master decide chi siede** (D297, D301): il seggio passa a `occupante` (un PG o un PNG; vuoto = lo lascia
    vuoto), adesso sull'orologio, e il mandato riparte. Chi sedeva perde il titolo del seggio, chi siede lo riceve
    (e con lui le facoltà che il titolo concede). Nessuna regola lo impedisce: l'usurpazione è sempre possibile; la
    storia la registra con il motivo che il Master scrive. Rimettere chi siede già è rinnovargli il mandato."""
    s = seggio(db, sid)
    scelta = risolvi(db, occupante, OCCUPANTI, "Occupante")
    da_tipo, da = occupante_di(db, s)
    note: list[str] = []
    stesso = scelta is not None and da is not None and scelta[0] == da_tipo and scelta[1].id == da.id
    if da is not None and not stesso:
        note += _togli_titolo(db, s, da)
    s.pg_id = s.npc_id = None
    if scelta is not None:
        setattr(s, f"{scelta[0]}_id", scelta[1].id)
    adesso = _adesso(db)
    s.insediato_ora = adesso if scelta is not None else None
    db.flush()
    if scelta is not None and not stesso:
        note += _dai_titolo(db, s, scelta[1], applicata_da)
    db.add(RegnoEvento(ora=adesso, creato_at=_ora(), genere="insediamento", regno_id=s.regno_id, seggio_id=s.id,
                       da_nome=_nome_entita(db, da_tipo, da) if da is not None else "",
                       a_nome=_nome_entita(db, *scelta) if scelta is not None else "",
                       dati={"seggio": s.nome, "da": entita_api(db, da_tipo, da),
                             "a": entita_api(db, *scelta) if scelta else None, "rinnovo": stesso},
                       nota=_testo(motivo, NOTA_MAX, "Il motivo")))
    db.flush()
    # D481: chi lascia il seggio e chi lo prende toccano il regno
    _tocchi_tempo(db, [(da_tipo, da), scelta or (None, None)], [db.get(Regno, s.regno_id)])
    return s, note


def successione(db: Session, s: Seggio) -> dict:
    """**La proposta di successione** (D300, D301): gli elettori secondo il seggio (chi siede nei seggi elettori, i
    membri dei gruppi elettori) e i candidati secondo la legge (gli elettori stessi con `candidati_elettori`; chi
    sedeva con `rieleggibile`). Senza elettori sceglie il Master; con un PG fra gli elettori il Master può lasciar
    scegliere i giocatori. Il programma propone, il Master decide (`insedia`)."""
    legge = db.get(Voce, s.legge_id) if s.legge_id else None
    flag = set(catalogo.flag_di(db, [legge.id]).get(legge.id, [])) if legge else set()
    elettori, visti = [], set()

    def aggiungi(tipo: str, x: Any, via: str) -> None:
        k = (tipo, x.id)
        if k not in visti:
            visti.add(k)
            elettori.append({"tipo": tipo, "id": x.id, "nome": x.name, "via": via})
    for e in _elettori_righe(db, s):
        if e.elettore_seggio_id is not None:
            altro = db.get(Seggio, e.elettore_seggio_id)
            t, x = occupante_di(db, altro)
            if x is not None:
                aggiungi(t, x, altro.nome)
        else:
            g = db.get(Regno, e.elettore_regno_id)
            for m in OR.partecipanti(db, g):
                if isinstance(m, Character):
                    aggiungi("pg", m, g.voce.nome)
                elif isinstance(m, Npc):
                    aggiungi("npc", m, g.voce.nome)
    candidati = [dict(x) for x in elettori] if "candidati_elettori" in flag else []
    t, x = occupante_di(db, s)
    if x is not None and "rieleggibile" in flag and not any(c["tipo"] == t and c["id"] == x.id for c in candidati):
        candidati.append({"tipo": t, "id": x.id, "nome": x.name, "via": "chi siede"})
    giocatori = any(e["tipo"] == "pg" for e in elettori)
    return {"seggio_id": s.id, "seggio": s.nome, "legge": _breve(legge), "elettori": elettori,
            "candidati": candidati, "decide": "elettori" if elettori else "master", "giocatori_fra_elettori": giocatori,
            "testo": (f"Secondo «{legge.nome}». " if legge else "Nessuna legge di successione. ")
            + ("Scelgono: " + ", ".join(e["nome"] for e in elettori) + "." if elettori else "Sceglie il Master.")
            + (" Un PG è fra gli elettori: puoi lasciar scegliere i giocatori." if giocatori else "")}


def autorita(db: Session, p: Any) -> list[dict]:
    """**L'autorità di un portatore sui regni** (D297): i seggi in cui siede, con le loro facoltà (D322)."""
    col = Seggio.pg_id if isinstance(p, Character) else Seggio.npc_id if isinstance(p, Npc) else None
    if col is None or p.id is None:
        return []
    return [{"regno_id": s.regno_id, "regno": nome_regno(db, s.regno_id), "seggio_id": s.id, "seggio": s.nome,
             "facolta": list(s.facolta or [])}
            for s in db.scalars(select(Seggio).where(col == p.id).order_by(Seggio.id))]


def con_facolta(db: Session, facolta: str, *, regno_id: int | None = None, pg_ids=None) -> list[tuple[int, int]]:
    """D322: (regno, PG) per ogni PG che siede in un seggio con quella facoltà; solo del regno `regno_id` e dei PG
    `pg_ids`, se indicati. La facoltà è un dato del seggio: sedere non basta."""
    q = select(Seggio.regno_id, Seggio.pg_id, Seggio.facolta).where(Seggio.pg_id.is_not(None))
    if regno_id is not None:
        q = q.where(Seggio.regno_id == regno_id)
    if pg_ids is not None:
        q = q.where(Seggio.pg_id.in_(list(pg_ids)))
    return sorted({(rid, pid) for rid, pid, f in db.execute(q) if facolta in (f or [])})


def ha_facolta(db: Session, facolta: str, regno_id: int) -> bool:
    """D322, D329: l'organizzazione ha almeno un seggio con quella facoltà, occupato o no (un pezzo che c'è o manca:
    un party non ha seggi)."""
    return any(facolta in (f or []) for f in db.scalars(select(Seggio.facolta).where(Seggio.regno_id == regno_id)))


# ---------------------------------------------------------------- inneschi (D302, D306, D358)
# Gli inneschi sono uno solo per tutti i sistemi (app/inneschi.py, la tabella `innesco`, la rotta `/api/inneschi`).
# Qui: il tipo di azione «dovuto» (il contratto di un vassallaggio, D306), il nome di un vassallaggio e la storia
# che una registrazione scrive.

def nome_vassallaggio(db: Session, vid) -> str:
    """«vassallo → signore», o "" se il vassallaggio non c'è."""
    v = db.get(Vassallaggio, vid)
    if v is None:
        return ""
    va, si = entita_api(db, *_lato(db, v, "vassallo")), entita_api(db, *_lato(db, v, "signore"))
    return f"{va['nome'] if va else '?'} → {si['nome'] if si else '?'}"


def _dovuto_valido(db: Session, i: Innesco) -> None:
    if i.misura_id is None or (i.percentuale is None) == (i.quantita is None):
        raise RegnoNonValido("Il contratto di vassallaggio dice che cosa si deve (una misura) e quanto: una "
                             "percentuale del dominio del vassallo oppure una quantità.")
    _pezzo(db, i.misura_id, "misura", vuoto=False)
    for v, cosa in ((i.percentuale, "La percentuale"), (i.quantita, "La quantità")):
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
            raise RegnoNonValido(f"{cosa} è un numero non negativo.")


def dovuto(db: Session, i: Innesco, scatti: int = 1) -> dict | None:
    """**Quanto deve il vassallo** (D306) per `scatti` ricorrenze: la quantità fissa, oppure la percentuale della
    misura **nel dominio del vassallo** (i suoi possedimenti e quelli dei suoi vassalli, con i suoi pezzi: prima di
    passare a chi sta sopra). Una proposta: nessun trasferimento (scelta 4041)."""
    if i.vassallaggio_id is None or i.misura_id is None:
        return None
    v = db.get(Vassallaggio, i.vassallaggio_id)
    vt, vx = _lato(db, v, "vassallo")
    base = None
    if i.quantita is not None:
        per_volta = i.quantita
    else:
        stat = next((s for s in dominio(db, vt, _id_di(vt, vx))["statistiche"] if s["misura_id"] == i.misura_id), None)
        base = stat["valore"] if stat else 0.0
        per_volta = base * (i.percentuale or 0) / 100
    return {"misura_id": i.misura_id, "misura": nome_regno(db, i.misura_id), "per_volta": round(per_volta, 4),
            "scatti": scatti, "totale": round(per_volta * scatti, 4), "dominio_del_vassallo": base,
            "percentuale": i.percentuale, "quantita": i.quantita,
            "vassallo": entita_api(db, vt, vx), "signore": entita_api(db, *_lato(db, v, "signore"))}


def regno_di_innesco(db: Session, i: Innesco) -> int | None:
    """Il regno nella cui storia va un innesco: il suo, o quello del signore (o del vassallo) del vassallaggio."""
    if i.regno_id is not None:
        return i.regno_id
    v = db.get(Vassallaggio, i.vassallaggio_id) if i.vassallaggio_id else None
    return (v.signore_regno_id or v.vassallo_regno_id) if v is not None else None


def storia_innesco(db: Session, i: Innesco, n: int, nota: str, d: dict | None) -> None:
    """La storia dice quante volte è scattato e, per un contratto, quanto si doveva (D301, D306). Non sposta niente:
    dare il dovuto, aprire la missione proposta, sono gesti del Master con le loro rotte."""
    db.add(RegnoEvento(ora=_adesso(db), creato_at=_ora(), genere="registrazione", regno_id=regno_di_innesco(db, i),
                       innesco_id=i.id, da_nome=d["vassallo"]["nome"] if d else "",
                       a_nome=d["signore"]["nome"] if d else "",
                       dati={"testo": i.testo, "scatti": n, "dovuto": d, "missione_id": i.missione_id},
                       nota=_testo(nota, NOTA_MAX, "La nota")))


def _dovuto_testo(db: Session, i: Innesco, n: int) -> str:
    d = dovuto(db, i, n)
    return (f"{d['vassallo']['nome']} deve a {d['signore']['nome']}{inneschi.volte(n)}: {d['totale']:g} "
            f"{d['misura']}. {i.testo}".strip())


def _dovuto_registra(db: Session, i: Innesco, n: int, nota: str) -> dict:
    d = dovuto(db, i, n)
    storia_innesco(db, i, n, nota, d)
    return {"dovuto": d}


inneschi.nuova_azione(inneschi.Azione(
    "dovuto", ("vassallaggio",), ("misura_id", "percentuale", "quantita"), _dovuto_valido, _dovuto_testo,
    _dovuto_registra, extra=lambda db, i, n: {"dovuto": dovuto(db, i, n)}))


# ---------------------------------------------------------------- avvisi e storia

def avvisi(db: Session) -> list[dict]:
    """**Gli avvisi dei regni per il Master** (D301, D302), calcolati in lettura dallo stato (come quelli delle
    missioni): un mandato scaduto, chi siede morto (un PNG), un seggio rimasto vuoto (aveva qualcuno: un PG eliminato),
    ognuno con la proposta di successione; un innesco scattato (con il dovuto, per un vassallaggio); una relazione
    cominciata o finita che il Master non ha ancora visto. Un regno archiviato non dà avvisi.
    [{tipo, regno_id, testo, …}]."""
    adesso = _adesso(db)
    out: list[dict] = []
    attivi = {r.voce_id: r for r in tutti(db, archiviati=False)}
    for s in db.scalars(select(Seggio).order_by(Seggio.regno_id, Seggio.ordine, Seggio.id)):
        if s.regno_id not in attivi:
            continue
        regno_nome = attivi[s.regno_id].voce.nome
        t, x = occupante_di(db, s)
        tipo = None
        if x is None and s.insediato_ora is not None:
            tipo, testo = "seggio_vacante", f"{regno_nome}: il seggio «{s.nome}» è rimasto vuoto."
        elif t == "npc" and not archivio.vivo(db, x):
            tipo, testo = "occupante_morto", f"{regno_nome}: {x.name}, che siede come «{s.nome}», è morto."
        elif x is not None and inneschi.passata(scadenza(s), adesso):
            tipo, testo = "mandato_scaduto", f"{regno_nome}: il mandato di {x.name} come «{s.nome}» è scaduto."
        if tipo:
            p = successione(db, s)
            out.append({"tipo": tipo, "regno_id": s.regno_id, "seggio_id": s.id, "successione": p,
                        "testo": f"{testo} {p['testo']}"})
    # D358: gli inneschi delle organizzazioni e dei vassallaggi, dal motore unico (app/inneschi.py)
    for a in inneschi.avvisi(db, [i for i in inneschi.elenco(db) if i.pg_id is None], adesso):
        out.append({"tipo": "innesco", "regno_id": a["regno_id"] or regno_di_innesco(db, db.get(Innesco, a["id"])),
                    "innesco_id": a["id"], "scatti": a["scattato"], "dovuto": a["dovuto"],
                    "missione_id": a["missione"]["id"] if a["missione"] else None, "testo": a["avviso"]})
    for x in db.scalars(select(RegnoRelazione).where(RegnoRelazione.vista.is_(False)).order_by(RegnoRelazione.id)):
        if x.regno_id not in attivi and x.altro_id not in attivi:
            continue
        verbo = "è finita" if x.all_ora is not None else "è cominciata"
        out.append({"tipo": "relazione", "regno_id": x.regno_id, "relazione_id": x.id,
                    "testo": f"{nome_regno(db, x.regno_id)} e {nome_regno(db, x.altro_id)}: «{nome_regno(db, x.tipo_id)}» "
                             f"{verbo}. Vuoi proporre una missione, una successione, un avviso ai giocatori?"})
    return out


def storia(db: Session, *, regno_id=None, possedimento_id=None, seggio_id=None) -> list[dict]:
    """La storia (D296, D301): passaggi di mano, insediamenti, registrazioni; dalla più vecchia."""
    q = select(RegnoEvento)
    if regno_id is not None:
        q = q.where(RegnoEvento.regno_id == regno_id)
    if possedimento_id is not None:
        q = q.where(RegnoEvento.possedimento_id == possedimento_id)
    if seggio_id is not None:
        q = q.where(RegnoEvento.seggio_id == seggio_id)
    return [{"id": e.id, "ora": e.ora, "creato_at": e.creato_at, "genere": e.genere, "regno_id": e.regno_id,
             "possedimento_id": e.possedimento_id, "seggio_id": e.seggio_id, "innesco_id": e.innesco_id,
             "da": e.da_nome, "a": e.a_nome, "dati": e.dati, "nota": e.nota}
            for e in db.scalars(q.order_by(RegnoEvento.ora, RegnoEvento.id))]


# ---------------------------------------------------------------- cittadinanza (D298) e partenza (D291)

def regno_sceglibile(db: Session, rid, cosa: str) -> int | None:
    """Un regno da scrivere sulla scheda: vuoto, o un regno non archiviato (un'organizzazione che dà la
    cittadinanza, D298, D329)."""
    if rid is None:
        return None
    r = per_id(db, Regno, rid)
    if r is None or not OR.ha(db, r, OR.CITTADINANZA):
        raise RegnoNonValido(f"{cosa}: regno non trovato.")
    if archiviato(r):
        raise RegnoNonValido(f"{cosa}: {r.voce.nome} è archiviato.")
    return r.voce_id


# ---------------------------------------------------------------- il PG e i suoi regni, per il giocatore (scelta 4120)

def _chi_pubblico(e: dict | None, nomi=None) -> dict | None:
    """Un titolare, un amministratore o un signore come lo sa il giocatore: di un PNG il nome, non l'id (come chi siede
    in un seggio in `pubblico`; D511: il nome che il PG conosce, con `nomi`); di un PG, un regno o un seggio anche
    l'id."""
    if e is None:
        return None
    if e["tipo"] != "npc":
        return e
    return {"tipo": e["tipo"], "nome": nomi.per_id(e["id"]) if nomi is not None else e["nome"]}


def _vassallo_pg(v: dict, nomi=None) -> dict:
    """Un vassallo nel dominio di un PG: chi è, quanti possedimenti tiene e i suoi vassalli; non le sue statistiche."""
    return {"vassallaggio_id": v["vassallaggio_id"], "titolare": _chi_pubblico(v["titolare"], nomi),
            "possedimenti": len(v["possedimenti"]), "vassalli": [_vassallo_pg(x, nomi) for x in v["vassalli"]]}


def _missioni_del_regno(db: Session, c: Character) -> list[dict]:
    """D310: le missioni del regno di cui il PG è cittadino che il PG conosce (`missioni.conosce`, con le righe di
    conoscenza del Master); `in_corso` se il regno ne ha una partecipazione aperta."""
    from . import missioni as MS  # import locale: missioni importa regni
    from . import rules
    from .models import MissionePartecipazione
    if c.cittadinanza_id is None:
        return []
    pars = list(db.scalars(select(MissionePartecipazione).where(
        MissionePartecipazione.regno_id == c.cittadinanza_id, MissionePartecipazione.missione_id.is_not(None))
        .order_by(MissionePartecipazione.id)))
    out: dict[int, dict] = {}
    for p in pars:
        m = db.get(Missione, p.missione_id)
        if m.id not in out:
            if not MS.conosce(db, c, m):
                continue
            out[m.id] = {"id": m.id, "titolo": m.titolo, "rarita": m.rarita, "rarita_nome": rules.rarita_nome(m.rarita),
                         "livello_consigliato": m.livello_consigliato, "descrizione": m.descrizione, "in_corso": False}
        out[m.id]["in_corso"] = out[m.id]["in_corso"] or p.stato == "aperta"
    return list(out.values())


def del_pg(db: Session, c: Character, *, master: bool = False) -> dict:
    """**Il PG e i regni, per il suo giocatore** (passo 2): la cittadinanza e il regno di partenza (D291, D298), i suoi
    possedimenti con la posizione (D293, D295), il suo dominio (D292: le statistiche dei suoi possedimenti e di quelli
    dei suoi vassalli, le province; dei vassalli solo chi sono e quanti possedimenti tengono), il suo signore se è
    vassallo, le missioni del suo regno che conosce (D310). Di un PNG il nome soltanto; dei regni ciò che dà già
    `pubblico` (D308). D489: i regni nascosti che il PG non conosce sono «????» (`maschera`; `master`: tutto)."""
    propri = list(db.scalars(select(Possedimento).where(Possedimento.pg_id == c.id)
                             .order_by(Possedimento.nome, Possedimento.id)))
    from . import png_nomi  # D511: i PNG con i nomi che il PG conosce (il Master: quello di sempre)
    nomi = None if master else png_nomi.Nomi(db, c)
    possedimenti_ = []
    for p in _possedimenti_api(db, propri):
        p["amministratore"] = _chi_pubblico(p["amministratore"], nomi)
        possedimenti_.append(p)
    d = dominio(db, "pg", c.id)
    sv = _signore_attuale(db, "pg", c.id)
    return maschera({"pg": {"id": c.id, "nome": c.name},
            "cittadinanza": regno_breve(db, c.cittadinanza_id),
            "regno_di_partenza": regno_breve(db, c.regno_di_partenza_id),
            "luogo_di_partenza": luogo_breve(db, c.luogo_di_partenza_id),
            "possedimenti": possedimenti_,
            "dominio": {"statistiche": [{k: s[k] for k in ("misura_id", "nome", "base", "valore")}
                                        for s in d["statistiche"]],
                        "province": d["province"], "vassalli": [_vassallo_pg(v, nomi) for v in d["vassalli"]]},
            "signore": _chi_pubblico(entita_api(db, *_lato(db, sv, "signore")), nomi) if sv is not None else None,
            "missioni": _missioni_del_regno(db, c)}, ignoti_a(db, [c], master=master))



# ---------------------------------------------------------------- nel tempo: visione e calendario (D382)

def _pos_nome(db: Session, pid) -> str:
    p = db.get(Possedimento, pid) if pid is not None else None
    return p.nome if p is not None else "un possedimento"


def nome_nel_tempo(db: Session, x) -> str:
    """Il nome di un fatto nel tempo dei regni per la visione e il calendario."""
    if isinstance(x, Innesco):
        pt, pid = inneschi.proprietario(x)
        return f"{inneschi.nome_entita(db, pt, pid)}: {x.testo or x.azione}"
    if isinstance(x, Seggio):
        tipo, occ = occupante_di(db, x)
        chi = f"{_nome_entita(db, tipo, occ)} in " if occ is not None else ""
        return f"il mandato di {chi}{_nome_entita(db, 'seggio', x)}"
    if isinstance(x, Vassallaggio):
        return f"vassallaggio {nome_vassallaggio(db, x.id)}"
    if isinstance(x, RegnoEvento):
        d = x.dati or {}
        if x.genere == "passaggio":
            return (f"{d.get('possedimento') or _pos_nome(db, x.possedimento_id)} passa da {x.da_nome or 'nessuno'} "
                    f"a {x.a_nome or 'nessuno'}")
        if x.genere == "insediamento":
            return f"{x.a_nome or 'nessuno'} siede in {d.get('seggio') or 'un seggio'}"
        return f"registrato: {d.get('testo') or 'un innesco'}"
    if isinstance(x, PossedimentoPosizione):
        piano = catalogo.nome(db, x.piano_id) or "un piano"
        return f"{_pos_nome(db, x.possedimento_id)} su {piano} ({x.x:g}, {x.y:g})"
    return ""


def _e_lui(chi: dict | None, pg: Character) -> bool:
    return bool(chi) and chi.get("tipo") == "pg" and chi.get("id") == pg.id


def parte_di(db: Session, pg: Character, x) -> str:
    """**D382: il PG è parte di un fatto nel tempo dei regni?** Il perché (per `visione.spiega`), "" se no: i suoi
    inneschi e i contratti dei suoi vassallaggi, il seggio in cui siede, i suoi vassallaggi (signore o vassallo), le
    posizioni dei suoi possedimenti, la storia che tocca lui, i suoi possedimenti, il suo seggio o un suo innesco."""
    if isinstance(x, Innesco):
        if x.pg_id == pg.id:
            return "È un innesco del suo PG"
        v = db.get(Vassallaggio, x.vassallaggio_id) if x.vassallaggio_id else None
        return "È il contratto di un suo vassallaggio" if v is not None and parte_di(db, pg, v) else ""
    if isinstance(x, Seggio):
        return "Siede in questo seggio" if x.pg_id == pg.id else ""
    if isinstance(x, Vassallaggio):
        return "È un suo vassallaggio" if pg.id in (x.vassallo_pg_id, x.signore_pg_id) else ""
    if isinstance(x, PossedimentoPosizione):
        p = db.get(Possedimento, x.possedimento_id)
        return "È un suo possedimento" if p is not None and p.pg_id == pg.id else ""
    if isinstance(x, RegnoEvento):
        d = x.dati or {}
        if _e_lui(d.get("da"), pg) or _e_lui(d.get("a"), pg):
            return "La storia lo riguarda"
        p = db.get(Possedimento, x.possedimento_id) if x.possedimento_id else None
        if p is not None and p.pg_id == pg.id:
            return "Tocca un suo possedimento"
        s = db.get(Seggio, x.seggio_id) if x.seggio_id else None
        if s is not None and s.pg_id == pg.id:
            return "Tocca il seggio in cui siede"
        i = db.get(Innesco, x.innesco_id) if x.innesco_id else None
        return "Registra un innesco che conosce come parte" if i is not None and parte_di(db, pg, i) else ""
    return ""


def _voci_mandati(db: Session, f, lettore) -> list[dict]:
    """La fine dei mandati (D300) dentro la finestra."""
    from . import calendario as CAL
    out = []
    for s in db.scalars(select(Seggio).where(Seggio.mandato_s.is_not(None), Seggio.insediato_ora.is_not(None))
                        .order_by(Seggio.id)):
        fine_ = scadenza(s)
        if fine_ is None or not f.tocca(fine_) or not lettore.conosce(s):
            continue
        tipo, occ = occupante_di(db, s)
        out.append(CAL.voce(db, fine_, "mandato", dato=("seggio", s.id),
                            testo=f"Finisce {nome_nel_tempo(db, s)}",
                            entita=[{"tipo": "regno", "id": s.regno_id},
                                    {"tipo": tipo, "id": occ.id, "nome": _nome_entita(db, tipo, occ)}],
                            stato="scaduto" if fine_ <= f.adesso else ""))
    return out


def _voci_vassallaggi(db: Session, f, lettore) -> list[dict]:
    from . import calendario as CAL
    q = select(Vassallaggio).where(Vassallaggio.dall_ora <= f.a,
                                   or_(Vassallaggio.all_ora.is_(None), Vassallaggio.all_ora >= f.da))
    out = []
    for v in db.scalars(q.order_by(Vassallaggio.dall_ora, Vassallaggio.id)):
        if not lettore.conosce(v):
            continue
        ents = [e for e in (entita_api(db, *_lato(db, v, "vassallo")), entita_api(db, *_lato(db, v, "signore"))) if e]
        out.append(CAL.intervallo(CAL.voce(db, v.dall_ora, "vassallaggio", dato=("vassallaggio", v.id),
                                           fine=v.all_ora, testo=nome_nel_tempo(db, v)[:1].upper()
                                           + nome_nel_tempo(db, v)[1:], entita=ents,
                                           stato="rotto" if v.all_ora is not None else ""), v.all_ora))
    return out


def _voci_relazioni(db: Session, f, lettore) -> list[dict]:
    from . import calendario as CAL
    q = select(RegnoRelazione).where(RegnoRelazione.dall_ora <= f.a,
                                     or_(RegnoRelazione.all_ora.is_(None), RegnoRelazione.all_ora >= f.da))
    out = []
    for x in db.scalars(q.order_by(RegnoRelazione.dall_ora, RegnoRelazione.id)):
        if not lettore.conosce(x):
            continue
        tipo = _voce_breve(db, x.tipo_id)
        testo = f"{(tipo or {}).get('nome') or 'Relazione'} fra {nome_regno(db, x.regno_id)} e {nome_regno(db, x.altro_id)}"
        out.append(CAL.intervallo(CAL.voce(db, x.dall_ora, "relazione", dato=("relazione", x.id), fine=x.all_ora,
                                           testo=testo, entita=[{"tipo": "regno", "id": x.regno_id},
                                                                {"tipo": "regno", "id": x.altro_id}],
                                           stato="finita" if x.all_ora is not None else ""), x.all_ora))
    return out


def _voci_storia(db: Session, f, lettore) -> list[dict]:
    from . import calendario as CAL
    q = select(RegnoEvento).where(RegnoEvento.ora >= f.da, RegnoEvento.ora <= f.a)
    out = []
    for e in db.scalars(q.order_by(RegnoEvento.ora, RegnoEvento.id)):
        if not lettore.conosce(e):
            continue
        d = e.dati or {}
        ents = [{"tipo": "regno", "id": e.regno_id}] if e.regno_id else []
        ents += [x for x in (d.get("da"), d.get("a")) if isinstance(x, dict) and x.get("id") is not None]
        if e.possedimento_id:
            ents.append({"tipo": "possedimento", "id": e.possedimento_id, "nome": _pos_nome(db, e.possedimento_id)})
        testo = nome_nel_tempo(db, e)
        delta = []
        if e.genere == "passaggio" and e.possedimento_id is not None:  # D387: chi lo perde, chi lo prende
            pos = {"tipo": "possedimento", "id": e.possedimento_id, "nome": _pos_nome(db, e.possedimento_id)}
            for lato, v in (("da", -1), ("a", 1)):
                x = d.get(lato)
                if isinstance(x, dict) and x.get("id") is not None:
                    delta.append({"entita": x, "misura": "possedimenti", "verso": pos, "valore": v})
        out.append(CAL.voce(db, e.ora, "storia", dato=("evento_regno", e.id),
                            testo=(testo[:1].upper() + testo[1:]) + (f" ({e.nota})" if e.nota else ""), entita=ents,
                            stato=e.genere, delta=delta))
    return out


def _voci_posizioni(db: Session, f, lettore) -> list[dict]:
    from . import calendario as CAL
    q = select(PossedimentoPosizione).where(
        PossedimentoPosizione.da_ora <= f.a,
        or_(PossedimentoPosizione.a_ora.is_(None), PossedimentoPosizione.a_ora >= f.da))
    out = []
    for x in db.scalars(q.order_by(PossedimentoPosizione.da_ora, PossedimentoPosizione.id)):
        if not lettore.conosce(x):
            continue
        out.append(CAL.intervallo(CAL.voce(db, x.da_ora, "posizione", dato=("posizione", x.id), fine=x.a_ora,
                                           testo=nome_nel_tempo(db, x),
                                           entita=[{"tipo": "possedimento", "id": x.possedimento_id,
                                                    "nome": _pos_nome(db, x.possedimento_id)}]), x.a_ora))
    return out


def _registra_calendario() -> None:
    from . import calendario
    for nome, fn in (("mandati", _voci_mandati), ("vassallaggi", _voci_vassallaggi), ("relazioni", _voci_relazioni),
                     ("storia dei regni", _voci_storia), ("posizioni", _voci_posizioni)):
        calendario.registra_fonte(nome, fn)


_registra_calendario()


# ---------------------------------------------------------------- il generatore dei PNG (una fonte sola)

def per_generatore(db: Session) -> dict[str, dict]:
    """**L'identità dei regni per il generatore dei PNG** (D289, scelta 4060): {chiave: {id, nome, capitale, moneta,
    culto, popoli}} dei regni con una chiave. I file del generatore tengono solo ciò che è loro (nomi, fasce, ciò che
    conta), con la stessa chiave. I popoli si scrivono con la chiave del preset della razza (`razze.per_preset` legge
    «_» come spazio: qui il contrario)."""
    out = {}
    for r in tutti(db, archiviati=False):
        if not r.chiave:
            continue
        cap = _capitale(db, r.voce_id)
        abitanti = None
        if cap is not None:
            ab = db.scalar(select(Voce.id).where(Voce.tipo == "misura", Voce.nome_norm == "abitanti"))
            riga = db.get(PossedimentoMisura, (cap.id, ab)) if ab else None
            abitanti = int(riga.valore) if riga is not None else None
        popoli = {catalogo.norm(p["nome"]).replace(" ", "_"): p["quota"] for p in _popoli(db, r.voce_id)}
        moneta, culto = moneta_api(db, r)["moneta"], culto_maggioritario(_culti(db, r.voce_id))
        out[r.chiave] = {"id": r.voce_id, "nome": r.voce.nome,
                         "capitale": {"nome": cap.nome, "abitanti": abitanti} if cap else None,
                         "moneta": moneta["nome"] if moneta else None, "culto": culto["nome"] if culto else None,
                         "popoli": popoli or None}
    return out


# ---------------------------------------------------------------- il seme

def _revisione_0067():
    """La revisione 0067, che porta il mondo di partenza: un dato e un caricatore soli per i DB nuovi e per quelli
    migrati (scelta 4002)."""
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0067_regni.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0067", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _revisione(file: str):
    """Una revisione, da file (scelta 4002): la 0070 per i tipi di organizzazione di partenza (D329)."""
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _revisione_0069():
    """La revisione 0069, che dà le facoltà ai seggi del seme (D322): lo stesso caricatore per il DB nuovo."""
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0069_facolta_e_moneta_di_conto.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0069", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> dict:
    """Il mondo di partenza (D289) su un DB che non ha ancora un regno: lo stesso della revisione 0067
    (`semina_mondo`), sulla connessione della sessione, con le facoltà dei seggi della 0069 (D322). Dopo le razze, gli
    dei e le monete."""
    db.flush()
    tipi = _revisione("0070_organizzazioni.py").semina_tipi(db.connection())  # D329: i tipi, prima dei regni
    memo.dimentica(db)
    if db.scalar(select(func.count()).select_from(Regno)):
        return {}
    fatte = _revisione_0067().semina_mondo(db.connection(), tipo_regno=tipi["Regno"])
    _revisione_0069().semina_facolta(db.connection())
    return fatte
