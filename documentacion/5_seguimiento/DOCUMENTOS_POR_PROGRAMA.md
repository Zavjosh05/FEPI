# Documentos que se reciben y se generan por programa (ROP 2026)

Cotejo, contra el texto de las Reglas de Operación (ROP) 2026 de PROBOSQUE, de cada documento que la persona
solicitante o beneficiaria entrega y de cada documento que PROBOSQUE emite, en cinco programas: **PSAHEM, RHF, PS, MFS y
PEG** (Capturando Carbono, CC, queda fuera a petición del equipo). Revisión del 15-dic-2026 (`W-54`), rectificada el
mismo día contra las Convocatorias y los checklists de las Solicitudes Únicas (ver «Rectificaciones» al final).

## Fuentes

- `sistema/especificacion/ROP_PROBOSQUE_2026_texto.txt`: texto de la Gaceta del Gobierno del 27-ene-2026 (Convocatoria
  y ROP de PSAHEM, RHF, PS y MFS, y Manual de formatos FO-PB-501-A, FO-PB-501-B y FO-PB-502) y del 23-mar-2026 (ROP y
  Convocatoria del PEG). El índice por líneas está en `sistema/reglas/indice_rop.json`.
- Convocatoria general (bases segunda a sexta), Convocatoria del PEG (bases segunda a sexta) y checklist de
  documentos de FO-PB-501-A y FO-PB-501-B (apartado IV), que también obligan y a veces dicen más que las ROP.
- `sistema/reglas/<PROGRAMA>.json`: requisitos ya capturados, con su numeral y su línea. Cada renglón de este documento
  se volvió a leer en el texto de las ROP.
- Búsqueda en la web (15-dic-2026): no apareció fe de erratas ni modificación de estas ROP posterior a esas dos
  publicaciones, así que el texto del repositorio sigue vigente.

## Cómo leer las tablas

- Las ROP no tienen «artículos»: se organizan en **numerales** (8.1.1.2, 10.1, etc.) con fracciones (fr.) o incisos
  (inc.). El numeral citado es el del programa de esa columna. «Conv.» es la Convocatoria del programa y «L» la línea
  del archivo de texto, cuando el numeral no basta para encontrarlo.
- **Sí**: lo piden a todas las personas del programa (o a todas las del tipo que se indica).
- **Cond.**: solo en el supuesto que se indica.
- **Opc.**: la persona decide si lo presenta.
- **No**: las ROP de ese programa no lo piden ni lo prevén.
- Salvo que se diga otra cosa, los requisitos de PSAHEM, RHF, PS y MFS están en el numeral **8.1.1.2**; en PEG, en
  **8.1.1.2 a)** (autoridades del núcleo agrario) y **8.1.1.2 b)** (persona propuesta como guardabosque).

---

## 1. Documentos que se reciben con la solicitud

### 1.1 Comunes (formatos, identidad y expediente)

