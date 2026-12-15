# Modelo de datos

Diagrama entidad-relación del Sistema de programas, generado a partir de los modelos de Django con
`herramientas/diagrama_er.py` (no se dibuja a mano: si cambia un modelo, se vuelve a generar). Son
79 tablas propias en nueve apps (`nucleo`, `recepcion`, `dictamen`, `contrato`, `pagos`, `portal`, `ejecucion`,
`seguimiento` y `convocatorias`) sobre PostgreSQL + PostGIS, en nueve áreas (secciones 1 a 9). El diagrama
completo, con todos los campos, está en [`modelo_datos.mmd`](modelo_datos.mmd).

Para leerlo: `||--o{` es «uno a muchos» obligatorio, `|o--o{` «uno a muchos» opcional, `||--o|` «uno a uno»
y `}o--o{` «muchos a muchos». Aquí cada tabla muestra su llave, sus llaves foráneas y sus campos
principales. No se dibujan las relaciones hacia `Usuario` (casi todas las tablas guardan quién registró)
ni las tablas de historial que crea django-simple-history (una `Historical…` por tabla del trámite).

```bash
docker compose --profile pruebas run --rm --no-deps --entrypoint python pruebas herramientas/regenerar_modelo_datos.py
```

(`regenerar_modelo_datos.py` vuelve a dibujar cada diagrama de este archivo con sus mismas entidades y el `.mmd` completo.)

## 1. Reglas por programa y catálogos (núcleo)

Lo que cambia de un programa a otro vive aquí como datos: requisitos por tipo de persona y modalidad,
plazos, montos y ministraciones de cada ejercicio (y los formatos oficiales en `Ejercicio.datos`); los estados del trámite
y sus transiciones permitidas; las unidades (incluidos los viveros con `tipo='vivero'`) con sus usuarios y los municipios
que atiende cada Delegación.

```mermaid
erDiagram
  Ejercicio |o--o{ Ejercicio : generado_de
  Ejercicio ||--o{ Ministracion : ejercicio
  Ejercicio ||--o{ Modalidad : ejercicio
  Ejercicio ||--o{ MontoApoyo : ejercicio
  Ejercicio ||--o{ Plazo : ejercicio
  Ejercicio ||--o{ Requisito : ejercicio
  Ejercicio ||--o{ TipoPersona : ejercicio
  Estado ||--o{ Transicion : destino
  Estado ||--o{ Transicion : origen
  Modalidad |o--o{ MontoApoyo : modalidad
  Municipio |o--o{ Tecnico : municipio_base
  Municipio |o--o{ Unidad : municipio
  Programa |o--o{ Transicion : programa
  Programa ||--o{ Ejercicio : programa
  Requisito }o--o{ Modalidad : modalidades
  Requisito }o--o{ TipoPersona : tipos_persona
  Tecnico }o--o{ Programa : programas
  Unidad |o--o{ Municipio : delegacion
  Unidad |o--o{ Tecnico : delegacion
  Unidad |o--o{ Usuario : unidad
  Unidad }o--o{ Programa : programas
  DiaInhabil {
    int id PK
    fecha fecha UK
    texto descripcion
    texto fuente
  }
  Ejercicio {
    int id PK
    int programa_id FK
    int anio
    bool vigente
    texto fuente
    texto archivo_reglas
    fecha_hora reglas_cargadas
    json datos
    int generado_de_id FK
  }
  Estado {
    int id PK
    texto clave UK
    texto nombre
    texto descripcion
    texto tipo_unidad_bandeja
    texto visible_para
    texto flujo_alterno
    bool final
  }
  Ministracion {
    int id PK
    int ejercicio_id FK
    int numero
    decimal porcentaje
    texto regimen
    texto condicion
    texto fundamento
    bool supuesto
  }
  Modalidad {
    int id PK
    bool vigente
    int ejercicio_id FK
    texto clave
    texto nombre
    texto descripcion
    texto fundamento
    bool seleccionable
  }
  MontoApoyo {
    int id PK
    int ejercicio_id FK
    texto concepto
    decimal monto
    texto unidad
    int modalidad_id FK
    texto fundamento
    json datos
  }
  Municipio {
    int id PK
    texto clave UK
    texto nombre UK
    geom_multipoligono geom
    int delegacion_id FK
  }
  Plazo {
    int id PK
    int ejercicio_id FK
    texto clave
    texto descripcion
    int cantidad
    texto unidad
    fecha fecha_fin
    texto corre_desde
  }
  Programa {
    int id PK
    texto clave UK
    texto nombre
    bool usa_poligono
    texto descripcion
    bool activo
  }
  Requisito {
    int id PK
    bool vigente
    int ejercicio_id FK
    texto clave
    texto texto
    bool aplica_en_refrendo
    bool es_documento_legal
    bool requiere_documento
  }
  RolUsuario {
    int id PK
    int usuario_id FK
    texto rol
    int asignado_por_id FK
    fecha_hora asignado_en
  }
  Tecnico {
    int id PK
    texto clave UK
    texto tipo
    texto nombre
    int delegacion_id FK
    int usuario_id FK
    texto cargo
    texto rfn
    texto rfn_libro
    texto rfn_tipo
    int municipio_base_id FK
  }
  TipoPersona {
    int id PK
    bool vigente
    int ejercicio_id FK
    texto clave
    texto nombre
    texto fundamento
    int orden
  }
  Transicion {
    int id PK
    int programa_id FK
    int origen_id FK
    int destino_id FK
    texto tipo_unidad
    texto accion
    bool requiere_motivo
  }
  Unidad {
    int id PK
    texto clave UK
    texto nombre
    texto tipo
    texto sede
    int municipio_id FK
    texto domicilio
    texto telefono
    bool asignacion_confirmada
  }
  Usuario {
    int id PK
    texto username UK
    int unidad_id FK
    texto cargo
    texto rfc
    texto curp
    bool debe_cambiar_contrasena
    texto motivo_cambio_unidad
  }
```

