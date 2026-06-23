#!/bin/sh
set -eu

# Bundles overlay fonts into the utility Lambda layer at /opt/share/fonts.
FONT_DIR="layers/packages/share/fonts"
CUSTOM_FONT_DIR="layers/packages/fonts"
CARLITO_FONT_URL="https://raw.githubusercontent.com/googlefonts/carlito/main/fonts/ttf/Carlito-Bold.ttf"

echo "Building font assets in ${FONT_DIR}"
rm -rf "${FONT_DIR}"
mkdir -p "${FONT_DIR}"

curl -fsSL "${CARLITO_FONT_URL}" -o "${FONT_DIR}/calibri.ttf"

if [ -f "${CUSTOM_FONT_DIR}/calibri.ttf" ]; then
  cp "${CUSTOM_FONT_DIR}/calibri.ttf" "${FONT_DIR}/calibri.ttf"
  echo "Bundled Calibri font from ${CUSTOM_FONT_DIR}/calibri.ttf"
elif [ -f "${CUSTOM_FONT_DIR}/Calibri.ttf" ]; then
  cp "${CUSTOM_FONT_DIR}/Calibri.ttf" "${FONT_DIR}/calibri.ttf"
  echo "Bundled Calibri font from ${CUSTOM_FONT_DIR}/Calibri.ttf"
else
  echo "Using Carlito-Bold as Calibri-compatible overlay font"
fi

echo "Font assets ready in ${FONT_DIR}"
