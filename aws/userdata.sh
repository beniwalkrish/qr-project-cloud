#!/usr/bin/env bash
set -e
apt-get update -y
apt-get install -y docker.io docker-compose-plugin git curl
systemctl enable --now docker
usermod -aG docker ubuntu || true
