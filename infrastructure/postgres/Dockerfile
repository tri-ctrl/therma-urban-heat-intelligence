FROM postgres:16-bookworm@sha256:cd0e9518bda5f2ea667ff84d22795d089720c883f288e215d97ce57437e8ef37
# The upstream postgis/postgis:16-3.5 index has no native ARM64 image.
ARG POSTGIS_PACKAGE_VERSION=3.7.0+dfsg-2.pgdg12+1
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-16-postgis-3=${POSTGIS_PACKAGE_VERSION} postgresql-16-postgis-3-scripts=${POSTGIS_PACKAGE_VERSION} && rm -rf /var/lib/apt/lists/*
COPY init.sql /docker-entrypoint-initdb.d/10-postgis.sql
COPY provision.sh /opt/therma/provision.sh