| Documento | PSAHEM | RHF | PS | MFS | PEG |
| --- | --- | --- | --- | --- | --- |
| Solicitud Única | **Sí**, FO-PB-501-A (fr. II; 8.1.4 b) | **Sí**, FO-PB-501-A (inc. b; 8.1.4 a) | **Sí**, FO-PB-501-A (fr. I; 8.1.4 b) | **Sí**, FO-PB-501-B (fr. II; 8.1.4 a) | **Sí**, del núcleo agrario, dirigida a la Dirección General, con la vigencia de la representación (a fr. I; 8.1.4 b). No trae clave ni viene en el Manual de formatos |
| Registro de Información (FO-PB-502) | **Sí** (fr. III; 8.1.4 a) | **Sí** (inc. d; 8.1.4 b) | **Sí** (fr. IV; 8.1.4 a) | **Sí** (fr. III; 8.1.4 b) | **Sí** como formato (8.1.4 a); 8.1.1.2 no lo lista entre los requisitos |
| Designación de segunda persona beneficiaria (en la solicitud) | **Sí** (fr. II) | **Sí** (inc. c) | **Sí** (fr. II) | **Sí** (fr. II y VI) | **Opc.**: persona cobeneficiaria por enfermedad grave o defunción (8.1.6 h) |
| Carta poder alterna | **Opc.** (fr. II, 2.º párr.) | **Opc.** (inc. c) | **Opc.** (fr. III) | **Opc.** (fr. VII) | **No** |
| Identificación oficial vigente | **Sí** (fr. IV) | **Sí** (inc. e) | **Sí** (fr. V) | **Sí** (fr. IV) | **Sí**, de la persona guardabosque (b fr. X) |
| Comprobante de domicilio | **Cond.**: si la identificación no trae domicilio; vigencia ≤ 3 meses (fr. IV) | **Cond.**: igual (inc. e) | **Cond.**: igual (fr. V) | **Cond.**: igual (fr. IV) | **Sí**: ≤ 90 días naturales, acredita que radica en el área de influencia (b fr. VI) |
| CURP actualizada | **Sí** (fr. V) | **Sí** (inc. f) | **Sí** (fr. VI) | **Sí** (fr. V) | **Sí** (b fr. IX) |
| Declaratoria de no litigio ni condicionante | **Sí**, hoja 2 de FO-PB-501-A (Manual de formatos, L12084) | **Sí**, igual | **Sí**, igual | **Sí**, en FO-PB-501-B | **No** como declaratoria; pide escrito libre de que no hay conflicto en el núcleo (a fr. V) |

### 1.2 Propiedad, posesión y representación

| Documento | PSAHEM | RHF | PS | MFS | PEG |
| --- | --- | --- | --- | --- | --- |
| Núcleo agrario: PHINA, Carpeta Básica o ADDATE/ADDATBC | **Sí** (fr. VI a) | **Sí** (inc. g.1) | **Sí** (fr. VII a) | **Sí**, en ETF y certificación de manejo (fr. XI A núm. 1; XI B fila 11) | **Sí**; se da por cumplido si ya obra en PROBOSQUE (a fr. II) |
| Persona física o jurídica: escritura, inmatriculación, sentencia, compraventa, certificado parcelario, etc. | **Sí** (fr. VI b) | **Sí** (inc. g.2 fr. I) | **Sí** (fr. VII b) | **Sí**, lista más corta: escritura, inmatriculación o sentencia, inscritas en el registro público (fr. XI A núm. 1; XI B filas 12 a 15) | **No** (solo participan núcleos agrarios) |
| Certificado parcelario o constancia de pertenecer al núcleo | **No** | **No** | **No** | **No** | **Sí**, de la persona guardabosque (b fr. I) |
| Constancia de posesión | **Opc.** como acreditación (fr. VI b, L1610-1633) | **Opc.** (inc. g.2 fr. III) | **Opc.** (fr. VII.I) | **No** (no está entre los documentos aceptados) | **No** |
| Constancia de la superficie total del predio | **No** como documento aparte: la constancia de posesión ya debe traerla (fr. VI b, L1633) | **Cond.**: si los documentos no muestran la superficie (inc. g.2 fr. IV) | **Cond.**: igual, expedida por la autoridad municipal (fr. VII.I, último párr.) | **No** | **No** |
| Contrato de usufructo o arrendamiento | **Cond.** (fr. VI b, 2.º párr.) | **Cond.** (inc. g.2 fr. II) | **Cond.**, también comodato (fr. VII b) | **No** | **No** |
| Plano o croquis del predio | **Sí**, con al menos una coordenada de un vértice, firmado (fr. VI, último párr.) | **No**: la poligonal la levanta la Delegación (10.1 c) | **No**: igual (10.1 c) | **Sí** en ETF: polígono georreferenciado en *shapefile* (fr. XI A núm. 4) | **No** |
| Acta de elección del comisariado o credenciales del RAN | **Sí**, núcleos (fr. VII a.1) | **Sí** (inc. h.1 fr. I) | **Sí** (fr. VIII a.1) | **Sí** (fr. XI A núm. 2) | **No**: basta la vigencia de la representación anotada en la solicitud (a fr. I) |
| Acta de asamblea inscrita en el RAN | **Sí**: incorporación al programa (fr. VII a.2) | **Sí**: incorporación (inc. h.1 fr. III) | **Sí**: incorporación (fr. VIII a.2) | **Sí**: incorporación (fr. XI A núm. 3) | **Sí**, pero es la que designa a la persona guardabosque (a fr. III) |
| Manifestación bajo protesta si no hubo asamblea por contingencia sanitaria | **Cond.** (fr. VII a.2) | **Cond.** (inc. h.1 fr. IV) | **No** | **Cond.** (fr. X) | **No** |
| Acta de defunción y manifestación (falta un integrante del comisariado) | **Cond.** (fr. VII a.1, L1647) | **Cond.** (inc. h.1 fr. II) | **Cond.** (fr. VIII a.1, L5578) | **Cond.** (fr. IX) | **No** |
| Poder o documento de representación legal (personas físicas o jurídicas) | **Cond.**: poder notarial o carta poder simple (fr. VII b) | **Cond.** (inc. h.2 fr. I y II) | **Cond.** (fr. VIII b y b.1) | **Cond.**: solo poder notarial (fr. XI A núms. 2 y 3) | **No** |
| Acta constitutiva (personas jurídico colectivas) | **Sí** (fr. VII b, último párr.) | **Sí** (inc. h.2 fr. III) | **Sí** (fr. VIII b.2; checklist de FO-PB-501-A, núm. 7, que aplica a todos los programas) | **Sí** (fr. XI A núm. 1) | **No** |

