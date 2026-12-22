"""La vista Mondo della sezione Economia (D607; app/mercato.py): il mercato di ogni luogo, per il Master."""
from __future__ import annotations

from .base import Forma, campo
from .comuni import Breve
from .economia import ScambioRegistro


class RitoccoPressione(Forma):
    """L'ultima correzione del Master alla pressione di un mercato."""
    motivo: str
    valore: float
    ora_gioco: int | None
    at: str | None


class MercatoSeguito(Forma):
    """Il mercato più grande che un luogo segue (D608, D639)."""
    luogo: Breve
    ore: float = campo("le ore di viaggio dal mercato grande a qui, con il mezzo più veloce")
    ritorno: float
    sopra: float = campo("di quanto, al massimo, qui una merce vale più che lì, in percentuale")
    sotto: float = campo("di quanto, al massimo, qui una merce vale meno che lì, in percentuale")


class MercatoRiga(Forma):
    """Il mercato di una categoria in un luogo, adesso (D607)."""
    luogo: Breve
    categoria: Breve
    taglia: float = campo("la taglia del luogo: la somma pesata delle sue misure che contano")
    giro: float = campo("valore della merce al giorno, nella moneta di conto")
    scorta: float = campo("il giro dei giorni di scorta, in valore")
    pressione: float = campo("valore della merce comprata (più di zero) o venduta (meno di zero) e non ancora riassorbita")
    spostamento: float = campo("di quanto il prezzo è spostato adesso, in percentuale, fra −tetto e +tetto")
    torna_in: int | None = campo("fra quanti secondi di gioco la pressione è riassorbita; vuoto = non ce n'è")
    segue: MercatoSeguito | None = campo("vuoto = il luogo fa mercato da solo")
    ritocco: RitoccoPressione | None


class MisuraTaglia(Forma):
    id: int
    nome: str
    peso: float | None = campo("vuoto = la misura non conta per la taglia")


class CategoriaGiro(Forma):
    id: int
    nome: str
    giro: float | None = campo("valore al giorno per un luogo della taglia di riferimento; vuoto = non è di mercato")


class Mondo(Forma):
    """D607: i mercati del mondo, e ciò che il Master scrive per farli (pesi, giri, le regole)."""
    ora: int = campo("l'ora dell'orologio del mondo a cui la pressione è calcolata")
    righe: list[MercatoRiga]
    misure: list[MisuraTaglia]
    categorie: list[CategoriaGiro]
    regole: dict[str, float]


class RicostruzioneMercato(Forma):
    righe: int = campo("quante pressioni restano scritte")
    mondo: Mondo


class MossaMercato(Forma):
    """Un fatto che ha mosso un mercato: uno scambio, o una correzione del Master (uno dei due)."""
    scambio: ScambioRegistro | None
    ritocco: RitoccoPressione | None = campo("da una correzione il conto della pressione riparte dal suo valore")
    preme: float | None = campo("di quanto lo scambio ha premuto, in valore: più di zero comprata, meno di zero venduta")


class MosseMercato(Forma):
    """A011: gli scambi che hanno mosso una riga della vista Mondo, dal più recente."""
    mosse: list[MossaMercato]
    altre: int = campo("quante più vecchie non sono nell'elenco")