## 2. Expediente y recepción (M1)

El expediente único por predio: la solicitud, la revisión de cada requisito con su documento, los
polígonos (el vigente y los anteriores), la validación con su aviso de faltantes y la observación de la Dirección
en cada requisito (`ObservacionValidacion`) con la respuesta que la atiende y cómo se resolvió
(`RespuestaObservacion`), los acuses y la bitácora.
La notificación por conducto de la Delegación (`Notificacion`, con el envío y la notificación a la persona) y
los hitos que arrancan plazos (`Hito`: publicación, firma, entrega del Vale o del cheque) son del núcleo y
los usan todos los módulos.

```mermaid
erDiagram
  Acuse |o--o{ Documento : acuse
  Acuse |o--o{ Evento : acuse
  Acuse |o--o{ Notificacion : acuse_envio
  Acuse |o--o{ Notificacion : acuse_notificacion
  Acuse |o--o{ Validacion : acuse
  Acuse |o--o{ VisitaCampo : constancia
  Documento |o--o{ RespuestaObservacion : documento
  Documento |o--o{ RespuestaObservacion : documento_anterior
  Documento |o--o{ RevisionRequisito : documento
  Documento |o--o{ VisitaCampo : documento_terreno
  Ejercicio |o--o{ Ejercicio : generado_de
  Ejercicio ||--o{ Expediente : ejercicio
  Ejercicio ||--o{ Requisito : ejercicio
  Estado |o--o{ Evento : estado_destino
  Estado |o--o{ Evento : estado_origen
  Estado ||--o{ Expediente : estado
  Expediente |o--o{ Acuse : expediente
  Expediente |o--o{ Documento : expediente
  Expediente ||--o{ Asignacion : expediente
  Expediente ||--o{ Evento : expediente
  Expediente ||--o{ Hito : expediente
  Expediente ||--o{ Notificacion : expediente
  Expediente ||--o{ Poligono : expediente
  Expediente ||--o{ RevisionRequisito : expediente
  Expediente ||--o{ SolicitudCorreccion : expediente
  Expediente ||--o{ Validacion : expediente
  Expediente ||--o{ VisitaCampo : expediente
  Municipio |o--o{ Tecnico : municipio_base
  Municipio |o--o{ Unidad : municipio
  Municipio ||--o{ Predio : municipio
  Notificacion ||--o| Validacion : notificacion
  ObservacionValidacion ||--o| RespuestaObservacion : observacion
  Persona |o--o{ Expediente : persona_beneficiaria
  Persona |o--o{ Notificacion : destinatario
  Persona |o--o{ Poligono : prestador
  Persona ||--o{ Expediente : solicitante
  Persona ||--o{ Predio : titular
  Poligono |o--o{ Poligono : anterior
  Poligono |o--o{ VisitaCampo : poligono
  Predio ||--o{ Expediente : predio
  Requisito |o--o{ Documento : requisito
  Requisito ||--o{ RevisionRequisito : requisito
  RevisionRequisito ||--o{ ObservacionValidacion : revision
  Tecnico |o--o{ Poligono : tecnico
  Tecnico |o--o{ VisitaCampo : tecnico
  Unidad |o--o{ Acuse : unidad
  Unidad |o--o{ Documento : unidad
  Unidad |o--o{ Evento : unidad
  Unidad |o--o{ Municipio : delegacion
  Unidad |o--o{ Notificacion : unidad_origen
  Unidad |o--o{ Tecnico : delegacion
  Unidad ||--o{ Asignacion : unidad
  Unidad ||--o{ Expediente : delegacion
  Unidad ||--o{ Notificacion : delegacion
  Unidad ||--o{ SolicitudCorreccion : unidad_responsable
  Validacion ||--o{ ObservacionValidacion : validacion
  Validacion }o--o{ RevisionRequisito : faltantes
  Acuse {
    int id PK
    texto folio UK
    int expediente_id FK
    texto referencia
    texto tipo
    texto titulo
    fecha_hora fecha_hora
    int unidad_id FK
    texto destinatario
    json contenido
  }
  Asignacion {
    int id PK
    int expediente_id FK
    texto etapa
    int unidad_id FK
    fecha_hora fecha_asignacion
    bool vigente
    texto motivo_reasignacion
  }
  Documento {
    int id PK
    int expediente_id FK
    texto tipo
    int requisito_id FK
    texto clave
    texto nombre
    archivo archivo
    texto huella
    fecha_hora fecha_entrega
    int unidad_id FK
    int acuse_id FK
  }
  Ejercicio {
    int id PK
    int anio
    bool vigente
    texto fuente
    texto archivo_reglas
    fecha_hora reglas_cargadas
    json datos
    int generado_de_id FK
  }
  Estado {
    int id PK
    texto clave UK
    texto nombre
    texto descripcion
    texto tipo_unidad_bandeja
    texto visible_para
    texto flujo_alterno
    bool final
  }
  Evento {
    int id PK
    int expediente_id FK
    fecha_hora fecha_hora
    int unidad_id FK
    texto tipo
    texto descripcion
    int estado_origen_id FK
    int estado_destino_id FK
    texto motivo
    int acuse_id FK
    json datos
  }
  Expediente {
    int id PK
    texto folio UK
    int ejercicio_id FK
    int predio_id FK
    int solicitante_id FK
    int persona_beneficiaria_id FK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    int delegacion_id FK
    int estado_id FK
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
  Hito {
    int id PK
    int expediente_id FK
    texto clave
    fecha_hora fecha_hora
    texto referencia
    json datos
    fecha_hora registrado_en
  }
  Municipio {
    int id PK
    texto clave UK
    texto nombre UK
    geom_multipoligono geom
    int delegacion_id FK
  }
  Notificacion {
    int id PK
    int expediente_id FK
    texto tipo
    texto asunto
    int destinatario_id FK
    int unidad_origen_id FK
    int delegacion_id FK
    fecha_hora enviada_en
    int acuse_envio_id FK
    fecha_hora notificada_en
    texto medio
    int acuse_notificacion_id FK
    texto observaciones
  }
  Persona {
    int id PK
    texto tipo
    texto nombre
    texto curp
    texto rfc
    texto rfn
    texto representante
  }
  Predio {
    int id PK
    texto folio UK
    texto nombre
    int municipio_id FK
    texto localidad
    int titular_id FK
    decimal superficie_declarada_ha
    fecha_hora creado
  }
  Requisito {
    int id PK
    bool vigente
    int ejercicio_id FK
    texto clave
    texto texto
    bool aplica_en_refrendo
    bool es_documento_legal
    bool requiere_documento
  }
  SolicitudCorreccion {
    int id PK
    int expediente_id FK
    texto etapa
    int unidad_responsable_id FK
    fecha_hora solicitada_en
    texto que_cambiar
    texto motivo
    texto estado
    fecha_hora resuelta_en
  }
  Tecnico {
    int id PK
    texto clave UK
    texto tipo
    texto nombre
    int delegacion_id FK
    texto cargo
    texto rfn
    texto rfn_libro
    texto rfn_tipo
    int municipio_base_id FK
  }
  Unidad {
    int id PK
    texto clave UK
    texto nombre
    texto tipo
    texto sede
    int municipio_id FK
    texto domicilio
    texto telefono
    bool asignacion_confirmada
  }
  ObservacionValidacion {
    int id PK
    int validacion_id FK
    int revision_id FK
    bool faltante
    texto origen
    texto observacion
  }
  Poligono {
    int id PK
    int expediente_id FK
    geom_multipoligono geom
    decimal superficie_ha
    texto levantado_por
    int tecnico_id FK
    int prestador_id FK
    texto responsable
    fecha fecha_levantamiento
    texto origen
    int anterior_id FK
  }
  RespuestaObservacion {
    int id PK
    int observacion_id FK
    texto tipo
    texto texto
    int documento_anterior_id FK
    int documento_id FK
    fecha_hora registrada_en
    texto resolucion
    texto motivo_resolucion
    fecha_hora resuelta_en
  }
  RevisionRequisito {
    int id PK
    int expediente_id FK
    int requisito_id FK
    texto estado
    int documento_id FK
    bool en_archivo_probosque
    fecha fecha_documento
    texto observaciones
    fecha_hora revisado_en
  }
  Validacion {
    int id PK
    int expediente_id FK
    texto resultado
    fecha_hora fecha_hora
    texto observaciones
    json detalle
    fecha fecha_limite
    texto plazo_aplicado
    int acuse_id FK
    int notificacion_id FK
  }
  VisitaCampo {
    int id PK
    int expediente_id FK
    int documento_terreno_id FK
    int tecnico_id FK
    bool en_cola
    fecha_hora tomada_en
    json confirmaciones
    decimal densidad_pct
    int edad_estimada_anios
    texto tipo_cobertura
    int poligono_id FK
    int constancia_id FK
  }
```

