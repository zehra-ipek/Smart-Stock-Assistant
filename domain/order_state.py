from enum import Enum


class OrderStatus(str, Enum):
    DRAFT = "DRAFT"           # Taslak
    SENT = "SENT"             # Gönderildi
    PARTIAL = "PARTIAL"       # Kısmen geldi
    RECEIVED = "RECEIVED"     # Teslim alındı
    CANCELLED = "CANCELLED"   # İptal


ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.DRAFT: {OrderStatus.SENT, OrderStatus.CANCELLED},
    OrderStatus.SENT: {OrderStatus.PARTIAL, OrderStatus.RECEIVED, OrderStatus.CANCELLED},
    OrderStatus.PARTIAL: {OrderStatus.PARTIAL, OrderStatus.RECEIVED, OrderStatus.CANCELLED},
    OrderStatus.RECEIVED: set(),
    OrderStatus.CANCELLED: set(),
}


def validate_transition(current: str | OrderStatus, target: str | OrderStatus) -> OrderStatus:
    curr_enum = OrderStatus(current)
    targ_enum = OrderStatus(target)
    if targ_enum not in ALLOWED_TRANSITIONS[curr_enum]:
        raise ValueError(f"Geçersiz sipariş durum geçişi: {curr_enum.value} -> {targ_enum.value}")
    return targ_enum
