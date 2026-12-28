"""Read-only check of the Win64 Unity 2022.3 combat silhouette resource."""
import hashlib
from pathlib import Path
import runpy
import struct


_atlas = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'Player/Atlas/scan.py'))
_objects, _resources = _atlas['objects'], _atlas['resource_map']
_u32, _text, _require = _atlas['u32'], _atlas['text'], _atlas['require']
KEY = 'combatsilhouette'
NAME = 'Hidden/DuskTown/CombatSilhouette'


def _programs(body, name):
    # Shader.m_Name may be empty. Use the length-prefixed SerializedShader name.
    encoded = name.encode('utf8')
    pos = body.find(struct.pack('<I', len(encoded)) + encoded)
    _require(pos >= 0 and pos % 4 == 0, 'Missing shader name: ' + name)
    _, pos = _text(body, pos)
    _, pos = _text(body, pos)  # custom editor
    _, pos = _text(body, pos)  # fallback name
    # This shader declares no dependencies or pipeline-specific custom editors.
    _require(body[pos:pos+8] == bytes(8), 'Unexpected shader dependencies')
    pos += 12  # plus aligned disableNoSubshadersMessage

    def array():
        nonlocal pos
        count = _u32(body, pos)
        pos += 4
        _require(0 < count <= (len(body) - pos) // 4, 'Empty or truncated shader array')
        result = struct.unpack_from(f'<{count}I', body, pos)
        pos += count * 4
        return result

    platforms = array()
    tables = []
    for _ in range(3):  # offsets, compressed lengths, uncompressed lengths
        _require(_u32(body, pos) == len(platforms), 'Shader platform table mismatch')
        pos += 4
        tables.append([array() for _ in platforms])
    size = _u32(body, pos)
    pos += 4
    _require(0 < size <= len(body) - pos, 'Missing shader blob')
    for offsets, packed, unpacked in zip(*tables, strict=True):
        for start, length, raw in zip(offsets, packed, unpacked, strict=True):
            _require(length and raw and start + length <= size and
                     any(body[pos+start:pos+start+length]), 'Missing compiled shader program')
    return list(platforms), size


def verify(data: Path) -> dict:
    index = _resources(_objects(data / 'globalgamemanagers'))
    _require(KEY in index, 'Missing Resources.Load key: ' + KEY)
    oid = index[KEY]
    tid, body = _objects(data / 'resources.assets')[oid]
    _require(tid == 48 and all(p in body for p in (b'_HeroMask', b'_Ink', b'_Rim')),
             'Expected CombatSilhouette Shader (48) and mask properties')
    platforms, size = _programs(body, NAME)
    return dict(key=KEY, name=NAME, path_id=oid, class_id=tid, platforms=platforms,
                program_bytes=size, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