## 3. Dictamen y Comité (M2)

Un dictamen técnico y uno jurídico por expediente, el Listado de Personas Beneficiarias Incumplidas (con llave foránea a
`Programa` y `anio`) y los predios sancionados, las sesiones del Comité (cuyos documentos viven en `nucleo.Documento`), la
resolución de cada expediente en la sesión de aprobación y los acuerdos de seguimiento con su área responsable. Cada dictamen
guarda su folio, su documento PDF (`Documento` de tipo «dictamen») y su huella; el jurídico integra además la revisión de la
propiedad o legal posesión del predio (documento, titular, superficie, vigencia, conflicto y resultado). `MovimientoListado`
es el registro único de las bajas (`sale`), las reasignaciones (`entra`) y el recurso liberado sin salida de la lista
(`libera`: ajuste de superficie y reintegro), con su origen y referencia, sean del acuerdo directo del Comité (HU-2.4) o de
la propuesta del área (HU-6.1 y HU-6.2); va sin acuerdo cuando el recurso lo liberó la Dirección por un contrato sin firma en
plazo (HU-3.3), la verificación o el reintegro.

```mermaid
erDiagram
  Acuerdo |o--o{ MovimientoListado : acuerdo
  Acuerdo }o--o{ Expediente : expedientes
  Ejercicio |o--o{ Ejercicio : generado_de
  Ejercicio ||--o{ Expediente : ejercicio
  Ejercicio ||--o{ SesionComite : ejercicio
  Expediente ||--o{ MovimientoListado : expediente
  Expediente ||--o{ ProgramacionSesion : expediente
  Expediente ||--o{ ResolucionSesion : expediente
  Expediente ||--o| DictamenJuridico : expediente
  Expediente ||--o| DictamenTecnico : expediente
  Persona |o--o{ Expediente : persona_beneficiaria
  Persona |o--o{ PersonaIncumplida : persona
  Persona ||--o{ Expediente : solicitante
  Persona ||--o{ Predio : titular
  Predio |o--o{ PredioSancionado : predio
  Predio ||--o{ Expediente : predio
  SesionComite |o--o{ Acuerdo : sesion_autorizada
  SesionComite ||--o{ Acuerdo : sesion
  SesionComite ||--o{ ProgramacionSesion : sesion
  SesionComite ||--o{ ResolucionSesion : sesion
  Unidad ||--o{ Acuerdo : unidad_responsable
  Unidad ||--o{ Expediente : delegacion
  Acuerdo {
    int id PK
    int sesion_id FK
    texto numero
    texto tipo
    texto descripcion
    int unidad_responsable_id FK
    int ministracion
    texto periodo
    texto estado
    int sesion_autorizada_id FK
  }
  DictamenJuridico {
    int id PK
    int expediente_id FK
    texto resultado
    texto motivo
    json cotejo
    json documentacion
    fecha_hora fecha_hora
    texto folio UK
    texto huella
  }
  DictamenTecnico {
    int id PK
    int expediente_id FK
    texto resultado
    texto motivo
    decimal superficie_factible_ha
    json verificacion
    json analisis
    fecha fecha_limite
    texto folio UK
  }
  MovimientoListado {
    int id PK
    int acuerdo_id FK
    texto motivo
    texto origen
    texto referencia
    int expediente_id FK
    texto movimiento
    texto estado_anterior
    texto estado_nuevo
  }
  PersonaIncumplida {
    int id PK
    texto nombre
    texto curp
    texto rfc
    int persona_id FK
    int anio
    texto motivo
    texto acuerdo
  }
  PredioSancionado {
    int id PK
    int predio_id FK
    texto descripcion_predio
    texto tipo
    texto descripcion
    texto autoridad
    fecha fecha
    bool reintegro_realizado
  }
  ProgramacionSesion {
    int id PK
    int expediente_id FK
    int sesion_id FK
    decimal puntuacion
    json desglose
    fecha_hora programado_en
    bool movido_manualmente
    texto motivo_movimiento
    bool vigente
  }
  ResolucionSesion {
    int id PK
    int sesion_id FK
    int expediente_id FK
    texto resultado
    texto resultado_propuesto
    int orden
    int orden_propuesto
    decimal monto
    json criterios
  }
  SesionComite {
    int id PK
    int ejercicio_id FK
    texto tipo
    texto caracter
    texto numero
    fecha_hora fecha_hora
    texto lugar
    texto orden_del_dia
  }
  Ejercicio {
    int id PK
    int anio
    bool vigente
    texto fuente
    texto archivo_reglas
    fecha_hora reglas_cargadas
    json datos
    int generado_de_id FK
  }
  Expediente {
    int id PK
    texto folio UK
    int ejercicio_id FK
    int predio_id FK
    int solicitante_id FK
    int persona_beneficiaria_id FK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    int delegacion_id FK
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
  Persona {
    int id PK
    texto tipo
    texto nombre
    texto curp
    texto rfc
    texto rfn
    texto representante
  }
  Predio {
    int id PK
    texto folio UK
    texto nombre
    texto localidad
    int titular_id FK
    decimal superficie_declarada_ha
    fecha_hora creado
  }
  Unidad {
    int id PK
    texto clave UK
    texto nombre
    texto tipo
    texto sede
    texto domicilio
    texto telefono
    bool asignacion_confirmada
  }
```

