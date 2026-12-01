"""Genera los datos de prueba del sprint 3: documentos (comprobaciones, verificación, reportes de Guardabosques, escritos de la
persona beneficiaria y comprobante de reintegro) y dos polígonos difíciles que completan los del sprint 1 (un multipolígono y
un Shapefile en UTM 14N). Los demás polígonos, los PDF de requisitos y las fichas de solicitudes son los del sprint 1
(`documentacion/3_sprints/sprint_1/datos_prueba/`); los del contrato y los pagos, los del sprint 2.

Se corre desde la raíz del repositorio con el entorno de la Calculadora (geopandas, pyogrio, matplotlib):

    python documentacion/3_sprints/sprint_3/datos_prueba/generar_datos_prueba.py

Todo es ficticio y sin validez oficial.
"""
import csv
import math
import pathlib
import zipfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[4]
SALIDA = pathlib.Path(__file__).resolve().parent / "documentos"
POLIGONOS = pathlib.Path(__file__).resolve().parent / "poligonos"
UTM = 32614

DOCUMENTOS = [
    ("informe_final_de_actividades", "Informe Final de Actividades",
     "Lo envía la persona beneficiaria por el portal o lo entrega en la Delegación (HU-4.1).\n"
     "En uno real se describen los trabajos realizados, con fotografías."),
    ("informe_final_firmado", "Informe Final de Actividades firmado",
     "Documento de la verificación en campo: lo firman la persona beneficiaria y el personal\n"
     "comisionado (HU-4.2). En PS y RHF es el formato de verificación de conclusión."),
    ("acta_caso_fortuito", "Acta de caso fortuito o fuerza mayor",
     "Avala una incidencia de la verificación (helada, incendio, plaga) (HU-4.2)."),
    ("reporte_mensual_guardabosque", "Reporte mensual de actividades del Guardabosque",
     "Lo envía el Guardabosque por el portal o lo entrega en la Delegación (HU-4.1 y HU-4.3)."),
    ("acuse_de_deposito", "Acuse de recibo del depósito",
     "La Delegación lo recaba del Guardabosque después de cada depósito (HU-4.3)."),
    ("bitacora_programa_de_manejo", "Bitácora del Programa de Manejo Forestal",
     "Entregable de MFS en la modalidad de estudios técnicos forestales (HU-4.1 y HU-4.2)."),
    ("escrito_de_desistimiento", "Escrito de desistimiento",
     "La persona beneficiaria renuncia al apoyo por escrito, con su firma (HU-6.1)."),
    ("aviso_de_fallecimiento", "Aviso del fallecimiento de la persona titular",
     "Acta de defunción ficticia; abre el plazo de la sustitución (HU-6.1)."),
    ("solicitud_de_sustitucion", "Solicitud de sustitución de la persona beneficiaria",
     "La segunda persona beneficiaria manifiesta su interés en continuar (HU-6.1)."),
    ("escrito_de_prorroga", "Solicitud de prórroga por causa externa",
     "MFS: la entidad certificadora pospuso la auditoría (HU-6.1, prórroga)."),
    ("comprobante_de_reintegro", "Comprobante del depósito del reintegro",
     "Lo registra Administración y Finanzas al comprobar el depósito (HU-6.2)."),
    ("documento_de_sesion_seguimiento", "Asuntos para la sesión de seguimiento",
     "Documento de la convocatoria de una sesión de seguimiento del Comité o del CASPEG\n"
     "(HU-4.3, HU-6.1, HU-6.2 y HU-6.3)."),
]


def generar():
    SALIDA.mkdir(exist_ok=True)
    for archivo, titulo, uso in DOCUMENTOS:
        fig = plt.figure(figsize=(8.5, 11))
        fig.text(0.1, 0.9, "PROBOSQUE · DATOS DE PRUEBA · SPRINT 3", fontsize=11, color="#666")
        fig.text(0.1, 0.84, titulo, fontsize=16, weight="bold")
        fig.text(0.1, 0.76, "Documento ficticio para probar el sistema.\nNo tiene validez oficial.\n\n" + uso, fontsize=12,
                 va="top")
        fig.text(0.5, 0.45, "DOCUMENTO DE PRUEBA", fontsize=40, color="#d33", alpha=0.25, rotation=30, ha="center",
                 va="center")
        fig.savefig(SALIDA / f"{archivo}.pdf")
        plt.close(fig)
    return [a for a, _, _ in DOCUMENTOS]


def poligonos():
    """Un multipolígono (dos parcelas del mismo predio) y un Shapefile con .prj en UTM 14N, sobre la capa de municipios que
    carga el sistema y en el mismo punto de Amecameca que la demostración (como los del sprint 1)."""
    import geopandas as gpd
    from shapely.geometry import MultiPolygon, Polygon

    municipios = gpd.read_file(RAIZ / "sistema" / "datos" / "municipios_edomex.geojson").to_crs(UTM)
    c = municipios[municipios["nombre"] == "Amecameca"].geometry.iloc[0].representative_point()

    def cuadro(x, y, hectareas):
        h = math.sqrt(hectareas * 10000) / 2
        return Polygon([(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h), (x - h, y - h)])

    POLIGONOS.mkdir(exist_ok=True)
    filas = []
    multi = MultiPolygon([cuadro(c.x - 300, c.y, 4), cuadro(c.x + 300, c.y, 3)])
    capa = gpd.GeoDataFrame({"nombre": ["08_amecameca_dos_parcelas"]}, geometry=[multi], crs=UTM)
    capa.to_crs(4326).to_file(POLIGONOS / "08_amecameca_dos_parcelas_multipoligono.geojson", driver="GeoJSON")
    filas.append(("08_amecameca_dos_parcelas_multipoligono.geojson", "Amecameca", multi.area / 10000,
                  "Se acepta como un solo polígono del predio con dos parcelas (multipolígono); la superficie es la suma: 7 ha."))
    utm = cuadro(c.x, c.y + 50, 9)
    temporal = POLIGONOS / "_utm"
    temporal.mkdir(exist_ok=True)
    gpd.GeoDataFrame({"nombre": ["09_amecameca_utm"]}, geometry=[utm], crs=UTM).to_file(
        temporal / "09_amecameca_utm14n.shp", driver="ESRI Shapefile")
    with zipfile.ZipFile(POLIGONOS / "09_amecameca_utm14n_shapefile.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for parte in sorted(temporal.iterdir()):
            z.write(parte, parte.name)
            parte.unlink()
    temporal.rmdir()
    filas.append(("09_amecameca_utm14n_shapefile.zip", "Amecameca", utm.area / 10000,
                  "Shapefile en otra proyección (UTM 14N, con su .prj): se reproyecta y queda «Dentro del municipio», 9 ha."))
    with open(POLIGONOS / "LEEME.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["archivo", "municipio", "superficie_ha", "que_debe_pasar"])
        for archivo, mun, ha, que in filas:
            w.writerow([archivo, mun, f"{ha:.2f}", que])
    return [f[0] for f in filas]


if __name__ == "__main__":
    print(len(generar()), "documentos en", SALIDA)
    print(len(poligonos()), "polígonos en", POLIGONOS)
