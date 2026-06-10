# Official HL7 FHIR Validator. Two run modes from one image:
#   • Default entrypoint = CLI  (host `docker run fhirgate-validator <args>`)
#   • Service mode (compose overrides entrypoint): python3 /validator/server.py  -> HTTP on :8080
#
#   Build:    docker build -t fhirgate-validator ./validator
#   Validate: docker run --rm -v "$PWD":/work -v fhirgate_fhircache:/root/.fhir \
#               fhirgate-validator /work/bundle.json -version 4.0.1 \
#               -ig de.gematik.isik-basismodul#4.0.3 -tx n/a -output /work/oo.json
FROM eclipse-temurin:21-jre

# Python lets the same image run the small HTTP wrapper (service mode).
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /validator
ADD https://github.com/hapifhir/org.hl7.fhir.core/releases/latest/download/validator_cli.jar /validator/validator_cli.jar
COPY server.py /validator/server.py

ENTRYPOINT ["java", "-jar", "/validator/validator_cli.jar"]
