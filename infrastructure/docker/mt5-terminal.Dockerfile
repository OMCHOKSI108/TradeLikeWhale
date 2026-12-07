FROM lprett/mt5linux:latest AS mt5-runtime

FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    WINEARCH=win64 \
    WINEPREFIX=/opt/wineprefix \
    DISPLAY=:99 \
    WINEDEBUG=-all,+err \
    WIN_ROOT=/opt/wineprefix/drive_c \
    MT5=/opt/wineprefix/drive_c/MT5 \
    NOVNC_PORT=5901 \
    NOVNC_PAGE_PORT=8080 \
    NOVNC_HOST=0.0.0.0 \
    RPYC_PORT=18812

RUN dpkg --add-architecture i386 \
    && apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl gnupg wget xvfb x11vnc xdotool \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://dl.winehq.org/wine-builds/winehq.key -o /etc/apt/keyrings/winehq-archive.key \
    && curl -fsSL https://dl.winehq.org/wine-builds/ubuntu/dists/noble/winehq-noble.sources -o /etc/apt/sources.list.d/winehq-noble.sources \
    && apt-get update \
    && apt-get install -y --install-recommends winehq-staging \
    && rm -rf /var/lib/apt/lists/*

COPY --from=mt5-runtime /app /app
COPY --from=mt5-runtime /opt /opt

# The upstream script uses `wineboot -init`, which can leave a Wine 11+
# prefix without the CryptoAPI provider registry. Use the normal update path
# for both new and existing prefixes so the bundled Python can obtain entropy.
RUN sed -i 's/wineboot -init/wineboot -u/' /app/src/automation.sh

RUN wine --version | awk -F- '{split($2,v,"."); if (v[1] < 11) exit 1}'

RUN ln -sf /usr/bin/wine /usr/local/bin/wine64

EXPOSE 18812 5901 8080
ENTRYPOINT ["/app/src/main.sh"]
