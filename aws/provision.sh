#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.env"
AMI_ID=$(aws ec2 describe-images --region "$AWS_REGION" --owners "$AMI_OWNER" --filters "Name=name,Values=ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*" "Name=state,Values=available" --query "sort_by(Images, &CreationDate)[-1].ImageId" --output text)
SG_ID=$(aws ec2 create-security-group --region "$AWS_REGION" --group-name "$SG_NAME" --description "QR Attendance SG" --query "GroupId" --output text 2>/dev/null || aws ec2 describe-security-groups --region "$AWS_REGION" --group-names "$SG_NAME" --query "SecurityGroups[0].GroupId" --output text)
aws ec2 authorize-security-group-ingress --region "$AWS_REGION" --group-id "$SG_ID" --protocol tcp --port 22 --cidr 0.0.0.0/0 2>/dev/null || true
aws ec2 authorize-security-group-ingress --region "$AWS_REGION" --group-id "$SG_ID" --protocol tcp --port 80 --cidr 0.0.0.0/0 2>/dev/null || true
INSTANCE_ID=$(aws ec2 run-instances --region "$AWS_REGION" --image-id "$AMI_ID" --instance-type "$INSTANCE_TYPE" --key-name "$KEY_NAME" --security-group-ids "$SG_ID" --user-data file://aws/userdata.sh --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=qr-attendance-node}]" --query "Instances[0].InstanceId" --output text)
aws ec2 wait instance-running --region "$AWS_REGION" --instance-ids "$INSTANCE_ID"
PUBLIC_IP=$(aws ec2 describe-instances --region "$AWS_REGION" --instance-ids "$INSTANCE_ID" --query "Reservations[0].Instances[0].PublicIpAddress" --output text)
echo "Instance $INSTANCE_ID running at $PUBLIC_IP"
