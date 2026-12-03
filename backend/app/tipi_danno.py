"""Tipi di danno (D41, che corregge D3): un tipo di danno è sempre un **riferimento**, mai un nome libero.

È uno dei tre tipi di sistema (`fisico`, `magico`, `puro`: vocabolario chiuso del motore) oppure l'id della voce da
cui nasce:
- una **sfera** della magia (le dieci di oggi);
- un **dominio divino** (Luce, Sole, Ombra…): il tipo di danno dei miracoli concessi dal suo dio. I domini sono un
  albero (D152): il danno di un dominio derivato è anche danno del genitore, il danno del Sole è anche Luce;
- uno **status** che infligge un danno suo (Veleno): è lo status che indica se stesso come tipo di danno. Un derivato
  è anche il suo genitore: il danno di «Veleno forte» è anche danno da Veleno.

Qui non si tocca il database: `tabella` riceve le definizioni già lette (app/sfere.py, app/dei.py, app/status.py) e
prepara ciò che serve a tutti, in una forma che si salva nello stato di uno scontro (solo JSON). La compone
`status.per_scontro`, che la mette accanto agli status: il motore la riceve prima di ogni azione senza toccare il
database, e chi ha il database la chiede con `status.tipi_danno`.

Il riferimento (`rif`) è una stringa: il codice di sistema, oppure `voce:<id>`. Nel database sono due colonne
(`a_colonne`, `da_colonne`): il codice di sistema o la foreign key verso la voce.

Le meccaniche salvate indicano ancora un tipo di danno con il nome di sempre («Ignis», «Luce», «Veleno»): diventa un
riferimento in un punto solo, `risolvi` (D4 «Transizione»). Passa agli id al passo 7, con le abilità.
"""
from __future__ import annotations

from typing import Iterable

from .catalogo import norm
from .models import _TIPI_DANNO_SISTEMA

SISTEMA = _TIPI_DANNO_SISTEMA
PURO = "puro"      # ignora resistenze, difese e scudi
FISICO = "fisico"  # si può bloccare e passa dalla difesa fisica
MAGICO = "magico"  # passa dalla difesa magica; dal D127 non è più il tipo di un effetto che non ne indica uno
_PREFISSO = "voce:"
# I flag degli status il cui «a cosa si riferisce» è un tipo di danno (e non una statistica di combattimento).
FLAG_CON_TIPO = ("tick_danno", "resistenza", "vulnerabilita", "riflesso")
# D127, D128: i comportamenti che **infliggono** un danno (il danno a turno, il danno riflesso). Ognuno ha un tipo di
# danno solo, dichiarato da chi crea lo status o l'abilità: senza, non si salva e non agisce. Mai un valore predefinito.
FLAG_DANNO = ("tick_danno", "riflesso")


def rif_voce(voce_id: int) -> str:
    return f"{_PREFISSO}{int(voce_id)}"


def voce_di(rif) -> int | None:
    """L'id della voce di un riferimento, None per i tipi di sistema e per ciò che non è un riferimento."""
    testo = str(rif or "")
    return int(testo[len(_PREFISSO):]) if testo.startswith(_PREFISSO) and testo[len(_PREFISSO):].isdigit() else None


def da_colonne(sistema: str | None, voce_id: int | None) -> str | None:
    """Dalle due colonne del database al riferimento."""
    return rif_voce(voce_id) if voce_id is not None else (sistema or None)


def a_colonne(rif) -> tuple[str | None, int | None]:
    """Dal riferimento alle due colonne del database: (tipo di sistema, id della voce)."""
    vid = voce_di(rif)
    if vid is not None:
        return None, vid
    return (str(rif) if rif in SISTEMA else None), None


def tabella(sfere: Iterable[dict] = (), domini: Iterable[dict] = (), status: Iterable[dict] = ()) -> dict:
    """Tutti i tipi di danno, nell'ordine in cui si mostrano da sempre: i tre di sistema, le sfere, i domini divini,
    gli status che infliggono un danno proprio.
    `sfere` = sfere.definizioni, `domini` = dei.domini, `status` = status.definizioni (con `tipo_danno` e `catena`).
    Ritorna {tipi{rif: {rif, nome, origine, archiviata, catena[rif…]}}, ordine[rif…], nomi{nome in forma di confronto:
    rif}}. `catena` = il tipo e quelli di cui è anche un caso (per uno status e per un dominio: i suoi antenati)."""
    tab: dict = {"tipi": {}, "ordine": [], "nomi": {}}

    def metti(rif: str, nome: str, origine: str, archiviata: bool = False, catena: list[str] | None = None,
              altri_nomi: Iterable[str] = ()) -> None:
        tab["tipi"][rif] = {"rif": rif, "nome": nome, "origine": origine, "archiviata": bool(archiviata),
                            "catena": catena or [rif]}
        tab["ordine"].append(rif)
        for n in (nome, *altri_nomi):
            if norm(n):
                tab["nomi"].setdefault(norm(n), rif)
    for codice in SISTEMA:
        metti(codice, codice, "sistema")
    for s in sfere:
        metti(rif_voce(s["id"]), s["key"], "sfera", s.get("archiviata", False), altri_nomi=[s.get("name") or ""])
    for d in domini:
        metti(rif_voce(d["id"]), d["nome"], "dominio", d.get("archiviata", False),
              catena=[rif_voce(i) for i in d.get("catena") or [d["id"]]], altri_nomi=d.get("alias") or ())
    for st in status:
        if st.get("tipo_danno") == rif_voce(st["id"]):  # indica se stesso: è un tipo di danno
            metti(rif_voce(st["id"]), st["nome"], "status", st.get("archiviata", False),
                  catena=[rif_voce(i) for i in st.get("catena") or [st["id"]]], altri_nomi=st.get("alias") or ())
    return tab


