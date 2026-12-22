ARG AGENT_IMAGE=jenkins/inbound-agent:jdk21
FROM ${AGENT_IMAGE}
USER root
ENV UV_PYTHON_INSTALL_DIR=/opt/python \
    UV_PROJECT_ENVIRONMENT=/opt/testenv/.venv \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    PYTHONUNBUFFERED=1 \
    TDF_HEADLESS=true
ARG DEBIAN_MIRROR=https://mirrors.tuna.tsinghua.edu.cn
RUN sed -i "s|http://deb.debian.org|${DEBIAN_MIRROR}|g" /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends python3 python3-venv \
    && python3 -m venv /opt/uv \
    && /opt/uv/bin/pip install --no-cache-dir uv==0.11.23 --index-url https://pypi.tuna.tsinghua.edu.cn/simple \
    && ln -s /opt/uv/bin/uv /usr/local/bin/uv
COPY pyproject.toml uv.lock /opt/testenv/
RUN uv python install 3.14.6 \
    && uv sync --locked --python 3.14.6 --project /opt/testenv \
    && /opt/testenv/.venv/bin/python -m playwright install --with-deps chromium \
    && chmod -R a+rX /opt/python /opt/testenv /ms-playwright \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/opt/testenv/.venv/bin:${PATH}"
USER jenkins
WORKDIR /home/jenkins/agent
