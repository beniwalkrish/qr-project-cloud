#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.env"
TARGET_IP="${1:?Usage: $0 <EC2_PUBLIC_IP>}"
PEM_PATH="${2:?Usage: $0 <EC2_PUBLIC_IP> <PATH_TO_PEM>}"
ssh -o StrictHostKeyChecking=no -i "$PEM_PATH" "ubuntu@${TARGET_IP}" "sudo mkdir -p /opt/qr-attendance-cloud && sudo chown ubuntu:ubuntu /opt/qr-attendance-cloud && if [ -d /opt/qr-attendance-cloud/.git ]; then git -C /opt/qr-attendance-cloud pull; else git clone '$REPO_URL' /opt/qr-attendance-cloud; fi && cd /opt/qr-attendance-cloud && bash aws/deploy-on-node.sh"
