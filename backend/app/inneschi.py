"""**Gli inneschi: il nucleo comune** (D302; scelta tecnica 4030). Regni e missioni hanno i loro inneschi (a un'ora,
a ricorrenza, «ogni 7 anni», a evento), con flussi e rotte separati: le missioni in app/missioni.py (`/api/missioni`),
i regni in app/regni.py (`/api/regni`). Uno tocca l'altro solo per decisione del Master. Questo modulo è il solo
pezzo che condividono: **come un'ora dell'orologio della campagna (D261) si confronta con l'adesso**. Funzioni pure,
nessuna tabella, nessuna scrittura: l'orologio lo legge e lo muove app/tempo.py.

- `rimasti(ora, adesso)`: quanto manca a un'ora (0 se è passata; None senza ora). Lo usano le scadenze dei finali
  delle missioni (D248) e i mandati dei seggi (D300).
- `scatti(prossima, ogni, adesso)`: quante volte un innesco è scattato fino a adesso (una volta sola se non ricorre).
- `dopo(prossima, ogni, adesso)`: la prossima ora dopo averli registrati (None: l'innesco non ricorre più).

Un innesco scattato è un **avviso** che si calcola in lettura dallo stato (come gli avvisi delle missioni, scelta
3866): nessuna reazione all'orologio e nessuna riga da scrivere quando l'orologio si muove. Così l'orologio che torna
indietro (D269, D270) rimette le cose come stavano a quell'ora senza annullare niente."""
from __future__ import annotations

# quante ricorrenze si contano al più in un solo avviso: oltre, l'avviso dice «almeno»
SCATTI_MAX = 10_000


def rimasti(ora: int | None, adesso: int) -> int | None:
    """Quanti secondi di gioco mancano a `ora` (0 se è già passata); None senza ora."""
    return None if ora is None else max(0, int(ora) - int(adesso))


def passata(ora: int | None, adesso: int) -> bool:
    """L'ora è arrivata (o passata)."""
    return ora is not None and int(ora) <= int(adesso)


def fine(inizio: int | None, durata: int | None) -> int | None:
    """L'ora in cui finisce qualcosa che dura `durata` secondi da `inizio`; None se non finisce (a vita, senza
    scadenza) o non è cominciato."""
    return None if inizio is None or durata is None else int(inizio) + int(durata)


def scatti(prossima: int, ogni: int | None, adesso: int) -> int:
    """Quante volte l'innesco è scattato fino a `adesso`: 0 se `prossima` è nel futuro; 1 se non ricorre; altrimenti
    una volta all'ora `prossima` e una ogni `ogni` secondi dopo (al più `SCATTI_MAX`)."""
    if not passata(prossima, adesso):
        return 0
    if not ogni:
        return 1
    return min(SCATTI_MAX, 1 + (int(adesso) - int(prossima)) // int(ogni))


def dopo(prossima: int, ogni: int | None, adesso: int) -> int | None:
    """La prossima ora dell'innesco dopo aver registrato gli scatti fino a `adesso`; None se non ricorre (è finito)."""
    n = scatti(prossima, ogni, adesso)
    if not ogni:
        return prossima if n == 0 else None
    return int(prossima) + n * int(ogni)
