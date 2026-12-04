/**
 * Ordena respuestas asíncronas de captura sin conocer React ni el transporte.
 * Cada inicio invalida solicitudes anteriores; una edición local o un guardado
 * puede invalidarlas explícitamente antes de que exista otra petición.
 */
export class ControlUltimaRespuesta {
  private revision = 0;

  iniciar(): number {
    this.revision += 1;
    return this.revision;
  }

  invalidar(): void {
    this.revision += 1;
  }

  esVigente(revision: number): boolean {
    return revision === this.revision;
  }
}
