# FASE 2B — Sesión por pestaña con token sólo en memoria

**Estado:** entrega para auditoría independiente. **No se declara “luz verde”.**
**Rama:** `fase2b-sesion` (creada desde `fase2-sesion`, HEAD `3303865`).
**Commits de la entrega:**
- `636756b` Fase 2B backend
- `05a76a5` Fase 2B frontend
- commit de documentación de este archivo (posterior a los dos anteriores)

**Alcance:** reemplazar el contrato de Fase 2 (cookie de refresh, revocación al
login y canal entre pestañas) por sesión por pestaña con access token sólo en
memoria.

---

## 1. Contrato implementado

### Backend

- `POST /api/auth/login`
  - Autentica y crea una sesión nueva.
  - No emite cookie de refresh; sólo borra la cookie heredada
    `refresh_token` (`Path=/api/auth`).
  - No revoca ninguna sesión anterior, ni del mismo usuario ni de otro.
  - Se mantiene el mismo esquema de respuesta `TokenResponse`.
- `POST /api/auth/renovar`
  - Exige `X-LIS-Client: web` y `Authorization: Bearer` vigente.
  - Usa `require_auth`: firma, `exp`, sesión viva, usuario activo y
    correspondencia `sub`/`sid`.
  - Conserva el mismo `sub` y `sid`; emite `iat`/`exp` nuevos.
  - No emite, modifica ni borra cookies.
  - No registra actividad humana; la inactividad sólo avanza por heartbeat.
- `POST /api/auth/heartbeat`
  - Se mantiene sin cambios de contrato; el frontend lo envía con Bearer.
- `POST /api/auth/logout`
  - Revoca únicamente la sesión identificada por el Bearer.
  - Es idempotente: sin Bearer, Bearer inválido, vencido o ya revocado
    responde `204`.
  - Borra la cookie heredada.
- `GET /api/auth/me`
  - Se mantiene, aunque el arranque del frontend ya no lo consume.
- `Cache-Control: no-store`
  - En respuestas `200` y en errores de `/api/auth/login`,
    `/api/auth/renovar`, `/api/auth/logout` y `/api/auth/me`, mediante
    `app/core/errors.py`; no hay middleware global.
- `/api/auth/refresh`, `decode_access_token_para_refresco`,
  `SesionIdentidadDistintaError` y `decodificar_token_acceso_para_refresco`
  fueron retirados tras verificar 0 usos reales.

### Frontend

- El access token y la identidad viven sólo en variables de módulo en memoria.
- Cero uso de `localStorage`, `sessionStorage`, `document.cookie`, IndexedDB o
  cualquier persistencia de token/usuario.
- El arranque siempre muestra `/login`; no hay `refresh` ni `/me` iniciales.
- Cualquier `401` de una petición autenticada cierra la sesión local, sin
  reintentos, y muestra el aviso **“Sesión cerrada o expirada.”**
- La renovación se programa al ~50 % de `expires_in`
  (`frontend/src/api/renovacionSesion.ts`), con captura de generación y
  descarte si la generación cambió.
- El heartbeat usa el Bearer en memoria, es abortable con `AbortController` y
  descarta respuestas de una generación anterior.
- El logout limpia el estado y permite la navegación de inmediato; envía
  `/logout` en segundo plano con el Bearer capturado y timeout de 5 s.
- `LoginPage` muestra siempre el formulario vacío. Si ya hay usuario en
  memoria dentro de la SPA, redirige al panel. No anuncia una “sesión activa”
  ni ofrece cerrarla desde el login.
- Se eliminó el código muerto de Fase 2: `evaluarRefresco.ts`,
  `canalSesion.ts`, `refreshApi`, `getMeApi` y
  `cancelarRefrescoEnCurso`. Se conserva `generacionSesion.ts`.

---

## 2. Archivos tocados

### Backend

