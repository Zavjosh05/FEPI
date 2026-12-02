"""HU-3.3 · Firma del contrato: los campos de firma y sin firma viven en ``Contrato`` (C2) y los elementos de
formalización propia (MFS y PEG) en ``nucleo.Documento`` con ``tipo='formalizacion'`` (C1)."""
from .contratos import Contrato, Firmante, ruta_firma  # noqa: F401
