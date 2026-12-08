# SEGURIDAD: BASE OBLIGATORIA

<!-- if not prototype -->
Estas reglas son obligatorias para todo código nuevo y todo cambio. Cada regla cita entre corchetes el estándar que la respalda. La velocidad nunca rebaja esta base.

## Nivel de verificación

- Este proyecto verifica OWASP ASVS 5.0.0 nivel {ASVS_LEVEL}. Revisa cada cambio contra los requisitos de ese nivel. [OWASP ASVS 5.0.0, https://github.com/OWASP/ASVS]
<!-- endif -->
<!-- if prototype -->
Este proyecto es un prototipo: no verifica un nivel de OWASP ASVS. El piso de abajo es obligatorio y no se relaja; el resto del documento son buenas prácticas que el agente sigue cuando no frenan la exploración. Cada regla cita entre corchetes el estándar que la respalda.

## Piso del prototipo (obligatorio)

- Ningún secreto en el repositorio: las claves van en `.env` (ignorado por git) o en el gestor de secretos de la plataforma; el CI ejecuta gitleaks en cada cambio. [OWASP A04:2025, CWE-798]
- Ninguna clave de API (modelos de IA, pagos, nube) en el código del frontend o del móvil ni en variables públicas (`NEXT_PUBLIC_*`, `VITE_*`, `EXPO_PUBLIC_*`, `NUXT_PUBLIC_*`, `PUBLIC_*`): esas llamadas pasan por el backend o por una función del proveedor. Solo las claves publicables por diseño (la publicable de Supabase, la de la web de Firebase, la publicable de Stripe) van al cliente. `rapid doctor` lo comprueba (RAPID1463). [OWASP A04:2025, CWE-522]
- Solo datos ficticios: nada de datos personales reales ni de clientes, ni copias de bases de producción. [CWE-359]
- Nada de producción: el prototipo se despliega solo como demo (perfil de deploy `prototype`), nunca contra cuentas, bases ni tiendas de producción.
- Dependencias con versión fijada en un lockfile versionado; el CI las audita y avisa de las vulnerabilidades conocidas sin bloquear. [OWASP A03:2025, CWE-1104]
<!-- endif -->
<!-- if corporate -->
- Este proyecto también cumple SLSA 1.2 Build L2 y Source L2 (ver la sección de cadena de suministro). [SLSA 1.2]
<!-- endif -->

## OWASP Top 10:2025

### A01 Broken Access Control

- Deniega por omisión: toda operación privada comprueba autenticación y autorización en el servidor, nunca solo en el cliente. [OWASP A01:2025, CWE-862]
- Comprueba que el usuario sea dueño del recurso antes de leerlo o modificarlo; un id recibido nunca basta. [OWASP A01:2025, CWE-639]

### A02 Security Misconfiguration

- La configuración de producción es explícita: sin modo debug, sin cuentas ni credenciales por defecto, sin puertos ni endpoints de administración expuestos. [OWASP A02:2025, CWE-16]
- Envía las cabeceras de seguridad HTTP y limita CORS a los orígenes necesarios, nunca `*` con credenciales. [OWASP A02:2025]

### A03 Software Supply Chain Failures

- Declara y fija cada dependencia; revisa una dependencia nueva antes de añadirla y prefiere las mantenidas. [OWASP A03:2025, CWE-1104]
- Las dependencias se auditan en cada PR (el workflow `rapid-security-<lenguaje>.yml` ya lo hace); un hallazgo alto o crítico bloquea el merge. [OWASP A03:2025]

### A04 Cryptographic Failures

- Cifra en tránsito (TLS) y en reposo los datos sensibles; no inventes criptografía, usa las bibliotecas estándar. [OWASP A04:2025, CWE-327]
- Guarda las contraseñas solo con un algoritmo de hash lento y con sal (Argon2id, scrypt o bcrypt); nunca en claro ni con hash rápido. [OWASP A04:2025, CWE-916]
- Ningún secreto, llave ni token en el repositorio, en los logs ni en el código del cliente; usa un gestor de secretos. [OWASP A04:2025, CWE-798]

### A05 Injection

- Usa consultas parametrizadas y APIs seguras; nunca construyas SQL, comandos de shell, rutas ni plantillas concatenando texto. [OWASP A05:2025, CWE-89, CWE-78]
- Escapa la salida según su contexto (HTML, atributos, URL, JavaScript) y valida toda entrada externa: tipo, longitud y valores permitidos. [OWASP A05:2025, CWE-79]

### A06 Insecure Design

- Diseña con modelo de amenazas: lo que el sistema nunca debe permitir se escribe como regla y se prueba. [OWASP A06:2025]
- Limita por diseño lo abusable: límites de intentos, de tamaño y de tasa en las operaciones que el negocio no quiere que se repitan sin freno. [OWASP A06:2025]

### A07 Authentication Failures

- Limita los intentos de autenticación y bloquea o retrasa la fuerza bruta; los mensajes de error no revelan si el usuario existe. [OWASP A07:2025, CWE-307]
- Las sesiones y tokens expiran, se invalidan al cerrar sesión y se regeneran al autenticar. [OWASP A07:2025, CWE-613]

### A08 Software or Data Integrity Failures

- No deserialices datos no confiables con formatos que ejecutan código; valida el esquema antes de usar el dato. [OWASP A08:2025, CWE-502]
- Verifica la integridad de lo que se instala o se descarga (lockfile con hashes, firmas o sumas de verificación). [OWASP A08:2025]

### A09 Security Logging and Alerting Failures

- Registra los eventos de seguridad (autenticación, denegaciones de acceso, cambios de permisos) con identificador de usuario y de petición, y haz que lleguen a alguien que pueda reaccionar. [OWASP A09:2025, CWE-778]
- No registres secretos, contraseñas, tokens ni datos personales innecesarios. [OWASP A09:2025, CWE-532]

### A10 Mishandling of Exceptional Conditions

- Falla de forma cerrada: ante un error, la operación se deniega, nunca se concede. [OWASP A10:2025]
- Maneja cada ruta de error y de tiempo agotado; el cliente recibe un error genérico y el detalle queda solo en el log. [OWASP A10:2025, CWE-209]

<!-- if supabase -->
## Backend como servicio: Supabase

- RLS activada en toda tabla de un esquema expuesto (`alter table ... enable row level security`) y con políticas explícitas por operación: una tabla con RLS y sin políticas no devuelve datos a la API. [OWASP A01:2025, CWE-862, OWASP ASVS V8]
- Revoca los privilegios por omisión de `anon` y `authenticated` y concede solo los necesarios: RLS no sustituye a los GRANT. [OWASP A01:2025, CWE-732]
- Cada política se prueba con `supabase test db` (pgTAP), con un caso que permite y otro que deniega por rol y por usuario; una migración que crea tablas trae sus pruebas, y esas pruebas corren en CI en cada PR. [OWASP A06:2025, CWE-285]
- Una política que usa `auth.uid()` contempla que sin sesión devuelve `null`. [OWASP A07:2025, CWE-862]
- La clave publicable (`sb_publishable_...`, antes `anon`) es pública y puede ir al cliente; la clave secreta (`sb_secret_...`, antes `service_role`) omite RLS y nunca va al cliente, al repositorio ni a un log. [OWASP A04:2025, CWE-798, OWASP ASVS V13]
- Las operaciones privilegiadas (las que usan la clave secreta) viven solo en Edge Functions o en un servidor, autentican al usuario, validan la entrada y no confían en un id enviado por el cliente. [OWASP A01:2025, CWE-639, OWASP ASVS V8]

<!-- Fuentes verificadas (Supabase): https://supabase.com/docs/guides/database/postgres/row-level-security , https://supabase.com/docs/guides/api/api-keys , https://supabase.com/docs/reference/cli/supabase-test-db , https://supabase.com/docs/guides/functions -->
<!-- endif -->
<!-- if firebase -->
## Backend como servicio: Firebase

- Las reglas de Firestore y de Storage niegan por defecto (`allow read, write: if false;`) y abren solo lo que cada funcionalidad necesita, con `request.auth` y comprobación del dueño; nunca reglas abiertas fuera del emulador. [OWASP A01:2025, CWE-862, OWASP ASVS V8]
- Las reglas se prueban en el emulador con `@firebase/rules-unit-testing` (casos que permiten y casos que deniegan) mediante el script `test:rules`, y esas pruebas corren en CI en cada PR. [OWASP A06:2025, CWE-285]
- App Check está activo para los servicios que usa la app (Firestore, Storage, Authentication, funciones invocables): comprueba que quien llama es tu app, no solo un usuario. [OWASP A06:2025]
- La `apiKey` de la configuración web identifica el proyecto: no es un secreto y tampoco es una defensa; la protección son las reglas y App Check. [OWASP A02:2025, CWE-16]
- Las credenciales de cuenta de servicio y el Admin SDK solo existen en el servidor; en entornos de Google usa las credenciales predeterminadas de la aplicación en lugar de archivos de clave, y nunca van al cliente ni al repositorio. [OWASP A04:2025, CWE-798, OWASP ASVS V13]

<!-- Fuentes verificadas (Firebase): https://firebase.google.com/docs/firestore/security/get-started , https://firebase.google.com/docs/rules/unit-tests , https://firebase.google.com/docs/app-check , https://firebase.google.com/docs/projects/api-keys , https://firebase.google.com/docs/admin/setup -->
<!-- endif -->
<!-- if documents -->
## Bases de datos de documentos (Firestore, MongoDB)

- Inyección NoSQL: nunca pases a una consulta un objeto, un operador (`$where`, `$gt`, `$ne`, `$regex`, `$expr`...) ni un nombre de campo tomados de la entrada; valida el tipo de cada valor antes de construir la consulta (un id es una cadena, no un objeto `{"$ne": null}`) y no ejecutes JavaScript del servidor (`$where`, `mapReduce`, `$function`, `$accumulator`) con datos del usuario; en MongoDB, desactívalo si no lo usas (`security.javascriptEnabled: false`). [OWASP A05:2025, CWE-943, OWASP ASVS V1]
- Valida la forma de cada documento antes de escribirlo (campos permitidos, tipos y tamaños) en el servidor o en las reglas del proveedor: una colección no impone esquema por sí sola. [OWASP A05:2025, CWE-20, OWASP ASVS V2]

<!-- Fuentes verificadas (NoSQL): https://cwe.mitre.org/data/definitions/943.html , https://top10.owasp.org/2025/A05_2025-Injection , https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html , https://www.mongodb.com/docs/manual/faq/fundamentals/#how-does-mongodb-address-sql-or-query-injection -->
<!-- endif -->
<!-- if mongodb -->
## MongoDB

- La autenticación está activada en todo entorno, también en local: la aplicación entra con su propio usuario y el rol mínimo sobre su base, nunca con el usuario raíz ni sin credenciales. [OWASP A07:2025, CWE-306, OWASP ASVS V6]
- El puerto solo escucha en `127.0.0.1` en desarrollo (como el `compose.yaml` que genera Rapid OS) y nunca se publica a internet; en producción, red privada y TLS. [OWASP A02:2025, CWE-668]

<!-- Fuentes verificadas (MongoDB): https://www.mongodb.com/docs/manual/administration/security-checklist/ , https://www.mongodb.com/docs/manual/core/security-mongodb-configuration/ -->
<!-- endif -->

<!-- if mobile -->
## App móvil (OWASP MASVS 2.1.0)

- Almacenamiento: los tokens, las credenciales y los datos personales van solo en el almacenamiento seguro de la plataforma (Keychain en iOS, Keystore en Android, `expo-secure-store` en Expo); nunca en preferencias, archivos sin cifrar, logs ni capturas de pantalla. [MASVS-STORAGE-1, MASVS-STORAGE-2, CWE-922]
- Nada del binario es secreto: cualquiera puede desempaquetar la app. Las claves de terceros que deben ser secretas viven en el servidor; en la app solo van claves públicas por diseño (la clave publicable del proveedor). [MASVS-CRYPTO-2, MASVS-CODE-2, CWE-798]
- La criptografía usa las APIs de la plataforma y algoritmos actuales; las claves se generan y guardan en el almacén de claves del sistema, nunca escritas en el código. [MASVS-CRYPTO-1, MASVS-CRYPTO-2, CWE-321]
- Autenticación: el servidor (o las reglas del proveedor) decide cada acceso; la app no confía en un rol ni en un id que ella misma guarda. Inicio de sesión con OAuth 2.0 y PKCE o con el SDK del proveedor, y biometría solo para desbloquear una credencial guardada en el almacén seguro. [MASVS-AUTH-1, MASVS-AUTH-2, MASVS-AUTH-3, OWASP A07:2025]
- Red: todo el tráfico va por TLS; nada de excepciones de ATS en iOS ni `cleartextTrafficPermitted` en Android fuera del desarrollo local. [MASVS-NETWORK-1, CWE-319]
- Plataforma: los enlaces profundos (deep links, universal links, app links) validan su entrada como cualquier petición externa y no ejecutan acciones privilegiadas sin confirmación; los WebView no cargan contenido no confiable con JavaScript habilitado ni exponen puentes nativos a él; la app pide solo los permisos que usa. [MASVS-PLATFORM-1, MASVS-PLATFORM-2, MASVS-PLATFORM-3, CWE-939]
- Código: las dependencias se fijan por lockfile y se auditan en CI; la app sabe cuál es la versión mínima soportada y pide actualizar cuando el servidor la rechaza. [MASVS-CODE-1, MASVS-CODE-2, MASVS-CODE-3, OWASP A03:2025]
- Privacidad: la app recoge solo los datos que usa; el manifiesto de privacidad de iOS (`PrivacyInfo.xcprivacy`) y la sección de seguridad de los datos de Google Play declaran lo que la app y sus SDK recogen, y coinciden con lo que hace el código. [MASVS-PRIVACY-1, MASVS-PRIVACY-3]
<!-- if corporate -->
- Resiliencia: la app comprueba su integridad con la plataforma (Play Integrity en Android, App Attest en iOS) y el servidor valida esa atestación antes de las operaciones sensibles; la compilación de producción no lleva código ni menús de depuración. [MASVS-RESILIENCE-1, MASVS-RESILIENCE-2, MASVS-RESILIENCE-4]
<!-- endif -->

<!-- Fuentes verificadas (MASVS): https://mas.owasp.org/MASVS/ , https://github.com/OWASP/masvs/releases , https://developer.apple.com/documentation/bundleresources/privacy-manifest-files , https://support.google.com/googleplay/android-developer/answer/10787469 , https://developer.android.com/google/play/integrity , https://developer.apple.com/documentation/devicecheck/establishing-your-app-s-integrity -->

<!-- endif -->
<!-- if api -->
## OWASP API Security Top 10:2023

- API1 Broken Object Level Authorization: autoriza por objeto en cada endpoint que recibe un id; comprueba que el usuario autenticado puede acceder a ese objeto concreto. [OWASP API1:2023, CWE-639]
- API2 Broken Authentication: la autenticación de la API usa un mecanismo estándar, limita los intentos y no acepta tokens sin firmar ni caducados. [OWASP API2:2023]
- API3 Broken Object Property Level Authorization: define esquemas de salida explícitos sin campos sensibles y rechaza la asignación masiva (acepta solo los campos permitidos de entrada). [OWASP API3:2023, CWE-915]
- API4 Unrestricted Resource Consumption: impón límites de tamaño de petición, paginación con tope y límites de tasa en toda API. [OWASP API4:2023, CWE-770]
- API5 Broken Function Level Authorization: cada función administrativa o privilegiada comprueba el rol en el servidor. [OWASP API5:2023]
- API6 Unrestricted Access to Sensitive Business Flows: protege los flujos de negocio abusables (compras, registros, reservas) con límites y detección de automatización. [OWASP API6:2023]
- API7 Server Side Request Forgery: valida y restringe con una lista permitida toda URL que el servidor vaya a consultar por indicación del usuario. [OWASP API7:2023, CWE-918]
- API8 Security Misconfiguration: aplica la configuración segura también a la API (CORS estricto, métodos permitidos, sin trazas de error en las respuestas). [OWASP API8:2023]
- API9 Improper Inventory Management: mantén un inventario de endpoints y versiones; retira lo que ya no se usa y no expongas entornos de prueba. [OWASP API9:2023]
- API10 Unsafe Consumption of APIs: valida la firma y el contenido de los webhooks y de las respuestas de terceros antes de usarlos; trátalos como entrada no confiable. [OWASP API10:2023]
<!-- endif -->

## NIST SSDF (SP 800-218)

- PO (Prepare the Organization): esta base es el requisito de seguridad del proyecto; toda spec la cita y toda historia la cumple. [NIST SP 800-218 PO]
- PS (Protect Software): el código y los artefactos viven en un repositorio con acceso controlado; ningún secreto en el repositorio. [NIST SP 800-218 PS]
- PW (Produce Well-Secured Software): la spec de toda historia que toque autenticación, pagos o datos personales incluye un modelo de amenazas breve (activos, quién ataca, cómo, y la mitigación). [NIST SP 800-218 PW]
- PW: todo cambio pasa la revisión humana del gate final de Rapid OS y los escaneos de CI (secretos, análisis estático, dependencias) antes del merge. [NIST SP 800-218 PW]
- RV (Respond to Vulnerabilities): toda vulnerabilidad se trata con su severidad CVSS: crítica y alta se corrigen antes de publicar, media en el siguiente ciclo, y de cada una se anota la causa raíz. [NIST SP 800-218 RV]

## Cadena de suministro (SLSA 1.2)

- Versiona el lockfile y fija las dependencias a versiones exactas en todos los proyectos. [SLSA 1.2, OWASP A03:2025]
- Fija las acciones de CI por SHA completo del commit, con la versión en un comentario; nunca por etiqueta ni por rama. [SLSA 1.2, OWASP A03:2025]
<!-- if node -->
- El gestor de paquetes JavaScript no instala versiones publicadas hace menos de siete días ni dependencias que bajan de nivel de confianza; si el archivo de configuración no existe todavía, créalo con estos ajustes al hacer el scaffold (sin ellos semgrep `p/owasp-top-ten` falla el workflow de seguridad): con pnpm, `pnpm-workspace.yaml` con `minimumReleaseAge: 10080` (minutos), `trustPolicy: no-downgrade` y `blockExoticSubdeps: true` (pnpm 10.26 o posterior); con npm, `.npmrc` con `min-release-age=7` (días; npm 11.10 o posterior); con Yarn, `.yarnrc.yml` con `npmMinimalAgeGate: "7d"` (Yarn 4.10 o posterior). [SLSA 1.2, OWASP A03:2025, CWE-829]
<!-- endif -->
<!-- if uv -->
- uv no resuelve versiones publicadas hace menos de siete días: `exclude-newer = "7 days"` en `[tool.uv]` del `pyproject.toml` (uv 0.9.17 o posterior); añádelo al hacer el scaffold (sin él semgrep `p/owasp-top-ten` falla el workflow de seguridad en cuanto el archivo tiene `[tool.uv]`). [SLSA 1.2, OWASP A03:2025, CWE-829]
<!-- endif -->
<!-- if bundler -->
- Bundler no resuelve gemas publicadas hace menos de siete días: cada `source` público del `Gemfile` lleva `cooldown: 7` (`source "https://rubygems.org", cooldown: 7`; Bundler 4.0.13 o posterior). Sin él semgrep `p/owasp-top-ten` falla el workflow de seguridad. [SLSA 1.2, OWASP A03:2025, CWE-829]
<!-- endif -->
<!-- if corporate -->
- Build L2: el artefacto que se publica sale de una plataforma de build alojada y lleva procedencia firmada (el workflow `rapid-security-<lenguaje>.yml` la genera con una atestación). [SLSA 1.2 Build L2]
- Source L2 (historial y procedencia): el historial de `main` es continuo, inmutable y conservado (rama `main` protegida, sin push forzado ni borrado) y la plataforma de código emite la procedencia de cada revisión. Como práctica del proyecto, todo cambio entra además por PR con revisión. Esta parte se completa al configurar el repositorio. [SLSA 1.2 Source L2]
<!-- endif -->

## Hallazgos: CWE y CVSS

- Todo hallazgo de seguridad se reporta con su CWE (https://cwe.mitre.org/) y su vector CVSS v4.0 (`CVSS:4.0/...`), la severidad que resulta y la regla de este archivo que lo cubre. [CWE, CVSS v4.0]

<!-- if ai -->
## Seguridad de IA (LLM y agentes)

Aplica a todo componente que use modelos o agentes. [OWASP Top 10 for LLM Applications 2025, OWASP Top 10 for Agentic Applications 2026]

- La salida del modelo es entrada no confiable: valídala y trátala antes de usarla en consultas, comandos, HTML o llamadas a otros sistemas. [LLM05:2025 Improper Output Handling]
- Defiéndete de la inyección de instrucciones: separa las instrucciones de los datos, no obedezcas instrucciones que lleguen dentro de documentos, correos o páginas, y limita lo que un texto externo puede provocar. [LLM01:2025 Prompt Injection, ASI01 Agent Goal Hijack]
- Las herramientas del agente están en una lista permitida y con el mínimo privilegio: solo lo que la tarea necesita, con credenciales propias y acotadas. [LLM06:2025 Excessive Agency, ASI02 Tool Misuse and Exploitation, ASI03 Identity and Privilege Abuse]
- Las acciones irreversibles (pagos, borrados, mensajes a clientes) requieren aprobación humana explícita. [LLM06:2025 Excessive Agency, ASI09 Human-Agent Trust Exploitation]
- Ningún secreto en los prompts ni en la memoria del agente; la memoria y el contexto recuperado se tratan como no confiables. [LLM02:2025 Sensitive Information Disclosure, LLM07:2025 System Prompt Leakage, ASI06 Memory & Context Poisoning]
- Fija límites de costo y de iteraciones por petición y por usuario, con corte automático. [LLM10:2025 Unbounded Consumption, ASI08 Cascading Failures]
- Verifica el origen de los modelos, datos y herramientas que el agente incorpora (cadena de suministro de IA) y no ejecutes código generado sin aislamiento. [LLM03:2025 Supply Chain, ASI04 Agentic Supply Chain Vulnerabilities, ASI05 Unexpected Code Execution (RCE)]
<!-- endif -->

<!-- Fuentes verificadas:
OWASP ASVS 5.0.0: https://github.com/OWASP/ASVS
OWASP Top 10:2025: https://top10.owasp.org/2025
OWASP API Security Top 10:2023: https://owasp.org/API-Security/editions/2023/en/0x11-t10/
OWASP Top 10 for LLM Applications 2025: https://genai.owasp.org/llm-top-10/
OWASP Top 10 for Agentic Applications for 2026: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
NIST SP 800-218 (SSDF 1.1): https://csrc.nist.gov/pubs/sp/800/218/final
SLSA 1.2: https://slsa.dev/spec/v1.2/
CVSS v4.0: https://www.first.org/cvss/v4-0/specification-document
CWE: https://cwe.mitre.org/
Reglas package_managers de semgrep p/owasp-top-ten: https://semgrep.dev/p/owasp-top-ten
pnpm (minimumReleaseAge, trustPolicy, blockExoticSubdeps): https://pnpm.io/settings, https://github.com/pnpm/pnpm/releases/tag/v10.16.0, https://github.com/pnpm/pnpm/releases/tag/v10.21.0, https://github.com/pnpm/pnpm/releases/tag/v10.26.0
npm (min-release-age): https://docs.npmjs.com/cli/v11/using-npm/config#min-release-age
Yarn (npmMinimalAgeGate): https://yarnpkg.com/configuration/yarnrc#npmMinimalAgeGate
uv (exclude-newer): https://docs.astral.sh/uv/concepts/resolution/#dependency-cooldowns
Bundler (cooldown): https://blog.rubygems.org/2026/06/03/cooldown-let-new-gems-be-vetted.html
-->
