"""**Le derivate come dati** (D412, revisione 0101; scelte tecniche 5310–5319).

Una derivata (precisione, evasione, difesa…) è una riga del catalogo `derivata`; la sua formula è **un piccolo albero
di espressione** in JSON, che il programma valuta e scrive da leggere senza mai eseguire testo (niente `eval`). I nodi
(verbi del telaio, chiusi; i numeri e le combinazioni sono del Master):

- un **numero**: `70`;
- `{"parametro": "divisore"}`: un parametro della derivata (`parametri`), già cambiato dai modificatori che lo
  riguardano (SCHEMA §3.8);
- `{"stat": RIF, "div": NODO?, "molt": NUMERO?, "sep": "/" | " / "?}`: **il contributo di una statistica** (D113 §5:
  valore × molt × fattore / divisore, con i modificatori del contributo). RIF = il codice di una statistica di sistema
  («DEX», D6), `{"flag": "fortuna"}` (la statistica emergente con quel flag) o l'id di una statistica. `sep` dice come
  si scrive la divisione;
- `{"somma": [NODI]}`, `{"per": [A, B]}`, `{"giu": NODO}` (la parte intera per difetto);
- `{"se": NODO, "positivo": bool?, "allora": NODO, "altrimenti": NODO?, "testo_altrimenti": "…"?}`: se il valore del
  nodo è diverso da 0 (con `positivo`, più di 0) vale `allora`, altrimenti `altrimenti` (assente = non c'è: nella
  somma non conta e non si scrive);
- `{"se_flag": "fortuna", "allora": NODO, "altrimenti": NODO?}`: se chi è calcolato ha la statistica con quel flag;
- `{"divisore_magico": NODO}`: il divisore del moltiplicatore magico (D398: base − passo × gradi del nucleo magico,
  mai sotto il minimo; le tre regole) con i gradi in più del nodo.

Il calcolo registra i contributi nell'ordine in cui li incontra, come le formule scritte in Python prima della 0101:
gli stessi numeri, la stessa spiegazione. La formula da leggere si genera dall'albero (i parametri e i divisori col
loro valore di adesso) salvo un `testo` scritto nella riga; la nota può citare `{magia_base}`, `{magia_passo}`,
`{magia_minimo}` e `{nucleo}`.
"""
from __future__ import annotations

import math
import re
from typing import Any, Callable

PROFONDITA_MAX = 12
NODI_MAX = 200
SEP = ("/", " / ")
_NODI = ("parametro", "stat", "somma", "per", "giu", "se", "se_flag", "divisore_magico")


class FormulaNonValida(ValueError):
    pass


