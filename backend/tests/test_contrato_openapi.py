"""Control reproducible del DTO TypeScript generado desde OpenAPI."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from app.core.config import docs_enabled_for_mode


CONTEXTO = Path(__file__).resolve().parents[1]
RAIZ = CONTEXTO if (CONTEXTO / "scripts").is_dir() else CONTEXTO.parent
SCRIPT = RAIZ / "scripts/generar_tipos_captura.py"
TIPOS = RAIZ / "frontend/src/api/generated/captura.ts"


class TestContratoOpenAPI(unittest.TestCase):
    def test_docs_requieren_habilitacion_explicita_segun_d35_01(self) -> None:
        for produccion in (False, True):
            for habilitada in (False, True):
                with self.subTest(produccion=produccion, habilitada=habilitada):
                    self.assertEqual(docs_enabled_for_mode(habilitada, produccion), habilitada)

    def ejecutar_check(self, destino: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python", str(SCRIPT), "--check", "--output", str(destino)],
            cwd=RAIZ,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_tipos_captura_versionados_coinciden_con_openapi(self) -> None:
        resultado = self.ejecutar_check(TIPOS)
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)

    def test_check_detecta_archivo_desactualizado(self) -> None:
        with tempfile.TemporaryDirectory() as directorio:
            destino = Path(directorio) / "captura.ts"
            destino.write_text(TIPOS.read_text(encoding="utf-8") + "\n// divergencia ficticia\n", encoding="utf-8")
            resultado = self.ejecutar_check(destino)
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("desactualizado", resultado.stderr)


if __name__ == "__main__":
    unittest.main()