### 1.3 Propios de un programa o concepto

| Documento | PSAHEM | RHF | PS | MFS | PEG |
| --- | --- | --- | --- | --- | --- |
| Certificado de manejo forestal (FSC u otro) | **Opc.**: para el monto con certificación (8.1.1.1, criterio 14; 8.1.2, lineamiento 14) | **No** | **No** | **Sí** en mantenimiento de la certificación de manejo (fr. XI B fila 13); certificado FSC del predio en declaración de servicios ecosistémicos (fila 15) | **No** |
| Convenio con las personas titulares (instituciones educativas u OSC que no administran el terreno) | **Cond.** (8.1.2, lineamiento 17) | **No** | **No** | **No** | **No** |
| Fondos concurrentes MLPSA-FC: solo la Solicitud Única y lo que no se presentó antes | **Cond.** (fr. IX y X) | **No** | **No** | **No** | **No** |
| Proyecto Técnico de Restauración Forestal Integral (PTRFI) | **No** | **Sí** en RFI Modalidad uno (inc. i.1); **Cond.** en Modalidad dos, si cambió la superficie o las actividades (inc. i.2) | **No** | **No** | **No** |
| Constancia de Registro de Plantaciones Forestales Comerciales | **No** | **No** | **Cond.**: mantenimiento de plantaciones navideñas (fr. VII.II) | **No** | **No** |
| Datos del prestador de servicios forestales con su Registro Forestal Nacional | **No** | **No** (el PTRFI puede elaborarlo un PSF, pero no se pide el dato) | **No** | **Sí** en ETF, dentro de FO-PB-501-B (fr. II) | **No** |
| Carta compromiso de que el RFN del prestador no está suspendido, con copia del registro | **No** | **No** | **No** | **Opc.**: si no se consulta el listado público (8.1.6 f) | **No** |
| Oficio de autorización de aprovechamiento maderable | **No** | **No** | **No** | **Sí** en certificación de manejo (fr. XI B fila 11) | **No** |
| Autorización del centro de almacenamiento, croquis UTM de la industria y carta de abastecimiento | **No** | **No** | **No** | **Sí** en certificación de cadena de custodia; la carta, solo si la materia prima viene de otros predios (fr. XI B fila 12) | **No** |
| Certificado de cadena de custodia | **No** | **No** | **No** | **Sí** en su mantenimiento (fr. XI B fila 14) | **No** |
| Carta del comisariado de no tener sanciones ni adeudos con PROBOSQUE | **No** | **No** | **No** | **No** | **Sí** (a fr. IV) |
| Carta Compromiso de Protección de Afluentes | **No** | **No** | **No** | **No** | **Sí** (a fr. VI) |
| Informe de no antecedentes penales (FGJEM, ≤ 90 días) | **No** | **No** | **No** | **No** | **Sí** (b fr. II) |
| Certificado médico (≤ 90 días) | **No** | **No** | **No** | **No** | **Sí** (b fr. IV) |
| Copia certificada del acta de nacimiento | **No** | **No** | **No** | **No** | **Sí** (b fr. V) |
| Fotografía digital JPG de 160 × 200 px | **No** | **No** | **No** | **No** | **Sí** (b fr. XI) |