def _numero(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _tipo(n: Any) -> str:
    if _numero(n):
        return "numero"
    if isinstance(n, dict):
        chiavi = [k for k in _NODI if k in n]
        if len(chiavi) == 1:
            return chiavi[0]
    raise FormulaNonValida(f"Nodo della formula non riconosciuto: {str(n)[:80]}. Valgono un numero o uno fra "
                           f"{', '.join(_NODI)}.")


def valida(formula: Any, parametri: dict | None = None) -> None:
    """Controlla un albero prima di salvarlo: nodi noti, profondità e grandezza limitate, parametri dichiarati, numeri
    finiti. Solleva `FormulaNonValida` con il motivo."""
    parametri = parametri or {}
    conta = [0]

    def giu(n: Any, prof: int) -> None:
        conta[0] += 1
        if prof > PROFONDITA_MAX or conta[0] > NODI_MAX:
            raise FormulaNonValida(f"Formula troppo grande (al più {NODI_MAX} nodi, profondità {PROFONDITA_MAX}).")
        t = _tipo(n)
        if t == "numero":
            return
        if t == "parametro":
            if n["parametro"] not in parametri:
                raise FormulaNonValida(f"Il parametro «{n['parametro']}» non è fra quelli della derivata "
                                       f"({', '.join(parametri) or 'nessuno'}).")
            return
        if t == "stat":
            rif = n["stat"]
            ok = (isinstance(rif, str) and rif) or (isinstance(rif, int) and not isinstance(rif, bool)) \
                or (isinstance(rif, dict) and isinstance(rif.get("flag"), str) and rif["flag"])
            if not ok:
                raise FormulaNonValida("Il riferimento di una statistica è un codice di sistema, {\"flag\": …} o un id.")
            if "molt" in n and not _numero(n["molt"]):
                raise FormulaNonValida("Il moltiplicatore di una statistica è un numero.")
            if "sep" in n and n["sep"] not in SEP:
                raise FormulaNonValida("Il separatore della divisione è «/» o « / ».")
            if "div" in n:
                giu(n["div"], prof + 1)
            return
        if t in ("somma", "per"):
            figli = n[t]
            if not isinstance(figli, list) or not figli or (t == "per" and len(figli) != 2):
                raise FormulaNonValida(f"«{t}» vuole un elenco di nodi" + (" (due)." if t == "per" else "."))
            for f in figli:
                giu(f, prof + 1)
            return
        if t in ("giu", "divisore_magico"):
            giu(n[t], prof + 1)
            return
        if t == "se_flag" and not (isinstance(n["se_flag"], str) and n["se_flag"]):
            raise FormulaNonValida("«se_flag» vuole il flag di una statistica.")
        if t == "se":
            giu(n["se"], prof + 1)
        if "allora" not in n:
            raise FormulaNonValida(f"«{t}» vuole «allora».")
        giu(n["allora"], prof + 1)
        if n.get("altrimenti") is not None:
            giu(n["altrimenti"], prof + 1)
        if n.get("testo_altrimenti") is not None and not isinstance(n["testo_altrimenti"], str):
            raise FormulaNonValida("«testo_altrimenti» è un testo.")

    giu(formula, 0)


class Lettore:
    """Ciò che serve all'albero da chi calcola (app/rules.py): il lettore dei contributi `k`, la scheda `c`, i
    parametri `p` già modificati, e tre funzioni della scheda (ha il flag, il codice di una statistica, il divisore
    magico) e il formattatore dei numeri. Così questo modulo non dipende da rules."""

    def __init__(self, k, c: dict, p: dict, *, ha_flag: Callable[[dict, str], bool], codice: Callable[[dict, Any], str],
                 divisore_magico: Callable[[dict, float], float], f: Callable[[float], str], num: Callable[[Any], float]):
        self.k, self.c, self.p = k, c, p
        self.ha_flag, self.codice, self.divisore_magico, self.f, self.num = ha_flag, codice, divisore_magico, f, num

    def rif(self, r: Any) -> Any:
        """Il riferimento come lo legge `Contributi`: un codice, un flag (testo) o un id."""
        return r["flag"] if isinstance(r, dict) else r


def valuta(n: Any, L: Lettore) -> float | None:
    """Il valore del nodo; None = «non c'è» (un «se» senza «altrimenti»)."""
    t = _tipo(n)
    if t == "numero":
        return n
    if t == "parametro":
        return L.num(L.p.get(n["parametro"]))
    if t == "stat":
        div = valuta(n["div"], L) if "div" in n else 1
        return L.k(L.rif(n["stat"]), div, n.get("molt", 1))
    if t == "somma":
        v = None
        for x in n["somma"]:
            y = valuta(x, L)
            if y is None:
                continue
            v = y if v is None else v + y
        return v
    if t == "per":
        a, b = (valuta(x, L) for x in n["per"])
        return L.num(a) * L.num(b)
    if t == "giu":
        return math.floor(L.num(valuta(n["giu"], L)))
    if t == "divisore_magico":
        return L.divisore_magico(L.c, L.num(valuta(n["divisore_magico"], L)))
    ramo = _ramo(n, L)
    return valuta(ramo, L) if ramo is not None else None


def _ramo(n: dict, L: Lettore) -> Any:
    if "se_flag" in n:
        vero = L.ha_flag(L.c, n["se_flag"])
    else:
        v = L.num(valuta(n["se"], L))
        vero = v > 0 if n.get("positivo") else v != 0
    return n["allora"] if vero else n.get("altrimenti")


def testo(n: Any, L: Lettore, *, spiegazione: bool) -> str | None:
    """Il nodo da leggere: la formula (`spiegazione` falso: i codici delle statistiche) o il calcolo (vero: i valori,
    con `k.testo`). None = il nodo non c'è."""
    t = _tipo(n)
    if t == "numero":
        return L.f(n)
    if t == "parametro":
        return L.f(L.num(L.p.get(n["parametro"])))
    if t == "stat":
        div = _senza_registrare(n["div"], L) if "div" in n else 1
        molt = n.get("molt", 1)
        sep = n.get("sep", " / ")
        if spiegazione:
            return L.k.testo(L.rif(n["stat"]), div, molt, sep=sep)
        s = L.codice(L.c, n["stat"])
        if "molt" in n:
            s += f"×{L.f(molt)}"
        if "div" in n:
            s += f"{sep}{L.f(div)}"
        return s
    if t == "somma":
        parti = [x for x in (testo(y, L, spiegazione=spiegazione) for y in n["somma"]) if x is not None]
        return " + ".join(parti) if parti else None
    if t == "per":
        a, b = n["per"]
        ta, tb = testo(a, L, spiegazione=spiegazione), testo(b, L, spiegazione=spiegazione)
        if ta is None or tb is None:
            return None
        return f"{ta} × ({tb})" if isinstance(b, dict) and "somma" in b else f"{ta} × {tb}"
    if t == "giu":
        x = testo(n["giu"], L, spiegazione=spiegazione)
        return f"⌊{x}⌋" if x is not None else None
    if t == "divisore_magico":
        return L.f(_senza_registrare(n, L))
    if "se_flag" in n:
        vero = L.ha_flag(L.c, n["se_flag"])
    else:
        v = L.num(_senza_registrare(n["se"], L))
        vero = v > 0 if n.get("positivo") else v != 0
    if vero:
        return testo(n["allora"], L, spiegazione=spiegazione)
    if n.get("testo_altrimenti") is not None and spiegazione:
        return n["testo_altrimenti"]
    return testo(n["altrimenti"], L, spiegazione=spiegazione) if n.get("altrimenti") is not None else None


def _senza_registrare(n: Any, L: Lettore) -> float:
    """Il valore di un nodo per scriverlo (un divisore, una condizione): con un lettore che non registra i contributi."""
    class _Muto:
        def __init__(self, k):
            self._k = k

        def __call__(self, rif, divisore=1, molt=1):
            return self._k.parti(rif, divisore, molt)["contributo"]

        def testo(self, *a, **kw):
            return self._k.testo(*a, **kw)
    muto = Lettore(_Muto(L.k), L.c, L.p, ha_flag=L.ha_flag, codice=L.codice, divisore_magico=L.divisore_magico,
                   f=L.f, num=L.num)
    return L.num(valuta(n, muto))


_SEGNAPOSTO = re.compile(r"\{(\w+)\}")


def nota(modello: str | None, valori: dict[str, str]) -> str | None:
    """La nota della derivata con i segnaposto sostituiti (`{magia_base}`…); un segnaposto ignoto resta com'è."""
    if modello is None:
        return None
    return _SEGNAPOSTO.sub(lambda m: valori.get(m.group(1), m.group(0)), modello)


# ---------------------------------------------------------------- il catalogo (database)

COLONNE = ("nome", "formato", "fonte", "ordine", "prima_delle_rigenerazioni", "solo_flag", "parametri", "tetto",
           "formula", "testo", "coda_formula", "coda_spiegazione", "nota")
CHIAVE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,39}$")


