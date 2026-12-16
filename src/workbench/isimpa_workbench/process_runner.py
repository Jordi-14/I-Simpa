"""Run one captured stage and retain its observed exit status across UI loss.

This file is copied into each run before its inputs are frozen. It accepts only
the supervisor-created request file, not browser-supplied shell commands.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def write(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value))
    temporary.replace(path)


def main():
    request_path = Path(sys.argv[1]).resolve()
    request = json.loads(request_path.read_text())
    status_path = request_path.with_suffix('.status.json')
    status = {'nonce': request['nonce'], 'runnerPid': os.getpid(), 'nativePid': None,
              'returnCode': None, 'heartbeat': time.time(), 'error': None}
    process=None
    try:
        with Path(request['stdout']).open('wb') as stdout, Path(request['stderr']).open('wb') as stderr:
            process = subprocess.Popen(request['argv'], cwd=request['directory'],
                                       stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                       env=request['environment'])
            status['nativePid'] = process.pid
            while process.poll() is None:
                status['heartbeat'] = time.time()
                write(status_path, status)
                time.sleep(.25)
            status['returnCode'] = process.wait()
    except BaseException as error:
        status['error'] = str(error)
        if process and process.poll() is None:
            process.terminate()
            try:process.wait(timeout=2)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    status['heartbeat'] = time.time()
    write(status_path, status)


if __name__ == '__main__':
    main()
