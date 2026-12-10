// B-09 (W-51): en el dictamen jurídico, «Vigente hasta» y la fecha del documento solo se muestran con constancia de
// posesión, usufructo o arrendamiento; la superficie avisa si ampara menos que el polígono vigente.
(function () {
  "use strict";
  document.querySelectorAll(".revision-propiedad").forEach(function (caja) {
    var tipos = (caja.dataset.tiposVigencia || "").split(",").filter(Boolean);
    var tipo = caja.querySelector("select[name=tipo_documento]");
    function vigencia() {
      var con = tipo && tipos.indexOf(tipo.value) !== -1;
      caja.querySelectorAll("[data-solo-vigencia]").forEach(function (b) { b.hidden = !con; });
    }
    if (tipo) tipo.addEventListener("change", vigencia);
    vigencia();
    var sup = caja.querySelector("input[name=superficie_documento_ha]");
    var aviso = caja.querySelector("[data-aviso-superficie]");
    function revisar() {
      if (!sup || !aviso) return;
      var minimo = parseFloat(aviso.dataset.avisoSuperficie);
      var valor = parseFloat(sup.value);
      aviso.hidden = !(minimo > 0 && valor >= 0 && valor + 0.0001 < minimo);
    }
    if (sup) sup.addEventListener("input", revisar);
    revisar();
  });
})();
