# Image unique du pipeline (webserver Dagster, daemon Dagster, dbt).
# Contexte de build : racine du dépôt (le package partagé src/sportsde y vit).
#   docker build -f 05_endurance_data_platform/Dockerfile -t endurance-platform .

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DAGSTER_HOME=/opt/dagster/home \
    DATA_DIR=/data \
    DUCKDB_PATH=/data/warehouse.duckdb \
    DBT_PROJECT_DIR=/app/platform/dbt \
    SOURCE_MODE=demo

WORKDIR /app

# 1. Dépendances figées par le lockfile (couche mise en cache tant que requirements.lock ne change pas) :
#    le build donne la même image aujourd'hui et dans six mois.
COPY 05_endurance_data_platform/requirements.lock ./platform/requirements.lock
RUN pip install -r platform/requirements.lock

# 2. sportsde, code du pipeline et projet dbt, sans nouvelle résolution de dépendances ;
#    manifest dbt généré au build (pas de dbt parse au démarrage)
COPY pyproject.toml README.md ./
COPY src ./src
COPY 05_endurance_data_platform/pyproject.toml ./platform/pyproject.toml
COPY 05_endurance_data_platform/endurance_pipeline ./platform/endurance_pipeline
COPY 05_endurance_data_platform/dbt ./platform/dbt
RUN pip install --no-deps . ./platform \
    && pip check \
    && cd platform/dbt && dbt parse --profiles-dir . && rm -rf logs

COPY 05_endurance_data_platform/docker/dagster.yaml ${DAGSTER_HOME}/dagster.yaml
COPY 05_endurance_data_platform/docker/workspace.yaml /app/workspace.yaml

# 3. Utilisateur non root ; /data et le stockage Dagster sont des volumes
RUN useradd --create-home --uid 1000 dagster \
    && mkdir -p /data /opt/dagster/storage \
    && chown -R dagster:dagster /data /opt/dagster /app/platform/dbt
USER dagster

EXPOSE 3000
CMD ["dagster-webserver", "-h", "0.0.0.0", "-p", "3000", "-w", "/app/workspace.yaml"]
