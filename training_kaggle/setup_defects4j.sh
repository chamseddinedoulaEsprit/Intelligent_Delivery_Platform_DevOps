#!/usr/bin/env bash
# Workspace-local bootstrap. No sudo, no global Java/PATH changes.
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_ROOT="$PWD"
IDP_TOOLS="$IDP_ROOT/training_kaggle/local-tools"
mkdir -p "$IDP_TOOLS"
for tool in curl git perl tar; do command -v "$tool" >/dev/null; done
if ! command -v unzip >/dev/null; then
  mkdir -p "$IDP_TOOLS/unzip-package"
  (cd "$IDP_TOOLS/unzip-package" && timeout 120 apt download unzip)
  for package in "$IDP_TOOLS/unzip-package"/*.deb; do
    dpkg-deb -x "$package" "$IDP_TOOLS/unzip-package/root"
  done
  export PATH="$IDP_TOOLS/unzip-package/root/usr/bin:$PATH"
fi
if [ ! -d "$IDP_TOOLS/defects4j" ]; then
  timeout 300 git clone https://github.com/rjust/defects4j.git "$IDP_TOOLS/defects4j"
fi
git -C "$IDP_TOOLS/defects4j" checkout --detach 8c16da8230843cdc918eaf4ddb449637f02b83c6
if [ ! -d "$IDP_TOOLS/jdk11" ]; then
  mkdir -p "$IDP_TOOLS/jdk11"
  curl --fail --location --max-time 600 --retry 2 \
    'https://api.adoptium.net/v3/binary/latest/11/ga/linux/x64/jdk/hotspot/normal/eclipse' \
    -o "$IDP_TOOLS/jdk11.tar.gz"
  tar -xzf "$IDP_TOOLS/jdk11.tar.gz" --strip-components=1 -C "$IDP_TOOLS/jdk11"
fi
export JAVA_HOME="$IDP_TOOLS/jdk11"
export PATH="$JAVA_HOME/bin:$IDP_TOOLS/defects4j/framework/bin:$PATH"
export TZ=America/Los_Angeles
export PERL5LIB="$IDP_TOOLS/perl5/lib/perl5${PERL5LIB:+:$PERL5LIB}"
java -version
cd "$IDP_TOOLS/defects4j"
# Fail explicitly if Perl modules are missing. No unapproved system installation.
perl -MJSON -MDBI -MConfig::IniFiles -e 'print "Perl modules available\n";'
printf 'Bootstrap complete. Official init.sh is still required before checkout.\n'
