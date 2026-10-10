# MaRCoS simulator (marga FPGA model + marcos_server) on Linux.
#   docker build -t marga-sim .                         # from inside setup/
#   docker run --rm -it -p 11111:11111 marga-sim        # simulator on localhost:11111
#   docker run --rm marga-sim test                      # MaRCoS self-test (49 tests)
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        verilator cmake make g++ zlib1g-dev psmisc util-linux \
        python3 python3-numpy python3-matplotlib python3-msgpack \
    && rm -rf /var/lib/apt/lists/*
ENV MPLBACKEND=Agg
COPY third_party /marcos
RUN mkdir -p /marcos/marga/build && cd /marcos/marga/build && cmake ../src && make -j"$(nproc)"
COPY local_config.example.py /marcos/marcos_client/local_config.py
COPY docker-entrypoint.sh /entrypoint.sh
EXPOSE 11111
ENTRYPOINT ["/entrypoint.sh"]
CMD ["server"]
