# AdaptiveSockpuppet (Medium / OSINT) — "Chirp"
# Single Flask + SQLite container. Non-root. Port 80.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CHIRP_DATA=/home/ctf/data \
    PORT=80

# xxd + hostname: required verbatim by _SHARED/entrypoint.flag.sh
# fonts-dejavu-core: the seeded sign renderer needs a real TTF
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        xxd hostname fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "Flask==3.0.3" "gunicorn==22.0.0" "Pillow==10.4.0"

RUN useradd --create-home --shell /usr/sbin/nologin ctf \
 && mkdir -p /home/ctf/data /flags \
 && chown -R ctf:ctf /home/ctf /flags

WORKDIR /app
COPY app/ /app/
COPY entrypoint.flag.sh /entrypoint.flag.sh
COPY start.sh /start.sh
RUN chmod 0555 /entrypoint.flag.sh /start.sh && chown -R root:root /app

USER ctf
EXPOSE 80

# entrypoint.flag.sh mints INSTANCE_SEED + FLAG, registers the flag, then execs.
ENTRYPOINT ["/entrypoint.flag.sh"]
CMD ["/start.sh"]