def riga_valida(chiave: Any, dati: Any) -> dict:
    """Una riga di `derivata` controllata (import del catalogo, seme): {colonna: valore}. Solleva FormulaNonValida."""
    from .models import _FORMATI_DERIVATA
    if not isinstance(chiave, str) or not CHIAVE_RE.match(chiave):
        raise FormulaNonValida(f"Chiave di una derivata non valida: «{chiave}».")
    if not isinstance(dati, dict):
        raise FormulaNonValida(f"Derivata «{chiave}»: i dati sono un oggetto.")
    out = {k: dati[k] for k in COLONNE if k in dati}
    parametri = out.get("parametri") or {}
    if not isinstance(parametri, dict) or any(not isinstance(k, str) or not _numero(v) for k, v in parametri.items()):
        raise FormulaNonValida(f"Derivata «{chiave}»: i parametri sono {{nome: numero}}.")
    if "tetto" in parametri:
        raise FormulaNonValida(f"Derivata «{chiave}»: «tetto» non è un parametro, è la colonna `tetto`.")
    out["parametri"] = parametri
    if out.get("formato") not in _FORMATI_DERIVATA:
        raise FormulaNonValida(f"Derivata «{chiave}»: formato fra {', '.join(_FORMATI_DERIVATA)}.")
    if not isinstance(out.get("nome"), str) or not out["nome"].strip():
        raise FormulaNonValida(f"Derivata «{chiave}»: manca il nome.")
    if out.get("tetto") is not None and (not _numero(out["tetto"]) or out["tetto"] < 0):
        raise FormulaNonValida(f"Derivata «{chiave}»: il tetto è un numero da 0 in su, o vuoto.")
    if "formula" not in out:
        raise FormulaNonValida(f"Derivata «{chiave}»: manca la formula.")
    valida(out["formula"], parametri)
    return out


