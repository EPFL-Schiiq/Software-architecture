#!/usr/bin/env bash
# Load the pinned rp-122 bitstream and build the pinned marcos_server on the Red Pitaya.
#   ./deploy.sh <red-pitaya-ip>        then:  ssh root@<ip> ~/marcos_server
# Same steps as third_party/marcos_extras/marcos_setup.sh, but uses the vendored
# server instead of cloning marcos_server master from GitHub.
set -euo pipefail
IP=${1:?usage: ./deploy.sh <red-pitaya-ip>}
RP=root@$IP
cd "$(dirname "$0")/third_party"

SCP="scp"; scp -q marcos_extras/LICENSE "$RP:/tmp/" 2>/dev/null || SCP="scp -O"

echo "Setting board clock..."
ssh "$RP" "date -u -s '$(date -u '+%Y-%m-%d %H:%M:%S')'" >/dev/null

echo "Loading FPGA bitstream..."
(cd marcos_extras && ./copy_bitstream.sh "$IP" rp-122)

echo "Copying and compiling marcos_server on the board (1-2 min)..."
ssh "$RP" "killall marcos_server 2>/dev/null; rm -rf /tmp/marcos_server; mkdir -p /tmp/marcos_server"
$SCP -r marcos_server/src "$RP:/tmp/marcos_server/"
ssh "$RP" "cd /tmp/marcos_server && mkdir build && cd build && cmake ../src >/dev/null && make -j2 && cp marcos_server ~/"

echo "Done. Start the server with:  ssh $RP ~/marcos_server"
