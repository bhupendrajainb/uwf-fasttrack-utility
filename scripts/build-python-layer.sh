#!/bin/sh
set -eu

# Install Python dependencies into the Lambda layer using manylinux wheels
# compatible with Amazon Linux 2023 (Python 3.12 / x86_64).
TARGET_DIR="layers/packages/python"
REQUIREMENTS="layers/packages/requirements.txt"
PYTHON_VERSION="3.12"
PLATFORM="manylinux_2_28_x86_64"
NATIVE_PACKAGES="Pillow numpy"

echo "Building Python layer in ${TARGET_DIR}"
rm -rf "${TARGET_DIR}"
mkdir -p "${TARGET_DIR}"

TEMP_REQUIREMENTS="$(mktemp)"
grep -v -E "^($(echo "${NATIVE_PACKAGES}" | tr ' ' '|'))(==|~=|>=|<=|$)" "${REQUIREMENTS}" > "${TEMP_REQUIREMENTS}"

pip install --target "${TARGET_DIR}" -r "${TEMP_REQUIREMENTS}"

# Native extensions must be installed with Lambda-compatible manylinux wheels.
# Installing on macOS or the wrong Linux ABI produces broken imports such as PIL._imaging.
pip install \
  --platform "${PLATFORM}" \
  --target "${TARGET_DIR}" \
  --implementation cp \
  --python-version "${PYTHON_VERSION}" \
  --only-binary=:all: \
  --upgrade \
  Pillow==11.1.0 \
  numpy

rm -f "${TEMP_REQUIREMENTS}"

echo "Python layer ready in ${TARGET_DIR}"
