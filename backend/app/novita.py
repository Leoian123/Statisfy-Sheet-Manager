"""**Le novità per il giocatore** (D497; tavolo simulato del 7 dicembre: oggetti ricevuti, livello, missioni chiuse e
reputazione cambiata arrivavano senza un avviso, e Steve doveva confrontare la scheda a memoria).

Un pezzo solo, che non conosce i gesti: le novità sono la **differenza** fra ciò che il giocatore ha già visto di un
suo PG e ciò che vede adesso. Nessun gesto del Master scrive una novità, così vale per ogni gesto di oggi e di domani
e per un Master che agisce scrivendo dati (anche un modello linguistico).

- **L'istantanea** (`istantanea`) è fatta dalle stesse risposte che il giocatore riceve (la scheda di
  `GET /api/characters/{id}` e le missioni di `GET /api/missioni?pg_id=`): la visione è già applicata lì (status
  nascosti, regni «????»), qui non si decide niente su chi vede che cosa. Si riduce a **sezioni** di voci per id:
  `{sezione: {ref: [nome, valore]}}`; una voce scalare (il livello) ha la sola chiave `"="`. D511: una voce che fa
  qualcosa finché c'è (uno status, una maledizione) ha in più ciò che fa (`[nome, valore, [righe]]`): quando
  sparisce, la novità dice che cosa torna («Status finito: «Indebolito» — non più: DEX −5»).
- **La differenza** (`differenza`) dice per ogni voce se è comparsa, sparita o ha cambiato valore, con i nomi di
  allora. Le sezioni (`SEZIONI`) dicono solo da dove si legge una voce e come si chiama: nessun caso particolare.
- **Il confronto** (`confronta`) scrive le novità e rinnova l'istantanea; la prima volta fa solo l'istantanea.
  `assorbi` rinnova senza scrivere: lo usa il giocatore dopo un suo gesto, che conosce già.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from . import quando, sessioni
from .models import Novita, NovitaVista

TENUTE = 200  # le novità che restano per giocatore e PG (le più vecchie, lette o no, se ne vanno)


@dataclass(frozen=True)
class Sezione:
    chiave: str
    voci: Callable[[dict, dict], dict[str, list]]  # (scheda, missioni) -> {ref: [nome, valore]}
    nuova: str      # «Ricevuto», «Nuovo status»…
    tolta: str      # «Non hai più», «Status finito»…
    cambiata: str   # prefisso del cambio di valore («Oggetto», «Reputazione con»…)
    formato: Callable[[Any], str] = lambda v: str(v)
    # D504: una sezione che dice solo i cambi di valore (gli obiettivi «1 di 3 → 2 di 3»): la voce che compare o sparisce
    # la dice già un'altra sezione (la missione presa)
    solo_cambi: bool = False
    # D591: una sezione che dice solo ciò che compare (i racconti): se sparisce, l'ha tolto il Master
    solo_nuove: bool = False


def _elenco(chiave: str, valore: Callable[[dict], Any] = lambda x: None, nome: str = "nome",
            finisce: Callable[[dict], list[str]] | None = None):
    """Le voci di un elenco della scheda per id: [nome, valore], più (D511, `finisce`) ciò che finisce con la voce
    quando sparisce («DEX −5», «Salta il turno»): la novità «Status finito» dice che cosa torna. Non è un valore:
    se cambia non fa una novità."""
    def voci(scheda: dict, _m: dict) -> dict[str, list]:
        out = {}
        for x in scheda.get(chiave) or []:
            if isinstance(x, dict) and x.get("id") is not None:
                out[str(x["id"])] = [str(x.get(nome) or x.get("name") or "?"), valore(x)] + ([finisce(x)] if finisce else [])
        return out
    return voci


def cosa_fa(x: dict) -> list[str]:
    """**D511: che cosa fa uno status addosso, in righe da leggere**, dalla riga della scheda (`status_istanze.di`,
    `maledizioni.di`): i suoi effetti in numeri (D503, «DEX −5»), i comportamenti con il testo del catalogo («Salta il
    turno»; «valore» diventa l'intensità dell'istanza, se ne ha una), l'abilità che limita e ciò che concede. Quando lo
    status finisce, è ciò che torna come prima."""
    from . import catalogo  # import locale: il vocabolario dei flag
    out = [str(t) for t in x.get("effetti") or [] if t]
    v = x.get("valore")
    for f in x.get("flags") or []:
        t = catalogo.FLAGS.get(f) if f in catalogo.COMPORTAMENTI else None
        if t:
            out.append(t.replace("valore", f"{v:g}".replace(".", ",")) if isinstance(v, (int, float)) and v else t)
    b = x.get("blocco") or {}
    if b.get("abilita"):
        out.append(f"«{b['abilita']}» limitata")
    out += [str(t) for t in x.get("concede") or [] if t]
    return list(dict.fromkeys(out))


def _scalare(leggi: Callable[[dict], Any]):
    def voci(scheda: dict, _m: dict) -> dict[str, list]:
        v = leggi(scheda)
        return {} if v is None else {"=": ["", v]}
    return voci


def _reputazione(scheda: dict, _m: dict) -> dict[str, list]:
    out = {}
    for r in scheda.get("reputation") or []:
        b = r.get("bersaglio") or {}
        ref = f"{b.get('tipo')}:{b.get('id')}" if b.get("id") is not None else str(r.get("id"))
        fascia = r.get("fascia") or r.get("label") or ""
        out[ref] = [str(b.get("nome") or r.get("target") or "?"), f"{r.get('valore', r.get('value'))}" + (f" ({fascia})" if fascia else "")]
    return out


def _esemplari(scheda: dict, _m: dict) -> dict[str, list]:
    fam = scheda.get("famigli") or {}
    return {str(e["id"]): [str(e.get("nome") or "?"), None] for e in fam.get("esemplari") or [] if e.get("id") is not None}


def _missioni(_s: dict, m: dict) -> dict[str, list]:
    return {str(x["id"]): [str(x.get("titolo") or "?"), None] for x in m.get("missioni") or [] if x.get("id") is not None}


def _partecipazioni(_s: dict, m: dict) -> dict[str, list]:
    out = {}
    for x in m.get("missioni") or []:
        for p in x.get("partecipazioni") or []:
            if p.get("id") is not None:
                out[str(p["id"])] = [str(x.get("titolo") or "?"), p.get("stato")]
    return out


def _obiettivi(_s: dict, m: dict) -> dict[str, list]:
    """D504: gli obiettivi di ogni partecipazione, «x di y» (quelli che il giocatore vede)."""
    out = {}
    for x in m.get("missioni") or []:
        for p in x.get("partecipazioni") or []:
            ob = p.get("obiettivi") or []
            if p.get("id") is not None and ob:
                fatti = sum(1 for o in ob if o.get("spuntato"))
                out[str(p["id"])] = [str(x.get("titolo") or "?"), f"{fatti} di {len(ob)}"]
    return out


def _quantita(v: Any) -> str:
    return f"×{v}"


SEZIONI: tuple[Sezione, ...] = (
    Sezione("livello", _scalare(lambda s: s.get("level")), "Livello", "Livello", "Livello"),
    Sezione("exp", _scalare(lambda s: s.get("exp_pct")), "EXP", "EXP", "EXP", lambda v: f"{v}%"),
    Sezione("cittadinanza", _scalare(lambda s: (s.get("cittadinanza") or {}).get("nome")), "Cittadinanza",
            "Cittadinanza tolta", "Cittadinanza"),
    Sezione("oggetti", _elenco("oggetti", lambda x: x.get("quantita")), "Ricevuto", "Non hai più", "Oggetto", _quantita),
    Sezione("status", _elenco("status", finisce=cosa_fa), "Nuovo status", "Status finito", "Status"),
    Sezione("abilita", _elenco("abilita"), "Nuova abilità", "Abilità persa", "Abilità"),
    Sezione("titoli", _elenco("titoli"), "Nuovo titolo", "Titolo perso", "Titolo"),
    Sezione("talenti", _elenco("talenti"), "Nuovo talento", "Talento perso", "Talento"),
    Sezione("classi", _elenco("classi"), "Nuova classe", "Classe persa", "Classe"),
    Sezione("devozioni", _elenco("devozioni"), "Nuova devozione", "Devozione persa", "Devozione"),
    Sezione("maledizioni", _elenco("maledizioni", finisce=cosa_fa), "Nuova maledizione", "Maledizione finita",
            "Maledizione"),
    Sezione("famigli", _esemplari, "Nuovo compagno", "Compagno perso", "Compagno"),
    Sezione("reputazione", _reputazione, "Reputazione con", "Reputazione tolta con", "Reputazione con"),
    Sezione("missioni", _missioni, "Nuova missione", "Missione non più nota", "Missione"),
    Sezione("partecipazioni", _partecipazioni, "Missione presa", "Missione lasciata", "Missione",
            lambda v: str(v).replace("_", " ")),
    # D504: gli obiettivi spuntati e le organizzazioni (con il rango) arrivano anche loro
    Sezione("obiettivi", _obiettivi, "", "", "Obiettivi di", solo_cambi=True),
    Sezione("organizzazioni", _elenco("organizzazioni", lambda x: (x.get("rango") or {}).get("nome")),
            "Ora sei membro di", "Non sei più membro di", "Rango in"),
    Sezione("racconti", _elenco("racconti"), "Hai saputo", "", "", solo_nuove=True),
    Sezione("esistenze", _elenco("esistenze", nome="testo"), "Sai che c'è", "", "", solo_nuove=True),
)
PER_CHIAVE = {s.chiave: s for s in SEZIONI}


def istantanea(scheda: dict, missioni: dict) -> dict[str, dict[str, list]]:
    """Ciò che il giocatore vede, a sezioni di voci per id (vedi il modulo)."""
    return {s.chiave: s.voci(scheda, missioni or {}) for s in SEZIONI}


def _testo_valore(s: Sezione, v: Any) -> str:
    return "" if v is None else s.formato(v)


def differenza(prima: dict, dopo: dict) -> list[dict]:
    """Le voci comparse, sparite o cambiate da `prima` a `dopo`: `[{sezione, ref, testo}]`, nell'ordine delle
    sezioni. Una sezione che `prima` non aveva (un'istantanea scritta prima che la sezione esistesse) non dice niente:
    altrimenti ogni sua voce sembrerebbe nuova."""
    out: list[dict] = []
    for s in SEZIONI:
        if s.chiave not in prima:
            continue
        a, b = prima.get(s.chiave) or {}, dopo.get(s.chiave) or {}
        for ref, (nome, v, *_) in b.items():
            if ref not in a:
                if s.solo_cambi:
                    continue
                if ref == "=":
                    out.append({"sezione": s.chiave, "ref": ref, "testo": f"{s.nuova}: {_testo_valore(s, v)}"})
                else:
                    coda = f" {_testo_valore(s, v)}" if v is not None and s.chiave != "partecipazioni" else ""
                    out.append({"sezione": s.chiave, "ref": ref, "testo": f"{s.nuova}: «{nome}»{coda}"})
            elif a[ref][1] != v:
                prima_v, dopo_v = _testo_valore(s, a[ref][1]) or "—", _testo_valore(s, v) or "—"
                chi = "" if ref == "=" else f" «{nome}»"
                out.append({"sezione": s.chiave, "ref": ref, "testo": f"{s.cambiata}{chi}: {prima_v} → {dopo_v}"})
        for ref, (nome, _v, *fine) in a.items():
            if ref not in b and not s.solo_cambi and not s.solo_nuove:
                testo = s.tolta if ref == "=" else f"{s.tolta}: «{nome}»"
                # D511: che cosa torna (ciò che la voce faceva, com'era nell'istantanea); un'istantanea di prima non
                # lo ha: la novità resta com'era
                if fine and fine[0]:
                    testo += f" — non più: {', '.join(fine[0])}"
                out.append({"sezione": s.chiave, "ref": ref, "testo": testo})
    return out


def origini_exp(db: Session, pg_id: int, dopo_at: str) -> list[str]:
    """D504: da dove viene l'EXP arrivata dopo `dopo_at` (ora vera), come la dicono le righe di ricompensa
    (app/ricompense.py): «+11% dallo scontro «Il ponte»», «+20% dal Master». Ciò che nessuna riga racconta (un numero
    corretto a mano) non si inventa: resta solo il cambio."""
    from . import libreria_forgia  # l'unico modulo che legge le voci della Forgia (gli incontri)
    from .models import MissionePartecipazione, Ricompensa, Scontro
    q = select(Ricompensa).where(Ricompensa.pg_id == pg_id, Ricompensa.exp_pct.is_not(None))
    if dopo_at:  # al secondo: il resto è solo il segno di `quando.diverso_da`
        q = q.where(Ricompensa.at >= quando.data(dopo_at).replace(microsecond=0))
    righe = db.scalars(q.order_by(Ricompensa.id))
    somme: dict[str, float] = {}
    for r in righe:
        if r.scontro_id is not None:
            s = db.get(Scontro, r.scontro_id)
            da = f"dallo scontro «{s.name}»" if s is not None and s.name else "da uno scontro"
        elif r.incontro_id is not None:
            e = libreria_forgia.voce(db, r.incontro_id)
            da = f"dall'incontro «{e.name}»" if e is not None and e.name else "da un incontro"
        elif r.partecipazione_id is not None:  # D509: l'EXP del finale di una missione
            p = db.get(MissionePartecipazione, r.partecipazione_id)
            da = f"dalla missione «{p.missione_titolo}»" if p is not None and p.missione_titolo else "da una missione"
        else:
            da = "dal Master"
        somme[da] = somme.get(da, 0.0) + float(r.exp_pct or 0)
    return [f"+{round(v, 2):g}% {da}".replace(".", ",") for da, v in somme.items()]


def confronta(db: Session, user_id: int, pg_id: int, adesso: dict, *, assorbi: bool = False,
              ora_gioco: int | None = None) -> list[Novita]:
    """Confronta `adesso` (un'`istantanea`) con ciò che il giocatore ha visto del PG: scrive le novità (salvo
    `assorbi`) e rinnova l'istantanea. La prima volta non ci sono novità. Se un altro confronto ha già rinnovato
    l'istantanea nel frattempo (`at` cambiato), questo non scrive niente: le stesse novità non si scrivono due volte.
    D504: `ora_gioco` = l'ora del mondo (il presente del PG) a cui il giocatore le vede arrivare; il cambio
    dell'EXP dice da dove viene (`origini_exp`)."""
    ora = quando.adesso()
    vista = db.scalar(select(NovitaVista).where(NovitaVista.user_id == user_id, NovitaVista.pg_id == pg_id))
    if vista is None:
        db.add(NovitaVista(user_id=user_id, pg_id=pg_id, istantanea=adesso, at=ora))
        db.flush()
        return []
    prima, prima_at = vista.istantanea or {}, vista.at
    if prima == adesso:
        return []
    rinnovata = db.execute(update(NovitaVista).where(NovitaVista.id == vista.id, 
                                                  NovitaVista.at == prima_at if prima_at else NovitaVista.at.is_(None))
                           .values(istantanea=adesso, at=quando.diverso_da(prima_at)))
    db.expire(vista)
    if rinnovata.rowcount != 1 or assorbi:
        return []
    diff = differenza(prima, adesso)
    if any(d["sezione"] == "exp" for d in diff):
        origini = origini_exp(db, pg_id, prima_at)
        for d in diff:
            if d["sezione"] == "exp" and origini:
                d["testo"] += f" ({', '.join(origini)})"
    nuove = [Novita(user_id=user_id, pg_id=pg_id, sezione=d["sezione"], ref=d["ref"][:40], testo=d["testo"][:300],
                    **sessioni.quando(db, ora_gioco))
             for d in diff]
    db.add_all(nuove)
    db.flush()
    _sfoltisci(db, user_id, pg_id)
    return nuove


def _sfoltisci(db: Session, user_id: int, pg_id: int) -> None:
    ids = db.scalars(select(Novita.id).where(Novita.user_id == user_id, Novita.pg_id == pg_id)
                     .order_by(Novita.id.desc()).offset(TENUTE)).all()
    if ids:
        db.execute(delete(Novita).where(Novita.id.in_(ids)))


def elenco(db: Session, user_id: int, pg_id: int, limite: int = 50) -> list[Novita]:
    """Le novità del PG per il giocatore, dalla più recente."""
    return list(db.scalars(select(Novita).where(Novita.user_id == user_id, Novita.pg_id == pg_id)
                           .order_by(Novita.id.desc()).limit(limite)))


def non_lette(db: Session, user_id: int, pg_id: int) -> int:
    from sqlalchemy import func
    return db.scalar(select(func.count(Novita.id)).where(Novita.user_id == user_id, Novita.pg_id == pg_id,
                                                         Novita.letta.is_(False))) or 0


def segna_lette(db: Session, user_id: int, pg_id: int, fino_a: int | None = None) -> int:
    """Segna lette le novità del PG (fino all'id `fino_a`, se dato: quelle arrivate dopo restano nuove)."""
    q = update(Novita).where(Novita.user_id == user_id, Novita.pg_id == pg_id, Novita.letta.is_(False))
    if fino_a is not None:
        q = q.where(Novita.id <= fino_a)
    return db.execute(q.values(letta=True)).rowcount or 0


def out(n: Novita) -> dict:
    """D504: `ora_gioco` = l'ora del mondo a cui è arrivata (null per quelle di prima della revisione 0120); `at` l'ora
    vera."""
    return {"id": n.id, "pg_id": n.pg_id, "sezione": n.sezione, "ref": n.ref, "testo": n.testo, "letta": n.letta,
            "at": n.at, "ora_gioco": n.ora_gioco}
