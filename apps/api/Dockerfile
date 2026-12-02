FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /app
COPY pom.xml .
COPY src src
FROM build AS test
RUN mvn -B test
FROM build AS package
RUN mvn -B -DskipTests package && cp target/*.jar /app/app.jar
FROM eclipse-temurin:21-jre AS runtime
WORKDIR /app
RUN groupadd -r therma && useradd -r -g therma therma
COPY --from=package /app/app.jar app.jar
USER therma
EXPOSE 8080
ENTRYPOINT ["java","-jar","app.jar"]
