from datetime import date 
from sqlalchemy import Integer, String, Text, Date
from sqlalchemy.orm import Mapped, mapped_column
from database import Base

class CPEEntry(Base):
    __tablename__ = "cpe_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key = True, autoincrement = True)

    cpe_title: Mapped[str | None] = mapped_column(String(512), nullable=True, index=True)
    cpe_22_uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    cpe_23_uri: Mapped[str | None] = mapped_column(Text, nullable=True, index=True)

    reference_links: Mapped[str|None] = mapped_column(Text, nullable = True)
    cpe_22_deprecation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    cpe_23_deprecation_date: Mapped[date|None] = mapped_column(Date, nullable = True)

    def to_dict(self):
        import json
        links = []
        if self.reference_links:
            try:
                links = json.loads(self.reference_links)
            except Exception:
                links = []
        return{
            "id": self.id,
            "cpe_title":self.cpe_title,
            "cpe_22_uri":self.cpe_22_uri,
            "cpe_23_uri": self.cpe_23_uri,
            "reference_links":links,
            "cpe_22_deprecation_date": self.cpe_22_deprecation_date.isoformat() if self.cpe_22_deprecation_date else None,
            "cpe_23_deprecation_date": self.cpe_23_deprecation_date.isoformat() if self.cpe_23_deprecation_date else None,
        }