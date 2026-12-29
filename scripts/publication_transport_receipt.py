"""Keep a recoverable publication identity even when SSH has an unknown outcome."""
import json
import os
from pathlib import Path
import subprocess


def decoded(value):
    return value.decode('utf-8', 'replace') if isinstance(value, bytes) else (value or '')


def json_after(stdout, marker):
    if marker not in stdout:
        raise ValueError('Expected remote receipt marker is missing.')
    result = json.loads(stdout.split(marker, 1)[1])
    if not isinstance(result, dict):
        raise ValueError('Remote receipt must be a JSON object.')
    return result


def recorded_run(command, *, input, receipt_path, metadata, timeout, decode_result=None):
    receipt_path = Path(receipt_path)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt = dict(metadata, status='unconfirmed', returncode=None, stdout='', stderr='')
    with receipt_path.open('x', encoding='utf-8') as output:
        def persist():
            output.seek(0)
            json.dump(receipt, output, ensure_ascii=False, indent=2)
            output.write('\n')
            output.truncate()
            output.flush()
            os.fsync(output.fileno())

        # Written before starting SSH: interruption must not leave an empty file.
        persist()
        try:
            result = subprocess.run(command, input=input, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, timeout=timeout)
        except subprocess.TimeoutExpired as error:
            receipt.update(error='timeout', timeout_seconds=timeout,
                           stdout=decoded(error.stdout), stderr=decoded(error.stderr))
        except OSError as error:
            receipt.update(error='transport_error', error_type=type(error).__name__, stderr=str(error))
        else:
            receipt.update(returncode=result.returncode, stdout=decoded(result.stdout), stderr=decoded(result.stderr))
            if result.returncode == 0:
                try:
                    details = decode_result(receipt['stdout']) if decode_result else {}
                except (ValueError, TypeError, KeyError, RuntimeError) as error:
                    receipt.update(error='invalid_remote_receipt', detail=str(error))
                else:
                    receipt.update(status='completed')
                    receipt.update(details)
        persist()
    return receipt
