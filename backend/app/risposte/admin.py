"""La gestione degli utenti e dei PG da parte del Master (`/api/admin`)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .accesso import Role


class AdminChar(Forma):
    id: int
    name: str
    classe: str
    level: int


class AdminUserInvito(Forma):
    id: int
    creato_at: str


class AdminUserRientro(Forma):
    id: int
    creato_at: str
    scade_at: str


class AdminUser(Forma):
    id: int
    username: str
    display_name: str
    role: Role
    active: bool
    must_change_password: bool
    created_at: str = campo("ISO, \"\" se l'account è precedente all'amministrazione")
    last_login_at: str = campo("ISO, \"\" se non è mai entrato")
    is_self: bool
    characters: list[AdminChar]
    invito: AdminUserInvito | None = campo("D487: l'invito da cui l'account è nato (null se l'ha creato il Master)")
    rientro: AdminUserRientro | None = campo("D505: il link di rientro ancora aperto (null se non c'è); mai il "
                                             "segreto")


class WithTemp(Forma):
    """La password provvisoria arriva una sola volta: il server conserva solo l'hash."""
    user: AdminUser
    temporary_password: str = forse()


class RientroCreato(Forma):
    """D505: il link di rientro appena creato. Il segreto e il percorso arrivano una sola volta."""
    user: AdminUser
    rientro: AdminUserRientro
    segreto: str
    percorso: str


class Assigned(Forma):
    id: int
    name: str
    owner_id: int
    owner_name: str


type StatoInvito = Literal["aperto", "usato", "ritirato", "scaduto"]


class InvitoAccount(Forma):
    id: int
    username: str
    display_name: str


class Invito(Forma):
    """Un invito come lo vede il Master: mai il segreto. Date ISO; "" = non ancora."""
    id: int
    stato: StatoInvito
    nome_suggerito: str
    creato_da: InvitoAccount | None
    creato_at: str
    scade_at: str
    usato_at: str
    ritirato_at: str
    account: InvitoAccount | None = campo("l'account nato dall'invito")


class InvitoCreato(Forma):
    """Il segreto e il percorso del link arrivano una sola volta: il server conserva solo l'impronta."""
    invito: Invito
    segreto: str
    percorso: str


class AdminLogEntry(Forma):
    id: int
    at: str
    actor: str
    action: str
    target: str
    detail: str


class InvitoInfo(Forma):
    nome_suggerito: str
    scade_at: str
