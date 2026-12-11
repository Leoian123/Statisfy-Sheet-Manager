"""Il diario (`/api/journal`)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .calendario import DataLetta

type AttachKind = Literal["roll", "item", "title", "skill", "talent", "quest", "png"]


class JournalAttachment(Forma):
    """Allegato salvato: istantanea al momento dell'allegato (resta leggibile anche se l'elemento cambia)."""
    kind: AttachKind
    ref: str
    label: str
    detail: str
    rarity: str | None
    at: str = forse()


type JournalVisibility = Literal["privato", "gruppo"]


class JournalEntry(Forma):
    id: int
    author_id: int
    author_name: str
    mine: bool
    char_id: int | None
    char_name: str | None
    title: str
    body: str = campo("Testo semplice: va mostrato come testo (mai come HTML).")
    tags: list[str]
    attachments: list[JournalAttachment]
    visibility: JournalVisibility
    pinned: bool
    session: int | None
    ora_gioco: int | None = campo("D389: l'ora di gioco della pagina (null: una pagina di prima) e la sua data nei "
                                  "calendari")
    data_gioco: DataLetta | None
    created_at: str
    updated_at: str
    version: int


class JournalList(Forma):
    total: int
    tags: list[str]
    items: list[JournalEntry]


class AttachableItem(Forma):
    ref: str
    label: str
    detail: str
    rarity: str | None = forse()
    at: str = forse()


type Attachables = dict[str, list[AttachableItem]]
