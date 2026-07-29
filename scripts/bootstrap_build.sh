#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS_DIR="${ROOT_DIR}/sentry_ws"
SDK_DIR="${WS_DIR}/src/Livox-SDK2"
DRIVER_DIR="${WS_DIR}/src/livox_ros_driver2"
DRIVER_COLCON_IGNORE="${DRIVER_DIR}/COLCON_IGNORE"

clean_dir_if_exists() {
  local target="$1"
  if [[ -d "${target}" ]]; then
    rm -rf "${target}"
    echo "[INFO] Removed old build dir: ${target}"
  fi
}

if [[ ! -d "${WS_DIR}" ]]; then
  echo "[ERROR] Workspace not found: ${WS_DIR}"
  exit 1
fi

if [[ ! -d "${SDK_DIR}" ]]; then
  echo "[ERROR] Livox-SDK2 not found: ${SDK_DIR}"
  exit 1
fi

if [[ ! -d "${DRIVER_DIR}" ]]; then
  echo "[ERROR] livox_ros_driver2 not found: ${DRIVER_DIR}"
  exit 1
fi

echo "[0/3] Clean old build artifacts"
clean_dir_if_exists "${WS_DIR}/build"
clean_dir_if_exists "${WS_DIR}/install"
clean_dir_if_exists "${WS_DIR}/log"
clean_dir_if_exists "${SDK_DIR}/build"
clean_dir_if_exists "${DRIVER_DIR}/build"

if [[ -f /opt/ros/humble/setup.bash ]]; then
  # ROS setup scripts may reference unset vars; temporarily disable nounset.
  set +u
  # shellcheck disable=SC1091
  source /opt/ros/humble/setup.bash
  set -u
else
  echo "[ERROR] /opt/ros/humble/setup.bash not found."
  exit 1
fi

echo "[1/3] Build & install Livox-SDK2"
pushd "${SDK_DIR}" >/dev/null
cmake -S . -B build
cmake --build build -j"$(nproc)"
sudo cmake --install build
popd >/dev/null

echo "[2/3] Build livox_ros_driver2 (must use ./build.sh humble)"
pushd "${DRIVER_DIR}" >/dev/null

restore_driver_colcon_ignore() {
  if [[ ! -f "${DRIVER_COLCON_IGNORE}" ]]; then
    touch "${DRIVER_COLCON_IGNORE}"
    echo "[INFO] Restored livox_ros_driver2/COLCON_IGNORE"
  fi
}

trap restore_driver_colcon_ignore EXIT

if [[ -f "${DRIVER_COLCON_IGNORE}" ]]; then
  rm -f "${DRIVER_COLCON_IGNORE}"
  echo "[INFO] Removed livox_ros_driver2/COLCON_IGNORE before ./build.sh humble"
fi

./build.sh humble
popd >/dev/null
trap - EXIT
restore_driver_colcon_ignore

echo "[3/3] Build workspace with colcon"
pushd "${WS_DIR}" >/dev/null
colcon build
popd >/dev/null

echo "[DONE] Build completed."
echo "Use: source ${WS_DIR}/install/setup.bash"
