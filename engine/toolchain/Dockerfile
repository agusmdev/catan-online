FROM ubuntu:24.04
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends ca-certificates curl clang-18 lld-18 libc6-dev python3 nodejs >/dev/null \
 && ln -s /usr/bin/clang-18 /usr/local/bin/clang && ln -s /usr/bin/wasm-ld-18 /usr/local/bin/wasm-ld
COPY install.sh /tmp/install.sh
RUN sh /tmp/install.sh --version 0.0.23 --root /opt/blood && chmod -R a+rX /opt/blood
ENV PATH=/opt/blood/bin:$PATH BLOOD_CPU=generic