| Archivo | Cambio |
|---|---|
| `backend/app/api/auth.py` | Login sin cookie ni revocación; `/renovar`; logout por Bearer; borrado de cookie heredada; `no-store` en endpoints. |
| `backend/app/api/deps.py` | Sólo se añadió `/api/auth/renovar` a la whitelist de cambio de password. **El resto del diff preexistente del árbol no forma parte de este commit.** |
| `backend/app/core/errors.py` | `no-store` en errores de las cuatro rutas de sesión; retiro de `SesionIdentidadDistintaError`. |
| `backend/app/core/security.py` | Retiro de `decode_access_token_para_refresco` y su alias. **No se modificó `decode_access_token`; su diff residual preexistente se conserva y no forma parte de este commit.** |
| `backend/tests/test_login.py` | Test 5 adaptado: sin cookie emitida y con borrado de la heredada. |
| `backend/tests/test_sesion.py` | Tests 14, T5-02c, T5-02d y T5-08 adaptados de `/refresh` a `/renovar`. |
| `backend/tests/test_sesion_aislamiento.py` | Reescrito al contrato 2B (mapa en §4). |
| `backend/tests/test_sesion_por_pestana.py` | Nuevo: P1–P9. |

### Frontend

| Archivo | Cambio |
|---|---|
| `frontend/src/api/client.ts` | Sin refresh ni reintentos; descarte por generación/identidad; 401 cierra local; `X-LIS-Client: web` en renovar/logout. |
| `frontend/src/api/auth.ts` | `renovarApi`; login/logout en memoria; logout best-effort con timeout; heartbeat con `AbortSignal`; retiro de `refreshApi` y `getMeApi`. |
| `frontend/src/api/renovacionSesion.ts` | Nuevo: cálculo puro del retraso de renovación (~50 %, mínimo 1 s). |
| `frontend/src/api/generacionSesion.ts` | Comentario actualizado; se conserva la API de generación. |
| `frontend/src/features/auth/AuthProvider.tsx` | Arranque sin restauración; renovación programada; heartbeat abortable; cierre local con mensaje; logout inmediato y best-effort. |
| `frontend/src/features/auth/LoginPage.tsx` | Formulario siempre vacío; sin aviso de sesión activa; redirección al panel si hay usuario en memoria. |
| `frontend/src/api/evaluarRefresco.ts` | Eliminado. |
| `frontend/src/features/auth/canalSesion.ts` | Eliminado. |
| `frontend/tests/sesionPorPestana.test.mjs` | Nuevo: Q1–Q4. |

### Archivos deliberadamente NO tocados

`calculation/`, `catalog/`, `db/init/`, `reports/`, `alembic/versions/`,
`backups/`, `.env*`, `docker-compose*.yml` y la base de datos activa. No hay
migración ni cambio de esquema.

---

## 3. Desviaciones y observaciones para el auditor

1. **`decode_access_token` no valida `typ` ni exige `iat`.** El contrato de
   Fase 2B prohíbe modificar el decodificador existente. Por eso las pruebas
   nuevas no exigen rechazar un token firmado con `typ` distinto o sin `iat`;
   sí exigen rechazar firma ajena, `sub` inválido, `sid`/`sub` ausentes y `exp`
   vencido. Es una limitación preexistente, no introducida por esta fase.
2. **`refresh_hash` residual.** El login sigue generando un hash opaco para
   satisfacer la columna existente, pero el token no se emite, no se guarda en
   el navegador y no autentica nada. No se cambió el esquema.
3. **Login conserva la cabecera `X-LIS-Client` fuera del contrato 2B.** El
   frontend no la envía en login; el backend no la exige en login. Se mantuvo
   el comportamiento previo para no ampliar el alcance.
4. **Logout exige `X-LIS-Client: web`.** Sin esa cabecera responde
   `400 VALIDACION`, igual que antes. Con cabecera y cualquier estado de
   Bearer responde `204` y borra la cookie heredada.
