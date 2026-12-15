#!/usr/bin/env bash
# Run only against the local OCI candidate and the upstream IDs used to build it.
set -euo pipefail

layout_workdir=$1
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$layout_workdir"

mkdir -p trivy-cache
trivy() {
    docker run --rm -v "$PWD:/release" -v "$PWD/trivy-cache:/root/.cache" aquasec/trivy:0.76.2 "$@"
}
trivy image --download-db-only
for arch in amd64 arm64; do
    baseline=$(jq -er --arg arch "$arch" \
        '[.manifests[] | select(.platform.os == "linux" and .platform.architecture == $arch)]
         | if length == 1 then .[0].digest else error("expected exactly one upstream child") end' upstream.json)
    [[ "$baseline" =~ ^sha256:[0-9a-f]{64}$ ]]
    tag="nextcloud-smb:candidate-$arch"
    skopeo copy "oci:$arch:candidate" "docker-daemon:$tag"
    DOCKER_DEFAULT_PLATFORM="linux/$arch" bash "$source_dir/container-test.sh" "$tag"
    docker image rm "$tag"
    trivy image --skip-db-update --scanners vuln,secret --format json --ignore-unfixed \
        --severity HIGH,CRITICAL --exit-code 0 --no-progress --output "/release/$arch-image.json" \
        --input "/release/$arch:candidate"
    trivy image --skip-db-update --scanners vuln,secret --format json --ignore-unfixed \
        --severity HIGH,CRITICAL --exit-code 0 --no-progress --output "/release/$arch-base.json" \
        --image-src remote --platform "linux/$arch" "docker.io/library/nextcloud@$baseline"
    for report in "$arch-base.json" "$arch-image.json"; do
        jq -e --arg arch "$arch" '
            .Metadata.ImageConfig.architecture == $arch and
            any(.Results[]?; .Class == "os-pkgs")' "$report" >/dev/null
    done
    printf "## linux/%s compared with %s\n\n" "$arch" "$baseline"
    python3 "$source_dir/vulnerability_gate.py" "$arch-base.json" "$arch-image.json"
done
