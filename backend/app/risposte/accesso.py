"""L'accesso: utente e sessione (`/api/auth`)."""
from __future__ import annotations

from typing import Literal

from .. import accounts
from .base import Forma, forse

type Role = Literal[*accounts.ROLES]


class User(Forma):
    id: int
    username: str
    display_name: str
    role: Role
    must_change_password: bool = forse("Password provvisoria data dal Master: finché non la cambia, l'utente vede "
                                       "solo la schermata di cambio.")


class LoginResponse(Forma):
    token: str
    user: User
