"""Data of the shop, in memory."""

import hashlib
import os
from dataclasses import dataclass


@dataclass
class User:
    id: int
    email: str
    name: str
    phone: str
    password_hash: str
    role: str = "customer"  # "customer" or "staff"
    credit_cents: int = 0  # Granted by the shop


@dataclass
class Invoice:
    id: int
    user_id: int
    number: str
    total_cents: int
    internal_note: str = ""  # Written by staff about the customer


users: dict[int, User] = {}
invoices: dict[int, Invoice] = {}
sessions: dict[str, int] = {}  # Token -> user id


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    return salt.hex() + "$" + hashlib.scrypt(password.encode(), salt=salt, n=2**12, r=8, p=1).hex()


def check_password(password: str, stored: str) -> bool:
    salt, digest = stored.split("$")
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**12, r=8, p=1).hex() == digest
