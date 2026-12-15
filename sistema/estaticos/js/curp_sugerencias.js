// Sugerencias locales a partir de la CURP (Paso 10, Punto 11).
// Extrae fecha de nacimiento, sexo, entidad y nacionalidad sin consultar servicios externos y NUNCA sobrescribe
// lo que la persona ya escribió; muestra aviso no bloqueante si no coinciden las iniciales.
(function () {
  const DICC = "0123456789ABCDEFGHIJKLMN\u00d1OPQRSTUVWXYZ";
  const ENTIDADES = {
    AS: "Aguascalientes", BC: "Baja California", BS: "Baja California Sur", CC: "Campeche",
    CL: "Coahuila", CM: "Colima", CS: "Chiapas", CH: "Chihuahua", DF: "Ciudad de M\u00e9xico",
    DG: "Durango", GT: "Guanajuato", GR: "Guerrero", HG: "Hidalgo", JC: "Jalisco",
    MC: "Estado de M\u00e9xico", MN: "Michoac\u00e1n", MS: "Morelos", NT: "Nayarit",
    NL: "Nuevo Le\u00f3n", OC: "Oaxaca", PL: "Puebla", QT: "Quer\u00e9taro",
    QR: "Quintana Roo", SP: "San Luis Potos\u00ed", SL: "Sinaloa", SR: "Sonora",
    TC: "Tabasco", TS: "Tamaulipas", TL: "Tlaxcala", VZ: "Veracruz", YN: "Yucat\u00e1n",
    ZS: "Zacatecas", NE: "Nacido en el extranjero"
  };
  const RE_CURP = /^[A-Z][AEIOUX][A-Z]{2}\d{6}[HMX][A-Z]{2}[B-DF-HJ-NP-TV-Z]{3}[0-9A-Z]\d$/;
  const PREPS = new Set(["DA","DAS","DE","DEL","DER","DI","DIE","DD","EL","LA","LOS","LAS","LE","LES","MAC","MC","VAN","VON","Y"]);
  const OMIT = new Set(["MARIA","MA","MA.","JOSE","J","J."]);
  const ALTIS = new Set(["BACA","BAKA","BUEI","BUEY","CACA","CACO","CAGA","CAGO","CAKA","CAKO","COGE","COGI","COJA","COJE","COJI","COJO","COLA","CULO","FALO","FETO","GETA","GUEI","GUEY","JETA","JOTO","KACA","KACO","KAGA","KAGO","KAKA","KAKO","KOGE","KOGI","KOJA","KOJE","KOJI","KOJO","KOLA","KULO","LILO","LOCA","LOCO","LOKA","LOKO","MAME","MAMO","MEAR","MEAS","MEON","MIAR","MION","MOCO","MOKO","MULA","MULO","NACA","NACO","PEDA","PEDO","PENE","PIPI","PITO","POPO","PUTA","PUTO","QULO","RATA","ROBA","ROBE","ROBO","RUIN","SENO","TETA","VACA","VAGA","VAGO","VAKA","VUEI","VUEY","WUEI","WUEY"]);

  function dvCurp(c17) {
    let suma = 0;
    for (let i = 0; i < 17; i++) {
      const p = DICC.indexOf(c17[i]);
      suma += (p < 0 ? 0 : p) * (18 - i);
    }
    return String((10 - (suma % 10)) % 10);
  }

  function analizarCurp(raw) {
    const c = (raw || "").trim().toUpperCase();
    if (!c) return null;
    if (c.length !== 18 || !RE_CURP.test(c)) {
      return { valida: false, error: "La CURP debe tener 18 caracteres con formato oficial RENAPO." };
    }
    const entidad = ENTIDADES[c.slice(11, 13)];
    if (!entidad) {
      return { valida: false, error: "Clave de entidad en CURP no v\u00e1lida." };
    }
    const esperado = dvCurp(c.slice(0, 17));
    if (c[17] !== esperado) {
      return { valida: false, error: "El d\u00edgito verificador de la CURP es incorrecto." };
    }
    const siglo = /\d/.test(c[16]) ? 1900 : 2000;
    const anio = siglo + parseInt(c.slice(4, 6), 10);
    const mes = c.slice(6, 8);
    const dia = c.slice(8, 10);
    const dt = new Date(Date.UTC(anio, parseInt(mes, 10) - 1, parseInt(dia, 10)));
    if (dt.getUTCFullYear() !== anio || dt.getUTCMonth() + 1 !== parseInt(mes, 10) || dt.getUTCDate() !== parseInt(dia, 10)) {
      return { valida: false, error: "La fecha de nacimiento de la CURP no es v\u00e1lida." };
    }
    const sexo = c[10];
    return {
      valida: true,
      curp: c,
      fecha_nacimiento: anio + "-" + mes + "-" + dia,
      sexo: sexo,
      entidad_clave: c.slice(11, 13),
      entidad_nombre: entidad,
      nacionalidad: c.slice(11, 13) === "NE" ? "" : "Mexicana"
    };
  }

  function limpiar(t) {
    return (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase().replace(/[^A-Z\s.]/g, " ").trim();
  }
  function parte(t, esNombre) {
    const pal = limpiar(t).split(/\s+/).filter(Boolean);
    let f = pal.filter(function (w) { return !PREPS.has(w.replace(/\.$/, "")); });
    if (!f.length) f = pal;
    if (esNombre && f.length > 1 && OMIT.has(f[0])) f = f.slice(1);
    return f.length ? f[0].replace(/\./g, "") : "";
  }
  function iniciales(nom, ap1, ap2) {
    const p1 = parte(ap1, false), p2 = parte(ap2, false), pn = parte(nom, true);
    if (!p1 || !pn) return "";
    let v = "X";
    for (let i = 1; i < p1.length; i++) {
      if ("AEIOU".indexOf(p1[i]) !== -1) { v = p1[i]; break; }
    }
    let pre = p1[0] + v + (p2 ? p2[0] : "X") + pn[0];
    if (ALTIS.has(pre)) pre = pre[0] + "X" + pre.slice(2);
    return pre;
  }

  function panelPara(input) {
    let box = input.parentElement && input.parentElement.querySelector('[data-curp-panel="1"]');
    if (!box) {
      box = document.createElement("div");
      box.dataset.curpPanel = "1";
      box.className = "small mt-1";
      input.insertAdjacentElement("afterend", box);
    }
    return box;
  }

  // Campos de nombre que corresponden a cada CURP del formulario (para comparar iniciales).
  // «curp» es la persona solicitante: su nombre desglosado está en el FO-PB-502 (f502_nombres y apellidos).
  function camposNombre(nombreCurp) {
    if (nombreCurp === "curp" || nombreCurp === "f502_curp") {
      return ["f502_nombres", "f502_primer_apellido", "f502_segundo_apellido"];
    }
    const m = /^(com_(?:presidente|secretario|tesorero)|seg_ben)_curp$/.exec(nombreCurp);
    if (m) return [m[1] + "_nombre", m[1] + "_primer_apellido", m[1] + "_segundo_apellido"];
    return null;
  }

  function valorCampo(form, nombre) {
    const el = form.querySelector('[name="' + nombre + '"]');
    return el ? String(el.value || "") : "";
  }

  // Mapa explícito CURP -> persona y campos destino propios (A-02, P-68).
  // Cada CURP solo puede llenar los campos de su misma persona; si una persona no tiene campos
  // propios de fecha/sexo/entidad (Comisariado, segunda persona beneficiaria, cobeneficiaria),
  // su lista de destinos queda vacía y no se muestra el botón «Llenar con la CURP».
  function configuracionCurp(form, nombreCurp) {
    if (!form) return null;
    if (nombreCurp === "curp" || nombreCurp === "f502_curp") {
      if (!form.querySelector('[data-prueba="bloque-fo-pb-502"]')) {
        return { persona: "la persona solicitante", destinos: [] };
      }
      return {
        persona: "la persona solicitante",
        destinos: [
          { campo: "f502_fecha_nacimiento", clave: "fecha_nacimiento", etiqueta: "fecha de nacimiento" },
          { campo: "f502_sexo", clave: "sexo", etiqueta: "sexo" },
          { campo: "f502_entidad_nacimiento", clave: "entidad", etiqueta: "entidad de nacimiento" },
          { campo: "f502_nacionalidad", clave: "nacionalidad", etiqueta: "nacionalidad" },
        ],
      };
    }
    if (nombreCurp === "beneficiaria_curp") {
      if (!form.querySelector('[data-prueba="bloque-datos-guardabosque"]')) {
        return { persona: "la persona Guardabosque", destinos: [] };
      }
      return {
        persona: "la persona Guardabosque",
        destinos: [
          { campo: "f502_fecha_nacimiento", clave: "fecha_nacimiento", etiqueta: "fecha de nacimiento" },
          { campo: "f502_sexo", clave: "sexo", etiqueta: "sexo" },
          { campo: "f502_entidad_nacimiento", clave: "entidad", etiqueta: "entidad de nacimiento" },
        ],
      };
    }
    if (nombreCurp === "representante_curp") {
      const hayCurpSolicitante = !!form.querySelector('input[name="curp"]');
      const hay502 = !!form.querySelector('[data-prueba="bloque-fo-pb-502"]');
      if (!hayCurpSolicitante && hay502) {
        return {
          persona: "la persona representante legal",
          destinos: [
            { campo: "f502_fecha_nacimiento", clave: "fecha_nacimiento", etiqueta: "fecha de nacimiento" },
            { campo: "f502_sexo", clave: "sexo", etiqueta: "sexo" },
            { campo: "f502_entidad_nacimiento", clave: "entidad", etiqueta: "entidad de nacimiento" },
            { campo: "f502_nacionalidad", clave: "nacionalidad", etiqueta: "nacionalidad" },
          ],
        };
      }
      return { persona: "la persona representante legal", destinos: [] };
    }
    if (/^com_(?:presidente|secretario|tesorero)_curp$/.test(nombreCurp)) {
      return { persona: "integrante del Comisariado", destinos: [] };
    }
    if (nombreCurp === "seg_ben_curp") {
      return { persona: "la segunda persona beneficiaria", destinos: [] };
    }
    if (nombreCurp === "din_peg_cobeneficiaria_curp" || nombreCurp === "peg_cobeneficiaria_curp") {
      return { persona: "la persona cobeneficiaria", destinos: [] };
    }
    return { persona: "", destinos: [] };
  }

  // Asigna la sugerencia sin sobrescribir; devuelve true si llenó el campo vacío.
  function asignarSiVacio(el, valores) {
    if (!el || String(el.value || "").trim()) return false;
    if (el.tagName === "SELECT") {
      const opcion = Array.from(el.options).find(function (o) {
        return o.value && valores.some(function (v) { return v && (o.value === v || o.text.trim() === v); });
      });
      if (!opcion) return false;
      el.value = opcion.value;
    } else {
      const v = valores.find(Boolean);
      if (!v) return false;
      el.value = v;
    }
    el.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }

  function valoresDeInfo(info, clave) {
    if (clave === "fecha_nacimiento") return [info.fecha_nacimiento];
    if (clave === "sexo") return [info.sexo];
    if (clave === "entidad") return [info.entidad_clave, info.entidad_nombre];
    if (clave === "nacionalidad") return [info.nacionalidad];
    return [];
  }

  // La procedencia dura solo en esta pantalla. Una corrección manual deja de
  // pertenecer al autollenado, incluso si la persona volvió a elegir el mismo valor.
  const sugeridos = new Map();
  const analizados = new WeakMap();

  function procesarCurp(evt) {
    const el = evt.target;
    if (!el.form || el.form.id !== "formulario-registro" || !el.name) return;
    if (evt.type !== "blur") sugeridos.delete(el.name);
    if (el.name === "firma_rfc_curp" || !el.name.includes("curp")) return;
    analizarCampoCurp(el, evt.type !== "blur", evt.type === "input");
  }

  function analizarCampoCurp(inp, completar = false, escribiendo = false) {
    const valor = inp.value.trim().toUpperCase();
    const info = analizarCurp(valor);
    if (completar && !inp.disabled) {
      const cfg = configuracionCurp(inp.form, inp.name) || { destinos: [] };
      for (const d of cfg.destinos) {
        const anterior = sugeridos.get(d.campo);
        if (!anterior || anterior.origen !== inp.name || anterior.curp === valor) continue;
        const el = inp.form.elements.namedItem(d.campo);
        sugeridos.delete(d.campo);
        if (el && el.value === anterior.valor) {
          el.value = "";
          el.dispatchEvent(new Event("change", { bubbles: true }));
        }
      }
    }
    const panel = panelPara(inp);
    if (info && info.valida && analizados.get(inp) === valor) return;
    analizados.delete(inp);
    panel.textContent = "";
    if (!info || inp.disabled || (escribiendo && valor.length < 18)) return;
    if (!info.valida) {
      panel.innerHTML = '<span class="text-danger">' + info.error + "</span>";
      return;
    }
    const form = inp.closest("form");
    let avisoIniciales = "";
    const nombres = form ? camposNombre(inp.name) : null;
    if (nombres) {
      const esp = iniciales(valorCampo(form, nombres[0]), valorCampo(form, nombres[1]), valorCampo(form, nombres[2]));
      if (esp && info.curp.slice(0, 4) !== esp) {
        avisoIniciales = '<div class="text-warning-emphasis" data-prueba="aviso-iniciales-curp">Aviso: las iniciales (' + info.curp.slice(0, 4) + ") no coinciden con el nombre capturado (" + esp + ").</div>";
      }
    }
    const cfg = configuracionCurp(form, inp.name) || { persona: "", destinos: [] };
    const destinosPresentes = form
      ? cfg.destinos.filter(function (d) { return !!form.querySelector('[name="' + d.campo + '"]'); })
      : [];

    if (!destinosPresentes.length) {
      const resumenSolo = "CURP v\u00e1lida: nac. " + info.fecha_nacimiento + " \u00b7 sexo " + info.sexo + " \u00b7 " + info.entidad_nombre;
      panel.innerHTML = '<div class="text-muted">' + resumenSolo + "</div>" + avisoIniciales;
      return;
    }

    const resumen = "Sugerencia CURP: nac. " + info.fecha_nacimiento + " \u00b7 sexo " + info.sexo + " \u00b7 " + info.entidad_nombre + (info.nacionalidad ? " \u00b7 " + info.nacionalidad : "");
    const ayuda = "Llena fecha de nacimiento, sexo y entidad de " + cfg.persona + " con lo que dice la CURP; no cambia lo que ya escribi\u00f3.";
    panel.innerHTML =
      '<div class="text-muted">' + resumen +
      ' <button type="button" class="btn btn-outline-success btn-sm py-0 px-2 ms-1 align-baseline" data-usar-sugerencia-curp="1">Llenar con la CURP</button></div>' +
      '<div class="text-secondary" data-prueba="ayuda-llenar-curp" style="font-size:.82em">' + ayuda + "</div>" +
      '<div data-prueba="resultado-llenar-curp" role="status" aria-live="polite"></div>' +
      avisoIniciales;

    const btn = panel.querySelector('[data-usar-sugerencia-curp="1"]');
    const resEl = panel.querySelector('[data-prueba="resultado-llenar-curp"]');
    analizados.set(inp, valor);
    function llenar(automatico) {
      const llenados = [];
      destinosPresentes.forEach(function (d) {
        const el = form.elements.namedItem(d.campo);
        if (el && !el.disabled && !el.readOnly && asignarSiVacio(el, valoresDeInfo(info, d.clave))) {
          sugeridos.set(d.campo, { origen: inp.name, curp: valor, valor: el.value });
          llenados.push(d.etiqueta);
        }
      });
      if (llenados.length) {
        resEl.className = "text-success fw-semibold mt-1";
        resEl.textContent = "Se llenaron: " + llenados.join(", ") + ".";
      } else if (!automatico) {
        resEl.className = "text-secondary mt-1";
        resEl.textContent = "No había campos vacíos que llenar.";
      }
    }
    btn.addEventListener("click", function () { llenar(false); });
    if (completar) llenar(true);
  }

  document.addEventListener("input", procesarCurp);
  document.addEventListener("change", procesarCurp);
  document.addEventListener("blur", procesarCurp, true);

  function reactivar() {
    const form = document.getElementById("formulario-registro");
    if (!form) return;
    for (const [campo, origen] of sugeridos) {
      if (!form.elements.namedItem(origen.origen)) sugeridos.delete(campo);
    }
    form.querySelectorAll('input[name*="curp"]:not([name="firma_rfc_curp"])').forEach(function (inp) {
      if (inp.value && !inp.disabled) analizarCampoCurp(inp, true);
    });
  }
  document.addEventListener("DOMContentLoaded", reactivar);
  document.addEventListener("htmx:afterSettle", reactivar);

  // Si se corrige el nombre después de la CURP, se vuelve a comparar con la CURP ya capturada.
  document.addEventListener("blur", function (evt) {
    const el = evt.target;
    if (!el || !el.name || !el.form) return;
    el.form.querySelectorAll('input[name*="curp"]').forEach(function (inpCurp) {
      const nombres = camposNombre(inpCurp.name);
      if (nombres && nombres.indexOf(el.name) !== -1 && String(inpCurp.value || "").trim()) {
        analizados.delete(inpCurp);
        analizarCampoCurp(inpCurp);
      }
    });
  }, true);
  window.PROBOSQUE_CURP = { analizarCurp: analizarCurp, iniciales: iniciales };
})();
