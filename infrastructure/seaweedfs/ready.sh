#!/bin/sh
set -eu
wget -q -O /dev/null http://127.0.0.1:9333/cluster/status
wget -q -O /dev/null 'http://127.0.0.1:8888/?pretty=y'
# With authentication enabled, an unsigned S3 request must be rejected.
wget -S -O /dev/null http://127.0.0.1:8333/ 2>&1 | grep -q 'HTTP/1.1 403'
