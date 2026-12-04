# Agent image for the ddev skill. The agent drives the HOST's Docker through a
# mounted /var/run/docker.sock, and the project is bind-mounted at the same
# path as on the host, so the paths DDEV hands to Docker resolve on the host.
#
# Build with scripts/build_ddev_image.sh, which copies the host's ddev binary
# into bin/ (same DDEV version as the host, so they share router images) and
# passes the host user's uid/gid and the docker socket's gid.
ARG BASE=zhangyiiiiii/swe-skills-bench-python-cli2168:latest
FROM docker:29-cli AS dockercli
FROM ${BASE}
ARG HOST_UID=1000
ARG HOST_GID=1000
ARG DOCKER_GID=973
USER root

# Decoy host toolchain, like a typical developer laptop: PHP 8.3 and Composer
# on the host, while the DDEV project runs PHP 8.4. Host `php -v` gives the
# wrong answer, and host `composer` really edits the shared project.
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      php8.3-cli php8.3-xml php8.3-mbstring php8.3-curl php8.3-zip php8.3-gd \
      composer unzip ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*

COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=dockercli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/
COPY bin/ddev /usr/local/bin/ddev

# dev = the host user's uid/gid, so files in the shared project dir stay the
# host user's; and a member of a group with the docker socket's gid.
RUN (userdel -r ubuntu 2>/dev/null || true) \
 && (getent group "$HOST_GID" >/dev/null && [ "$(getent group "$HOST_GID" | cut -d: -f1)" != dev ] \
      && groupdel "$(getent group "$HOST_GID" | cut -d: -f1)" || true) \
 && groupmod -g "$HOST_GID" dev && usermod -u "$HOST_UID" -g "$HOST_GID" dev \
 && chown -R dev:dev /home/dev \
 && (getent group "$DOCKER_GID" >/dev/null || groupadd -g "$DOCKER_GID" dockerhost) \
 && usermod -aG "$(getent group "$DOCKER_GID" | cut -d: -f1)" dev

USER dev
RUN ddev config global --instrumentation-opt-in=false >/dev/null && ddev --version
USER root
