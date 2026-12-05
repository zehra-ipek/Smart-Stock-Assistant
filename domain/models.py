from dataclasses import dataclass, field, asdict
from datetime import datetime


@dataclass
class User:
    id: int | None
    full_name: str
    email: str
    password_hash: str
    role: str  # OWNER | CASHIER | SUPPLIER
    is_active: bool = True

    def to_public_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
        }


@dataclass
class Product:
    id: int | None
    sku: str
    name: str
    category: str
    stock: int
    selling_price: float
    purchase_price: float
    low_stock_limit: int
    target_stock: int
    reorder_policy: str = "TARGET_GAP"
    default_supplier_id: int | None = None

    @property
    def is_low_stock(self) -> bool:
        return self.stock <= self.low_stock_limit

    def to_dict(self) -> dict:
        data = asdict(self)
        data["is_low_stock"] = self.is_low_stock
        return data


@dataclass
class SaleItem:
    product_id: int
    product_name: str
    quantity: int
    unit_price: float
    line_total: float
    unit_cost: float | None = None

    @property
    def line_cost(self) -> float | None:
        if self.unit_cost is None:
            return None
        return round(self.quantity * self.unit_cost, 2)

    @property
    def gross_profit(self) -> float | None:
        if self.line_cost is None:
            return None
        return round(self.line_total - self.line_cost, 2)
@dataclass
class Sale:
    id: int | None
    cashier_id: int
    total_amount: float
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    items: list[SaleItem] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "cashier_id": self.cashier_id,
            "total_amount": round(self.total_amount, 2),
            "created_at": self.created_at,
            "items": [asdict(i) for i in self.items],
            }


@dataclass
class SupplierOrderItem:
    id: int | None
    product_id: int
    product_name: str
    ordered_qty: int
    received_qty: int
    unit_cost: float


@dataclass
class SupplierOrder:
    id: int | None
    supplier_id: int
    created_by: int
    status: str
    notes: str = ""
    total_cost: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    items: list[SupplierOrderItem] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "supplier_id": self.supplier_id,
            "created_by": self.created_by,
            "status": self.status,
            "notes": self.notes,
            "total_cost": round(self.total_cost, 2),
            "created_at": self.created_at,
            "items": [asdict(i) for i in self.items],
        }


@dataclass
class StockAlert:
    id: int | None
    product_id: int
    product_name: str
    current_stock: int
    low_stock_limit: int
    suggested_reorder_qty: int
    is_resolved: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self) -> dict:
        return asdict(self)
