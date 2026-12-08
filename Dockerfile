# Both stages must use the same Python version, otherwise the virtualenv copied
# from the builder ends up in a site-packages path the runtime Python ignores.
ARG PYTHON_VERSION=3.15
ARG ALPINE_VERSION=3.23
ARG NODE_VERSION=26
# Same Tailwind release upstream used for its committed main.css (see the
# header of src/static/css/main.css). Newer 4.x changes the default font stack,
# so bump this only together with upstream.
ARG TAILWIND_VERSION=4.1.4

# --- CSS stage: compile Tailwind from the templates actually shipped ---
# Upstream commits a pre-built main.css; building it here keeps the stylesheet
# in sync with fork-only template classes (e.g. max-w-[60%] on tag badges).
FROM node:${NODE_VERSION}-alpine AS css
ARG TAILWIND_VERSION
WORKDIR /build
RUN npm install --no-save --no-audit --no-fund \
    tailwindcss@${TAILWIND_VERSION} @tailwindcss/cli@${TAILWIND_VERSION}
COPY src ./src
RUN npx --no-install tailwindcss --cwd ./src \
    --input ./static/css/input.css --output ./static/css/main.css --minify

# --- Builder stage: build the virtualenv with uv ---
FROM ghcr.io/astral-sh/uv:0.13.13-python${PYTHON_VERSION}-alpine${ALPINE_VERSION} AS builder

# Disable development dependencies
ENV UV_NO_DEV=1
# Enable bytecode compilation
ENV UV_COMPILE_BYTECODE=1
# Copy from cache instead of symlinking (cache is discarded with the builder)
ENV UV_LINK_MODE=copy

WORKDIR /yamtrack

COPY ./pyproject.toml ./pyproject.toml
COPY ./uv.lock ./uv.lock

RUN uv sync --locked

# --- Final stage: minimal runtime image ---
FROM python:${PYTHON_VERSION}-alpine${ALPINE_VERSION}

# https://stackoverflow.com/questions/58701233/docker-logs-erroneously-appears-empty-until-container-stops
ENV PYTHONUNBUFFERED=1

# Define build argument with default value
ARG VERSION=dev
# Set it as an environment variable
ENV VERSION=$VERSION
# Put the virtualenv on PATH so python/gunicorn/celery/supervisord resolve directly
ENV PATH="/yamtrack/.venv/bin:$PATH"

WORKDIR /yamtrack

COPY ./entrypoint.sh /entrypoint.sh
COPY ./supervisord.conf /etc/supervisord.conf
COPY ./nginx.conf /etc/nginx/nginx.conf
# Generate a copy of the nginx config with IPv6 support.
RUN sed 's/listen 8000;/listen 8000; listen [::]:8000;/' /etc/nginx/nginx.conf > /etc/nginx/nginx.ipv6.conf

RUN apk add --no-cache nginx shadow \
    && chmod +x /entrypoint.sh \
    # create user abc for later PUID/PGID mapping
    && useradd -U -M -s /bin/sh abc \
    # Create required nginx directories and set permissions
    && mkdir -p /var/log/nginx \
    && mkdir -p /var/lib/nginx/body

# Copy the pre-built virtualenv from the builder stage
COPY --from=builder /yamtrack/.venv /yamtrack/.venv

# Django app
COPY src ./
COPY --from=css /build/src/static/css/main.css ./static/css/main.css
RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["/entrypoint.sh"]

HEALTHCHECK --interval=45s --timeout=15s --start-period=30s --retries=5 \
    CMD wget --no-verbose --tries=1 --spider http://127.0.0.1:8000/health/ || exit 1
