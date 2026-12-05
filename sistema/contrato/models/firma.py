"""HU-3.3 · Firma del contrato: los campos de firma (autógrafa o e.firma X.509) y sin firma viven en ``Contrato`` (C2)
y los elementos de formalización propia (MFS y PEG) en ``nucleo.Documento`` con ``tipo='formalizacion'`` (C1)."""
from .contratos import Contrato, Firmante, TipoFirma, ruta_firma  # noqa: F401
