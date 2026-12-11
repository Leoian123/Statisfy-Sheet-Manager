"""**L'estremo di un legame, o il nodo della mappa** (T3 della mappa A001; D523, D533, revisione 0133): uno fra un
portatore (PG, PNG, esemplare), un regno o un'organizzazione, un possedimento, una persona scritta a mano.

Nel database ogni genere ha la sua colonna con la sua chiave esterna, e un CHECK ne vuole una sola: tolto ciò che
indica, la riga se ne va da sé. Nelle rotte e nella mappa l'estremo è una **chiave**, «<genere>:<id>»: `chiave(prefisso)`
è la proprietà di un modello che la legge e la scrive. Qui sta la traduzione, una volta sola."""
import re

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import mapped_column

from .attori import attore

# colonna (senza prefisso) → tabella e colonna che indica
COLONNE = {"portatore_id": "portatore.id", "regno_id": "regno.voce_id", "possedimento_id": "possedimento.id",
           "persona_id": "mappa_persone.id"}
# genere, nella chiave → attributo (senza prefisso) con l'id
GENERI = {"pg": "pg_id", "png": "npc_id", "ese": "creatura_id", "org": "regno_id", "pos": "possedimento_id",
          "per": "persona_id"}
_ATTORI = {"pg_id": "pg", "npc_id": "npc", "creatura_id": "creatura"}  # gli id ricavati dal portatore
# solo cifre ASCII: «per:1٠» non è «per:10»
CHIAVE = re.compile(rf"^({'|'.join(GENERI)}):([1-9][0-9]{{0,9}})$", re.ASCII)


def colonne() -> tuple:
    """Le colonne di un estremo, nell'ordine di `COLONNE`."""
    return tuple(mapped_column(Integer, ForeignKey(verso, ondelete="CASCADE"), nullable=True, default=None, index=True)
                 for verso in COLONNE.values())


def attori_di(prefisso: str) -> tuple[hybrid_property, ...]:
    """Gli id di PG, PNG ed esemplare ricavati da `<prefisso>portatore_id`."""
    return tuple(attore(prefisso + nome, tipo, f"{prefisso}portatore_id") for nome, tipo in _ATTORI.items())


def uno_solo(prefisso: str) -> str:
    """Il CHECK: un estremo è di un genere solo."""
    return " + ".join(f"({prefisso}{c} IS NOT NULL)" for c in COLONNE) + " = 1"


def leggi(chiave: str) -> tuple[str, int] | None:
    """(genere, id) di una chiave; None se non è scritta bene."""
    m = CHIAVE.match(chiave or "")
    return (m.group(1), int(m.group(2))) if m else None


def chiave(prefisso: str) -> property:
    def get(self) -> str | None:
        for genere, nome in GENERI.items():
            ident = getattr(self, prefisso + nome)
            if ident is not None:
                return f"{genere}:{ident}"
        return None

    def scrivi(self, valore: str) -> None:
        letto = leggi(valore)
        if letto is None:
            raise ValueError(f"Nodo non valido: {valore!r}.")
        if get(self) == valore:
            return
        for c in COLONNE:
            setattr(self, prefisso + c, None)
        self.__dict__.get("_attori_attesi", {}).pop(f"{prefisso}portatore_id", None)
        setattr(self, prefisso + GENERI[letto[0]], letto[1])

    return property(get, scrivi)
