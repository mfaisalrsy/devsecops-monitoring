#!/usr/bin/env bash
set -e

echo "=== 1. Generating 120 HTTP requests to Nginx (200, 401, 404, 500) ==="
for i in $(seq 1 40); do
  curl -s -o /dev/null http://localhost:8088/
  curl -s -o /dev/null http://localhost:8088/api/login
  curl -s -o /dev/null http://localhost:8088/nonexistent-$i
  curl -s -o /dev/null http://localhost:8088/api/error
done

echo "=== 2. Generating 50 simulated SSH brute-force logs into nginx/logs/auth.log ==="
mkdir -p ./nginx/logs
IPS=("185.220.101.1" "45.155.205.10" "91.240.118.172" "8.8.8.8" "1.1.1.1")
for i in $(seq 1 50); do
  IP=${IPS[$((i % 5))]}
  echo "$(date '+%b %d %H:%M:%S') homeserver sshd[10$i]: Failed password for invalid user admin from $IP port $((40000 + i)) ssh2" >> ./nginx/logs/auth.log
done

echo "=== 3. Triggering attack spike on app-metrics ==="
curl -s http://localhost:18080/trigger-attack
curl -s http://localhost:18080/trigger-attack

echo "=== Done! Wait ~15-30 seconds for Filebeat/Logstash/Prometheus to ingest. ==="
