#!/bin/sh
# One-shot setup, safe to re-run. Each step checks first and skips if already done.
#   1. Create the S3 bucket in SeaweedFS
#   2. Bootstrap Lakekeeper (first-time server setup)
#   3. Create the Lakekeeper warehouse that points at the bucket
set -eu

S3_URL=http://seaweedfs:8333
LK_URL=http://lakekeeper:8181/management/v1

# 1. Bucket. curl signs the S3 request itself (AWS SigV4), so no extra client is needed.
s3() {
  curl -sf -o /dev/null --aws-sigv4 "aws:amz:${S3_REGION}:s3" \
    --user "${AWS_ACCESS_KEY_ID}:${AWS_SECRET_ACCESS_KEY}" "$@"
}
if s3 -I "${S3_URL}/${S3_BUCKET}"; then
  echo "bucket ${S3_BUCKET}: already exists"
else
  s3 -X PUT "${S3_URL}/${S3_BUCKET}"
  echo "bucket ${S3_BUCKET}: created"
fi

# 2. Bootstrap
if curl -sf "${LK_URL}/info" | grep -q '"bootstrapped":true'; then
  echo "lakekeeper: already bootstrapped"
else
  curl -sf -X POST -H 'Content-Type: application/json' \
    --data '{"accept-terms-of-use": true}' "${LK_URL}/bootstrap"
  echo "lakekeeper: bootstrapped"
fi

# 3. Warehouse. STS and remote signing are off: Trino and Spark use their own static S3 keys.
# The storage layout puts the schema name in every path, s3://<bucket>/<schema>/<table>-<uuid>/,
# so `make size` can add up bytes per schema. {uuid} keeps a re-created table in a new folder.
if curl -sf "${LK_URL}/warehouse" | grep -q "\"name\":\"${LAKEKEEPER_WAREHOUSE}\""; then
  echo "warehouse ${LAKEKEEPER_WAREHOUSE}: already exists"
else
  curl -sf -X POST -H 'Content-Type: application/json' "${LK_URL}/warehouse" --data @- <<EOF
{
  "warehouse-name": "${LAKEKEEPER_WAREHOUSE}",
  "storage-profile": {
    "type": "s3",
    "bucket": "${S3_BUCKET}",
    "region": "${S3_REGION}",
    "endpoint": "${S3_URL}",
    "path-style-access": true,
    "flavor": "s3-compat",
    "sts-enabled": false,
    "remote-signing-enabled": false,
    "storage-layout": {
      "type": "full-hierarchy",
      "namespace": "{name}",
      "tabular": "{name}-{uuid}"
    }
  },
  "storage-credential": {
    "type": "s3",
    "credential-type": "access-key",
    "access-key-id": "${AWS_ACCESS_KEY_ID}",
    "secret-access-key": "${AWS_SECRET_ACCESS_KEY}"
  }
}
EOF
  echo
  echo "warehouse ${LAKEKEEPER_WAREHOUSE}: created"
fi