## 4. Publicación y contrato (M3)

La publicación de resultados de una sesión de aprobación con acta (`Publicacion`, con un `ResultadoPublicado` por solicitud: lo que
ve el público), el modelo de contrato por programa con sus versiones validadas por la Unidad Jurídica (`ModeloContrato`,
`VersionModelo`), el contrato elaborado por solicitud (`Contrato`, con su huella, su `Adendum` para ampliar plazos, y los
campos integrados de la firma en Delegación y del señalamiento y liberación por vencimiento sin firma; los elementos de
formalización propios de MFS y PEG se almacenan en `nucleo.Documento`) y el Vale de Planta con sus renglones y las salidas
del vivero (`ValePlanta`, `RenglonVale`, `SalidaPlanta`, ligados al catálogo `Especie` y a `nucleo.Unidad` de tipo `vivero`).
Los avisos a la persona no tienen tabla propia: son `Notificacion` del núcleo, igual que los hitos que arrancan los plazos.

```mermaid
erDiagram
  Contrato ||--o{ Adendum : contrato
  Especie ||--o{ RenglonVale : especie
  Expediente ||--o{ Notificacion : expediente
  Expediente ||--o{ ResultadoPublicado : expediente
  Expediente ||--o{ ValePlanta : expediente
  Expediente ||--o| Contrato : expediente
  ModeloContrato ||--o{ VersionModelo : modelo
  Publicacion ||--o{ ResultadoPublicado : publicacion
  RenglonVale ||--o{ SalidaPlanta : renglon
  ValePlanta |o--o{ ValePlanta : repone
  ValePlanta ||--o{ RenglonVale : vale
  VersionModelo |o--o{ Adendum : version_modelo
  VersionModelo |o--o{ Contrato : version_modelo
  Adendum {
    int id PK
    int contrato_id FK
    int version_modelo_id FK
    texto motivo
    fecha plazo_original
    fecha plazo_nuevo
    archivo archivo
    fecha_hora creado_en
  }
  Contrato {
    int id PK
    int expediente_id FK
    texto folio UK
    int version_modelo_id FK
    texto tipo
    texto texto
    json datos
    archivo archivo
    texto huella
    fecha_hora elaborado_en
  }
  Especie {
    int id PK
    texto nombre UK
    texto nombre_cientifico
    bool activa
  }
  ModeloContrato {
    int id PK
    texto tipo
    texto nombre
    bool es_base
    fecha_hora creado_en
  }
  Publicacion {
    int id PK
    fecha_hora publicada_en
    texto lugares
    fecha fecha_limite
    bool dentro_de_fecha
    texto fundamento_fecha
  }
  RenglonVale {
    int id PK
    int vale_id FK
    int especie_id FK
    int cantidad
  }
  ResultadoPublicado {
    int id PK
    int publicacion_id FK
    int expediente_id FK
    texto resultado
    int orden
    texto folio
    texto predio
    texto municipio
    texto persona
  }
  SalidaPlanta {
    int id PK
    int renglon_id FK
    int cantidad
    fecha_hora salido_en
    fecha_hora registrada_en
    texto observaciones
  }
  ValePlanta {
    int id PK
    texto folio UK
    int expediente_id FK
    fecha_hora entregado_en
    fecha vence_el
    texto vigencia_texto
    bool anticipado
    archivo carta_compromiso
    int propuesta_total
    int repone_id FK
  }
  VersionModelo {
    int id PK
    int modelo_id FK
    int numero
    texto texto
    texto estado
    fecha_hora creada_en
    fecha_hora revisada_en
    texto observaciones
  }
  Expediente {
    int id PK
    texto folio UK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
  Notificacion {
    int id PK
    int expediente_id FK
    texto tipo
    texto asunto
    fecha_hora enviada_en
    fecha_hora notificada_en
    texto medio
    texto observaciones
  }
```