5. **Cambios ajenos preexistentes.** El árbol de trabajo ya contenía decenas
   de cambios ajenos. En `backend/app/api/deps.py` y
   `backend/app/core/security.py` hay hunks preexistentes que se conservan en
   el árbol pero **no** se incluyen en los commits de esta fase. Los commits se
   hicieron con hunks explícitos, no con `git add .`.

---

## 4. Mapa de pruebas

### Backend: `test_sesion_aislamiento.py`

| Fase 2 (antes) | Fase 2B (después) | Justificación |
|---|---|---|
| `test_t10_login_reemplaza_sesion_previa_y_emite_sid_nuevo` | `test_t10_login_no_revoca_sesion_previa_y_emite_sid_nuevo` | S1 prohíbe revocar; se comprueba que ambas sesiones siguen vivas y con `sid` distinto. |
| `test_t11_refresh_acepta_bearer_vencido_de_la_misma_sesion` | `test_t11_renovar_rechaza_bearer_vencido` | S2 exige Bearer vigente; ya no se ignora `exp`. |
| `test_t12_refresh_con_identidades_distintas_responde_409_sin_filtrar` | `test_t12_renovar_no_usa_cookie_y_conserva_sub_sid` | Ya no existe identidad de cookie; renovar sólo mira el Bearer. |
| `test_t13_refresh_sin_bearer_adopta_la_identidad_de_la_cookie` | `test_t12_renovar_no_usa_cookie_y_conserva_sub_sid` | Se fusiona en T12: sin Bearer no hay renovación y la cookie heredada no autentica. |
| `test_t14_refresh_con_cookie_ausente_invalida_o_revocada_responde_401` | `test_t14_renovar_sesion_revocada_o_inexistente` | La sesión se identifica por el `sid` del Bearer, no por cookie. |
| `test_t15_refresh_con_bearer_invalido_responde_401` | `test_t15_renovar_bearer_invalido` | Mismo riesgo, endpoint nuevo: firma, `sub`, `sid` y claims obligatorios. |
| `test_t16_logout_coincidente_revoca_sesion_y_borra_cookie` | `test_t16_logout_por_bearer_revoca_y_borra_cookie_heredada` | Logout por Bearer; la cookie sólo se borra. |
| `test_t17_logout_con_bearer_distinto_revoca_solo_esa_sesion` | `test_t17_logout_solo_revoca_la_sesion_del_bearer` | Se mantiene el aislamiento entre sesiones. |
| `test_t18_logout_idempotente_y_sin_500` | `test_t18_logout_idempotente_y_sin_500` | Se conserva y se amplía con Bearer vencido e inválido. |
| `test_t19_cache_control_no_store_solo_en_rutas_de_autenticacion` | `test_t19_cache_control_no_store` | Se sustituye `/refresh` por `/renovar`. |

No se debilitó ninguna comprobación de seguridad: las pruebas de cookie se
sustituyen por pruebas equivalentes de Bearer/sesión, y P3–P9 añaden
cobertura del contrato 2B.

### Backend: `test_sesion.py`

| Antes | Después |
|---|---|
| `test_14_refresh_comportamiento_cabecera_y_sesion` | `test_14_renovar_cabecera_sesion_y_expiracion` |
| `test_t5_02c_refresh_no_actualiza_actividad` | `test_t5_02c_renovar_no_actualiza_actividad` |
| `test_t5_02d_access_expirado_se_renueva_mientras_sesion_vigente` | `test_t5_02d_renovar_emite_token_nuevo_y_rechaza_access_vencido` |
| `test_t5_08_login_refresh_devuelven_config_y_heartbeat_segundos_restantes` | `test_t5_08_login_renovar_devuelven_config_y_heartbeat_segundos_restantes` |

### Frontend