### 1.4 Refrendo o trámite simplificado

| Programa | Qué se presenta | Numeral |
| --- | --- | --- |
| PSAHEM | Solo Solicitud Única y Registro de Información (la nota de la 501-A agrega la CURP) si la documentación legal obra en PROBOSQUE con antigüedad de hasta 3 años; se actualizan cartas poder, actas y constancias vencidas | 8.1.1.2 fr. VIII; L12076 |
| RHF | Lo mismo, más la CURP, solo en Preservación y RFI Modalidad dos sin cambios al PTRFI; no aplica a RFI Modalidad uno ni a Bosques de agua | 8.1.1.2 inc. i); 10.1 d) |
| PS | Lo mismo, solo para mantenimiento (concepto II) | 8.1.1.2 fr. IX; 10.1 d) |
| MFS | No hay refrendo: toda solicitud es nueva, y quien ya recibió el mismo concepto no es elegible | 8.1.1.3 inc. c) |
| PEG | Solo un escrito de ratificación firmado por el órgano de representación vigente | 8.1.2 k) |

---

## 2. Documentos que se reciben después de la aprobación o durante la ejecución

| Documento | PSAHEM | RHF | PS | MFS | PEG |
| --- | --- | --- | --- | --- | --- |
| Documento bancario con CLABE a nombre de la persona beneficiaria | **No**: paga con cheque (8.1.7 fr. XVI) | **Sí**, al firmar el contrato (inc. i, L3034) | **Sí**, al firmar el contrato (fr. XX) | **Sí**, al firmar el contrato (fr. VIII) | **Sí**, si resulta asignada (b fr. III) |
| Contrato de cuenta mancomunada (núcleos agrarios) | **No** | **Sí** (inc. i, L3037) | **Sí** (fr. XX) | **Sí** (fr. VIII) | **No**: la cuenta es de la persona guardabosque |
| Escrito de aviso de cambio de cuenta bancaria | **No** (paga con cheque) | **Cond.** (inc. i, L3039) | **Cond.** (fr. XX, L5655) | **Cond.** (fr. VIII, L7021) | **No** |
| «Aplicación de los recursos asignados» (FO-PB-520 A), anexo al contrato | **Sí** (8.1.2, lineamiento 10; 8.1.7 fr. XII) | **No** | **No** | **No** | **No** |
| PTRFI ajustado a la superficie asignada (10 días hábiles) | **No** | **Cond.**: si la superficie asignada difiere de la solicitada (inc. i; 8.1.9 b fr. 4) | **No** | **No** | **No** |
| Contrato de prestación de servicios técnicos | **No** | **No** | **No** | **Cond.**: «en su caso», para liberar el pago (10.1.1 l) | **No** |
| Carta compromiso para retirar la planta antes de firmar el contrato | **No** | **Opc.** (8.1.6 g; 10.1 i) | **Opc.** (8.1.6 f) | **No** | **No** |
| Escrito de cambio de lugar del polígono, antes de plantar | **No** | **No** | **Cond.** (8.1.7 j) | **No** | **No** |
| Aviso escrito de conflictos o siniestros (≤ 15 días hábiles) | **Cond.** (8.1.7 fr. VII) | **Cond.** (8.1.7 i) | **Cond.** (8.1.7 k) | **Cond.**, sin plazo: no informar conflictos o litigios es causa de incumplimiento (8.1.8 b) | **No** (solo denunciar irregularidades ante la autoridad, 8.1.7 j) |
| Documentos del cambio de representantes o del nuevo comisariado (acta de elección y FO-PB-502) | **Cond.** (fr. XI) | **Cond.** (inc. i) | **Cond.** (fr. XIII y XIV) | **Cond.** (8.1.1.2, párrafos finales, L7247) | **No**: si cambia el órgano de representación, la persona deja de ser guardabosque (8.2) |
| Carta poder notariada para que siga la segunda persona beneficiaria | **No** | **No** | **No** | **Cond.** (10.2 a) | **No** |
| Documentación complementaria que pida PROBOSQUE | **Cond.** (10.1 fr. III) | **Cond.** (10.1 e) | **Cond.** (fr. XI) | **Cond.** (10.1.1 e) | **Cond.**: aviso en 10 días naturales (b fr. XII; 10.1 fr. VII) |
| Informe o entregable de cumplimiento | **Sí**: informe final con comprobación de gastos (notas, facturas, listas de raya y fotos) a más tardar al vencer el contrato (8.1.7 fr. XVII; 8.1.2, lineamiento 10) | **No**: solo avisa el término «por cualquier medio» (10.1 t) | **No**: igual (7.2, criterio general 7) | **Sí**: bitácora o autorización del estudio (ETF) o solicitud o plan de auditoría (FSC) (8.1.7 m a o; 8.2) | **Sí**: reporte mensual de actividades en formato preestablecido (7.2.1; 8.1.7 l) |
| Anexo Técnico: Reporte de Integridad Territorial con fotos georreferenciadas | **No** | **No** | **No** | **No** | **Cond.**: núcleos en zonas estratégicas (8.1.4 d; 8.1.7 l) |
| Evidencia de que informó al núcleo agrario de sus actividades | **No** | **No** | **No** | **No** | **Sí**, al final del ejercicio o de sus funciones (8.1.7 k) |
| Firma de recibo del pago | **Sí**: póliza de cheque (fr. XI, L1707) | **Sí**: recibo de transferencia o póliza de cheque (inc. i, L3007) | **No** lo mencionan | **No** lo mencionan | **Sí**: acuse de recibo del depósito (10.1 fr. XV) |