## 5. Pagos (M5)

La solicitud de cada ministración con su lista de soportes (`SolicitudPago`), la revisión de Administración y Finanzas, que
acepta o devuelve (`RevisionSolicitud`), y el pago registrado (`Pago`, uno por solicitud aceptada, que integra también la
remisión a la Fiduciaria y el ciclo del cheque —emisión, envío, entrega y cobro— en PSAHEM). El oficio de la Delegación y el
comprobante de la cuenta bancaria se almacenan unificados en `nucleo.Documento`, y el aviso de pago a la persona es una
`Notificacion` del núcleo.

En Guardabosques, `SolicitudPago.periodo` y `Pago.periodo` identifican un mes cuando la ministración cubre uno solo.
En ese caso `Pago.reporte` enlaza la comprobación mensual. Si cubre varios, sus claves quedan en los acuses de solicitud
y pago. Cada depósito tiene su propia evidencia (`Pago.acuse_recepcion` apunta a `Comprobacion`). La confirmación y
la verificación conservan responsable y fecha en `recepcion_confirmada_por`, `recepcion_confirmada_en`,
`recepcion_verificada_por` y `recepcion_verificada_en`. El diagrama completo incluye estas relaciones.

```mermaid
erDiagram
  Expediente ||--o{ Notificacion : expediente
  Expediente ||--o{ SolicitudPago : expediente
  Notificacion |o--o{ Pago : aviso
  SolicitudPago ||--o{ RevisionSolicitud : solicitud
  SolicitudPago ||--o| Pago : solicitud
  Expediente {
    int id PK
    texto folio UK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
  Notificacion {
    int id PK
    int expediente_id FK
    texto tipo
    texto asunto
    fecha_hora enviada_en
    fecha_hora notificada_en
    texto medio
    texto observaciones
  }
  Pago {
    int id PK
    int solicitud_id FK
    decimal importe
    texto tipo
    texto referencia
    fecha fecha_pago
    texto motivo_cheque
    fecha_hora registrado_en
    int aviso_id FK
    texto numero_cheque UK
  }
  RevisionSolicitud {
    int id PK
    int solicitud_id FK
    texto resultado
    int envio
    texto observaciones
    fecha_hora revisada_en
  }
  SolicitudPago {
    int id PK
    int expediente_id FK
    int ministracion
    texto periodo
    decimal porcentaje
    decimal importe
    texto tipo_pago
    texto estado
  }
```

