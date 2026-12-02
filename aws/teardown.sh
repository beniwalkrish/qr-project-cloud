#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.env"
IDS=$(aws ec2 describe-instances --region "$AWS_REGION" --filters "Name=tag:Name,Values=qr-attendance-node" "Name=instance-state-name,Values=running,pending,stopped" --query "Reservations[].Instances[].InstanceId" --output text)
if [ -n "$IDS" ]; then aws ec2 terminate-instances --region "$AWS_REGION" --instance-ids $IDS; aws ec2 wait instance-terminated --region "$AWS_REGION" --instance-ids $IDS; fi
