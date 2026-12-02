#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.env"
MY_IP=$(curl -s http://checkip.amazonaws.com)/32
aws ec2 authorize-security-group-ingress --region "$AWS_REGION" --group-name "$SG_NAME" --protocol tcp --port 22 --cidr "$MY_IP" 2>/dev/null || true
