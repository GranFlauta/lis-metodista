from datetime import datetime

from pydantic import BaseModel


class ConsultaInformeItem(BaseModel):
    folio: str
    paciente_nombre: str
    paciente_ci: str | None
    publicado_en: datetime
    estudios: list[str]


class ConsultaInformeLista(BaseModel):
    items: list[ConsultaInformeItem]
    total: int
    limit: int
    offset: int


class TrazaItem(BaseModel):
    id: str
    origen: str
    accion: str
    creado_en: datetime
    id_usuario: int | None
    usuario_nombre: str
    folio: str | None


class TrazaLista(BaseModel):
    items: list[TrazaItem]
    total: int
    limit: int
    offset: int
