# ARQUITECTURA: MONOLITO POR CAPAS

Este proyecto es un prototipo y arranca con un monolito por capas: las capas del stack aparecen una sola vez, sin módulos. Rapid OS lo comprueba con `rapid arch check`, pero durante el prototipo solo avisa y nunca bloquea.

Las responsabilidades son las mismas en todos los lenguajes: **entrada** (HTTP, eventos), **aplicación** (casos de uso), **dominio** (reglas sin framework) e **infraestructura** (persistencia y adaptadores). Lo que cambia es el nombre de la carpeta o del paquete; está en «Estructura por stack», más abajo.

## Capas

- entrada: HTTP, eventos y esquemas de entrada y salida;
- aplicación: casos de uso;
- dominio: entidades, reglas e invariantes. Sin framework web ni ORM;
- infraestructura: repositorios, ORM y adaptadores de sistemas externos.

## Dirección de dependencias

- entrada -> aplicación -> dominio.
- infraestructura -> aplicación y dominio.
- El dominio no importa nada de las otras capas ni librerías de framework web, ORM o clientes externos.

## shared/

- `shared/` es un núcleo mínimo: configuración, sesión de base de datos y errores base.
- `shared/` no importa ninguna capa.

## En un prototipo

- La lógica va en el dominio y el framework en la entrada y la infraestructura: así el prototipo se puede graduar sin reescribirlo.
- Si una capa estorba para probar la hipótesis, sáltala y anótalo con `rapid note debt "..."`. Si rompes una dirección de dependencias, anota por qué con `rapid note decision "..."`.

## Por qué esta forma

- Un prototipo necesita avanzar rápido: separar por capas cuesta poco y evita mezclar el framework con las reglas.
- Los módulos por capacidad de negocio llegan después: cuando el prototipo se gradúa a `mvp`, Rapid OS propone migrar a un monolito modular con `rapid setup set architecture-style modular` y un run de `/rapid-refactor`.

## Estructura por stack

## Verificación

- Ejecuta `rapid arch check` antes de dar un paso por terminado y anota lo que no cumpla.
- La regla en forma de máquina está en `.rapid-os/standards/architecture.json`. Nunca la edites para que un check pase: cambia el código o pide a la persona que cambie la regla.
