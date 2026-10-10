#!/bin/sh
set -e
if [ "$(nproc)" -lt 4 ]; then
    echo "marga_sim needs >= 4 CPUs (built with --threads 4); got $(nproc)."
    echo "On macOS:  colima stop && colima start --cpu 4 --memory 4"
    exit 1
fi
fallocate -l 516KiB /tmp/marcos_server_mem
case "$1" in
    server)
        echo "MaRCoS simulator listening on port 11111 (Ctrl-C to stop)"
        trap 'exit 0' INT TERM
        while true; do /marcos/marga/build/marga_sim; done ;;
    test)
        cd /marcos/marcos_client && exec python3 test_marga_model.py ;;
    *)
        exec "$@" ;;
esac
