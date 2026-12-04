# Generado por rapid deploy scaffold: imagen multi-stage, usuario sin privilegios y healthcheck.
# Ajusta la versión de Java a la del proyecto y el build (Maven o Gradle) a tu aplicación.
FROM eclipse-temurin:21-jdk AS build
WORKDIR /src
COPY . .
RUN <<BUILD_COMMAND>>

FROM eclipse-temurin:21-jre
RUN useradd --create-home --uid 10001 app
ENV PORT=<<PORT>>
WORKDIR /app
COPY --from=build /src/<<JAR_PATH>> /app/app.jar
USER app
EXPOSE <<PORT>>
# Comprueba que el puerto acepta conexiones (la imagen no trae curl): si tu app expone un endpoint de salud,
# instala curl en esta etapa y cambia la comprobación por una petición a <<HEALTH_PATH>>.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD bash -c 'exec 3<>/dev/tcp/127.0.0.1/${PORT}' || exit 1
CMD ["java", "-jar", "/app/app.jar"]
