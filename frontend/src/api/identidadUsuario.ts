/**
 * Contrato único de identidad de usuario en las respuestas HTTP.
 * H01: el backend publica el identificador canónico como `id`.
 * No se acepta `id_usuario` como sustituto silencioso en el cliente: una
 * respuesta sin `id` numérico positivo es un contrato inválido.
 */

export function validarIdentidadUsuario<T extends { id?: unknown }>(
  usuario: T,
): T & { id: number } {
  if (
    typeof usuario.id !== "number" ||
    !Number.isSafeInteger(usuario.id) ||
    usuario.id < 1
  ) {
    throw new Error(
      "Contrato de identidad inválido: la respuesta de usuario no incluye un 'id' numérico positivo.",
    );
  }
  return usuario as T & { id: number };
}

export function validarListaIdentidades<T extends { id?: unknown }>(
  usuarios: T[],
): Array<T & { id: number }> {
  return usuarios.map((usuario) => validarIdentidadUsuario(usuario));
}
