"""Panel girişi. Parolalar Argon2id özetiyle saklanır (SRS 6.3, NFR-03)."""
import secrets
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Danisman, Oturum

_hasher = PasswordHasher()
# Çıkış yapılmasa da oturum bu süreden sonra geçersiz olur (ortak bilgisayarda açık unutulan panel).
OTURUM_SURESI = timedelta(hours=8)
# Kullanıcı yoksa da aynı sürede cevap vermek için sahte özet (kullanıcı adı tahminini zorlaştırır).
_SAHTE_OZET = _hasher.hash("kullanici-yok")


def parola_ozeti(parola: str) -> str:
    return _hasher.hash(parola)


def giris(session: Session, kullanici_adi: str, parola: str) -> Danisman | None:
    """Başarısız girişte hangi alanın yanlış olduğu söylenmez (UC-05 E1)."""
    kullanici = session.scalar(select(Danisman).where(Danisman.kullanici_adi == kullanici_adi))
    try:
        _hasher.verify(kullanici.parola_ozeti if kullanici else _SAHTE_OZET, parola)
    except (VerificationError, InvalidHashError):
        return None
    return kullanici


def oturum_ac(session: Session, danisman: Danisman, zaman: datetime) -> str:
    token = secrets.token_hex(32)
    session.add(Oturum(token=token, danisman_id=danisman.id, olusturulma=zaman))
    session.commit()
    return token


def oturum_kullanicisi(session: Session, token: str | None, simdi: datetime) -> Danisman | None:
    """Süresi dolmuş oturum silinir ve giriş yapılmamış sayılır."""
    if not token:
        return None
    oturum = session.get(Oturum, token)
    if oturum is None:
        return None
    if simdi - oturum.olusturulma > OTURUM_SURESI:
        session.delete(oturum)
        session.commit()
        return None
    return session.get(Danisman, oturum.danisman_id)


def oturum_kapat(session: Session, token: str | None) -> None:
    if token and (oturum := session.get(Oturum, token)):
        session.delete(oturum)
        session.commit()
