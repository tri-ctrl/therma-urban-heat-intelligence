FROM maven:3.9-eclipse-temurin-21@sha256:99e61abcff91a9b1333463bd8451fb18495d6eba9250ac66a338b518f8278320 AS build
WORKDIR /app
RUN --mount=type=secret,id=build_ca if test -s /run/secrets/build_ca; then keytool -importcert -noprompt -trustcacerts -cacerts -storepass changeit -alias therma-build-ca -file /run/secrets/build_ca; fi
COPY pom.xml .
COPY src src
FROM build AS test
RUN --mount=type=cache,target=/root/.m2,sharing=locked mvn -B -Dmaven.artifact.threads=2 test
FROM build AS package
RUN --mount=type=cache,target=/root/.m2,sharing=locked mvn -B -Dmaven.artifact.threads=2 -DskipTests package && cp target/*.jar /app/app.jar
FROM eclipse-temurin:21-jre@sha256:6685f53f44eb3e4878625c6995e05384066e9d400df2eb18fcc7888740492ec7 AS runtime
WORKDIR /app
RUN groupadd -r therma && useradd -r -g therma therma
COPY --from=package /app/app.jar app.jar
COPY --from=package /app/target/classes/org/therma/ReadinessCheck.class /app/probe/org/therma/ReadinessCheck.class
USER therma
EXPOSE 8080
ENTRYPOINT ["java","-jar","app.jar"]