## 6. Portal de personas beneficiarias

La cuenta externa (`CuentaExterna`: un `Usuario` sin unidad interna, con la CURP como usuario, ligado a la `Persona`), los
expedientes que ve (`AccesoExpediente`, con el papel de persona beneficiaria o de prestador) y el código de consulta del
expediente (`CodigoConsulta`, respaldo sin cuenta). Los códigos se guardan cifrados y se imprimen en un `Acuse`. Además,
el `Expediente` guarda además a la persona beneficiaria cuando no es quien solicita (`persona_beneficiaria`: el
Guardabosque en PEG).

```mermaid
erDiagram
  Acuse |o--o{ AccesoExpediente : acuse
  Acuse |o--o{ CodigoConsulta : acuse
  CuentaExterna ||--o{ AccesoExpediente : cuenta
  Expediente |o--o{ Acuse : expediente
  Expediente ||--o{ AccesoExpediente : expediente
  Expediente ||--o| CodigoConsulta : expediente
  Persona |o--o{ Expediente : persona_beneficiaria
  Persona ||--o{ CuentaExterna : persona
  Persona ||--o{ Expediente : solicitante
  Acuse {
    int id PK
    texto folio UK
    int expediente_id FK
    texto referencia
    texto tipo
    texto titulo
    fecha_hora fecha_hora
    texto destinatario
    json contenido
  }
  Expediente {
    int id PK
    texto folio UK
    int solicitante_id FK
    int persona_beneficiaria_id FK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
  Persona {
    int id PK
    texto tipo
    texto nombre
    texto curp
    texto rfc
    texto rfn
    texto representante
  }
  AccesoExpediente {
    int id PK
    int cuenta_id FK
    int expediente_id FK
    texto rol
    fecha_hora otorgado_en
    int acuse_id FK
  }
  CodigoConsulta {
    int id PK
    int expediente_id FK
    texto codigo_hash
    fecha_hora creado_en
    int acuse_id FK
  }
  CuentaExterna {
    int id PK
    int persona_id FK
    fecha_hora creada_en
    texto codigo_hash
    fecha_hora codigo_emitido_en
    fecha_hora activada_en
  }
```

## 7. Ejecución y verificación (M4)

Lo que la persona beneficiaria (o el Guardabosque, o el prestador con RFN) envía desde el portal o entrega en la Delegación, con
su acuse y el medio (`Comprobacion`, que integra también la revisión de la Delegación para los reportes mensuales de
Guardabosques); el resultado de la verificación en campo con la superficie verificada, su ajuste y lo ministrado de más
(`Verificacion`) y las incidencias con su tipo y documento (`Incidencia`, ligada a su verificación). En Guardabosques, la
evaluación interna por Guardabosque y por periodo (`EvaluacionPeriodo`) y su envío al CASPEG (`EnvioEvaluacion`), que lo valida
con un `Acuerdo` de su sesión de seguimiento.

