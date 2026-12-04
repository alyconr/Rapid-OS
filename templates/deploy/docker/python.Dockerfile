# Generado por rapid deploy scaffold: imagen multi-stage, usuario sin privilegios y healthcheck.
# Ajusta la versión de Python a la del proyecto y el comando de arranque a tu aplicación.
FROM python:3.13-slim AS build
WORKDIR /app
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements*.txt pyproject.toml* ./
RUN python -m venv /venv && /venv/bin/pip install -r requirements.txt
COPY . .

FROM python:3.13-slim
ENV PATH="/venv/bin:$PATH" PYTHONUNBUFFERED=1 PORT=<<PORT>>
WORKDIR /app
RUN useradd --create-home --uid 10001 app
COPY --from=build /venv /venv
COPY --from=build --chown=app:app /app /app
USER app
EXPOSE <<PORT>>
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '<<HEALTH_PATH>>', timeout=4)"]
CMD <<START_COMMAND>>
