#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
IDP_TOOLS="$PWD/training_kaggle/local-tools"
IDP_D4J="$IDP_TOOLS/defects4j"
test "$(realpath "$IDP_D4J")" = "$PWD/training_kaggle/local-tools/defects4j"
export JAVA_HOME="$IDP_TOOLS/jdk11"
export PERL5LIB="$IDP_TOOLS/perl5/lib/perl5${PERL5LIB:+:$PERL5LIB}"
export PATH="$JAVA_HOME/bin:$IDP_TOOLS/unzip-package/root/usr/bin:$IDP_D4J/framework/bin:$PATH"
export TZ=America/Los_Angeles
exec > >(tee -a "$IDP_TOOLS/defects4j-init.log") 2>&1
IDP_COMPLETE=false
printf '{"state":"running","complete":false}\n' > "$IDP_TOOLS/defects4j-init-status.json"
trap 'code=$?; printf "{\"exit_code\":%s,\"complete\":%s}\n" "$code" "$IDP_COMPLETE" > "$IDP_TOOLS/defects4j-init-status.json"' EXIT
printf '\nInitialization started: %s\n' "$(date -u +%FT%TZ)"
perl -MDBI -MDBD::CSV -MJSON -MJSON::Parse -e 'print "Perl dependencies OK\n";'
cd "$IDP_D4J"
IDP_ARCHIVE="$IDP_D4J/project_repos/defects4j-repos-v3.zip"
if ! unzip -tq "$IDP_ARCHIVE" >/dev/null 2>&1; then
  echo 'Resuming incomplete project repository archive'
  curl --fail --location --remote-time --continue-at - --max-time 14400 --retry 3 \
    https://defects4j.org/downloads/defects4j-repos-v3.zip -o "$IDP_ARCHIVE"
  unzip -tq "$IDP_ARCHIVE" >/dev/null
fi
# Extract repository contents before official init. Preserve remote archive time
# so get_repos.sh's conditional request does not download the same archive again.
python3 - "$IDP_ARCHIVE" "$IDP_D4J/project_repos" <<'PY'
import pathlib, shutil, sys, zipfile
root = pathlib.Path(sys.argv[2]).resolve()
prefix = 'defects4j/project_repos/'
with zipfile.ZipFile(sys.argv[1]) as archive:
    for item in archive.infolist():
        if not item.filename.startswith(prefix):
            continue
        relative = item.filename[len(prefix):]
        target = (root / relative).resolve()
        if not target.is_relative_to(root):
            raise ValueError('Archive path outside repository directory')
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(item) as source, target.open('wb') as destination:
            shutil.copyfileobj(source, destination)
print('Project repositories extracted')
PY
timeout 18000 bash init.sh
defects4j info -p Lang
IDP_COMPLETE=true
