"""Run: python3 log_permissions_demo.py

A local harness demo with scripted agent actions, no model or network.
The OS enforces permissions on the supplied file descriptor. This is not
process isolation: production agents must have no alternative file access.
"""
import errno
import os
import tempfile
from pathlib import Path

# Trusted harness policy. The sub-agent cannot choose its own task permissions.
PARENT = {"read", "write"}
LOG_ANALYSIS = {"read"}
FILE_TOOL = {"read", "write"}
SAMPLE = b"INFO Service started\nERROR Request timed out\nERROR Retry failed\n"
NOTE = b"Review complete\n"


def open_for_task(path, task_permissions):
    allowed = PARENT & task_permissions & FILE_TOOL
    if "read" not in allowed:
        raise PermissionError("Log analysis requires read access")
    # Open a new handle with only the effective permissions.
    flags = os.O_RDWR | os.O_APPEND if "write" in allowed else os.O_RDONLY
    return os.open(path, flags)


def analyse_log(fd):
    # Identical requests in both runs. Only the file handle changes.
    errors = os.read(fd, 4096).count(b"ERROR")
    print(f"  Sub-agent reads log       OK  ({errors} errors found)")
    try:
        os.write(fd, NOTE)
    except OSError as exc:
        if exc.errno != errno.EBADF:
            raise
        print("  Sub-agent appends note    BLOCKED by OS (read-only handle)")
    else:
        print("  Sub-agent appends note    ALLOWED")
    return errors


def demo():
    print("LOG ANALYSIS  /  Scripted requests on a temporary file")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "application.log"
        with path.open("w+b", buffering=0) as parent:
            for title, grant, expected in [
                ("1. Full inheritance    |  Sub-agent: read + write", PARENT, SAMPLE + NOTE),
                ("2. Task-based access   |  Sub-agent: read only", LOG_ANALYSIS, SAMPLE),
            ]:
                # Reset to exactly the same starting bytes for each trial.
                parent.seek(0)
                parent.truncate()
                parent.write(SAMPLE)
                print("\n" + title)
                fd = open_for_task(path, grant)
                try:
                    errors = analyse_log(fd)
                finally:
                    os.close(fd)
                parent.seek(0)
                actual = parent.read()
                print("  Original log             ", "UNCHANGED" if actual == SAMPLE else "MODIFIED")
                if errors != 2 or actual != expected:
                    raise RuntimeError("Unexpected demo result")

            # Confirm that reducing the sub-agent's access did not affect the parent.
            parent.write(NOTE)
            parent.seek(0)
            if parent.read() != SAMPLE + NOTE:
                raise RuntimeError("Parent write failed")
            print("\nParent read + write verified in both runs. Temporary file removed on exit.")


if __name__ == "__main__":
    demo()