```mermaid
erDiagram
  Acuerdo }o--o{ Expediente : expedientes
  Comprobacion |o--o{ EvaluacionPeriodo : comprobacion
  Comprobacion |o--o{ Verificacion : comprobacion
  EnvioEvaluacion |o--o{ EvaluacionPeriodo : envio
  Expediente ||--o{ Comprobacion : expediente
  Expediente ||--o{ EvaluacionPeriodo : expediente
  Expediente ||--o{ RevisionSatelital : expediente
  Expediente ||--o{ Verificacion : expediente
  Verificacion |o--o{ RevisionSatelital : verificacion
  Verificacion ||--o{ Incidencia : verificacion
  Acuerdo {
    int id PK
    texto numero
    texto tipo
    texto descripcion
    int ministracion
    texto periodo
    texto estado
  }
  Comprobacion {
    int id PK
    int expediente_id FK
    texto tipo
    texto nombre
    texto fundamento
    texto medio
    fecha_hora enviada_en
    texto persona_entrega
  }
  EnvioEvaluacion {
    int id PK
    texto periodo
    texto nombre_periodo
    fecha_hora enviado_en
    int cumplen
    int no_cumplen
    int no_entregaron
  }
  EvaluacionPeriodo {
    int id PK
    int expediente_id FK
    texto periodo
    texto nombre_periodo
    texto resultado
    texto motivo
    int comprobacion_id FK
    bool automatica
    fecha_hora evaluada_en
    int envio_id FK
  }
  Incidencia {
    int id PK
    int verificacion_id FK
    texto tipo
    texto descripcion
    archivo archivo
    texto huella
    fecha_hora registrada_en
    fecha_hora atendida_en
  }
  RevisionSatelital {
    int id PK
    int expediente_id FK
    json corridas
    json cifras
    texto resultado
    texto motivo
    fecha_hora registrada_en
    int verificacion_id FK
    texto confirmacion
  }
  Verificacion {
    int id PK
    int expediente_id FK
    int comprobacion_id FK
    texto tipo_documento
    texto nombre_documento
    fecha fecha_visita
    decimal superficie_aprobada_ha
    decimal superficie_verificada_ha
    decimal ajuste_pct
  }
  Expediente {
    int id PK
    texto folio UK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
```

## 8. Seguimiento y cierre (M6)

**Lista de espera, sustituciones e incumplimientos.** Las solicitudes de la persona (sustitución, desistimiento, fallecimiento)
con su acuse (`SolicitudPersona`); las propuestas del área responsable al Comité (`Propuesta`: reasignación, baja, sustitución,
caso fortuito, cancelación, suspensión), que se ejecutan al cumplirse su `Acuerdo`; lo que sale, entra o se libera en los
listados y a quién se reasigna (`MovimientoListado`, el mismo registro de HU-2.4, sección 3); el aviso de omisiones con la fecha que fija el área (`AvisoOmision`); lo que el sistema señala para que una
persona lo confirme (`Senalamiento`) y el requerimiento de devolución con su monto, la cuenta (`CuentaReintegro`) y el depósito
(`Requerimiento`). La prórroga de MFS (`Prorroga`) y el adendum (`Adendum`, sección 4) no se dibujan.

```mermaid
erDiagram
  Acuerdo |o--o{ MovimientoListado : acuerdo
  Acuerdo |o--o{ Requerimiento : acuerdo
  Acuerdo ||--o| Propuesta : acuerdo
  Acuerdo }o--o{ Expediente : expedientes
  CuentaReintegro |o--o{ Requerimiento : cuenta
  Expediente ||--o{ AvisoOmision : expediente
  Expediente ||--o{ MovimientoListado : expediente
  Expediente ||--o{ Requerimiento : expediente
  Expediente ||--o{ Senalamiento : expediente
  Expediente ||--o{ SolicitudPersona : expediente
  Propuesta |o--o{ Requerimiento : propuesta
  Propuesta |o--o{ Senalamiento : propuesta
  Propuesta |o--o{ SolicitudPersona : propuesta
  Propuesta }o--o{ Expediente : expedientes
  Acuerdo {
    int id PK
    texto numero
    texto tipo
    texto descripcion
    int ministracion
    texto periodo
    texto estado
  }
  MovimientoListado {
    int id PK
    int acuerdo_id FK
    texto motivo
    texto origen
    texto referencia
    int expediente_id FK
    texto movimiento
    texto estado_anterior
    texto estado_nuevo
  }
  Expediente {
    int id PK
    texto folio UK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
  AvisoOmision {
    int id PK
    int expediente_id FK
    texto omisiones
    texto causa
    fecha vence
    texto plazo_texto
    texto estado_al_avisar
    fecha_hora creado_en
  }
  CuentaReintegro {
    int id PK
    texto titular
    texto banco
    texto cuenta
    texto referencia
    texto nota
    bool vigente
  }
  Propuesta {
    int id PK
    texto tipo
    texto descripcion
    texto fundamento
    decimal monto_liberado
    decimal monto_asignado
    decimal saldo
    int acuerdo_id FK
  }
  Requerimiento {
    int id PK
    int expediente_id FK
    int propuesta_id FK
    int acuerdo_id FK
    texto motivo
    texto base
    decimal monto_ministrado
    decimal monto_base
    int plantas_no_establecidas
    decimal precio_planta
    int cuenta_id FK
  }
  Senalamiento {
    int id PK
    int expediente_id FK
    texto tipo
    texto clave
    texto descripcion
    texto fundamento
    json datos
    fecha_hora creado_en
    int propuesta_id FK
  }
  SolicitudPersona {
    int id PK
    int expediente_id FK
    texto tipo
    texto nombre
    texto medio
    fecha_hora presentada_en
    texto persona_presenta
    texto motivo
    int propuesta_id FK
  }
```

**Cierre del ejercicio.** La copia de los resultados finales de cada expediente al cerrarlo (`CierreExpediente`) y el registro
consolidado por programa y ejercicio (`CierreEjercicio`), que agrupa la publicación del padrón (el padrón se calcula en cada
consulta) y el informe anual al Comité con la fecha y la hora de su envío y de su recepción, y la sesión en que se presenta.

