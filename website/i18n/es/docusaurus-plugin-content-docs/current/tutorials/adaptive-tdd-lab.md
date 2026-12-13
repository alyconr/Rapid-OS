# TDD selectivo en un prototipo

Usa un repositorio Git inicializado como [prototipo](../guides/prototype.md). Pide a `/rapid-explore` una vista previa de una reserva de inventario. Espera la recomendación de una línea y confirma `tdd`. Si prefieres hacer el ejercicio desde la terminal, ejecuta

```bash
rapid explore start "reserve 3 of 12 leaves 9" --testing tdd
rapid explore status --json
rapid next --json
```

1. Deduce el resultado 9 de la hipótesis. Crea `test_stock.py` con una comprobación de `available(12, 3) == 9`. Ejecuta la prueba y revisa la causa del fallo. Implementa la regla mínima en `stock.py` y vuelve a probar. Prueba después una reserva inválida.
2. Revisa `rapid next --json`. Busca `test_stock.py` en `action.observed_test_files`. Retira temporalmente esa prueba nueva del ejercicio. Con código modificado aparece `code_without_tests`. Restaura la prueba. La falta de comando de pruebas tiene su propio aviso. Ninguno bloquea la sesión.
3. Registra `rapid note learning "La vista previa deja 9 unidades"`. Ejecuta `rapid explore end --outcome validated` y `rapid prototype summary`. Compara `DEMO.md` con lo que ejecutaste. Los archivos no demuestran el orden rojo → verde.
4. Antes de graduar, retira los borradores. Cuando la persona ejecute `rapid prototype graduate`, revisa las pruebas heredadas en `GRADUATION.md` antes de establecer la línea base de la primera funcionalidad gobernada.

Para un experimento visual espera `off`. La CLI directa usa `off` por defecto. La opción explícita `--testing adaptive` pregunta por `tdd` u `off` en la terminal. En automatización indica la opción final.
