"""One desktop service owns a workspace on Windows and POSIX hosts."""
import os


def acquire(storage):
    storage.mkdir(parents=True, exist_ok=True)
    handle = (storage / '.desktop-owner.lock').open('a+b')
    try:
        if os.name == 'nt':
            import msvcrt
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b'\0')
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        handle.close()
        raise RuntimeError('Another desktop service already owns this workspace') from error
    return handle
