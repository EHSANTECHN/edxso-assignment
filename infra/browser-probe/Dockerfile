FROM mcr.microsoft.com/playwright/python:v1.66.0-noble
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
WORKDIR /probe
RUN python -m pip install --no-cache-dir playwright==1.66.0 redis==8.2.1 \
    && python -m pip check
COPY infra/browser-probe/probe.py ./probe.py
USER pwuser
CMD ["python", "/probe/probe.py"]
