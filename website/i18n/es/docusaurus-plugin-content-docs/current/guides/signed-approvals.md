---
title: Aprobaciones firmadas
description: Firma rapid approve con tu clave SSH para que rapid finish sepa que las aprobaciones de un run son tuyas, y qué protege y qué no.
---

# Aprobaciones firmadas

`rapid approve` puede firmar cada aprobación con tu clave SSH. Así `rapid finish` comprueba que cada aprobación del run la hizo alguien que está en `.rapid-os/allowed_signers`, y que nada de lo que avala cambió después de que firmaste.

| Arquetipo | Firma |
| :--- | :--- |
| `corporate` | **Obligatoria.** `rapid approve` se niega hasta que ejecutes `rapid signing setup` (`RAPID1453`), y `rapid finish` rechaza una aprobación sin firma (`RAPID1454`). |
| `mvp` | **Opcional.** Las aprobaciones se firman cuando ejecutas `rapid signing setup`; una firma que esté debe verificar. |

## Configurarla

Necesitas OpenSSH (`ssh-keygen`), que viene con Windows 10 y posteriores (característica opcional "Cliente OpenSSH"), macOS y Linux. En tu proyecto, en tu propia terminal (no desde el agente):

```bash
rapid signing setup            # usa ~/.ssh/id_ed25519 y `git config user.email`
git add .rapid-os/allowed_signers
git commit -m "Permitir que mi clave firme aprobaciones"
rapid signing status           # Ready to sign: yes
```

`setup` añade tu clave pública a `.rapid-os/allowed_signers`, la lista de claves cuyas aprobaciones cuentan en este proyecto. Guarda la ruta de tu clave privada en tu propio `~/.rapid-os/signing.json`, nunca en el proyecto. Usa `--key <ruta.pub>` para otra clave, y `--principal <email>` cuando `git config user.email` no es el nombre que quieres en la lista.

Cada persona que aprueba ejecuta `setup` una vez en su máquina y hace commit de su línea. Haz commit de `allowed_signers` como del código: `rapid doctor` avisa mientras tenga cambios sin commit (`RAPID1455`).

## Qué se firma

Cuando respondes `s`, `rapid approve` firma una declaración con:

- el run, su contrato y el gate;
- la decisión (`approved` o `changes_requested`), el revisor y el motivo;
- el árbol de trabajo que aprobaste;
- el `evidence_set_digest` de todos los registros de evidencia anteriores a la aprobación.

ssh-keygen te pide la passphrase, o que toques tu clave FIDO. La firma y el principal se guardan en el registro del review, así que la [cadena de evidencia](../cookbooks/evidence-engine.md) también los cubre.

`rapid finish` reconstruye la declaración a partir del registro y de la evidencia anterior, y la comprueba con `ssh-keygen -Y verify` contra `.rapid-os/allowed_signers`. Si cambió el review, algún registro anterior o la clave en `allowed_signers`, la firma no verifica: `RAPID1454`, y el run queda abierto sin veredicto. Una firma hecha para otro fin (un commit de git, namespace `git`) no verifica aquí.

La misma clave sella el diario del proyecto (`rapid note seal`, namespace `rapid-os-journal`): una clave en la que `allowed_signers` confía para aprobar también vale para el diario, y un sello no verifica como aprobación, ni una aprobación como sello. Ver [el diario](./prototype.md#el-diario).

## Qué protege y qué no

El agente se ejecuta como el mismo usuario del sistema operativo que tú. Así que una clave que Rapid OS pudiera usar desde la sesión del agente, el agente también podría usarla. Por eso solo firma `rapid approve`, que ya rechaza las sesiones de agentes y exige una terminal (`RAPID1310`). Y por eso la fuerza de una firma depende de tu clave:

- **Una clave con passphrase, o una clave FIDO (`ssh-keygen -t ed25519-sk`)**, añade el paso humano: el agente no puede escribir la passphrase ni tocar la clave.
- **Una clave sin passphrase, o una ya desbloqueada en un ssh-agent**, la puede usar cualquier programa que se ejecute como tú, incluido el agente. Entonces la firma prueba poco.

Los hooks de Rapid OS también deniegan `ssh-keygen -Y sign` y cualquier comando que nombre tu clave de firma. Es un mejor esfuerzo, como el resto de los hooks: un programa decidido que se ejecute como tú puede saltárselo.

No cubre:

- El veredicto de `rapid finish` no lo firmas tú: lo ejecuta el agente. En su lugar queda atado a tu aprobación firmada: finish se niega si cambió lo que firmaste.
- Quien puede hacer commit en el repositorio puede añadir una clave a `allowed_signers`. Revisa sus cambios como revisarías un cambio al código que despliega.
- Los runs aprobados antes de configurar la firma no están firmados.

## Desactivarla en una máquina

```bash
rapid signing remove
```

Esta máquina deja de firmar. Tu línea sigue en `allowed_signers`, así que las aprobaciones que ya firmaste siguen verificando. Para dejar de confiar en la clave, quita su línea allí y haz commit.
