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


def own_windows_process(process):
    """Closing or terminating this runner also terminates its native children."""
    import ctypes
    from ctypes import wintypes

    class BasicLimits(ctypes.Structure):
        _fields_ = [('process_time', ctypes.c_longlong), ('job_time', ctypes.c_longlong),
                    ('flags', wintypes.DWORD), ('minimum_working_set', ctypes.c_size_t),
                    ('maximum_working_set', ctypes.c_size_t), ('active_processes', wintypes.DWORD),
                    ('affinity', ctypes.c_size_t), ('priority', wintypes.DWORD), ('scheduling', wintypes.DWORD)]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [('basic', BasicLimits), ('io_counters', ctypes.c_ulonglong * 6),
                    ('process_memory', ctypes.c_size_t), ('job_memory', ctypes.c_size_t),
                    ('peak_process_memory', ctypes.c_size_t), ('peak_job_memory', ctypes.c_size_t)]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    limits = ExtendedLimits()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    try:
        if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not kernel.AssignProcessToJobObject(handle, wintypes.HANDLE(int(process._handle))) and process.poll() is None:
            raise ctypes.WinError(ctypes.get_last_error())
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    return lambda: kernel.CloseHandle(handle)


def main():
    request_path = Path(sys.argv[1]).resolve()
    request = json.loads(request_path.read_text())
    status_path = request_path.with_suffix('.status.json')
    status = {'nonce': request['nonce'], 'runnerPid': os.getpid(), 'nativePid': None,
              'returnCode': None, 'heartbeat': time.time(), 'error': None}
    process=None
    release_job = None
    try:
        with Path(request['stdout']).open('wb') as stdout, Path(request['stderr']).open('wb') as stderr:
            process = subprocess.Popen(request['argv'], cwd=request['directory'],
                                       stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                       env=request['environment'])
            if os.name == 'nt':
                release_job = own_windows_process(process)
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
    if release_job:
        release_job()


if __name__ == '__main__':
    main()
