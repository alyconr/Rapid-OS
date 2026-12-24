# Laboratorios prácticos de RAPID OS

La mayoría de los laboratorios usa un proyecto pequeño en Python sin dependencias. El de escritorio requiere herramientas nativas. Sigue estos pasos para los laboratorios con proyecto inicial.

1. **Prepara el ejemplo**: copias la carpeta `starter` y haces un commit.
2. **`/rapid-init`** en tu agente: acepta lo que propone.
3. Pide el trabajo con un shortcut (`/rapid-<modo>`): el agente lo hace.
4. **`rapid approve`** en tu terminal cuando el agente te lo pida, y `/rapid-next` para cerrar.

No necesitas aprender ningún otro comando. Si aún no tienes los shortcuts, una sola vez: `rapid shortcuts install --global --harness claude` (cambia `claude` por tu agente). Detalle en la [guía de shortcuts](../guides/shortcuts.md).

¿No sabes por dónde empezar? La [ruta de adopción](../getting-started/next-steps.md) ordena estos laboratorios para un primer día, una primera semana en tu propio repositorio y la adopción en un equipo.

---

## Aprende los modos

**¿Usas Pi?** [Verifica un cambio en dos terminales](./pi-lab.md). El laboratorio prepara su propio proyecto. Elige reservas o precios, inspecciona las evidencias y repasa el cambio con Comprehend.

Un laboratorio por modo de ingeniería. Empieza por Feature.

| Laboratorio | Shortcut | Qué practicas |
|---|---|---|
| [1. Feature](feature-lab.md) | `/rapid-feature` | Añadir una funcionalidad con criterios de aceptación y tests. Empieza aquí. |
| [2. Bugfix](bugfix-lab.md) | `/rapid-bugfix` | Reproducir el bug con un test en rojo antes de corregirlo. |
| [3. Refactor](refactor-lab.md) | `/rapid-refactor` | Cambiar la estructura sin que bajen los tests que pasan. |
| [4. Hardening](hardening-lab.md) | `/rapid-hardening` | Endurecer seguridad en una copia aislada del repositorio, con revisión humana. |
| [5. Research](research-lab.md) | `/rapid-research` | Un spike que compara opciones y deja los hallazgos registrados. |

## Mira los dolores que resuelve

Cuatro laboratorios construidos alrededor de un dolor. Cada uno tiene puntos de control: la salida exacta y los códigos `RAPID` que deberías ver.

| Laboratorio | Shortcuts | El dolor que muestra |
|---|---|---|
| [Atrapa al agente](catch-the-agent-lab.md) | `/rapid-feature` | Un agente dice "hecho" con tests huecos o debilitados, o se aprueba a sí mismo. Tú haces de ese agente y ves cómo se rechaza cada atajo. |
| [Proyecto existente](existing-project-lab.md) | `/rapid-init`, `/rapid-bugfix` | Adoptar una herramienta en un repositorio real sin tocar su código, y corregir un bug reportado con un test que lo reproduce. |
| [De prototipo a MVP](prototype-lab.md) | `/rapid-explore` | Prototipos que no dejan registro y llegan a producción con deuda sin escribir. Explora, lleva un diario, escribe la demo y gradúa. |
| [TDD selectivo](adaptive-tdd-lab.md) | `/rapid-explore` | Observar pruebas durante una exploración. |
| [Escritorio](desktop-lab.md) | `/rapid-init`, `/rapid-feature` | Construir una ventana, probar una regla y preparar un paquete nativo. |
| [Prepara un despliegue](deploy-lab.md) | `/rapid-deploy` | Un agente que despliega con tus claves, o escribe un pipeline con secretos de larga duración. El plan se acuerda y los archivos se verifican; no se despliega nada. |

Los [ejemplos](https://github.com/alyconr/Rapid-OS/tree/v3.18.0/examples) también se instalan en `~/.rapid-os/examples/` con el instalador oficial. Los laboratorios clásicos incluyen `starter/` y `solution/`. El de TDD selectivo usa un prototipo y el de escritorio ofrece tres aplicaciones en `examples/desktop/`. Para disponer de todos los ejemplos, actualiza a `v3.18.0`.

---

## Qué hace Rapid OS y qué hace tu agente

- **Tu agente** edita el código, ejecuta los tests y redacta la spec.
- **Rapid OS** fija las reglas del run (tareas, gates, tests obligatorios), registra la evidencia de lo que se ejecutó y da un veredicto. Nunca aprueba por ti: los gates humanos los apruebas tú en tu terminal.

---

## Modo avanzado

Los laboratorios no usan los comandos v3. Si necesitas hacer el trabajo a mano (para CI, auditoría o para entender qué registra Rapid OS en cada paso), sigue el [recorrido manual (Bajo el capó)](first-governed-project.md), en la sección **Referencia y modo avanzado**.

Si algo falla, revisa la [guía de problemas en los laboratorios](../troubleshooting/tutorials.md).