| Archivo antes | Tests | Destino |
|---|---|---|
| `evaluarRefresco.test.mjs` | 7 | Eliminado con `evaluarRefresco.ts`. La frescura de respuestas queda cubierta por Q2 y Q3. |
| `canalSesion.test.mjs` | 4 | Eliminado con `canalSesion.ts`; el canal entre pestañas ya no forma parte del contrato 2B. |
| `clientIdentidadSesion.test.mjs` (untracked) | 2 | Sustituido por Q1 (401 sin reintento) y Q2 (descarte por generación). |
| `authGeneracionSesion.test.mjs` (untracked) | 2 | Sustituido por Q3 (renovación y latido) y Q4 (logout con Bearer capturado). |
| `sesionPorPestana.test.mjs` (nuevo) | 4 | Q1–Q4. |

---

## 5. Resultados reales

### Línea base Fase 2B (antes de editar)

- Backend, suite completa: `Ran 348 tests in 133.397s` → `OK`.
- Frontend: `# tests 51`, `# pass 51`, `# fail 0`.

### Resultado final

- Backend, suite completa: `Ran 355 tests in 138.271s` → `OK`
  (salida real en `/tmp/lis_fase2b_backend_full.log`).
  - Mapa de esta fase: −1 prueba en `test_sesion_aislamiento.py` (10 → 9) y
    +9 en `test_sesion_por_pestana.py` = +8.
  - La línea base registrada fue 348 y el resultado final es 355 (+7). La
    diferencia de una prueba se explica por los cambios ajenos concurrentes
    del árbol compartido (que también modifican el número de pruebas de otros
    archivos); no procede de esta fase.
- Frontend `node --test tests/*.test.mjs`: `# tests 40`, `# pass 40`,
  `# fail 0`.
- Frontend `npm run build`: `tsc -b && vite build` → `✓ built in 2.04s`.
- Grep de almacenamiento prohibido en `frontend/src`:
  `localStorage`, `sessionStorage`, `document.cookie`, `indexedDB` →
  **0 coincidencias**.
- `npx tsc --noEmit`: sin salida (sin errores).

### Comandos ejecutados

```sh
# Entorno aislado de test
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml up -d db_test
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm --build bootstrap_test
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests

# Frontend
cd frontend
node --test tests/*.test.mjs
npx tsc --noEmit
npm run build

# Prohibición de persistencia
cd frontend
grep -rn "localStorage\|sessionStorage\|document\.cookie\|indexedDB" src
```

---

## 6. Lo NO probado

- Navegador real, dos pestañas reales, `BroadcastChannel`, restauración de
  pestaña, suspensión del equipo y comportamiento de autocompletado.
- El timeout de 5 s del logout no se midió en tiempo real; la prueba Q4
  verifica que la señal existe y que el fallo no se propaga.
- Renovación con reloj real durante 5–10 minutos; el cálculo del 50 % se probó
  como función pura.
- Interacción real con proxies/Caddy, HTTPS, `Secure`/`SameSite` y cookies
  heredadas en navegadores concretos.
- Concurrencia PostgreSQL de dos logins simultáneos, dos logout cruzados o
  renovación simultánea en varias pestañas.
- Pruebas de carga, latencia, accesibilidad y regresión visual.
- Migración/esquema: no aplica; no se creó ninguna migración.

---

## 7. Instrucción de revisión

Revisar en este orden:

1. `backend/app/api/auth.py`, `backend/app/api/deps.py` (sólo whitelist),
   `backend/app/core/errors.py`.
2. `backend/tests/test_sesion_por_pestana.py` y el mapa de
   `backend/tests/test_sesion_aislamiento.py`.
3. `frontend/src/api/client.ts`, `frontend/src/api/auth.ts`,
   `frontend/src/features/auth/AuthProvider.tsx` y
   `frontend/src/features/auth/LoginPage.tsx`.
4. `frontend/tests/sesionPorPestana.test.mjs`.
5. Confirmar que el árbol conserva los cambios ajenos y que los commits no
   los incluyen.

Esta entrega no afirma que el sistema esté listo para producción; sólo
presenta el contrato 2B implementado y los resultados reproducibles.