VUOTA = tabella()  # senza catalogo (prove del solo motore): esistono solo i tre tipi di sistema


def ammessi_miracolo(tab: dict | None, dominio_id: int | None) -> list[str]:
    """**I tipi di danno ammessi in un miracolo del dio con quel dominio** (D200, precisa D41), nell'ordine in cui si
    mostrano: i tre di sistema, le sfere, il dominio del dio e tutto il ramo che ne deriva (i domini la cui catena lo
    comprende). Non i domini fratelli né ciò che deriva da loro, e non gli status. Un dio senza dominio: sistema e
    sfere."""
    tab = tab or VUOTA
    dom = rif_voce(dominio_id) if dominio_id is not None else None
    out = []
    for rif in tab["ordine"]:
        t = tab["tipi"][rif]
        if t["origine"] in ("sistema", "sfera") or (dom is not None and t["origine"] == "dominio" and dom in t["catena"]):
            out.append(rif)
    return out


def risolvi(tab: dict | None, testo) -> str | None:
    """Il riferimento del tipo di danno indicato da `testo`: un riferimento già pronto, oppure il nome scritto in una
    meccanica o arrivato dalle API (maiuscole, accenti e spazi doppi non contano). None se non è un tipo di danno.
    È l'unico punto in cui un nome diventa un riferimento."""
    tab = tab or VUOTA
    t = str(testo or "").strip()
    if not t:
        return None
    if t in tab["tipi"]:
        return t
    return tab["nomi"].get(norm(t))


def nome(tab: dict | None, rif) -> str:
    """Come si mostra un tipo di danno. Un riferimento sconosciuto si mostra com'è."""
    return ((tab or VUOTA)["tipi"].get(str(rif or "")) or {}).get("nome") or str(rif or "")


def catena(tab: dict | None, rif) -> list[str]:
    """Il tipo e quelli di cui è anche un caso: il danno di «Veleno forte» è anche danno da Veleno."""
    return list(((tab or VUOTA)["tipi"].get(str(rif or "")) or {}).get("catena") or [str(rif or "")])


def copre(tab: dict | None, rif, danno) -> bool:
    """Il tipo `rif` comprende un danno di tipo `danno`? Sì se è lo stesso o se `danno` ne deriva («Veleno forte» è
    Veleno). Per resistenze e vulnerabilità si usa `coperto`, che aggiunge le loro regole."""
    return str(rif or "") in catena(tab, danno)


# D121: «ogni tipo di danno», il valore esplicito di una resistenza a tutto. Comprende anche i tipi creati in futuro.
# Non è mai un valore predefinito: si sceglie apposta (app/dati_comportamento.py).
OGNI = "*"


def coperto(tab: dict | None, rif, danno, *, resistenza: bool) -> bool:
    """**L'unica funzione che decide se un danno di tipo `danno` è coperto da una resistenza (`resistenza` vero) o da
    una vulnerabilità al tipo `rif`** (D121). `rif` = il riferimento di un tipo di danno, oppure `OGNI`.
    - Vale la derivazione: resistere a un tipo è resistere anche a ciò che ne deriva (`copre`).
    - **Danno puro** (comportamento di sempre, mantenuto: D121 non gliene attribuisce uno nuovo): nessuna resistenza lo
      copre, nemmeno una a ogni tipo; una vulnerabilità sì, se è a ogni tipo o al tipo puro. Un'eventuale regola
      futura sul danno puro si aggiunge qui."""
    if resistenza and str(danno or "") == PURO:
        return False
    if rif == OGNI:
        return True
    return copre(tab, rif, danno)


def scelte(tab: dict | None) -> list[str]:
    """I nomi dei tipi di danno fra cui si sceglie, nell'ordine di sempre: quelli non archiviati."""
    tab = tab or VUOTA
    return [tab["tipi"][r]["nome"] for r in tab["ordine"] if not tab["tipi"][r]["archiviata"]]


def tutti(tab: dict | None, *, senza_puro: bool = False) -> list[str]:
    """I riferimenti di tutti i tipi di danno non archiviati (per una resistenza «a tutto»)."""
    tab = tab or VUOTA
    return [r for r in tab["ordine"] if not tab["tipi"][r]["archiviata"] and not (senza_puro and r == PURO)]
