# PySpark in local mode with the Iceberg jars. Build context is the repo root.
# Java 17 (required by Spark 4) on Ubuntu 24.04.
FROM eclipse-temurin:17.0.21_9-jre-noble

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv

ENV UV_PYTHON_INSTALL_DIR=/opt/python \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    SPARK_CONF_DIR=/app/conf

WORKDIR /app

# The project's dependencies (httpx, pyyaml) and the spark group (PySpark), with the exact
# versions recorded in uv.lock. The dev group (Ruff, pytest) stays out of the image.
# --no-cache: the downloaded archives would otherwise stay in the image.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-cache --no-default-groups --group spark --python 3.12.13

# Iceberg: the Spark integration, and the AWS SDK that S3FileIO needs.
# Spark 4.1 is built with Scala 2.13.
ENV MAVEN=https://repo1.maven.org/maven2/org/apache/iceberg \
    SPARK_JARS=/opt/venv/lib/python3.12/site-packages/pyspark/jars
ADD ${MAVEN}/iceberg-spark-runtime-4.1_2.13/1.12.0/iceberg-spark-runtime-4.1_2.13-1.12.0.jar ${SPARK_JARS}/
ADD ${MAVEN}/iceberg-aws-bundle/1.12.0/iceberg-aws-bundle-1.12.0.jar ${SPARK_JARS}/
