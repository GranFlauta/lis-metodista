import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import ts from "typescript";

const fuente = readFileSync(new URL("../src/features/ordenes/presentacionNuevaOrden.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(fuente, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2020 },
});
const modulo = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

const estudio = (codigo, extra = {}) => ({ codigo, nombre: codigo, categoria: "", seleccion_parcial: false, ...extra });

test("ordena los estudios como la pantalla de referencia y conserva los restantes al final", () => {
  const ordenReferencia = [
    "HEMOGRAMA",
    "COAGULOGRAMA",
    "QUIMICA_SANGUINEA",
    "ELECTROLITOS",
    "PERFIL_LIPIDICO",
    "HEPATOGRAMA",
    "PROTEINOGRAMA",
    "EGO",
    "PERFIL_CARDIACO",
    "PERFIL_PANCREATICO",
    "PARASITOLOGIA",
    "CURVA_TOLERANCIA",
    "SEROLOGIA",
    "INMUNOSEROLOGIA",
  ];
  const estudios = [
    ...ordenReferencia.slice().reverse().map((codigo) => estudio(codigo)),
    estudio("ESTUDIO_NUEVO"),
  ];

  assert.deepEqual(
    modulo.ordenarEstudiosNuevaOrden(estudios).map((item) => item.codigo),
    [...ordenReferencia, "ESTUDIO_NUEVO"],
  );
});

test("el ticker reproduce las descripciones y el orden de la referencia", () => {
  assert.equal(
    modulo.textoTickerEstudio(estudio("HEMOGRAMA")),
    "Glóbulos Blancos • Hematocrito • Glóbulos Rojos • Hemoglobina • V.E.S. • Plaquetas",
  );
  assert.equal(
    modulo.textoTickerEstudio(estudio("INMUNOSEROLOGIA")),
    "Hepatitis A • Hepatitis B • Hepatitis C • HCG • VIH • SARS COV2",
  );
});

test("los estudios futuros sin ticker mantienen una descripción desde el catálogo", () => {
  assert.equal(modulo.textoTickerEstudio(estudio("ESTUDIO_NUEVO", {
    parametros: [{ codigo: "CAMPO", nombre: "Campo del catálogo" }],
  })), "Campo del catálogo");
});