---

## 3. Documentos que genera PROBOSQUE

| Documento | PSAHEM | RHF | PS | MFS | PEG |
| --- | --- | --- | --- | --- | --- |
| Comprobante de recepción con nombre y firma de quien recibe | **Sí** (Conv. base cuarta, L759; FO-PB-501-A) | **Sí**, igual | **Sí**, igual | **Sí** (Conv. base cuarta; FO-PB-501-B) | **Sí** (Conv. PEG base cuarta, L9500) |
| Aviso de faltantes (5 días hábiles) y folio de solicitud | **Sí** (8.1.1.2, último párr.; Conv. base cuarta) | **Sí** (inc. i) | **Sí** (fr. XII) | **Sí** (8.1.1.2, párrafos finales) | **No** el plazo de 5 días; solo el aviso de documentación complementaria en 10 días naturales (b fr. XII) |
| Lugar y fecha de la visita técnica, anotados en el comprobante de recepción | **Sí** (FO-PB-501-A, hoja 1, L12052) | **Sí**, igual | **Sí**, igual | **No**: FO-PB-501-B no trae ese campo | **No** |
| Diagnóstico técnico (visita de la Delegación, previa al dictamen) | **No** con ese nombre, pero sí hay visita técnica y calificación en campo (8.1.7 fr. II; Conv. base quinta, fr. II) | **Sí** (3, glosario) | **Sí**, «Diagnóstico Técnico Forestal» (3, glosario) | **No** con ese nombre, pero sí hay evaluación en campo y levantamiento de la poligonal (Conv. base quinta, fr. II; 10.1.1 c y f) | **No**: no hay visita al predio |
| Dictamen técnico | **Sí** (3; 10.1 fr. IV; Conv. base quinta, fr. II) | **Sí** (3; 10.1 f; Conv. base quinta, fr. III) | **Sí** (3; 10.1 f; Conv. base quinta, fr. III) | **Sí** (3; 10.1.1 f; Conv. base quinta, fr. II) | **Sí**: «dictaminación técnica y jurídica» en no más de 45 días hábiles, antes de someter la solicitud al CASPEG (Conv. PEG base quinta, fr. II, L9514-9519); la base sexta solo reasigna a «solicitudes técnica y jurídicamente procedentes». Las ROP no definen su contenido; la «evaluación interna» (3; 10.1 fr. XIII) es otra cosa: la revisión de los reportes mensuales para pagar |
| Dictamen jurídico | **Sí** (3; 10.1 fr. IV); no en fondos concurrentes (8.1.1.2 fr. X) | **Sí** (3; 10.1 b y f) | **Sí** (3; 10.1 b y f) | **Sí** (3; 10.1.1 b y f) | **Sí**: «Dictaminación jurídica» de la Unidad Jurídica (3; 10.1 fr. III; Conv. PEG base quinta, fr. II) |
| Listado preliminar de solicitudes factibles y no factibles | **Sí** (10.1 fr. IV) | **Sí** (10.1 f) | **Sí** (10.1 f) | **Sí** (10.1.1 f) | **Sí** (10.1 fr. VIII) |
| Acta de la sesión del Comité | Acuerdos del Comité Técnico del FIPASAHEM; las actas se rigen por su Reglamento Interno, arts. 25 a 30 (9.4.2) | **Sí** (9.4.2) | **Sí** (9.4.2) | **Sí** (9.4.2) | **Sí** (9.4.2; 9.4.3, Secretaría Técnica núm. 3) |
| Publicación de resultados | **Sí**: web, oficinas y Gaceta del Gobierno (Conv. base sexta; 10.1 fr. VI) | **Sí**: web y oficinas (Conv. base sexta; 10.1 h) | **Sí** (Conv. base sexta; 10.1 h) | **Sí** (Conv. base sexta; 10.1.1 h) | **Sí** (10.1 fr. XI; Conv. PEG bases quinta, fr. IV, y sexta) |
| Notificación personal del resultado | **Sí** a las no aprobadas (10.1 fr. VI); y aviso de que el cheque está listo (10.1 fr. X) | **Sí**: aviso de ser persona beneficiaria y de que hay recurso, para firmar en 10 días hábiles (Conv. base quinta, fr. VI; inc. i, L3031); y rechazo por falta de presupuesto a quien esperaba sustitución (10.2) | **Sí**: cita a firmar contrato en 5 días hábiles (10.1 h; Conv. base quinta, fr. VI) | **Sí**: notificación de ser persona beneficiaria; no firmar en 10 días hábiles es causa de baja (8.1.9.2 e) | **Sí**: oficio a quien entra por sustitución (10.2) |
| Padrón de personas beneficiarias | **Sí** (8.1.5) | **Sí** (8.1.5) | **Sí** (8.1.5) | **Sí** (8.1.5) | **Sí** (8.1.5; 10.1 fr. X) |
| Lista de espera | **Sí** (Conv. base sexta) | **Sí** (Conv. base sexta; 7.1, L2736) | **Sí** (Conv. base sexta) | **Sí** (Conv. base sexta) | **Sí**, la aprueba el CASPEG (9.4.3 a) |
| Contrato de Adhesión | **Sí**, o Convenio de Concertación en fondos concurrentes (10.1 fr. VI y VII) | **Sí** (10.1 j y k) | **Sí** (10.1 i y j) | **Sí** (10.1.1 i y j) | **Sí** (8.1.4 c; 10.1 fr. XII) |
| Adenda o adendum al contrato | **Sí**, en su caso (10.1 fr. VII) | **Sí**, en su caso (10.1 j) | **No** | **Sí**, en su caso; también ampliación de plazo por causa externa (10.1.1 j y n) | **No** |
| Vale de planta | **No** | **Sí**, salvo RFI Modalidad uno (3; 7.1 b; 8.1.7 d y e) | **Sí**, «Vale de Salida de Planta» (3; 8.1.7 e) | **No** | **No** |
| Oficio o solicitud de pago | **Sí**: oficio y solicitud de cheque por persona beneficiaria al Comité Técnico (10.1 fr. VIII) | **Sí**: oficio de la Delegación (10.1 l y o) | **Sí** (10.1 k) | **Sí** (10.1.1 k) | **Sí**, tras la evaluación interna, sin oficio de la Delegación (10.1 fr. XIII) |
| Medio de pago | Cheque (8.1.7 fr. XVI; 10.1 fr. X) | Transferencia y/o cheque (10.1 a) | Transferencia y/o cheque (10.1 a) | Transferencia y/o cheque (10.1.1 a) | Transferencia; cheque solo por excepción (7.2.1) |
| Documento de verificación en campo | **Sí**: minuta firmada por la persona beneficiaria y el técnico (7.2; 10.1 fr. XI; Conv. base quinta, fr. VII) | **Sí**: formato de verificación de conclusión (10 días hábiles) y minutas de verificación (10.1 n, t y u) | **Sí**: anexo o documento de verificación (30 días hábiles) (7.2, criterios generales 6 y 7; 10.1 m); verificaciones parciales en RHF y PS (Conv. base quinta, fr. VIII) | **No** como documento: la Conv. (base quinta, fr. VIII) fija el periodo de verificación hasta recibir la bitácora o la solicitud de auditoría, y la persona debe dar facilidades para las visitas (8.1.7 k) | **No**: revisión documental de los reportes mensuales (10.1 fr. XIII) |
| Listado de resultados finales | **Sí** (10.1 fr. XIII) | **Sí** (10.1 p) | **Sí** (10.1 o) | **No** | **Sí**: informe de resultados finales al CASPEG (10.1 fr. XVI) |
| Listado de Personas Beneficiarias Incumplidas (publicado) | **Sí** (3, L1242; 8.1.9.1) | **Sí** (3, L2620; 8.1.9) | **Sí** (3, L5237; 8.1.9) | **Sí** (3, L6614; 8.1.9.1) | **No** |
| Informe anual a la Instancia Normativa | **Sí** (16, L2367) | **Sí** (15) | **Sí** (15 y 16) | **Sí** (15) | **Sí**, en la primera sesión del ejercicio siguiente (15) |
| Credencial de guardabosque | **No** | **No** | **No** | **No** | **Sí** (8.1.6 g) |
| Oficio al núcleo agrario por incumplimiento o baja | **No** | **No** | **No** | **No** | **Sí** (9.4.3, Secretaría Técnica núm. 5) |
| Notificación de reintegro | **Sí** (8.1.7 fr. XIV y XXIII) | **Sí** (8.1.7 j y q) | **Sí** (8.1.7 l y r) | **Sí** (8.1.7 j y t) | **Sí** (8.1.7 d) |
| Constancia de graduación, finiquito o cierre | **No**: la graduación solo se comprueba con visitas y evaluación documental (8.2) | **No** (8.2) | **No** (8.2) | **No**: se gradúa con la bitácora o la solicitud de auditoría (8.2) | **No**: el CASPEG acuerda el cierre del ejercicio (8.2) |

