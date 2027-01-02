"""Launch one optional survey producer for the lifetime of this terminal."""
import hashlib
import importlib.util
import secrets
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def cache_root():
    base = Path(os.getenv('XDG_CACHE_HOME', Path.home() / '.cache')) / 'splativerse/planet'
    return Path(os.getenv('SPLATIVERSE_TERRAIN_CACHE', base)).resolve()


def store(path):
    if not path.is_file():
        raise ValueError('Planet cache tools unavailable in this installation.')
    spec = importlib.util.spec_from_file_location("planet_cache", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inspect(args, session=None, folder=None, ray=None):
    manual = session is None and len(args) == 2 and args[0] in ('pin', 'unpin')
    if not manual and (not args or args[0] not in ('status', 'prune', 'verify', 'config', 'get', 'set', 'unset', 'reset')):
        raise ValueError('Use cache status, verify, prune, config, get, set, unset or reset.')
    path = Path(os.getenv('SPLATIVERSE_CACHE_TOOL', ''))
    root = Path(os.environ['SPLATIVERSE_TERRAIN_ROOT']) if os.getenv('SPLATIVERSE_TERRAIN_ROOT') else cache_root()
    return store(path).command(root, *args)


def start(bodies, studies, gpu):
    import fcntl
    worker = bodies.resolve().parent / 'planet/tools/online.py'
    root = studies.resolve()
    work = root / 'out/diffusion'
    python = gpu.absolute() if gpu else work / 'venv/bin/python'
    if not hasattr(os, 'pidfd_open') or not shutil.which('node'):
        raise ValueError('Online terrain requires Linux pidfds and Node')
    if not os.getenv('SPLATIVERSE_HEIGHT_PROVIDER'):
        raise ValueError('Online terrain requires a Planet height provider in the installation')
    if os.getenv('SPLATIVERSE_PLANET_PROFILE'):
        raise ValueError('Choose online terrain or a pinned planet profile')
    model = work / 'terrain-q8.gguf'
    scripts = root / 'planet/scripts/diffusion'
    for path in (worker, worker.with_name('diffusion.mjs'), model, python,
                 scripts / 'generate.py', scripts / 'cube.py', scripts / 'weights.py'):
        if not path.is_file():
            raise ValueError(f'Missing terrain dependency {path}')
    if not os.access(python, os.X_OK):
        raise ValueError(f'Cannot run terrain Python {python}')

    # Cheap invalidation on approach. The producer separately hashes the full
    # weights, guide, runtime and inference sources when preparing raw fields.
    version = hashlib.sha256()
    for path in (worker.with_name('diffusion.mjs'), model, python, *sorted(scripts.glob('*.py')),
                 *sorted(scripts.glob('*.js')), *sorted((root / 'planet/src').glob('*.js')),
                 *sorted((work / 'terrain-diffusion/terrain_diffusion').rglob('*.py'))):
        st = path.stat()
        version.update(f'{path}/{st.st_size}/{st.st_mtime_ns}\n'.encode())
    device = 'gpu' if gpu else 'cpu'
    policy = store(worker.with_name('cache_store.py'))
    parent = cache_root()
    policy.limits(parent)
    cache = parent / (device + '-' + version.hexdigest()[:20])
    if cache.is_symlink():
        raise ValueError('Terrain namespace must be a real directory')
    cache.mkdir(parents=True, exist_ok=True)
    (cache / '.used').touch()
    # The lock follows exec into ray_line. A killed session leaves only
    # unlocked markers which the next collector can reclaim.
    with policy.locked(parent / '.eviction.lock'):
        if any((parent / name).is_symlink() for name in ('.live', '.saved')):
            raise ValueError('Unsafe terrain pin directory')
        lease = parent / '.live' / secrets.token_hex(16)
        lease.mkdir(parents=True, mode=0o700)
        owner = os.open(lease / 'owner', os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        fcntl.flock(owner, fcntl.LOCK_EX)
        os.set_inheritable(owner, True)
    os.environ.update(SPLATIVERSE_TERRAIN_ROOT=str(parent), SPLATIVERSE_TERRAIN_LEASE=str(lease))
    session = tempfile.mkdtemp(prefix='splat-terrain-')
    env = dict(os.environ, SPLATIVERSE_TERRAIN_CACHE=str(cache),
               SPLATIVERSE_TERRAIN_SESSION=session, SPLATIVERSE_TERRAIN_GPU=str(python) if gpu else '')
    log = cache / 'worker.log'
    try:
        with log.open('ab') as output:
            subprocess.Popen([sys.executable, worker, root, str(os.getpid())], env=env,
                             start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=output, stderr=subprocess.STDOUT)
    except OSError:
        os.close(owner)
        os.rmdir(session)
        raise
    os.environ.update(SPLATIVERSE_TERRAIN_CACHE=str(cache), SPLATIVERSE_TERRAIN_SESSION=session)
    print(f'Planet terrain producer ({device}) logging to {log}', file=sys.stderr)
