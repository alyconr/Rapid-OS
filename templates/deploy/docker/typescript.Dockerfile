# Generado por rapid deploy scaffold: imagen multi-stage, usuario sin privilegios y healthcheck.
# Ajusta la versión de Node a la del proyecto, el build y el comando de arranque a tu aplicación.
FROM node:24-slim AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build && npm prune --omit=dev

FROM node:24-slim
ENV NODE_ENV=production PORT=<<PORT>>
WORKDIR /app
COPY --from=build --chown=node:node /app /app
USER node
EXPOSE <<PORT>>
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:' + process.env.PORT + '<<HEALTH_PATH>>').then(r => process.exit(r.ok ? 0 : 1), () => process.exit(1))"]
CMD <<START_COMMAND>>
