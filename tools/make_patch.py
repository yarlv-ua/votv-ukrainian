"""Збирає патч української локалізації Voices of the Void.

Використання:
    uv run --with cityhash python tools/make_patch.py <шлях до VotV-WindowsNoEditor.pak> [вихідний .pak]

Що робить:
  1. Читає індекс оригінального архіву гри (pak v11, без стиснення) і дістає з нього
     en/Game.locres та ui_langs.uexp.
  2. Будує uk/Game.locres: усі ключі з англійського файлу + ключі, які розробник забув
     внести в локалізацію (translation/extra_keys.json), з перекладом із translation/en_to_uk.json.
  3. Виправляє назву мови в меню ("Eкраїнська" -> "Українська").
  4. Пакує все разом із пропатченим шрифтом (assets/DroidSansFallback.ufont) у
     VotV-WindowsNoEditor_uk_P.pak.
"""
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from build import load_full, write_locres, write_pak  # noqa: E402

from cityhash import CityHash64  # noqa: E402


def keyhash(s):
    v = CityHash64(s.encode('utf-16-le'))
    return ((v & 0xFFFFFFFF) + ((v >> 32) * 23)) & 0xFFFFFFFF


def srchash(s):
    return zlib.crc32(s.encode('utf-32-le'))


def pak_files(path):
    """Повертає {шлях: (offset, size)} для pak v11 без стиснення."""
    f = open(path, 'rb')
    f.seek(0, 2)
    f.seek(f.tell() - 221)
    ft = f.read(221)
    magic, ver, ioff, isz = struct.unpack_from('<IIqq', ft, 17)
    assert magic == 0x5A6F12E1 and ver == 11, 'Непідтримувана версія архіву'
    f.seek(ioff)
    idx = f.read(isz)
    p = 0

    def rd(fmt, buf, pos):
        return struct.unpack_from(fmt, buf, pos)[0], pos + struct.calcsize(fmt)

    def fs(buf, pos):
        n, pos = rd('<i', buf, pos)
        if n < 0:
            return buf[pos:pos - 2 * n].decode('utf-16-le')[:-1], pos - 2 * n
        return buf[pos:pos + n].decode('latin-1')[:-1], pos + n

    mount, p = fs(idx, p)
    p += 4 + 8
    hasph, p = rd('<I', idx, p)
    if hasph:
        p += 16 + 20
    hasfd, p = rd('<I', idx, p)
    fdoff, p = rd('<q', idx, p)
    fdsz, p = rd('<q', idx, p)
    p += 20
    encsz, p = rd('<I', idx, p)
    enc = idx[p:p + encsz]
    f.seek(fdoff)
    fd = f.read(fdsz)
    q = 0
    out = {}
    nd, q = rd('<i', fd, q)
    for _ in range(nd):
        d, q = fs(fd, q)
        nf, q = rd('<i', fd, q)
        for _ in range(nf):
            fn, q = fs(fd, q)
            eo, q = rd('<i', fd, q)
            v = struct.unpack_from('<I', enc, eo)[0]
            o = eo + 4
            if (v & 0x3F) == 0x3F:
                o += 4
            off = struct.unpack_from('<I' if v & (1 << 31) else '<Q', enc, o)[0]
            o += 4 if v & (1 << 31) else 8
            usz = struct.unpack_from('<I' if v & (1 << 30) else '<Q', enc, o)[0]
            assert (v >> 23) & 0x3F == 0, 'Стиснені файли не підтримуються'
            out[(d + fn)] = (off, usz)
    return f, out


def read_file(f, files, name):
    off, size = files[name]
    f.seek(off + 53)  # пропустити вбудований заголовок FPakEntry
    return f.read(size)


def main():
    game_pak = sys.argv[1]
    out_pak = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'release', 'VotV-WindowsNoEditor_uk_P.pak')
    f, files = pak_files(game_pak)

    tmp = os.path.join(ROOT, 'build')
    os.makedirs(tmp, exist_ok=True)
    en_path = os.path.join(tmp, 'en.locres')
    open(en_path, 'wb').write(read_file(f, files, 'VotV/Content/Localization/Game/en/Game.locres'))

    tr = json.load(open(os.path.join(ROOT, 'translation', 'en_to_uk.json'), encoding='utf-8'))
    extra = {(e['namespace'], e['key']): e['source']
             for e in json.load(open(os.path.join(ROOT, 'translation', 'extra_keys.json'), encoding='utf-8'))}

    nss = load_full(en_path)
    stats = dict(translated=0, untouched=0, stale=0, added=0)
    for _nh, ns, keys in nss:
        for k in keys:
            cur = extra.pop((ns, k[1]), None)
            if cur is not None:  # текст у грі змінено після створення en.locres
                k[2] = srchash(cur)
                k[3] = tr.get(cur, cur)
                stats['stale'] += 1
            elif k[3] in tr:
                k[3] = tr[k[3]]
                stats['translated'] += 1
            else:
                stats['untouched'] += 1
    for (ns, key), src in extra.items():
        if src not in tr:
            continue
        nsent = next(x for x in nss if x[1] == ns)
        nsent[2].append([keyhash(key), key, srchash(src), tr[src]])
        stats['added'] += 1
    uk_path = os.path.join(tmp, 'uk.locres')
    write_locres(nss, uk_path)

    langs = bytearray(read_file(f, files, 'VotV/Content/umg/interfaces/ui_langs.uexp'))
    bad, good = 'Eкраїнська'.encode('utf-16-le'), 'Українська'.encode('utf-16-le')
    if bad in langs:
        langs = langs.replace(bad, good)

    os.makedirs(os.path.dirname(os.path.abspath(out_pak)), exist_ok=True)
    write_pak([
        ('VotV/Content/Localization/Game/uk/Game.locres', open(uk_path, 'rb').read()),
        ('Engine/Content/EngineFonts/Faces/DroidSansFallback.ufont',
         open(os.path.join(ROOT, 'assets', 'DroidSansFallback.ufont'), 'rb').read()),
        ('VotV/Content/umg/interfaces/ui_langs.uexp', bytes(langs)),
    ], out_pak)
    print(stats)
    print('Готово:', out_pak)


if __name__ == '__main__':
    main()
