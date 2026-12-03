#!/usr/bin/env bash
# Upload ~/studex-secrets/backend.env ke /etc/studex/backend.env di EC2 lewat SSM (merge per-key, 0600 studex).
# Isi file TIDAK dicetak. Setelah sukses file lokal dihapus. Butuh /usr/local/sbin/studex-envmerge di server.
# Pakai: INSTANCE_ID=i-... [AWS_REGION=ap-southeast-2] deploy/push-secrets.sh
# Alasan base64 di parameter SSM: nilai tampil di riwayat perintah SSM (CloudTrail) -- jalur ini hanya utk lab/kecil;
# ponytail: upgrade ke SSM Parameter Store SecureString bila secret bertambah/ rotasi sering.
set -euo pipefail
SRC="${SECRETS_FILE:-$HOME/studex-secrets/backend.env}"
R="${AWS_REGION:-ap-southeast-2}"
: "${INSTANCE_ID:?INSTANCE_ID wajib}"
[ -f "$SRC" ] || { echo "file tidak ada: $SRC" >&2; exit 1; }
[ "$(stat -f %Lp "$SRC" 2>/dev/null || stat -c %a "$SRC")" = "600" ] || { echo "mode file harus 600" >&2; exit 1; }
grep -qE '^[A-Z][A-Z0-9_]*=.+' "$SRC" || { echo "tidak ada KEY=VAL" >&2; exit 1; }
echo "key yang diupload (tanpa nilai): $(grep -oE '^[A-Z][A-Z0-9_]*' "$SRC" | tr '\n' ' ')"
B64=$(base64 < "$SRC" | tr -d '\n')
CID=$(aws ssm send-command --region "$R" --instance-ids "$INSTANCE_ID" --document-name AWS-RunShellScript \
  --parameters "commands=[\"echo $B64 | base64 -d | /usr/local/sbin/studex-envmerge\"]" \
  --query Command.CommandId --output text)
for _ in $(seq 1 20); do
  s=$(aws ssm get-command-invocation --region "$R" --command-id "$CID" --instance-id "$INSTANCE_ID" --query Status --output text)
  [ "$s" != InProgress ] && [ "$s" != Pending ] && break; sleep 2
done
[ "$s" = Success ] || { echo "SSM gagal: $s (file lokal TIDAK dihapus)" >&2; exit 1; }
aws ssm get-command-invocation --region "$R" --command-id "$CID" --instance-id "$INSTANCE_ID" --query StandardOutputContent --output text
rm -P "$SRC" 2>/dev/null || rm -f "$SRC"
echo "OK: file lokal dihapus."
