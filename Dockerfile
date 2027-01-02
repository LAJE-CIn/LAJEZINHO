FROM docker.io/library/python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    PASTA_DADOS=/dados

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./

# Monte um volume em /dados para manter jams e ranking entre versões
RUN useradd --no-create-home bot && mkdir /dados && chown bot /dados
USER bot

EXPOSE 8080

CMD ["python", "bot.py"]