---

## 4. Hallazgos del cotejo

1. **PSAHEM no pide cuenta bancaria**: paga con cheque y la persona beneficiaria lo cobra en un plazo de hasta 3 meses
   (8.1.7 fr. XVI). Los demás programas piden el documento bancario al firmar el contrato.
2. **RHF y PS no piden plano ni polígono a la persona solicitante**: la poligonal la levanta la Delegación en campo
   (10.1 c). PSAHEM pide un croquis con al menos una coordenada y MFS, en los ETF, el *shapefile*.
3. **MFS acepta menos documentos de propiedad**: ni constancia de posesión ni contrato de usufructo o arrendamiento;
   y la representación debe ser con poder notarial (8.1.1.2 fr. XI A).
4. **MFS no regula** un documento de verificación de conclusión ni el listado de resultados finales; su comprobación es
   el entregable (bitácora o solicitud de auditoría). Tampoco pone plazo al aviso de conflictos (los demás dan 15 días
   hábiles), aunque no darlo es causa de incumplimiento (8.1.8 b).
5. **PEG sí lleva dictamen técnico y jurídico**: lo exige su Convocatoria (base quinta, fr. II: «integración,
   revisión, dictaminación técnica y jurídica» en no más de 45 días hábiles, antes del CASPEG). Sus ROP solo definen la
   dictaminación jurídica (numeral 3 y 10.1 fr. III) y no dicen qué revisa el dictamen técnico ni quién lo firma (no hay
   visita ni diagnóstico al predio): conviene preguntarlo al cliente. Las ROP tampoco listan el Registro de Información
   entre los requisitos, aunque sí entre los formatos (8.1.4 a).
