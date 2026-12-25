import uuid
from enum import StrEnum

from sqlalchemy import JSON, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Base
from shared.db.hub import Role, role_column_type


class Criticality(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Lifecycle(StrEnum):
    DEVELOPMENT = "development"
    LIVE = "live"
    RETIRING = "retiring"


class DataType(StrEnum):
    PERSONAL = "personal"
    PAYMENT = "payment"
    HEALTH = "health"
    CREDENTIALS = "credentials"
    NONE = "none"


class Compliance(StrEnum):
    """What the team is working towards. Choosing one does not mean it is met."""

    OWASP_TOP_10 = "owasp_top_10"
    PCI_DSS = "pci_dss"
    SOC_2 = "soc_2"
    ISO_27001 = "iso_27001"
    HIPAA = "hipaa"
    GDPR = "gdpr"


class Scope(Base):
    __tablename__ = "scopes"
    __table_args__ = (UniqueConstraint("hub_id", "name"),)

    hub_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hubs.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    criticality: Mapped[str | None] = mapped_column(String(10))
    lifecycle: Mapped[str | None] = mapped_column(String(20))
    data_types: Mapped[list[str]] = mapped_column(JSON, default=list, server_default="[]")
    compliance: Mapped[list[str]] = mapped_column(JSON, default=list, server_default="[]")
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, server_default="[]")
    contact_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )


class ScopeMember(Base):
    __tablename__ = "scope_members"
    __table_args__ = (UniqueConstraint("scope_id", "user_id"),)

    scope_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scopes.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[Role] = mapped_column(role_column_type())
