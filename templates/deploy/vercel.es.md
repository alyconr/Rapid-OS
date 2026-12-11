# Despliegue en Vercel

Plantilla de partida para `docs/DEPLOYMENT.md`. Rapid OS no despliega: lo haces tú.

## Destino
- **Frontend y funciones**: Vercel sirve el frontend y ejecuta Vercel Functions (una invocación por petición, escala sola y a cero).
- **No es el destino de una API que necesite conexiones WebSocket persistentes o un worker en ejecución continua.** Los límites de las funciones dependen del runtime, plan y Fluid Compute: las funciones Node.js y Python tienen 300 segundos por defecto, con hasta 30 minutos en Pro y Enterprise al habilitar Fluid Compute (las duraciones superiores a 800 segundos están en beta). En general, las solicitudes y respuestas tienen un límite de 4,5 MB; una beta pública opcional permite cuerpos de solicitud de hasta 20 MiB para runtimes compatibles con memoria de 4 GB. Revisa los límites vigentes antes de elegir Vercel para un backend. Ejecuta los servicios persistentes en otra plataforma (aws, azure, render, railway o dokploy) y el frontend en Vercel.

## Configuración y secretos
- Variables de entorno por entorno: Production, Preview y Development (`vercel env pull` las baja a `.env` local).
- Las variables marcadas como secretas son de solo escritura tras guardarlas. Un cambio aplica solo a despliegues nuevos. Nunca en el repositorio.

## Servicios gestionados
Vercel no aloja bases de datos propias en esta guía: se conectan por el Marketplace de integraciones.
| Rol | Opción |
|---|---|
| database (postgresql) | Integraciones del Marketplace (Neon, Supabase, Prisma Postgres, entre otras) |
| database (mongodb) | MongoDB Atlas (Marketplace) |
| cache (redis) | Upstash for Redis o Redis Cloud (Marketplace) |
| mysql, mariadb, queue, stream | Sin servicio gestionado documentado: fuera de Vercel |

## Con Supabase
- La integración de Supabase del Marketplace sincroniza las variables del proyecto con Vercel (entre ellas `NEXT_PUBLIC_SUPABASE_URL` y `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` para el navegador, y `SUPABASE_SECRET_KEY` solo para el servidor); el prefijo del navegador puede cambiarse en el panel de Supabase. Un SPA solo recibe las variables públicas; la clave secreta (`sb_secret_...`) nunca va a una variable expuesta al navegador.
- Las migraciones y las Edge Functions no se despliegan con Vercel: desde CI con la CLI de Supabase (`supabase link --project-ref <id>`, `supabase db push`, `supabase functions deploy`), con `SUPABASE_ACCESS_TOKEN` y `SUPABASE_DB_PASSWORD` como secretos del CI.

## Verificación y reversión
- Revisar el despliegue de Preview antes de promoverlo; comprobar logs tras producción.
- Reversión: Instant Rollback desde el panel (no cambia las variables de entorno); `vercel promote` deshace el rollback.

## Fuentes oficiales
- https://vercel.com/docs/functions
- https://vercel.com/docs/functions/limitations
- https://vercel.com/changelog/vercel-functions-can-now-run-up-to-30-minutes
- https://vercel.com/changelog/vercel-functions-now-support-request-bodies-up-to-20mib
- https://vercel.com/docs/environment-variables
- https://vercel.com/marketplace
- https://vercel.com/marketplace/supabase
- https://supabase.com/docs/guides/functions/deploy
- https://supabase.com/docs/guides/deployment/managing-environments
- https://vercel.com/docs/instant-rollback
