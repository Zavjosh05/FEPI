// Envío del formulario de registro sin recargar la página cuando hay errores de validación (P-47),
// de modo que todos los datos capturados y los archivos adjuntos (requisitos y e.firma) se conserven
// intactos para corregir únicamente lo señalado. También conserva los archivos seleccionados cuando
// HTMX actualiza secciones del formulario al cambiar modalidad, refrendo o representante legal.
(function () {
  let archivosGuardados = null;

  function escaparSelector(valor) {
    if (window.CSS && typeof window.CSS.escape === "function") {
      return window.CSS.escape(valor);
    }
    return String(valor).replace(/["\\]/g, "\\$&");
  }

  function limpiarErrores(form) {
    form.querySelectorAll("[data-error-ajax='1'], .invalid-feedback").forEach(function (el) {
      el.remove();
    });
    form.querySelectorAll(".is-invalid").forEach(function (el) {
      el.classList.remove("is-invalid");
    });
    form.querySelectorAll(".campo-error-resaltado").forEach(function (el) {
      el.classList.remove("campo-error-resaltado");
    });
    form.querySelectorAll("#tabla-documentos-registro tr.table-danger").forEach(function (tr) {
      tr.classList.remove("table-danger");
    });
  }

  function marcarFilasRequisitos(form, mensajes) {
    const tabla = form.querySelector("#tabla-documentos-registro");
    if (!tabla) return;
    const filas = Array.from(tabla.querySelectorAll("tr[data-req-clave]"));
    filas.forEach(function (tr) {
      const clave = tr.dataset.reqClave;
      if (!clave) return;
      const prefijo = clave + ":";
      if (mensajes.some(function (m) { return String(m).indexOf(prefijo) !== -1; })) {
        tr.classList.add("table-danger");
      }
    });
  }

  function pintarErrores(form, data) {
    limpiarErrores(form);
    const nonField = Array.isArray(data.non_field_errors) ? data.non_field_errors : [];
    const fieldErrors = data.field_errors && typeof data.field_errors === "object" ? data.field_errors : {};
    const fieldLabels = data.field_labels && typeof data.field_labels === "object" ? data.field_labels : {};

    // Un bloque que solo se usa cuando el servidor lo pide (A10) se abre antes de señalar sus campos.
    Object.keys(fieldErrors).forEach(function (nombre) {
      const campo = form.querySelector('[name="' + escaparSelector(nombre) + '"]');
      const bloque = campo && campo.closest("[data-mostrar-con-error]");
      if (bloque) bloque.hidden = false;
    });

    const resumen = nonField.slice();
    const nota = "Sus datos y archivos seleccionados se conservan; corrija únicamente lo indicado y vuelva a enviar.";

    if (window.ProbosqueAvisos && typeof window.ProbosqueAvisos.mostrarErroresFormulario === "function") {
      const resultado = window.ProbosqueAvisos.mostrarErroresFormulario(form, {
        non_field_errors: nonField.length || Object.keys(fieldErrors).length
          ? nonField
          : ["Revise los datos capturados e intente de nuevo."],
        field_errors: fieldErrors,
        field_labels: fieldLabels,
        nota: nota,
      });
      (resultado && resultado.items || []).forEach(function (it) {
        if (resumen.indexOf(it.texto) === -1) resumen.push(it.texto);
      });
    } else {
      Object.keys(fieldErrors).forEach(function (nombre) {
        const msgs = Array.isArray(fieldErrors[nombre]) ? fieldErrors[nombre] : [String(fieldErrors[nombre])];
        const etiqueta = fieldLabels[nombre] || nombre;
        const campo = form.querySelector('[name="' + escaparSelector(nombre) + '"]');
        if (campo) {
          campo.classList.add("is-invalid");
          campo.setAttribute("aria-invalid", "true");
          let punto = campo;
          msgs.forEach(function (m) {
            const fb = document.createElement("div");
            fb.className = "invalid-feedback d-block";
            fb.dataset.errorAjax = "1";
            fb.dataset.prueba = "error-" + nombre;
            fb.textContent = m;
            punto.insertAdjacentElement("afterend", fb);
            punto = fb;
          });
        }
        msgs.forEach(function (m) {
          const texto = campo ? etiqueta + ": " + m : m;
          if (resumen.indexOf(texto) === -1 && resumen.indexOf(m) === -1) {
            resumen.push(texto);
          }
        });
      });
    }

    marcarFilasRequisitos(form, resumen);
  }

  document.addEventListener("submit", function (evt) {
    const form = evt.target;
    if (!form || form.id !== "formulario-registro") return;
    if (!window.fetch || !window.FormData) return;

    evt.preventDefault();
    if (form.dataset.enviando === "1") return;
    form.dataset.enviando = "1";

    const boton = form.querySelector("[data-prueba='boton-registrar-solicitud']");
    const textoOriginal = boton ? boton.textContent : "";
    if (boton) {
      boton.disabled = true;
      boton.textContent = "Validando y registrando...";
    }

    const restaurarBoton = function () {
      form.dataset.enviando = "0";
      if (boton) {
        boton.disabled = false;
        boton.textContent = textoOriginal;
      }
    };

    const url = form.getAttribute("action") || window.location.href;
    fetch(url, {
      method: "POST",
      body: new FormData(form),
      headers: {
        "X-Registro-Ajax": "1",
        "X-Requested-With": "XMLHttpRequest",
      },
      credentials: "same-origin",
    })
      .then(function (resp) {
        const tipo = resp.headers.get("content-type") || "";
        if (tipo.indexOf("application/json") !== -1) {
          return resp.json().then(function (data) {
            return { okJson: true, status: resp.status, data: data };
          });
        }
        if (resp.redirected && resp.url) {
          window.location.assign(resp.url);
          return null;
        }
        return { okJson: false, status: resp.status };
      })
      .then(function (res) {
        if (!res) return;
        if (res.okJson && res.data) {
          if (res.data.ok && res.data.redirect_url) {
            window.location.assign(res.data.redirect_url);
            return;
          }
          pintarErrores(form, res.data);
          restaurarBoton();
          return;
        }
        pintarErrores(form, {
          non_field_errors: ["El servidor devolvió una respuesta inesperada (HTTP " + res.status + "). Intente enviar de nuevo."],
          field_errors: {},
          field_labels: {},
        });
        restaurarBoton();
      })
      .catch(function () {
        pintarErrores(form, {
          non_field_errors: ["No fue posible comunicarse con el servidor para validar el registro. Verifique su conexión e intente de nuevo."],
          field_errors: {},
          field_labels: {},
        });
        restaurarBoton();
      });
  });

  function sincronizarAvisoArchivoFila(fila) {
    if (!fila) return;
    const sel = fila.querySelector('select[name^="doc_estado_"]');
    const inp = fila.querySelector('input[type="file"]');
    const aviso = fila.querySelector("[data-aviso-sin-archivo]");
    if (!sel || !inp || !aviso) return;
    const enPb = fila.querySelector('input[name^="doc_archivo_pb_"]');
    const sinArchivo = sel.value === "entregado"
      && !(inp.files && inp.files.length)
      && !(enPb && enPb.checked);
    aviso.classList.toggle("d-none", !sinArchivo);
  }

  function sincronizarAvisosArchivos(form) {
    const raiz = form || document.getElementById("formulario-registro");
    if (!raiz) return;
    raiz.querySelectorAll("tr[data-req-clave]").forEach(sincronizarAvisoArchivoFila);
  }

  // Limpia la marca visual de error al modificar el campo o la fila del requisito.
  document.addEventListener("change", function (evt) {
    const el = evt.target;
    if (!el || !el.closest || !el.closest("#formulario-registro")) return;
    if (el.classList && el.classList.contains("is-invalid")) {
      el.classList.remove("is-invalid");
    }
    // La superficie se vuelve a revisar contra el rango del programa: si sigue fuera, conserva su marca (AU-15).
    if (el.name === "superficie_solicitada_ha") validarSuperficieInmediata(el);
    const fila = el.closest("tr[data-req-clave]");
    if (fila) {
      fila.classList.remove("table-danger");
      if (el.type === "file" && el.files && el.files.length) {
        const selEst = fila.querySelector('select[name^="doc_estado_"]');
        if (selEst && selEst.value === "") {
          selEst.value = "entregado";
          selEst.dispatchEvent(new Event("change", { bubbles: true }));
        }
      } else if (el.matches && el.matches('input[name^="doc_archivo_pb_"]') && el.checked) {
        const selEst = fila.querySelector('select[name^="doc_estado_"]');
        if (selEst && selEst.value === "") {
          selEst.value = "entregado";
          selEst.dispatchEvent(new Event("change", { bubbles: true }));
        }
      }
      sincronizarAvisoArchivoFila(fila);
    }
  });

  document.addEventListener("probosque:archivo-actualizado", function (evt) {
    const fila = evt.target && evt.target.closest && evt.target.closest("tr[data-req-clave]");
    if (fila) sincronizarAvisoArchivoFila(fila);
  });

  // Conserva los archivos seleccionados cuando HTMX recarga el formulario al cambiar
  // programa, tipo de persona, modalidad, refrendo o representante legal.
  document.body.addEventListener("htmx:beforeSwap", function (evt) {
    const target = evt && evt.detail && evt.detail.target;
    if (!target || target.id !== "formulario-registro") return;
    const mapa = {};
    let hay = false;
    target.querySelectorAll('input[type="file"]').forEach(function (inp) {
      if (inp.name && inp.files && inp.files.length) {
        mapa[inp.name] = Array.from(inp.files);
        hay = true;
      }
    });
    archivosGuardados = hay ? mapa : null;
  });

  function restaurarArchivosGuardados() {
    if (!archivosGuardados) return;
    const form = document.getElementById("formulario-registro");
    if (!form || typeof DataTransfer === "undefined") return;
    const copia = archivosGuardados;
    archivosGuardados = null;
    Object.keys(copia).forEach(function (nombre) {
      const inp = form.querySelector('input[type="file"][name="' + escaparSelector(nombre) + '"]');
      if (!inp) return;
      const dt = new DataTransfer();
      copia[nombre].forEach(function (archivo) {
        dt.items.add(archivo);
      });
      inp.files = dt.files;
      // Si ya había un archivo elegido, vale el archivo y no «Ya obra en PROBOSQUE» (U50).
      const enArchivo = form.querySelector(
        'input[name="' + escaparSelector(nombre.replace("doc_archivo_", "doc_archivo_pb_")) + '"][type="checkbox"]');
      if (enArchivo && enArchivo.checked) {
        enArchivo.checked = false;
        enArchivo.dispatchEvent(new Event("change", { bubbles: true }));
      }
      inp.dispatchEvent(new Event("change", { bubbles: true }));
    });
  }

  // Búsqueda del registro anterior (U50): Enter busca en lugar de enviar el formulario; un fallo de la consulta se
  // avisa para reintentar y no se confunde con «sin resultados».
  document.addEventListener("keydown", function (evt) {
    if (evt.key !== "Enter" || !evt.target || evt.target.id !== "id_buscar_antecedente") return;
    evt.preventDefault();
    const boton = document.getElementById("boton-buscar-antecedente");
    if (boton) boton.click();
  });

  function avisarFalloBusqueda(evt) {
    const zona = evt.detail && evt.detail.target;
    if (!zona || zona.id !== "resultados-antecedentes") return;
    zona.textContent = "";
    const aviso = document.createElement("div");
    aviso.className = "alert alert-danger small py-2";
    aviso.dataset.prueba = "fallo-busqueda";
    aviso.textContent = "No se pudo consultar los registros anteriores. Pulse «Buscar» para intentar de nuevo.";
    zona.appendChild(aviso);
  }
  document.body.addEventListener("htmx:responseError", avisarFalloBusqueda);
  document.body.addEventListener("htmx:sendError", avisarFalloBusqueda);

  function actualizarBloqueoDelegacion() {
    const cont = document.getElementById("formulario-registro");
    if (!cont) return;
    const form = cont.tagName === "FORM" ? cont : cont.querySelector("form");
    if (!form) return;
    const leyenda = form.querySelector("#delegacion-municipio [data-corresponde]");
    const bloqueado = !!(leyenda && leyenda.dataset.corresponde === "0");
    const permitidos = new Set(["csrfmiddlewaretoken", "ejercicio", "municipio"]);
    form.querySelectorAll("input, select, textarea, button").forEach(function (el) {
      if (permitidos.has(el.name) || el.id === "id_municipio" || el.id === "id_ejercicio") return;
      if (bloqueado) {
        if (!el.disabled) {
          el.dataset.bloqueadoPorDelegacion = "1";
          el.disabled = true;
        }
      } else if (el.dataset.bloqueadoPorDelegacion === "1") {
        el.disabled = false;
        delete el.dataset.bloqueadoPorDelegacion;
      }
    });
  }

  // Validación inmediata de superficie mínima y máxima según programa y concepto (Paso 11)
  function validarSuperficieInmediata(inp) {
    if (!inp) return true;
    const ayuda = document.getElementById("ayuda-superficie-minima");
    const errEl = document.getElementById("error-superficie-inmediato");
    if (!ayuda || !errEl) return true;
    const valStr = String(inp.value || "").trim().replace(",", ".");
    if (!valStr) {
      inp.classList.remove("is-invalid");
      errEl.textContent = "";
      errEl.style.display = "";
      return true;
    }
    const val = parseFloat(valStr);
    const minVal = ayuda.dataset.min !== "" ? parseFloat(ayuda.dataset.min) : null;
    const maxVal = ayuda.dataset.max !== "" ? parseFloat(ayuda.dataset.max) : null;
    const excl = ayuda.dataset.exclusiva === "1";
    const num = ayuda.dataset.numeral ? " (ROP " + ayuda.dataset.numeral + ")" : "";
    let msg = "";
    if (Number.isNaN(val) || val <= 0) {
      msg = "La superficie debe ser un número mayor a cero.";
    } else if (minVal !== null && (excl ? val <= minVal : val < minVal)) {
      msg = "La superficie es menor al mínimo permitido: " + (excl ? "mayor a " : "al menos ") + minVal + " ha" + num + ".";
    } else if (maxVal !== null && val > maxVal) {
      msg = "La superficie supera el máximo permitido de " + maxVal + " ha" + num + ".";
    }
    if (msg) {
      inp.classList.add("is-invalid");
      errEl.textContent = msg;
      errEl.style.display = "block";
      return false;
    }
    inp.classList.remove("is-invalid");
    errEl.textContent = "";
    errEl.style.display = "";
    return true;
  }

  document.addEventListener("input", function (evt) {
    if (evt.target && evt.target.name === "superficie_solicitada_ha") {
      validarSuperficieInmediata(evt.target);
    }
  });

  // Grupos prioritarios en chips: «Ninguno» es excluyente (Paso 09)
  document.addEventListener("change", function (evt) {
    const el = evt.target;
    if (!el || !el.matches || !el.matches('input[data-grupo-chip="1"]')) return;
    const contenedor = el.closest('[data-prueba="chips-grupos-prioritarios"]') || document;
    const todos = Array.from(contenedor.querySelectorAll('input[data-grupo-chip="1"]'));
    if (el.value === "ninguno" && el.checked) {
      todos.forEach(function (c) {
        if (c !== el) c.checked = false;
      });
    } else if (el.value !== "ninguno" && el.checked) {
      todos.forEach(function (c) {
        if (c.value === "ninguno") c.checked = false;
      });
    }
  });

  // Selector de colonia o localidad por código postal desde el catálogo local SEPOMEX (A-03, S-1)
  function sincronizarColoniaOtra(form, enfocar) {
    if (!form) return;
    const sel = form.querySelector('select[data-colonia-select="1"]');
    const inp = form.querySelector('input[data-colonia-otra="1"]');
    if (!sel || !inp) return;
    if (sel.value === "__otra__") {
      inp.classList.remove("d-none");
      if (enfocar) {
        try { inp.focus(); } catch (e) {}
      }
    } else {
      inp.value = sel.value || "";
      inp.classList.add("d-none");
    }
  }

  function repoblarColonias(form, colonias, cpCincoDigitos) {
    const sel = form.querySelector('select[data-colonia-select="1"]');
    const inp = form.querySelector('input[data-colonia-otra="1"]');
    if (!sel || !inp) return;
    const previo = String(inp.value || sel.dataset.valorInicial || "").trim();
    const otraElegida = sel.value === "__otra__";
    sel.textContent = "";

    if (cpCincoDigitos && !colonias.length) {
      // CP inexistente en catálogo: aparece solo «Otra (escribir)» y se abre el campo de texto.
      const opOtra = document.createElement("option");
      opOtra.value = "__otra__";
      opOtra.textContent = "Otra (escribir)";
      opOtra.selected = true;
      sel.appendChild(opOtra);
      inp.classList.remove("d-none");
      return;
    }

    const opVacia = document.createElement("option");
    opVacia.value = "";
    opVacia.textContent = colonias.length ? "— Seleccione colonia —" : "— Capture el código postal —";
    sel.appendChild(opVacia);

    let coincidio = false;
    colonias.forEach(function (col) {
      const op = document.createElement("option");
      op.value = col;
      op.textContent = col;
      if (previo && previo === col) {
        op.selected = true;
        coincidio = true;
      }
      sel.appendChild(op);
    });

    const opOtra = document.createElement("option");
    opOtra.value = "__otra__";
    opOtra.textContent = "Otra (escribir)";
    if ((previo && !coincidio) || (otraElegida && !previo)) {
      opOtra.selected = true;
    }
    sel.appendChild(opOtra);
    sincronizarColoniaOtra(form, false);
  }

  // RU-10: el código postal propone el municipio del domicilio. Solo llena el campo vacío o el que llenó antes;
  // lo que escribió la persona no se toca.
  function proponerMunicipio(form, municipio) {
    const inp = form.querySelector('input[name="f502_dom_municipio"]');
    if (!inp || (inp.value.trim() && inp.value !== inp.dataset.propuestoPorCp)) return;
    inp.value = municipio || "";
    inp.dataset.propuestoPorCp = inp.value;
    if (inp.value) inp.classList.remove("is-invalid");
  }

  function cargarColoniasParaCp(inpCp) {
    if (!inpCp) return;
    const form = inpCp.closest("form");
    if (!form) return;
    const sel = form.querySelector('select[data-colonia-select="1"]');
    if (!sel || !sel.dataset.coloniasUrl) return;
    const cp = String(inpCp.value || "").replace(/\D/g, "").slice(0, 5);
    if (cp.length !== 5) {
      if (sel.dataset.cpCargado) {
        delete sel.dataset.cpCargado;
        sel.removeAttribute("aria-busy");
        repoblarColonias(form, [], false);
      }
      return;
    }
    if (sel.dataset.cpCargado === cp) return;
    sel.dataset.cpCargado = cp;
    sel.setAttribute("aria-busy", "true");
    fetch(sel.dataset.coloniasUrl + "?cp=" + encodeURIComponent(cp), {
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then(function (r) { return r.ok ? r.json() : { colonias: [] }; })
      .then(function (data) {
        if (sel.dataset.cpCargado !== cp) return;
        repoblarColonias(form, Array.isArray(data.colonias) ? data.colonias : [], true);
        proponerMunicipio(form, data.municipio);
      })
      .catch(function () {
        if (sel.dataset.cpCargado !== cp) return;
        repoblarColonias(form, [], true);
      })
      .finally(function () {
        if (sel.dataset.cpCargado === cp) sel.removeAttribute("aria-busy");
      });
  }

  document.addEventListener("input", function (evt) {
    if (evt.target && evt.target.name === "f502_dom_cp") {
      cargarColoniasParaCp(evt.target);
    }
  });

  document.addEventListener("change", function (evt) {
    const el = evt.target;
    if (!el) return;
    if (el.name === "f502_dom_cp") {
      cargarColoniasParaCp(el);
    } else if (el.matches && el.matches('select[data-colonia-select="1"]')) {
      const form = el.closest("form");
      if (el.value === "__otra__") {
        const inp = form && form.querySelector('input[data-colonia-otra="1"]');
        if (inp && Array.from(el.options).some(function (o) { return o.value && o.value !== "__otra__" && o.value === inp.value; })) {
          inp.value = "";
        }
      }
      sincronizarColoniaOtra(form, el.value === "__otra__");
    }
  });

  function iniciarColoniasRegistro() {
    const form = document.getElementById("formulario-registro");
    if (!form) return;
    sincronizarColoniaOtra(form, false);
    const inpCp = form.querySelector('input[name="f502_dom_cp"]');
    if (inpCp && /^\d{5}$/.test(String(inpCp.value || "").trim())) {
      const sel = form.querySelector('select[data-colonia-select="1"]');
      if (sel) sel.dataset.cpCargado = String(inpCp.value || "").trim();
    }
  }

  // Campos dependientes (A-06): deshabilita y limpia los campos cuyo campo controlador no tiene el valor requerido.
  function sincronizarCamposDependientes(form) {
    const raiz = form || document.getElementById("formulario-registro");
    if (!raiz) return;
    raiz.querySelectorAll("[data-depende-campo]").forEach(function (el) {
      const nombreCtrl = el.dataset.dependeCampo;
      const valorReq = String(el.dataset.dependeValor || "").trim().toLowerCase();
      const ctrl = raiz.querySelector('[name="' + escaparSelector(nombreCtrl) + '"]');
      let activo = false;
      if (ctrl) {
        if (ctrl.type === "checkbox") {
          activo = String(Boolean(ctrl.checked)) === valorReq;
        } else {
          activo = String(ctrl.value || "").trim().toLowerCase() === valorReq;
        }
      }
      if (activo) {
        if (el.dataset.bloqueadoPorDelegacion !== "1") {
          el.disabled = false;
        }
      } else {
        el.disabled = true;
        if (el.type === "checkbox" || el.type === "radio") {
          el.checked = false;
        } else if (el.value !== "") {
          el.value = "";
        }
        el.classList.remove("is-invalid");
        const panelCurp = el.parentElement && el.parentElement.querySelector('[data-curp-panel="1"]');
        if (panelCurp) panelCurp.textContent = "";
      }
      // Los que solo aplican con una casilla marcada (p. ej. la persona cobeneficiaria de PEG) ni se muestran sin ella.
      const envoltura = el.closest("[data-ocultar-dependiente]");
      if (envoltura) envoltura.hidden = !activo;
    });
  }

  document.addEventListener("change", function (evt) {
    const el = evt.target;
    if (!el || !el.closest || !el.closest("#formulario-registro")) return;
    sincronizarCamposDependientes(el.closest("#formulario-registro"));
  });

  document.addEventListener("DOMContentLoaded", function () {
    actualizarBloqueoDelegacion();
    iniciarColoniasRegistro();
    sincronizarCamposDependientes();
    sincronizarAvisosArchivos();
  });
  document.body.addEventListener("htmx:afterSwap", function () {
    actualizarBloqueoDelegacion();
    iniciarColoniasRegistro();
    sincronizarCamposDependientes();
    sincronizarAvisosArchivos();
  });
  document.body.addEventListener("htmx:afterSettle", function () {
    const aviso = document.querySelector("#formulario-registro [data-enfocar='1']");
    if (aviso) {
      delete aviso.dataset.enfocar;
      aviso.focus({ preventScroll: true });
      // Tras reemplazar el formulario, el navegador ajusta la posición: se centra el aviso después de ese ajuste.
      window.requestAnimationFrame(function () { aviso.scrollIntoView({ block: "center" }); });
    }
    restaurarArchivosGuardados();
    actualizarBloqueoDelegacion();
    iniciarColoniasRegistro();
    sincronizarCamposDependientes();
    sincronizarAvisosArchivos();
  });
})();
