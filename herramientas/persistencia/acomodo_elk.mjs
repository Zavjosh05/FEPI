// Acomoda el grafo del modelo relacional con ELK (capas, líneas ortogonales y áreas anidadas).
// Uso: node acomodo_elk.mjs <carpeta de elkjs> <grafo.json> <salida.json>
import { createRequire } from "module";
import { readFileSync, writeFileSync } from "fs";
import path from "path";

const [carpetaElk, entrada, salida] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const ELK = require(path.join(carpetaElk, "lib", "elk.bundled.js"));
const elk = new ELK();
const grafo = JSON.parse(readFileSync(entrada, "utf8"));
const acomodado = await elk.layout(grafo);
writeFileSync(salida, JSON.stringify(acomodado));