6. **PS** prevé el acta de defunción cuando falta un integrante del comisariado, pero no la manifestación para cuando no
   se pudo celebrar la asamblea por contingencia, que sí tienen PSAHEM, RHF y MFS.
7. **Ningún programa emite constancia de cumplimiento, finiquito o cierre** para la persona beneficiaria.
8. **Formatos sin clave ni modelo en el texto**: Contrato de Adhesión, Convenio de Concertación, Vale de planta, minuta y
   formato de verificación, oficio de solicitud de pago, informe final de PSAHEM, Solicitud Única del PEG, reporte
   mensual y Anexo Técnico del PEG. FO-PB-520 A se cita en las ROP de PSAHEM, pero no viene en el Manual de formatos.

9. **El refrendo no se pide igual en las ROP y en la Solicitud Única**: las ROP de PSAHEM, RHF y PS piden la Solicitud
   Única y el Registro de Información (RHF y PS también la CURP); la nota del checklist de FO-PB-501-A pide la Solicitud
   Única, la CURP y la documentación legal actualizada, con el folio del expediente, y no menciona el Registro.

Los hallazgos 5 a 9 conviene llevarlos al cliente junto con
[PREGUNTAS_PENDIENTES_PROBOSQUE.md](PREGUNTAS_PENDIENTES_PROBOSQUE.md).

## Rectificaciones

Segunda lectura del 15-dic-2026, ahora también contra las Convocatorias y los checklists de las Solicitudes Únicas:

- **PEG, dictamen técnico**: de «No» a «Sí» (Conv. PEG base quinta, fr. II).
- **PS, acta constitutiva**: de «Cond.» a «Sí» (el checklist de FO-PB-501-A la pide a toda persona jurídico colectiva).
- **MFS, aviso de conflictos**: de «No» a «Cond.» (8.1.8 b: no informarlos es causa de incumplimiento).
- **Notificación personal del resultado**: RHF de «Cond.» a «Sí» y MFS de «No» a «Sí» (Conv. base quinta, fr. VI; 8.1.9.2 e).
- **PSAHEM y MFS, diagnóstico técnico**: siguen sin documento con ese nombre, pero sí hay visita o evaluación en campo.
- **Renglones nuevos**: aviso de cambio de cuenta bancaria; lugar y fecha de la visita técnica en el comprobante;
  Listado de Personas Beneficiarias Incumplidas; informe anual a la Instancia Normativa.
- Se agregaron las citas de la Convocatoria en dictamen técnico, publicación y verificación, y el hallazgo 9.
