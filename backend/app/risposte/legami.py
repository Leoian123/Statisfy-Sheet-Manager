"""La mappa dei legami e i segreti."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .comuni import Breve

# D519: il tono di un tipo di legame (il colore della freccia). L'elenco chiuso lo manda il server
# (`Impostazioni.toni`).
type Tono = str


class TipoLegame(Forma):
    """D519: un tipo di legame è una voce del catalogo. `archiviata`: il Master l'ha nascosto, non si sceglie per i
    legami nuovi (quelli esistenti lo tengono)."""
    id: int
    nome: str
    tono: Tono
    archiviata: bool


class MappaToni(Forma):
    tono: Tono
    nome: str


# D496: anche organizzazioni (regni compresi) e possedimenti sono capi di un legame.
type TipoNodo = Literal["pg", "png", "ese", "persona", "org", "pos"]


class NodoAlias(Forma):
    id: int
    nome: str
    scritta_da: str


class Nodo(Forma):
    key: str = campo("\"pg:3\", \"png:12\", \"per:5\"")
    tipo: TipoNodo
    id: int
    nome: str
    sotto: str
    mio: bool = campo("il PG di chi guarda")
    morto: bool
    scritta_da: str = forse("persona: chi l'ha scritta")
    char_id: int | None = forse()
    npc_id: int | None = forse("persona, vista del Master: PNG collegato")
    alias: list[NodoAlias] = forse("PNG, vista del Master: persone dei giocatori collegate")
    personalita: list[Breve] = forse("D590, PNG: le sue personalità. Del giocatore, quelle che il PG sa essere la stessa "
                                     "persona e che il nodo unisce; del Master, tutte, ognuna con il suo nodo.")
    gettone: str | None = forse("PNG con ritratto: versione del gettone (l'immagine si chiede a parte con "
                                "legamiApi.gettoni).")
    version: int = forse()


# D370: un legame lo vedono l'autore e il Master («nessuno») o, in più, i PG a cui il Master l'ha rivelato
# («alcuni»).
type Visibilita = Literal["nessuno", "alcuni"]


class Segreto(Forma):
    """Verità dietro un legame. `rivelato_a` c'è solo per il Master."""
    id: int
    legame_id: int
    tipo_id: int | None
    nota: str
    rivelato_a: list[int] = forse()
    version: int


class Legame(Forma):
    id: int
    da: str
    a: str
    tipo_id: int
    nota: str
    reciproco: bool
    char_id: int | None = campo("null = del Master")
    autore: str
    mio: bool = campo("chi guarda può modificarlo")
    visibilita: Visibilita
    visibile_a: list[int] = campo("solo per il Master")
    segreto: Segreto | None
    scoperto: bool = campo("segreto rivelato a chi guarda")
    segreto_ignoto: bool = campo("D596: chi guarda sa che c'è un segreto, non quale")
    version: int
    updated_at: str


class Scelta(Forma):
    key: str
    tipo: TipoNodo
    nome: str
    sotto: str


class PosizioneNodo(Forma):
    x: float
    y: float


type Posizioni = dict[str, PosizioneNodo]


class Mappa(Forma):
    vista: Literal["master", "giocatore"]
    pg: int | None
    anteprima: bool
    tipi: list[TipoLegame]
    toni: list[MappaToni] = campo("D519: i toni dei tipi di legame con il loro nome (vocabolario chiuso del motore).")
    nodi: list[Nodo]
    legami: list[Legame]
    scelte: list[Scelta]
    pg_tutti: list[Breve]
    png_tutti: list[Breve]
    da_collegare: list[Nodo]
    chiave_disposizione: str = campo("Vista per la disposizione salvata (\"master\", \"come:3\", \"pg:3\") e le posizioni "
                                     "dei nodi spostati a mano.")
    disposizione: Posizioni


class IncontroPng(Forma):
    """D586: un PG ha incontrato un PNG (solo Master, /api/legami/incontri)."""
    id: int
    pg_id: int
    pg: str
    npc_id: int
    ora: int = campo("l'ora di gioco del PG al primo incontro, in secondi")
    modo: str = campo("scontro, gesto o presentato")
    come: str = campo("il modo, come si mostra")


class TipoGestito(TipoLegame):
    """Finestra del Master «Mappa dei legami» (/api/legami/impostazioni): i tipi di legame e un riepilogo."""
    usati: int
    segreti: int


class ImpostazioniRiepilogo(Forma):
    legami: int
    legami_giocatori: int
    legami_giocatori_privati: int
    persone_da_collegare: int
    segreti: int
    segreti_rivelati: int


class Impostazioni(Forma):
    tipi: list[TipoGestito]
    toni: list[MappaToni] = campo("D519: i toni fra cui scegliere (vocabolario chiuso del motore), con il nome da "
                                  "mostrare.")
    riepilogo: ImpostazioniRiepilogo


class SegretoLegameDi(Forma):
    id: int
    da: str
    a: str
    da_nome: str
    a_nome: str
    tipo_id: int
    nota: str
    autore: str


class SegretoMaster(Forma):
    """Un segreto come lo gestisce il Master (`/api/legami/segreti`): il legame a cui sta dietro e i PG a cui è
    rivelato."""
    id: int
    legame_id: int
    legame: SegretoLegameDi | None
    tipo_id: int | None
    tipo_nome: str | None
    nota: str
    rivelato_a: list[Breve]
    version: int
    created_at: str
    updated_at: str
