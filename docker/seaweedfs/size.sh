#!/bin/sh
# `make size`: bytes per schema and for the whole bucket, counted by SeaweedFS.
# Runs inside the seaweedfs container. Table paths are <bucket>/<schema>/<table>-<uuid>/,
# so each top-level folder of the bucket is one schema.
set -eu

BUCKET_DIR=/buckets/${S3_BUCKET}
BUDGET_BYTES=10000000000             # 10 GB for the whole lakehouse
STOP_BYTES=${STOP_BYTES:-8000000000} # fail above 8 GB

weed_shell() {
  echo "$1" | weed shell
}

# Size of one folder. No trailing slash: `fs.du folder/` reports 0.
bytes_of() {
  size=$(weed_shell "fs.du $1" | awk '/logical size/ {print $(NF - 1)}')
  if [ -z "$size" ]; then
    echo "FAILED: SeaweedFS reported no size for $1" >&2
    exit 1
  fi
  echo "$size"
}

print_line() {
  # %.0f, not %d: this awk's %d overflows above 2 GB
  awk -v name="$1" -v bytes="$2" 'BEGIN {printf "%-16s %14.0f bytes %8.3f GB\n", name, bytes, bytes / 1e9}'
}

folders=$(weed_shell "fs.ls $BUCKET_DIR")
for folder in $folders; do
  folder_bytes=$(bytes_of "$BUCKET_DIR/$folder")
  print_line "$folder" "$folder_bytes"
done

total=$(bytes_of "$BUCKET_DIR")
print_line "bucket total" "$total"
print_line "budget" "$BUDGET_BYTES"

if [ "$total" -gt "$STOP_BYTES" ]; then
  echo "FAILED: the bucket is over $STOP_BYTES bytes. Stop and free space before loading more." >&2
  exit 1
fi
