"""Bounded trusted helper execution, including the entire Windows process tree.

The child MUST wait for b'IDP_START\n' on stdin before work. This is an internal
primitive, never a manifest-controlled argv. Not a sandbox for arbitrary code.
"""
import os
from pathlib import Path
import signal
import subprocess
import threading
import time

OUTPUT_BYTES = 65536


class _WindowsTree:
    def __init__(self, process):
        import ctypes as c
        from ctypes import wintypes as w
        class Basic(c.Structure):
            _fields_ = [('per_process', c.c_longlong), ('per_job', c.c_longlong),
                ('flags', w.DWORD), ('minimum_ws', c.c_size_t), ('maximum_ws', c.c_size_t),
                ('active', w.DWORD), ('affinity', c.c_size_t), ('priority', w.DWORD), ('scheduling', w.DWORD)]
        class IO(c.Structure):
            _fields_ = [(name, c.c_ulonglong) for name in ('read_ops', 'write_ops', 'other_ops', 'read_bytes', 'write_bytes', 'other_bytes')]
        class Extended(c.Structure):
            _fields_ = [('basic', Basic), ('io', IO), ('process_memory', c.c_size_t),
                ('job_memory', c.c_size_t), ('peak_process', c.c_size_t), ('peak_job', c.c_size_t)]
        self.kernel = c.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateJobObjectW.argtypes, self.kernel.CreateJobObjectW.restype = [c.c_void_p, w.LPCWSTR], w.HANDLE
        self.kernel.SetInformationJobObject.argtypes, self.kernel.SetInformationJobObject.restype = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD], w.BOOL
        self.kernel.AssignProcessToJobObject.argtypes, self.kernel.AssignProcessToJobObject.restype = [w.HANDLE, w.HANDLE], w.BOOL
        self.kernel.CloseHandle.argtypes, self.kernel.CloseHandle.restype = [w.HANDLE], w.BOOL
        self.handle = self.kernel.CreateJobObjectW(None, None)
        if not self.handle:
            raise OSError('process_tree_protection_unavailable')
        info = Extended()
        info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE; no breakaway.
        if not self.kernel.SetInformationJobObject(self.handle, 9, c.byref(info), c.sizeof(info)) or not self.kernel.AssignProcessToJobObject(self.handle, w.HANDLE(int(process._handle))):
            self.close()
            raise OSError('process_tree_protection_unavailable')

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def _environment():
    allowed = ('SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR')
    return {**{k: os.environ[k] for k in allowed if k in os.environ}, 'TZ': 'UTC', 'LC_ALL': 'C'}


def _text(raw, limit):
    return raw.decode('utf-8', errors='replace').encode('utf-8')[:limit].decode('utf-8', errors='ignore')


def run_trusted(argv, cwd, *, timeout_s, cancelled=lambda: False):
    if not 0 < timeout_s <= 10:
        raise ValueError('invalid_process_timeout')
    started = time.monotonic_ns()
    result = {'status': 'FAILED', 'exit_code': None, 'stdout': '', 'stderr': '',
              'output_truncated': False, 'error_summary': ''}
    process, tree, threads = None, None, []
    buffers, lock, overflow = [bytearray(), bytearray()], threading.Lock(), threading.Event()
    total = [0]

    def stop():
        if tree:
            tree.close()  # Also kills descendants after the immediate parent exits.
        elif process is not None and os.name != 'nt':
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if process is not None and process.poll() is None:
            process.kill()
        if process is not None:
            process.wait(timeout=3)

    def drain(stream, index):
        try:
            while True:
                chunk = stream.read(2048)
                if not chunk:
                    break
                with lock:
                    buffers[index].extend(chunk[:max(0, OUTPUT_BYTES - total[0])])
                    total[0] += len(chunk)
                    if total[0] > OUTPUT_BYTES:
                        overflow.set()
        finally:
            stream.close()

    try:
        options = {'creationflags': subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
        process = subprocess.Popen(argv, cwd=Path(cwd), env=_environment(), shell=False,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **options)
        if os.name == 'nt':
            tree = _WindowsTree(process)
        for index, stream in enumerate((process.stdout, process.stderr)):
            thread = threading.Thread(target=drain, args=(stream, index), daemon=True)
            thread.start()
            threads.append(thread)
        process.stdin.write(b'IDP_START\n')
        process.stdin.close()
        while True:
            if cancelled():
                result.update(status='CANCELLED', error_summary='pipeline_cancelled')
                break
            if overflow.is_set():
                result.update(status='FAILED', error_summary='process_output_budget', output_truncated=True)
                break
            if (time.monotonic_ns() - started) / 1e9 >= timeout_s:
                result.update(status='TIMED_OUT', error_summary='process_timeout')
                break
            if process.poll() is not None:
                result['status'] = 'SUCCEEDED' if process.returncode == 0 else 'FAILED'
                break
            time.sleep(.02)
    except (OSError, subprocess.SubprocessError):
        result.update(status='FAILED', error_summary='process_launch_or_protection_failed')
    finally:
        stop()
        for thread in threads:
            thread.join(timeout=2)
        if any(thread.is_alive() for thread in threads):
            result.update(status='FAILED', error_summary='process_streams_not_closed')
        if process:
            result['exit_code'] = process.returncode
            if process.stdin and not process.stdin.closed:
                process.stdin.close()
            for stream in (process.stdout, process.stderr):
                if stream and not stream.closed:
                    stream.close()
        result['duration_ms'] = max(0, (time.monotonic_ns() - started) // 1000000)
    result['stdout'] = _text(bytes(buffers[0]), OUTPUT_BYTES)
    remaining = OUTPUT_BYTES - len(result['stdout'].encode('utf-8'))
    result['stderr'] = _text(bytes(buffers[1]), remaining)
    if overflow.is_set():
        result.update(status='FAILED', output_truncated=True, error_summary='process_output_budget')
    return result
