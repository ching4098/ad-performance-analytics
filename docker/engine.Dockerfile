FROM python:3.15.3-slim-trixie@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/opt/venv/bin:$PATH

FROM base AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /usr/local/bin/uv
ENV UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv venv /opt/venv && \
    VIRTUAL_ENV=/opt/venv uv pip install -e ".[dev,secrets]"

FROM base AS engine
RUN useradd --create-home --uid 10001 adperf
COPY --from=build /opt/venv /opt/venv
WORKDIR /app
COPY --from=build /app /app
COPY tests ./tests
COPY scripts ./scripts
COPY docs ./docs
COPY docker ./docker
COPY app ./app
RUN chown -R adperf:adperf /app
USER adperf
ENV PYTHONPATH=/app \
    ADPERF_DATA_DIR=/work/data \
    ADPERF_SERVICE_DIR=/work/state \
    ADPERF_CONTACT=docker@example.invalid
