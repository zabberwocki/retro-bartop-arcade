#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Single-Command Reproducible Raspberry Pi 5 Bartop Arcade Image Builder
# Produces: deploy/pi5-bartop-arcade.img.xz (+ .sha256)
# ==============================================================================

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK_DIR="${REPO_ROOT}/.build"
PIGEN_DIR="${WORK_DIR}/pi-gen"
DEPLOY_OUT="${REPO_ROOT}/deploy"
PIGEN_BRANCH="${PIGEN_BRANCH:-bookworm-arm64}"

CLEAN_BUILD=0
CONTINUE_BUILD=0
for arg in "$@"; do
    case "$arg" in
        --clean) CLEAN_BUILD=1 ;;
        --continue) CONTINUE_BUILD=1 ;;
        -h|--help)
            echo "Usage: sudo ./build.sh [--clean] [--continue]"
            exit 0
            ;;
    esac
done

echo "==> [1/6] Checking build prerequisites (Docker, git, binfmt_misc)..."
for cmd in docker git curl xz sha256sum; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERROR: Required command '$cmd' is not installed." >&2
        exit 1
    fi
done

if [ "$(uname -m)" != "aarch64" ]; then
    echo "==> [2/6] Registering ARM64 QEMU binfmt_misc handler for cross-architecture chroot..."
    if ! command -v qemu-aarch64-static >/dev/null 2>&1 && [ -x /usr/bin/qemu-aarch64 ]; then
        echo "==> Providing qemu-aarch64-static shim (Ubuntu 25.10+/26.04 ships it as /usr/bin/qemu-aarch64)"
        ln -sf /usr/bin/qemu-aarch64 /usr/local/bin/qemu-aarch64-static
    fi
    docker run --rm --privileged tonistiigi/binfmt:latest --install arm64 >/dev/null
else
    echo "==> [2/6] Native aarch64 host detected; QEMU binfmt not required."
fi

if [ "$CLEAN_BUILD" -eq 1 ] && [ -d "$PIGEN_DIR" ]; then
    echo "==> Cleaning previous pi-gen workspace..."
    docker rm -f pigen_work >/dev/null 2>&1 || true
    rm -rf "$PIGEN_DIR"
fi

mkdir -p "$WORK_DIR" "$DEPLOY_OUT"

echo "==> [3/6] Preparing RPi-Distro/pi-gen (${PIGEN_BRANCH})..."
if [ ! -d "${PIGEN_DIR}/.git" ]; then
    git clone --depth 1 --branch "$PIGEN_BRANCH" https://github.com/RPi-Distro/pi-gen.git "$PIGEN_DIR"
fi

echo "==> [4/6] Syncing stage-arcade and normalizing LF line endings..."
rm -rf "${PIGEN_DIR}/stage-arcade"
cp -a "${REPO_ROOT}/stage-arcade" "${PIGEN_DIR}/stage-arcade"
cp -f "${REPO_ROOT}/config/pigen-arcade.conf" "${PIGEN_DIR}/config"
echo 'PRESERVE_CONTAINER=1' >> "${PIGEN_DIR}/config"
if [ "$CONTINUE_BUILD" -eq 1 ]; then
    echo 'CLEAN=1' >> "${PIGEN_DIR}/config"
    touch "${PIGEN_DIR}/stage0/SKIP" "${PIGEN_DIR}/stage1/SKIP" "${PIGEN_DIR}/stage2/SKIP"
else
    rm -f "${PIGEN_DIR}/stage0/SKIP" "${PIGEN_DIR}/stage1/SKIP" "${PIGEN_DIR}/stage2/SKIP"
fi

# Strip any Windows CRLF line endings and ensure stage scripts are executable
find "${PIGEN_DIR}/stage-arcade" "${PIGEN_DIR}/config" -type f -exec sed -i 's/\r$//' {} +
chmod +x "${PIGEN_DIR}/stage-arcade/prerun.sh"
find "${PIGEN_DIR}/stage-arcade" -maxdepth 2 -type f -name '*run*.sh' -exec chmod +x {} +
find "${PIGEN_DIR}/stage-arcade" -type f -path '*/files/arcade-*' -exec chmod +x {} +
chmod +x "${PIGEN_DIR}/stage-arcade/01-boot-and-splash/files/generate-default-splash.py"

# Skip intermediate image compression on stage0..stage2; only export final stage-arcade image
rm -f "${PIGEN_DIR}/stage2/EXPORT_IMAGE" "${PIGEN_DIR}/stage2/EXPORT_NOOBS"
touch "${PIGEN_DIR}/stage2/SKIP_IMAGES"

echo "==> [5/6] Running Dockerized pi-gen ARM64 build..."
pushd "$PIGEN_DIR" >/dev/null
export PIGEN_DOCKER_OPTS="${PIGEN_DOCKER_OPTS:--v /dev:/dev}"
if [ "$CONTINUE_BUILD" -eq 1 ] && docker ps -a --format '{{.Names}}' | grep -qx pigen_work; then
    docker rm -f pigen_work_cont >/dev/null 2>&1 || true
    CONTINUE=1 ./build-docker.sh
else
    docker rm -f pigen_work >/dev/null 2>&1 || true
    ./build-docker.sh
fi
popd >/dev/null

echo "==> [6/6] Collecting final bootable image artifact..."
LATEST_IMG=$(ls -1t "${PIGEN_DIR}/deploy/"*.img.xz 2>/dev/null | head -n1 || true)
if [ -z "$LATEST_IMG" ]; then
    LATEST_RAW=$(ls -1t "${PIGEN_DIR}/deploy/"*.img "${PIGEN_DIR}/deploy/"*.zip 2>/dev/null | head -n1 || true)
    if [ -z "$LATEST_RAW" ]; then
        echo "ERROR: No output image found in ${PIGEN_DIR}/deploy/" >&2
        exit 1
    fi
    if [[ "$LATEST_RAW" == *.img ]]; then
        xz -T0 -6 -k -f "$LATEST_RAW"
        LATEST_IMG="${LATEST_RAW}.xz"
    else
        LATEST_IMG="$LATEST_RAW"
    fi
fi

FINAL_ARTIFACT="${DEPLOY_OUT}/pi5-bartop-arcade.img.xz"
cp -f "$LATEST_IMG" "$FINAL_ARTIFACT"
(cd "$DEPLOY_OUT" && sha256sum "$(basename "$FINAL_ARTIFACT")" > "pi5-bartop-arcade.img.xz.sha256")

echo "=============================================================================="
echo "BUILD COMPLETE!"
echo "Flashable ARM64 Image : ${FINAL_ARTIFACT}"
echo "SHA-256 Checksum      : $(cat "${FINAL_ARTIFACT}.sha256")"
echo "=============================================================================="
