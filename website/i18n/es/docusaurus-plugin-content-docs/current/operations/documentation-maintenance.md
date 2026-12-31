# Guía de Mantenimiento y Operación Continua de Documentación

Este documento establece las directrices operativas para mantener la salud técnica, la seguridad, la precisión del contenido y la vigencia del portal de documentación de **Rapid OS**.

---

## 1. Cadencia y Tareas de Mantenimiento

### Mensual: Auditoría de Enlaces y Dependencias

1. **Actualización de Dependencias de Node.js:**
   - Revisar vulnerabilidades con `npm audit`:
     ```bash
     cd website
     npm audit
     ```
   - Actualizar paquetes menores/patches respetando las versiones fijadas de Docusaurus:
     ```bash
     npm update
     ```
2. **Validación de Enlaces Rotos:**
   - La configuración de Docusaurus (`onBrokenLinks: 'throw'`) bloquea enlaces internos rotos en cada compilación.
   - En auditorías periódicas, auditar enlaces externos hacia repositorios y herramientas de coding harnesses.

### Trimestral: Auditoría SEO y Metadatos

1. Verificar que los tags de Open Graph y Twitter Cards renderizan adecuadamente en herramientas de vista previa (e.g., opengraph.xyz).
2. Inspeccionar `sitemap.xml` para garantizar que todas las páginas nuevas del portal están indexadas.
3. Verificar compatibilidad con lectores de pantalla y directrices de accesibilidad web (WCAG 2.1 AA) mediante auditorías Lighthouse.

---

## 2. Documentación y versiones

El portal sigue la evolución del producto. Consulta las [notas de la versión v3.18.0](../release-v3.18.0.md) para conocer la versión publicada de la CLI. La rama `main` también puede incluir cambios registrados en `[Unreleased]` en el historial del repositorio.

- Abre un pull request hacia `main`. El flujo de documentación valida los cambios de `docs/` y `website/` en los pull requests y en los envíos a `main`.
- Cuando se publica una versión estable en GitHub, se activa el despliegue de Pages desde `main`. El equipo de mantenimiento también puede activar el flujo manualmente en `main` para publicar entre versiones. Un merge por sí solo deja intacto el sitio publicado. Consulta la [guía de despliegue](documentation-deployment.md).
- El portal ofrece un único conjunto de documentos en inglés y español. Para consultar el comportamiento histórico, revisa las notas de cada versión y el código etiquetado. Si en el futuro se incorporan copias por versión, deberán proceder de versiones verificadas y preservar el registro histórico.

---

## 3. Política de Contribución y Revisión

- Actualiza el contenido en inglés en `docs/` y los archivos correspondientes en español en `website/i18n/es/docusaurus-plugin-content-docs/current/`. Está prohibido duplicar o editar directamente en `website/build/` o crear carpetas paralelas en `website/docs/`.
- **Verificación Automatizada Requerida:** Todo PR que afecte la documentación debe pasar sin advertencias ni errores:
  - `npm ci`
  - `npm run typecheck`
  - `npm run build`
  - Pruebas Python de documentación (`tests/test_documentation_labs.py`, `tests/test_documentation_deployment.py`).

---

## 4. Directorio `site/` eliminado

El repositorio conservaba un `site/` con la plantilla por defecto de Docusaurus (`README.md`, `blog/`, `debug_rapid_config.py`, `docusaurus.config.ts`…). Ningún workflow, test, configuración de empaquetado ni documento lo usaba: el portal se construye y se publica **solo** desde `website/` (con `docs.path = '../docs'`). Se eliminó para que no haya dos proyectos Docusaurus. Si necesitas la plantilla, consulta el historial de git; no recrees `site/`: cualquier cambio documental va en `docs/` y la navegación en `website/sidebars.ts`.
