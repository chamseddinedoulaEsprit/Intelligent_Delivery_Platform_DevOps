#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_TOOLS="$PWD/training_kaggle/local-tools"
mkdir -p "$IDP_TOOLS/perl5"
exec > >(tee -a "$IDP_TOOLS/perl-install.log") 2>&1
trap 'code=$?; printf "{\"exit_code\":%s}\n" "$code" > "$IDP_TOOLS/perl-install-status.json"' EXIT
printf '\nInstallation started: %s\n' "$(date -u +%FT%TZ)"
export PERL5LIB="$IDP_TOOLS/perl5/lib/perl5${PERL5LIB:+:$PERL5LIB}"
export PATH="$IDP_TOOLS/perl5/bin:$PATH"
curl --fail --location --max-time 120 \
  https://raw.githubusercontent.com/miyagawa/cpanminus/master/cpanm \
  -o "$IDP_TOOLS/cpanm"
timeout 1800 perl "$IDP_TOOLS/cpanm" --local-lib-contained "$IDP_TOOLS/perl5" \
  --mirror https://cpan.metacpan.org --mirror-only \
  --installdeps "$IDP_TOOLS/defects4j"
timeout 300 perl "$IDP_TOOLS/cpanm" --local-lib-contained "$IDP_TOOLS/perl5" \
  --mirror https://cpan.metacpan.org --mirror-only Config::IniFiles
perl -MDBI -MDBD::CSV -MJSON -MJSON::Parse -MString::Interpolate -MURI -MConfig::IniFiles \
  -e 'print "Defects4J Perl runtime dependencies OK\n";'
