FROM python:3.11-slim

WORKDIR /app

# System deps for Arduino compile
RUN apt-get update && apt-get install -y \
    curl unzip tar git gcc \
    libstdc++6 libncurses6 libncurses-dev zlib1g \
    && rm -rf /var/lib/apt/lists/*

# Arduino CLI
RUN curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh \
    | BINDIR=/usr/local/bin sh && arduino-cli version

# Non-root user
RUN groupadd -g 1000 builder && \
    useradd -u 1000 -g builder -m -s /bin/bash builder

RUN mkdir -p /builds && chmod 777 /builds

# Python deps (slim — only what Builder needs)
COPY backend/Builder/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# App code
COPY --chown=builder:builder backend/Builder/ ./Builder/

# ── Offline ESP32 support ──────────────────────────────────────────────
# Uncomment and place these files in mini_arduinogen_backend/ to build offline:

COPY esp32-2.0.14.zip /tmp/esp32-2.0.14.zip
RUN mkdir -p /home/builder/.arduino15/packages/esp32/hardware/esp32/2.0.14 && \
    unzip /tmp/esp32-2.0.14.zip -d /tmp/esp32_tmp && \
    mv /tmp/esp32_tmp/*/* /home/builder/.arduino15/packages/esp32/hardware/esp32/2.0.14/ && \
    rm -rf /tmp/esp32_tmp /tmp/esp32-2.0.14.zip && \
    chmod -R 777 /home/builder/.arduino15 && chown -R builder:builder /home/builder/.arduino15

COPY xtensa-esp32-elf-gcc8_4_0-esp-2021r2-patch5-linux-amd64.tar.gz /tmp/toolchain.tar.gz
RUN mkdir -p /home/builder/.arduino15/packages/esp32/tools/xtensa-esp32-elf-gcc/8.4.0-esp-2021r2-patch5 && \
    tar -xzf /tmp/toolchain.tar.gz \
        -C /home/builder/.arduino15/packages/esp32/tools/xtensa-esp32-elf-gcc/8.4.0-esp-2021r2-patch5 \
        --strip-components=1 && \
    rm /tmp/toolchain.tar.gz && \
    chown -R builder:builder /home/builder/.arduino15

COPY esptool-4.5.1.zip /tmp/esptool.zip
RUN mkdir -p /tmp/esptool_tmp && \
    unzip /tmp/esptool.zip -d /tmp/esptool_tmp && \
    mkdir -p /home/builder/.arduino15/packages/esp32/tools/esptool_py/4.5.1 && \
    cp -r /tmp/esptool_tmp/esptool-4.5.1/. /home/builder/.arduino15/packages/esp32/tools/esptool_py/4.5.1/ 2>/dev/null || \
    cp -r /tmp/esptool_tmp/*/. /home/builder/.arduino15/packages/esp32/tools/esptool_py/4.5.1/ && \
    rm -rf /tmp/esptool_tmp /tmp/esptool.zip && \
    chown -R builder:builder /home/builder/.arduino15
# ──────────────────────────────────────────────────────────────────────

USER builder

RUN arduino-cli config init && \
    arduino-cli config set library.enable_unsafe_install true && \
    arduino-cli core list

ENV PYTHONPATH=/app
ENV BUILD_ROOT=/builds

EXPOSE 8003

CMD ["uvicorn", "Builder.main:app", "--host", "0.0.0.0", "--port", "8003"]
