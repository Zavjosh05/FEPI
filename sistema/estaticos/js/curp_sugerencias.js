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

  // Asigna la sugerencia sin sobrescribir; en listas desplegables elige la opción por clave o por texto.
  function asignarSiVacio(el, valores) {
    if (!el || String(el.value || "").trim()) return;
    if (el.tagName === "SELECT") {
      const opcion = Array.from(el.options).find(function (o) {
        return o.value && valores.some(function (v) { return v && (o.value === v || o.text.trim() === v); });
      });
      if (!opcion) return;
      el.value = opcion.value;
    } else {
      const v = valores.find(Boolean);
      if (!v) return;
      el.value = v;
    }
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function manejarBlurCurp(evt) {
    const inp = evt.target;
    if (!inp || !inp.name || inp.name.indexOf("curp") === -1) return;
    analizarCampoCurp(inp);
  }

  function analizarCampoCurp(inp) {
    const info = analizarCurp(inp.value);
    const panel = panelPara(inp);
    panel.textContent = "";
    if (!info) return;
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
    const resumen = "Sugerencia CURP: nac. " + info.fecha_nacimiento + " · sexo " + info.sexo + " · " + info.entidad_nombre + (info.nacionalidad ? " · " + info.nacionalidad : "");
    panel.innerHTML = '<div class="text-muted">' + resumen + ' <button type="button" class="btn btn-link btn-sm p-0 ms-1 align-baseline" data-usar-sugerencia-curp="1">Usar sugerencia</button></div>' + avisoIniciales;
    const btn = panel.querySelector('[data-usar-sugerencia-curp="1"]');
    if (btn && form) {
      btn.addEventListener("click", function () {
        asignarSiVacio(form.querySelector('[name="f502_fecha_nacimiento"]'), [info.fecha_nacimiento]);
        asignarSiVacio(form.querySelector('[name="f502_sexo"]'), [info.sexo]);
        // La lista de entidades usa la clave de la CURP («MC»); se acepta también el nombre por si cambia el catálogo.
        asignarSiVacio(form.querySelector('[name="f502_entidad_nacimiento"]'), [info.entidad_clave, info.entidad_nombre]);
        asignarSiVacio(form.querySelector('[name="f502_nacionalidad"]'), [info.nacionalidad]);
      });
    }
  }

  document.addEventListener("blur", manejarBlurCurp, true);

  // Si se corrige el nombre después de la CURP, se vuelve a comparar con la CURP ya capturada.
  document.addEventListener("blur", function (evt) {
    const el = evt.target;
    if (!el || !el.name || !el.form) return;
    el.form.querySelectorAll('input[name*="curp"]').forEach(function (inpCurp) {
      const nombres = camposNombre(inpCurp.name);
      if (nombres && nombres.indexOf(el.name) !== -1 && String(inpCurp.value || "").trim()) {
        analizarCampoCurp(inpCurp);
      }
    });
  }, true);
  window.PROBOSQUE_CURP = { analizarCurp: analizarCurp, iniciales: iniciales };
})();
