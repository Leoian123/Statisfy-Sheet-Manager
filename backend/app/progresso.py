"""La conversione fra gradi (D88, D89): **una sola funzione** per insight, prestito e blocco.

Funzioni pure, senza database: il rapporto fra i gradi arriva da chi chiama (`regole.rapporto_gradi`: è un dato che
il Master cambia, non una costante).

- `peso(g) = r ^ (g − 1)`: quanto vale un grado.
- `cambio(agito, personale) = peso(agito) / peso(personale)`: quanto vale, sul grado reale del personaggio, un punto
  di progresso maturato al grado a cui agisce. Sopra il proprio grado il progresso è amplificato, sotto è ridotto.
- `avanza`: applica dei punti di progresso a un'istanza, **ricalcolando il cambio a ogni grado raggiunto**: superato
  un grado, la parte che resta vale secondo il peso del grado dopo.

I tre casi sono la stessa chiamata, e cambia solo il grado a cui si agisce:
- **prestito** (D89): il livello concesso, finché è sopra il grado personale;
- **blocco** (D89): il grado usabile imposto dallo status, sotto il grado personale;
- **insight** (D88): i punti della regola `insight_punti` (D528; 100 nel seme) maturati al grado ricevuto. Con 100,
  stesso grado → un grado intero.

Due casi in più usano la stessa funzione, senza formule nuove (D91, D92, D93):
- **il proprio percorso che diventa insight** (D91): chi riceve più in alto un'abilità che ha già sale al grado
  ricevuto, e ciò che aveva vale `punti_del_percorso` punti maturati al suo grado di prima;
- **il progresso destinato a un'istanza già a X** (D92, D93): punti di grado X (o del grado ricevuto, per un insight)
  scritti sull'istanza che li riceve, cioè `avanza` con quel grado come grado a cui si agisce.
"""
from __future__ import annotations

from typing import Callable, NamedTuple

GRADO_INTERO = 100.0  # la scala: un grado intero sono cento punti percentuali
_EPS = 1e-9


class Avanzamento(NamedTuple):
    grado: int       # il grado dopo
    pct: float       # la percentuale dopo, da 0 a 100
    avanzo: float    # i punti dati che non hanno trovato posto: l'istanza è al grado massimo e al 100%
    passi: list      # [{grado, agito, cambio, punti, pct}]: come sono stati spesi i punti, grado per grado


def peso(grado: int, rapporto: float) -> float:
    """Il peso di un grado: `rapporto ^ (grado − 1)`. Il grado I pesa 1."""
    return float(rapporto) ** (int(grado) - 1)


def cambio(agito: int, personale: int, rapporto: float) -> float:
    """Quanto vale sul grado `personale` un punto maturato agendo al grado `agito`."""
    return peso(agito, rapporto) / peso(personale, rapporto)


def punti_del_percorso(pct: float) -> float:
    """**Quanto vale il percorso già fatto in un grado** (D91), in punti maturati a quel grado: il grado intero più la
    percentuale già maturata, cioè `peso(g) × (1 + pct)` una volta convertito. Spada II 50% → 150 punti di grado II.
    È un'**ipotesi di chi implementa**, isolata qui: se la percentuale va contata in un altro modo si corregge solo
    questa funzione."""
    return GRADO_INTERO + min(100.0, max(0.0, float(pct)))


def avanza(grado: int, pct: float, punti: float, *, x: int, rapporto: float,
           agito: Callable[[int], int]) -> Avanzamento:
    """Dà `punti` (punti percentuali, come li assegna il Master) a un'istanza al `grado` e alla percentuale `pct`.
    `agito(g)` = il grado a cui il personaggio agisce quando la sua istanza è al grado `g`: si richiede a ogni grado
    raggiunto, perché un prestito smette di amplificare quando il personaggio lo raggiunge. `x` = il grado massimo
    dell'istanza (quello che chiude il ciclo): lì la percentuale si ferma al 100% e i punti in più tornano in
    `avanzo`, senza perdersi in silenzio."""
    grado, pct, resto = int(grado), float(pct), max(0.0, float(punti))
    passi: list[dict] = []
    while resto > _EPS:
        a = max(1, int(agito(grado)))
        c = cambio(a, grado, rapporto)
        spazio = max(0.0, 100.0 - pct)
        servono = spazio / c if c > 0 else float("inf")  # i punti che portano l'istanza al grado dopo
        if grado >= x:  # al grado massimo non c'è un grado dopo
            usati = min(resto, servono)
            pct = min(100.0, pct + usati * c)
            resto -= usati
            passi.append({"grado": grado, "agito": a, "cambio": c, "punti": usati, "pct": pct})
            break
        if resto + _EPS >= servono:
            resto = max(0.0, resto - servono)
            passi.append({"grado": grado, "agito": a, "cambio": c, "punti": servono, "pct": 100.0})
            grado, pct = grado + 1, 0.0
        else:
            pct += resto * c
            passi.append({"grado": grado, "agito": a, "cambio": c, "punti": resto, "pct": pct})
            resto = 0.0
    return Avanzamento(grado, min(100.0, max(0.0, pct)), resto if resto > _EPS else 0.0, passi)
