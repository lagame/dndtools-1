"""Transport only reviewed data to the deployed canonical item-art importer.

Stages JSON/PNGs through SSH stdin and a read-only bind mount. No source code,
container installation, SCP, or application deployment is involved. The default
is a dry-run. Production writes require the exact manifest hash, a successful
verified-backup receipt, and a new local receipt path.
"""

import argparse
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import tarfile
from uuid import uuid4


def digest(data):
    return hashlib.sha256(data).hexdigest()


def input_archive(manifest_path):
    content = manifest_path.read_bytes()
    manifest = json.loads(content.decode("utf-8"))
    if manifest.get("schema") != "dndtools.item-art.v1" or not manifest.get("entries"):
        raise ValueError("Unsupported or empty item-art manifest.")
    files = {"import-manifest.json": content}
    for entry in manifest["entries"]:
        relative = PurePosixPath(entry["image_file"])
        if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            raise ValueError("Unsafe image path.")
        path = (manifest_path.parent / Path(*relative.parts)).resolve()
        if manifest_path.parent not in path.parents:
            raise ValueError("Image is outside the manifest directory.")
        data = path.read_bytes()
        if digest(data) != entry["sha256"]:
            raise ValueError(f"Image changed: {relative}")
        files[relative.as_posix()] = data
    stream = BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as archive:
        for name, data in files.items():
            member = tarfile.TarInfo(name)
            member.size, member.mode = len(data), 0o644
            archive.addfile(member, BytesIO(data))
    return content, stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--ssh-target", required=True)
    parser.add_argument("--identity-file", type=Path, default=Path.home() / ".ssh/dndtools_deploy_ed25519")
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--commit", action="store_true")
    parser.add_argument("--expected-manifest-sha256")
    parser.add_argument("--backup-proof", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@-]*", args.ssh_target):
        parser.error("Invalid existing SSH target.")
    raw, archive = input_archive(args.manifest.resolve())
    manifest_hash = digest(raw)
    if args.commit:
        if args.expected_manifest_sha256 != manifest_hash:
            parser.error("Commit requires the exact reviewed manifest SHA-256.")
        if not args.backup_proof:
            parser.error("Commit requires a verified backup receipt.")
        backup = json.loads(args.backup_proof.read_text(encoding="utf-8"))
        if backup.get("ssh_target") != args.ssh_target or backup.get("returncode") != 0 or not backup.get("restore_verified"):
            parser.error("Backup receipt does not confirm a successful restore for this target.")
    token = uuid4().hex
    remote_receipt = f"/var/lib/dndtools/item-art-ops/{manifest_hash[:16]}-{token}.receipt.json"
    compose = ["docker", "compose", "-f", "compose.yaml", "-f", "compose.tunnel.yaml", "-f", "compose.forum.prod.yaml"]
    command = compose + ["run", "--rm", "--no-deps", "-T", "-v", "$stage:/art-input:ro"]
    # Expand only the mktemp-created staging variable, never user-supplied shell text.
    command_text = shlex.join(command).replace("'$stage:/art-input:ro'", '"$stage:/art-input:ro"')
    if args.commit:
        command_text += " -v /var/lib/dndtools/item-art-ops:/art-receipts"
    command_text += " app python manage.py import_item_original_art /art-input/import-manifest.json"
    if args.commit:
        command_text += " --commit --receipt " + shlex.quote("/art-receipts/" + Path(remote_receipt).name)
    shell = """set -eu
stage=$(mktemp -d /tmp/dnd-item-art.XXXXXXXX)
case "$stage" in /tmp/dnd-item-art.*) ;; *) exit 1 ;; esac
trap 'rm -rf -- "$stage"' EXIT
chmod 755 "$stage"
base64 -d <<'ITEM_ART_DATA' | tar -xz -C "$stage"
""" + base64.b64encode(archive).decode("ascii") + "\nITEM_ART_DATA\n"
    if args.commit:
        shell += """if [ ! -d /var/lib/dndtools/item-art-ops ]; then
  install -d -o 10001 -g 10001 -m 700 /var/lib/dndtools/item-art-ops
fi
"""
    shell += "cd /opt/dndtools\n" + command_text + " </dev/null\n"
    if args.commit:
        shell += "printf '\\nITEM_ART_RECEIPT_JSON_START\\n'\ncat " + shlex.quote(remote_receipt) + "\n"
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    with args.receipt.open("x", encoding="utf-8") as destination:
        result = subprocess.run(["ssh", "-i", str(args.identity_file), "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
                                 "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=10", args.ssh_target, "bash", "-s"],
                                input=shell.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
        stdout, stderr = result.stdout.decode("utf-8"), result.stderr.decode("utf-8")
        report = {"mode": "commit" if args.commit else "dry_run", "manifest_sha256": manifest_hash,
                  "returncode": result.returncode, "stdout": stdout, "stderr": stderr,
                  "status": "unconfirmed" if result.returncode else "dry_run_validated"}
        if args.commit and result.returncode == 0 and "ITEM_ART_RECEIPT_JSON_START\n" in stdout:
            receipt = json.loads(stdout.split("ITEM_ART_RECEIPT_JSON_START\n", 1)[1])
            if receipt.get("manifest_sha256") != manifest_hash:
                raise RuntimeError("Remote receipt is not bound to this manifest.")
            report.update({"status": "committed", "remote_receipt": remote_receipt, "import_receipt": receipt,
                           "backup_proof": str(args.backup_proof.resolve())})
        json.dump(report, destination, ensure_ascii=False, indent=2)
        destination.write("\n")
    print(json.dumps({"status": report["status"], "manifest_sha256": manifest_hash,
                      "count": len(report.get("import_receipt", {}).get("items", [])),
                      "local_receipt": str(args.receipt.resolve()), "stdout": stdout if not args.commit else None}, ensure_ascii=False, indent=2))
    if result.returncode or (args.commit and report["status"] != "committed"):
        raise SystemExit("Remote outcome is unconfirmed. Read the receipt/database before retrying.")


if __name__ == "__main__":
    main()