```mermaid
erDiagram
  Acuse |o--o{ CierreEjercicio : acuse_informe
  Acuse |o--o{ CierreEjercicio : acuse_padron
  Acuse |o--o{ CierreEjercicio : acuse_recepcion
  Acuse |o--o{ CierreExpediente : acuse
  Acuse |o--o{ SesionComite : acuse_acta
  Acuse |o--o{ SesionComite : acuse_convocatoria
  Ejercicio |o--o{ Ejercicio : generado_de
  Ejercicio ||--o{ Expediente : ejercicio
  Ejercicio ||--o{ SesionComite : ejercicio
  Ejercicio ||--o| CierreEjercicio : ejercicio
  Expediente |o--o{ Acuse : expediente
  Expediente ||--o| CierreExpediente : expediente
  SesionComite |o--o{ CierreEjercicio : sesion
  SesionComite {
    int id PK
    int ejercicio_id FK
    texto tipo
    texto caracter
    texto numero
    fecha_hora fecha_hora
    texto lugar
    texto orden_del_dia
    int acuse_convocatoria_id FK
    int acuse_acta_id FK
  }
  Acuse {
    int id PK
    texto folio UK
    int expediente_id FK
    texto referencia
    texto tipo
    texto titulo
    fecha_hora fecha_hora
    texto destinatario
    json contenido
  }
  Ejercicio {
    int id PK
    int anio
    bool vigente
    texto fuente
    texto archivo_reglas
    fecha_hora reglas_cargadas
    json datos
    int generado_de_id FK
  }
  Expediente {
    int id PK
    texto folio UK
    int ejercicio_id FK
    bool es_refrendo
    bool con_representante_legal
    decimal superficie_solicitada_ha
    fecha_hora fecha_recepcion
    fecha_hora enviado_direccion
    texto observaciones
  }
  CierreEjercicio {
    int id PK
    int ejercicio_id FK
    fecha_hora publicada_en
    int acuse_padron_id FK
    texto fundamento
    json resumen
    archivo archivo
    texto huella
    fecha_hora enviado_en
    int acuse_informe_id FK
    int sesion_id FK
    int acuse_recepcion_id FK
  }
  CierreExpediente {
    int id PK
    int expediente_id FK
    texto tipo
    json resumen
    texto motivo
    fecha_hora cerrado_en
    int acuse_id FK
  }
```

## 9. Convocatorias públicas e histórico (M8)

La entrada pública de convocatorias vigentes y el histórico de ejercicios anteriores de PROBOSQUE: los
programas históricos sin operación en 2026 (`ProgramaHistorico`), la convocatoria publicada de cada ejercicio
(`Convocatoria`) con sus documentos oficiales y bloques editoriales (`DocumentoConvocatoria`,
`BloqueConvocatoria`), los campos adicionales por convocatoria (`CampoExtra`) y el resumen anual de resultados
(`ResultadoEjercicio`).

```mermaid
erDiagram
  Convocatoria ||--o{ BloqueConvocatoria : convocatoria
  Convocatoria ||--o{ CampoExtra : convocatoria
  Convocatoria ||--o{ DocumentoConvocatoria : convocatoria
  Ejercicio |o--o{ Convocatoria : ejercicio
  Ejercicio |o--o{ Ejercicio : generado_de
  Programa ||--o{ Convocatoria : programa
  Programa ||--o{ Ejercicio : programa
  Programa ||--o{ ProgramaHistorico : programa
  Programa ||--o{ ResultadoEjercicio : programa
  BloqueConvocatoria {
    int id PK
    int convocatoria_id FK
    texto titulo
    texto contenido_md
    bool es_faq
    int orden
  }
  CampoExtra {
    int id PK
    int convocatoria_id FK
    texto clave
    texto etiqueta
    texto tipo
    texto valor
    int orden
  }
  Convocatoria {
    int id PK
    int programa_id FK
    int ejercicio_id FK
    int anio
    texto titulo
    texto estado
    bool abre_recepcion
    fecha fecha_publicacion
    fecha apertura_recepcion
  }
  DocumentoConvocatoria {
    int id PK
    int convocatoria_id FK
    texto tipo
    texto titulo
    url url_oficial
    archivo archivo
    texto formato_archivo
    texto tamano_texto
  }
  ProgramaHistorico {
    int id PK
    int programa_id FK
    texto nombre
    texto anios
    texto nota
  }
  ResultadoEjercicio {
    int id PK
    int programa_id FK
    int anio
    texto nombre_historico
    texto fuente
    url url_fuente
    bool es_demostracion
    int personas_solicitantes
  }
  Ejercicio {
    int id PK
    int programa_id FK
    int anio
    bool vigente
    texto fuente
    texto archivo_reglas
    fecha_hora reglas_cargadas
    json datos
    int generado_de_id FK
  }
  Programa {
    int id PK
    texto clave UK
    texto nombre
    bool usa_poligono
    texto descripcion
    bool activo
  }
```
