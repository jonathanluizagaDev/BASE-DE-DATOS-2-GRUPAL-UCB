# Contribuir al proyecto

1. Actualizar main antes de comenzar una tarea:
   ```bash
   git switch main
   git pull --ff-only origin main
   git switch -c feature/tXX-descripcion
   ```
2. Trabajar en una sola tarea por rama y revisar `git diff` y `git status`.
3. Con MongoDB activo, ejecutar:
   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -s tests -v
   git diff --check
   ```
   Las pruebas de ventas usan una base temporal independiente.
4. Añadir archivos explícitos con `git add ruta/al/archivo`, revisar
   `git diff --cached` y crear commits descriptivos, por ejemplo
   `feat(t15): agregar reporte de ventas`.
5. Publicar con `git push -u origin feature/tXX-descripcion` y abrir un PR hacia
   `main`. Indicar tarea, cambios, pruebas, dependencias y limitaciones.
6. Solicitar revisión a otro integrante. Resolver observaciones y repetir las
   pruebas afectadas antes de fusionar. No confundir un PR cerrado con fusionado.
7. Tras la integración, actualizar main con `git pull --ff-only origin main`.

No subir `.venv`, credenciales, `.env`, logs ni archivos internos de MongoDB.
No usar force push en ramas compartidas. Ante conflictos, revisar cada cambio
con su autor; no reemplazar archivos completos para descartar trabajo ajeno.

El administrador debe configurar protección de main con PR obligatorio y una
aprobación de otro integrante, si el plan lo permite. Esta guía no activa esa
protección automáticamente. Las reuniones Daily deben registrar hechos reales:
qué se terminó, qué sigue y qué impedimentos existen.
