#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_TOOLS="$PWD/training_kaggle/local-tools"
IDP_SVN="$IDP_TOOLS/subversion"
mkdir -p "$IDP_SVN/packages" "$IDP_SVN/root"
exec > >(tee -a "$IDP_TOOLS/svn-install.log") 2>&1
cd "$IDP_SVN/packages"
timeout 300 apt download subversion libsvn1 libapr1t64 libaprutil1t64 libserf-1-1 libutf8proc3
for package in ./*.deb; do dpkg-deb -x "$package" "$IDP_SVN/root"; done
export LD_LIBRARY_PATH="$IDP_SVN/root/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
"$IDP_SVN/root/usr/bin/svn" --version --quiet
