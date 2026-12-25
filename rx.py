import pathlib, re, colorsys
import xml.etree.ElementTree as ET
from PIL import Image, ImageOps

root = pathlib.Path('app/app_mojo')
main = root / 'src/main'
icon = ImageOps.fit(Image.open('icon.jpg').convert('RGBA'), (512, 512))

def recolor(m):
    h = m.group(1)
    if len(h) in (3, 4):
        h = ''.join(c * 2 for c in h)
    a, rgb = (h[:2], h[2:]) if len(h) == 8 else ('', h)
    r, g, b = (int(rgb[i:i+2], 16) / 255 for i in (0, 2, 4))
    _, light, sat = colorsys.rgb_to_hls(r, g, b)
    if sat > 0.35 and 0.15 < light < 0.85:
        v = min(max(light, 0.4), 0.55)
    elif light < 0.45:
        v = light * 0.6
    else:
        return m.group(0)
    return '#' + a + ('%02X' % round(v * 255)) * 3

color = re.compile(r'(?<=[>"])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?=[<"])')
brand = re.compile(r'(?<![\w/.])(?:(?:mojo|mj) ?launcher|mojo)(?![\w/]|\.\w)', re.I)
new_name = lambda b: 'rx_cpvp' if b[0].lower() == 'mojo' else 'rx_cpvp client'

# Colors and names
for f in main.glob('res/**/*.xml'):
    old = f.read_text(encoding='utf-8')
    new = color.sub(recolor, old)
    if f.parent.name.startswith('values'):
        new = re.sub(r'>[^<]+<', lambda m: brand.sub(new_name, m[0]), new)
    if new != old:
        f.write_text(new, encoding='utf-8')

gradle = root / 'build.gradle'
gradle.write_text(re.sub(r'(["\'])(?:mojo|mj) ?launcher\1', r'\1rx_cpvp client\1',
                         gradle.read_text(), flags=re.I))

# Logos
logo = re.compile(r'pojav|mojo|mjl|logo', re.I)
for f in list(main.rglob('*')):
    if not f.is_file() or not logo.search(f.stem) or '.9.' in f.name or 'discord' in f.name:
        continue
    if f.suffix in ('.png', '.webp'):
        icon.resize(Image.open(f).size).save(f)
        print('Image:', f)
    elif f.suffix == '.xml' and f.parent.name.startswith('drawable') \
            and '<vector' in f.read_text(encoding='utf-8'):
        target = main / 'res/drawable-nodpi'
        target.mkdir(parents=True, exist_ok=True)
        f.unlink()
        icon.save(target / (f.stem + '.png'))

# App name and icon
drawable = main / 'res/drawable-nodpi'
drawable.mkdir(parents=True, exist_ok=True)
icon.save(drawable / 'rx_icon.png')
A = '{http://schemas.android.com/apk/res/android}'
ET.register_namespace('android', A[1:-1])
ET.register_namespace('tools', 'http://schemas.android.com/tools')
tree = ET.parse(main / 'AndroidManifest.xml')
app = tree.getroot().find('application')
entries = [app] + [i for i in app if any(
    c.get(A+'name') == 'android.intent.category.LAUNCHER' for c in i.iter('category'))]
for e in entries:
    e.set(A+'label', 'rx_cpvp client')
    e.set(A+'icon', '@drawable/rx_icon')
    e.set(A+'roundIcon', '@drawable/rx_icon')
tree.write(main / 'AndroidManifest.xml', encoding='utf-8', xml_declaration=True)
