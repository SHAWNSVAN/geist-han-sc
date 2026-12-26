#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="$ROOT/vendor"
SH_VERSION="2.004R"
SH_ARCHIVE="SourceHanSansSC.zip"
SH_URL="https://github.com/adobe-fonts/source-han-sans/releases/download/${SH_VERSION}/${SH_ARCHIVE}"
GEIST_VERSION="v1.10.0"
GEIST_ARCHIVE="geist-font-v1.10.0.zip"
GEIST_URL="https://github.com/vercel/geist-font/releases/download/${GEIST_VERSION}/${GEIST_ARCHIVE}"

mkdir -p "$DEST"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

curl -L --fail --retry 3 -o "$TMP/$SH_ARCHIVE" "$SH_URL"
curl -L --fail --retry 3 -o "$TMP/$GEIST_ARCHIVE" "$GEIST_URL"

mkdir -p "$TMP/sh-unpacked" "$TMP/geist-unpacked"

SH_WEIGHTS=(ExtraLight Light Normal Regular Medium Bold Heavy)
if command -v bsdtar >/dev/null 2>&1; then
  bsdtar -xf "$TMP/$SH_ARCHIVE" -C "$TMP/sh-unpacked" \
    'OTF/SimplifiedChinese/SourceHanSansSC-ExtraLight.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Light.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Normal.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Medium.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Bold.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Heavy.otf' \
    'LICENSE.txt'
  bsdtar -xf "$TMP/$GEIST_ARCHIVE" -C "$TMP/geist-unpacked" \
    'geist-font/Geist/otf/Geist-*.otf' \
    'geist-font/OFL.txt'
else
  unzip -q -o "$TMP/$SH_ARCHIVE" \
    'OTF/SimplifiedChinese/SourceHanSansSC-ExtraLight.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Light.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Normal.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Medium.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Bold.otf' \
    'OTF/SimplifiedChinese/SourceHanSansSC-Heavy.otf' \
    'LICENSE.txt' \
    -d "$TMP/sh-unpacked"
  unzip -q -o "$TMP/$GEIST_ARCHIVE" \
    'geist-font/Geist/otf/Geist-*.otf' \
    'geist-font/OFL.txt' \
    -d "$TMP/geist-unpacked"
fi

for weight in "${SH_WEIGHTS[@]}"; do
  cp "$TMP/sh-unpacked/OTF/SimplifiedChinese/SourceHanSansSC-${weight}.otf" "$DEST/"
done

for style in ExtraLight Light Regular Medium Bold Black; do
  cp "$TMP/geist-unpacked/geist-font/Geist/otf/Geist-${style}.otf" "$DEST/"
done

cp "$TMP/sh-unpacked/LICENSE.txt" "$DEST/LICENSE-SourceHan.txt"
cp "$TMP/geist-unpacked/geist-font/OFL.txt" "$DEST/OFL-Geist.txt"

echo "Fetched Source Han Sans SC ${SH_VERSION} static weights and Geist Sans ${GEIST_VERSION} upright weights into $DEST"
