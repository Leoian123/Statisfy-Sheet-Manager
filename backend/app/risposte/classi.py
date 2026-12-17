"""Classi e razze."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .comuni import Breve, RaritaDef, TipoPossessore
from .titoli import Concedibili, Concessione, StatisticaFonte, StatisticaScelta


class ClassePosseduta(Forma):
    """Una classe acquisita dal personaggio (`Character.classi`): l'ultima è la classe attuale."""
    id: int
    classe_id: int
    nome: str
    descrizione: str
    parent_id: int | None
    madre: str | None
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    archiviata: bool
    livello_ottenuta: int
    acquisita_at: str
    attuale: bool
    statistiche: list[StatisticaFonte] = forse()
    concessioni: list[Concessione]


class RazzaCambio(Forma):
    """D554: un cambio della razza, con i nomi di allora (vuoti = senza razza)."""
    prima_id: int | None
    prima: str
    dopo_id: int | None
    dopo: str
    at: str | None
    sessione: int | None
    ora_gioco: int | None


class RazzaPosseduta(Forma):
    """La razza del catalogo di un personaggio (`Character.razza`)."""
    id: int
    nome: str
    descrizione: str
    archiviata: bool
    statistiche: list[StatisticaFonte] = forse()
    concessioni: list[Concessione]


class AspettoClasse(Forma):
    """D486: come una classe si presenta a chi la sceglie. Vuoti = non ancora scritti. `icona` = una chiave di `icone`."""
    ruolo: str
    atmosfera: str
    adatto_a: str
    colore: str
    icona: str


class ClasseDefEreditati(Forma):
    concessioni: list[Concessione]
    statistiche: list[StatisticaFonte] = forse()


class Possessore(Forma):
    id: int
    nome: str
    tipo: TipoPossessore = forse()


class ClasseDef(AspettoClasse):
    id: int
    nome: str
    descrizione: str
    parent_id: int | None
    madre: str | None
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    scelta_creazione: bool = campo("si può scegliere creando un personaggio: una proprietà della classe, come la "
                                   "rarità (D83)")
    alias: list[str]
    stato: str
    abbozzo: bool
    archiviata: bool
    statistiche: list[StatisticaFonte] = campo("D113 §3: le statistiche che dà")
    concessioni: list[Concessione]
    ereditati: ClasseDefEreditati = campo("ciò che la classe ha perché lo hanno le sue madri: le sole concessioni e "
                                          "statistiche vincolate")
    possessori: list[Possessore]


class SezClassi(Forma):
    id: int = forse()
    note: list[str] = forse()
    classi: list[ClasseDef]
    rarita: list[RaritaDef]
    concedibili: Concedibili
    statistiche_catalogo: list[StatisticaScelta]
    icone: list[str] = forse("D486: le icone fra cui scegliere")


class ClasseCreazione(AspettoClasse):
    """Una classe che si può scegliere creando un personaggio. `equip` = i nomi degli oggetti che concede: il suo
    equipaggiamento iniziale, una concessione di oggetti come le altre (D170)."""
    id: int
    nome: str
    descrizione: str
    equip: list[str]
    concede: list[str]


class ClasseScelta(Forma):
    id: int
    nome: str
    madre: str | None
    alias: list[str]


class RazzaDef(Forma):
    id: int
    nome: str
    descrizione: str
    alias: list[str]
    stato: str
    abbozzo: bool
    archiviata: bool
    di_partenza: bool = campo("D538: la razza con cui nasce ogni personaggio (al più una)")
    statistiche: list[StatisticaFonte]
    concessioni: list[Concessione]
    possessori: list[Possessore]


class SezRazze(Forma):
    id: int = forse()
    note: list[str] = forse()
    razze: list[RazzaDef]
    concedibili: Concedibili
    statistiche_catalogo: list[StatisticaScelta]


class RazzaScelta(Forma):
    id: int
    nome: str
    alias: list[str]


# ---------- La richiesta `voce_catalogo` ---------- Il tipo di voce proposto (D6): `classe`, `razza`, `titolo`,
# `talento`, `statistica`, `oggetto`… quelli che il server registra (`GET /richieste-catalogo/tipi`).
type TipoVoce = str


class PezziTipoVoce(Forma):
    """I pezzi di un tipo di voce: se si dà a un personaggio, se ha una madre, se chiede un codice, se si ottiene a un
    livello."""
    si_da: bool
    madre: bool
    codice: bool
    livello: bool


class ContestoVoce(Forma):
    tipo: TipoVoce | None
    righe: list[tuple[str, str]]
    avviso: str
    nome_tipo: str | None = forse("il nome del tipo e i suoi pezzi (pacchetto B): chi mostra non guarda il nome del "
                                  "tipo")
    pezzi: PezziTipoVoce | None = forse()
    madri: list[Breve] = forse()
    voci: list[Breve]
    classi: list[Breve]


class TipoProponibile(PezziTipoVoce):
    tipo: TipoVoce
    nome: str
