#!/bin/sh
# Build both images, then run the probe and the grader with no network.
set -eu
cd "$(dirname "$0")/.."
out="${1:-container/out}"
mkdir -p "$out"
out="$(cd "$out" && pwd)"
flags="--rm --network=none --cap-drop=ALL --security-opt=no-new-privileges"

docker build -q -f container/Dockerfile --target sandbox -t rat-sandbox .
docker build -q -f container/Dockerfile --target grader -t rat-grader .

rc=0
docker run $flags rat-sandbox python /probe.py mne/io/base.py mne/io/tests/test_raw.py \
    > "$out/probe.json" || rc=1
cat "$out/probe.json"
docker run $flags -v "$out/probe.json:/probe.json:ro" rat-grader mne-14439 /probe.json \
    > "$out/grade.jsonl" || rc=1
cat "$out/grade.jsonl"
exit $rc