def semina(db) -> int:
    """Le derivate del seme che mancano (per chiave), con i loro dati (D412). Ritorna quante ne ha scritte."""
    from sqlalchemy import select

    from . import quadro
    from .models import Derivata
    presenti = set(db.scalars(select(Derivata.chiave)))
    nuove = [Derivata(chiave=r["chiave"], **riga_valida(r["chiave"], r)) for r in quadro.sezione("derivate")
             if r["chiave"] not in presenti]
    db.add_all(nuove)
    db.flush()
    return len(nuove)


def imposta(db, chiave: str, dati: dict) -> str:
    """Crea o aggiorna la derivata `chiave` con i dati (solo le colonne date). Ritorna «crea», «aggiorna» o «uguale».
    Solleva FormulaNonValida."""
    from sqlalchemy import select

    from .models import Derivata
    d = db.scalar(select(Derivata).where(Derivata.chiave == chiave))
    pieni = {**({k: getattr(d, k) for k in COLONNE} if d is not None else {}), **dati}
    riga = riga_valida(chiave, pieni)
    if d is None:
        db.add(Derivata(chiave=chiave, **riga))
        db.flush()
        return "crea"
    if all(getattr(d, k) == v for k, v in riga.items()):
        return "uguale"
    for k, v in riga.items():
        setattr(d, k, v)
    db.flush()
    return "aggiorna"


def crea(db, nome: str, dati: dict, chiave: str | None = None) -> dict:
    """D426, D427: una derivata nuova dal nome, dal formato e dalla formula. La chiave, se non scritta, viene dal nome
    (app/derivabili.py). Rifiuta una chiave che c'è già: per cambiarla c'è l'import (D412). Ritorna la riga, con
    `dalla_regola`. Solleva FormulaNonValida."""
    from sqlalchemy import select

    from . import derivabili
    from .models import Derivata
    from .rarita import chiave_da_nome
    d = derivabili.completa({"chiave": chiave}, {"chiave": lambda: chiave_da_nome(nome, 40)})
    k = d["valori"]["chiave"]
    if db.scalar(select(Derivata).where(Derivata.chiave == k)) is not None:
        raise FormulaNonValida(f"Esiste già una derivata con chiave «{k}».")
    imposta(db, k, {**dati, "nome": nome})
    return {**next(r for r in esporta(db) if r["chiave"] == k), "dalla_regola": d["dalla_regola"]}


def esporta(db) -> list[dict]:
    from sqlalchemy import select

    from .models import Derivata
    return [{"chiave": d.chiave, **{k: getattr(d, k) for k in COLONNE}}
            for d in db.scalars(select(Derivata).order_by(Derivata.ordine, Derivata.chiave))]
