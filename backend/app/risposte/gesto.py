"""Il gesto unico (`/api/gesto`, D224)."""
from __future__ import annotations

from typing import Any, Literal

from .base import Forma, campo, forse
from .comuni import TipoPortatore
from .pg_abilita import BacklashUso, UsoAbilita
from .presenti import Contatto
from .scheda import Character
from .scontri import CombatAbility, ParadigmCheck


class RettificatoRisorsa(Forma):
    id: int
    codice: str
    nome: str


class Rettificato(Forma):
    """L'esito di una rettifica del Master (D225): il valore di prima e di adesso; con un PG, la sua scheda."""
    risorsa: RettificatoRisorsa
    prima: float
    dopo: float
    character: Character = forse()


class EntitaGesto(Forma):
    """Una voce della lista unica delle entità (PG, PNG, esemplari di creature)."""
    tipo: TipoPortatore
    id: int
    nome: str
    livello: int | None
    sotto: str
    hp: float | None
    hp_max: int | None = campo("null: un avversario visto da un giocatore (D231, D243)")
    fascia: tuple[int, int | None] = forse("D243: il livello plausibile che vede il giocatore, la fascia della "
                                           "scala ([da, a], a = null per l'ultima).")
    stato_vita: str = forse("D371: la vita a parole (Illeso, Ferito, Gravemente ferito, Inerme), per chi non la "
                            "vede esatta.")
    vista: dict[str, int] = forse("D354: i gradi (0 nulla … 4 intero) con cui la vede chi guarda; assente = tutto.")
    presente: bool = forse()
    vita_pct: int = forse()


class ListaEntita(Forma):
    """`tiri_a_mano`: se chi chiede può dare i propri tiri (il Master sempre, un giocatore se la regola «Dadi del
    tavolo» è sì)."""
    chi: list[EntitaGesto]
    bersagli: list[EntitaGesto]
    rarita: list[str]
    taglie: list[str]
    tiri_a_mano: bool


class AbilitaGesto(CombatAbility):
    """Un'abilità che l'entità può usare, con la ricarica che resta (`ricarica` in turni, `ricarica_secondi` in tempo
    di gioco) e gli usi (D96). `id` = la chiave con cui si chiede il gesto."""
    ricarica: int
    ricarica_secondi: float = forse()
    usi_fatti: int = forse()
    su_oggetto: bool = forse("D714: si usa su un oggetto che chi agisce ha con sé")
    max_bersagli: int | None = forse("Quanti bersagli scelti raggiunge: 1 per un'abilità a bersaglio singolo, null "
                                     "senza limite, 0 se solo su di sé.")


class StimaAbilita(Forma):
    id: str
    nome: str
    tipo: str
    testo: bool


class Richiesta(Forma):
    key: str
    tipo: Literal["d100", "valore"]
    label: str
    min: int
    max: int
    soglia: int | None


class StimaBersaglio(Forma):
    cid: str
    nome: str
    stima: dict[str, tuple[int, int]]
    tipo_valore: Literal["danno", "cura", "scudo"] = forse()
    min: int = forse()
    max: int = forse()
    medio: int = forse()
    lanci: int | None = forse()
    per_costo: float | None = forse()


class StimaBacklash(BacklashUso):
    testo_effetto: str


class Stima(Forma):
    abilita: StimaAbilita
    costo: str
    costo_valore: int
    colpire: int | None
    critico: int | None
    nota: str = forse()
    tipo_valore: Literal["danno", "cura", "scudo"] = forse()
    min: int = forse()
    max: int = forse()
    medio: int = forse()
    lanci: int | None = forse()
    per_costo: float | None = forse()
    passi: list[str]
    eventi: list[str]
    richieste: list[Richiesta]
    paradigma: ParadigmCheck | None
    bersagli: list[StimaBersaglio]
    avviso: str = forse("D422: perché oggi non potrebbe usarla (costo, ricarica): la stima vale come se potesse.")
    backlash: StimaBacklash = forse("D422: il backlash che rischia un incantesimo, senza tiro.")


class RigaSimulatore(Forma):
    """Una riga del Simulatore: la stima di un'abilità; `nota` = perché non ha numeri."""
    id: str
    abilita: str
    tipo: str
    testo: bool
    costo: str = forse()
    costo_valore: int = forse()
    nota: str = forse()
    tipo_valore: Literal["danno", "cura", "scudo"] = forse()
    min: int = forse()
    max: int = forse()
    medio: int = forse()
    colpire: int | None = forse()
    critico: int | None = forse()
    lanci: int | None = forse()
    per_costo: float | None = forse()
    passi: list[str] = forse()
    bersagli: list[StimaBersaglio] = forse()


class ApplicatoBersagli(Forma):
    cid: str
    tipo: str
    id: int = forse()
    nome: str


class Applicato(Forma):
    esito: str
    eventi: list[str]
    passi: list[str]
    tiri: dict[str, int]
    consumata: bool
    note: list[str]
    uso: UsoAbilita | None
    bersagli: list[ApplicatoBersagli]
    character: Character = forse()
    tiri_a_mano: list[str]
    richieste: list[Richiesta]
    contatti: list[Contatto] = forse()


class GestoRichiesta(Forma):
    ticket_id: int = campo("D543: la richiesta `improvvisato` aperta per il Master.")

