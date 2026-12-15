"""Linux launcher for the pilot. Refuse network socket creation before imports."""
import ctypes
import errno
import runpy
import socket

lib = ctypes.CDLL('libseccomp.so.2')
lib.seccomp_init.argtypes = [ctypes.c_uint32]
lib.seccomp_init.restype = ctypes.c_void_p
lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
lib.seccomp_load.argtypes = [ctypes.c_void_p]
lib.seccomp_release.argtypes = [ctypes.c_void_p]
ctx = lib.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW
if not ctx:
    raise RuntimeError('Cannot initialize seccomp')
for name in (b'socket', b'connect', b'sendto', b'sendmsg', b'sendmmsg'):
    number = lib.seccomp_syscall_resolve_name(name)
    if number < 0 or lib.seccomp_rule_add(ctx, 0x00050000 | errno.EPERM, number, 0):
        raise RuntimeError('Cannot install offline rules')
if lib.seccomp_load(ctx):
    raise RuntimeError('Cannot load offline rules')
lib.seccomp_release(ctx)
try:
    socket.socket()
except PermissionError:
    print('Offline socket check passed', flush=True)
else:
    raise RuntimeError('Socket creation was allowed')
runpy.run_path('pilot.py', run_name='__main__')
