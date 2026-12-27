"""Generate autonomous deep-field SVGs. Python 3.10+, Pillow and NumPy."""
import base64
import io
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

root = Path(__file__).resolve().parent
src = {p.stem: Image.open(p).convert('RGB') for p in (root / 'sources').glob('*.jpg')}
out = root / 'assets'
out.mkdir(exist_ok=True)
definitions = []


def asset(name, im, width, height, fmt='PNG'):
    data = io.BytesIO()
    im.save(data, fmt, quality=95, optimize=True)
    uri = 'data:image/' + fmt.lower() + ';base64,' + base64.b64encode(data.getvalue()).decode()
    definitions.append(f'<image id="{name}" width="{width}" height="{height}" preserveAspectRatio="none" href="{uri}"/>')


def ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def animate(attr, values, duration, offset=0, keys=''):
    times = f' keyTimes="{keys}"' if keys else ''
    extra = f'dur="{duration}s" begin="-{offset}s" repeatCount="indefinite" values="{values}"{times}/>'
    if attr in ('scale','translate'):
        return f'<animateTransform attributeName="transform" type="{attr}" ' + extra
    return f'<animate attributeName="{attr}" ' + extra


def sprite(name, source, x, y, radius):
    im = src[source]
    k = im.width / 600
    box = tuple(round(v*k) for v in (x-radius, y-radius, x+radius, y+radius))
    a = np.asarray(im.crop(box)).astype(float)
    yy, xx = np.mgrid[-1:1:complex(len(a)), -1:1:complex(len(a[0]))]
    alpha = ease((1-np.hypot(xx, yy))/.53) * ease((a.max(2)-16)/48)
    rgb = np.clip((a-14)*1.13,0,255)
    patch = Image.fromarray(np.uint8(np.dstack((rgb,255*alpha))))
    patch.thumbnail((640,640))
    asset(name, patch, 200, 200)


asset('sky', src['webb'].resize((2304,960), Image.Resampling.LANCZOS), 1440,600,'JPEG')
for i, spec in enumerate([('euclid',43,197,26),('euclid',453,140,66),('euclid',98,174,28),
                          ('euclid',547,238,24),('roman',291,122,92),('roman',228,87,20),
                          ('euclid',226,86,43),('euclid',424,258,16),('webb',90,37,29)]):
    sprite('s'+str(i), *spec)
cloud = ImageOps.grayscale(src['nebula'].resize((750,420)))
asset('dust', ImageOps.colorize(cloud,'#000007','#685084'),1300,700,'JPEG')
rng = np.random.default_rng(42)
y,x = np.mgrid[0:650,0:1200]
noise = sum(np.asarray(Image.fromarray(rng.normal(size=(n,2*n)).astype('f')).resize((1200,650),3))*amp
            for n,amp in [(6,14),(17,6),(44,3)])
edge = np.minimum.reduce([x,1199-x,y*1.6,(470-y)*1.05])
mask = ease((edge+noise)/124)*ease(edge/38)
asset('edge',Image.fromarray(np.uint8(mask*255)),1200,650)
definitions.append('<mask id="fade" maskUnits="userSpaceOnUse" x="0" y="0" width="1200" height="650"><use href="#edge"/></mask>')
definitions.append('<radialGradient id="halo"><stop stop-color="#fff"/><stop offset=".14" stop-color="#b2d8ff" stop-opacity=".85"/><stop offset="1" stop-color="#657dff" stop-opacity="0"/></radialGradient>')
definitions.append('<linearGradient id="tail"><stop stop-color="#78aaff" stop-opacity="0"/><stop offset="1" stop-color="#f8ffff"/></linearGradient>')
sky = ['<g mask="url(#fade)"><rect width="1200" height="480" fill="#060911"/>']
sky.append('<g transform="translate(600 216)"><g>'+animate('scale','1;1.075;1',150))
sky.append('<use href="#sky" x="-720" y="-300"/></g></g>')
sky.append('<g style="mix-blend-mode:screen">'+animate('opacity','0;0;.46;0;0',150,0,'0;.58;.69;.81;1'))
sky.append('<use href="#dust" x="-50" y="-130"/></g>')
random.seed(81)
for j in range(3):
    for phase in [0,25,50]:
        sky.append('<g transform="translate(600 210)"><g>'+animate('scale','0.52;0.84;1.45;2.65',75,phase))
        sky.append(animate('opacity','0;1;1;0',75,phase,'0;.19;.74;1'))
        for _ in range(55):
            xx, yy = random.randint(-570,570), random.randint(-225,225)
            size = random.uniform(2,12)
            ref = random.choice([0,2,3,7,8])
            sky.append(f'<use href="#s{ref}" transform="translate({xx} {yy}) scale({size/200:.4f}) translate(-100 -100)"/>')
        sky.append('</g></g>')
# Each object travels outwards from one vanishing point, then resets while invisible.
objects = [(1,290,-62,292,74),(0,-315,71,144,82),(6,-210,-106,205,61),(3,310,88,103,88),
           (2,-280,29,148,104),(8,-260,-67,111,93),(7,130,104,75,80),(4,-232,-23,375,12),
           (5,174,81,114,41),(2,262,-90,105,19),(0,209,45,158,143),(3,-196,77,93,126),
           (8,201,-58,139,8),(6,240,92,196,119),(1,-320,-45,265,135),(7,-111,-36,70,21)]
for ref,dx,dy,w,offset in objects:
    sky.append('<g transform="translate(600 210)"><g>')
    sky.append(animate('scale','.28;.46;.72;1.06;1.6;2.65;4.8',150,offset))
    sky.append(animate('opacity','0;.95;1;0',150,offset,'0;.25;.72;1'))
    sky.append(f'<use href="#s{ref}" transform="translate({dx} {dy}) scale({w/200}) translate(-100 -100)"/></g></g>')
# A brief optical lens, supernova and comet.
sky.append('<g transform="translate(730 182)">'+animate('opacity','0;0;1;0;0',150,0,'0;.30;.36;.43;1'))
sky.append('<circle r="33" fill="#060914"/><g fill="none" stroke="#abd3ff">')
for r in range(34,43):
    sky.append(f'<circle r="{r}" opacity="{.75/(r-33)}" stroke-dasharray="83 10 57 13" transform="rotate({r*2})"/>')
sky.append('</g></g><g transform="translate(365 144)">'+animate('opacity','0;0;1;.18;0;0',150,0,'0;.127;.132;.15;.18;1'))
sky.append('<circle r="49" fill="url(#halo)"/><use href="#s8" x="-100" y="-100" transform="scale(.78)"/></g>')
sky.append('<g>'+animate('translate','-100 0;-100 0;1420 400;1420 400',150,0,'0;.835;.894;1'))
sky.append('<g transform="rotate(14.74)"><path d="M-145 -3 L0 0 L-145 3Z" fill="url(#tail)"/><circle r="9" fill="url(#halo)"/></g></g></g>')
# Free stars are deliberately outside the photographic mask, behind the credits.
for i in range(280):
    xx,yy = random.randrange(8,1192),random.randrange(270,632)
    radius = random.uniform(.45,1.65)
    a = random.uniform(.32,.94)*(.43 if 445<yy<593 and 90<xx<1110 else 1)
    sky.append(f'<g transform="translate({xx} {yy})"><g opacity="{a:.2f}">')
    sky.append(animate('translate','0 0;5 12;0 0',random.choice([30,50,75]),i%30))
    if i%11==0:
        sky.append('<circle r="9" fill="url(#halo)"/>')
    sky.append(f'<circle r="{radius:.2f}" fill="#cee0ff"/></g></g>')
for xx,yy,w in [(72,482,62),(1114,541,94),(268,603,41),(896,429,49),(1034,607,31)]:
    sky.append(f'<g transform="translate({xx} {yy})">'+animate('opacity','.42;1;.42',15,xx%15))
    sky.append(f'<use href="#s8" transform="scale({w/200}) translate(-100 -100)"/></g>')

credits = [
 'COSMOS Field  ·  NASA, ESA, CSA, STScI, R. Naidu (MIT), Image Processing: J. DePasquale (STScI)',
 'Abell 3128  ·  ESA/Euclid/Euclid Consortium/NASA, image processing by J.-C. Cuillandre and E. Bertin',
 'Fornax A  ·  NASA, STScI, Caltech/IPAC; Image Processing: Alyssa Pagan (STScI), Joseph DePasquale (STScI),',
 'Robert Hurt (Caltech/IPAC), Dario Fadda (STScI), Maxime Rizzo (NASA-GSFC)',
 'NGC 602  ·  ESA/Webb, NASA &amp; CSA, P. Zeidler, E. Sabbi, A. Nota']
for mobile in (False,True):
    height = 940 if mobile else 650
    size = 32 if mobile else 17
    lines = credits
    if mobile:
        lines = []
        for row, split in zip(credits, ['Image Processing', 'image processing', 'Image Processing', 'Dario Fadda', 'P. Zeidler']):
            head, tail = row.split(split, 1)
            lines.extend([head.strip(), split + tail])
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}">',
           '<title>Infinite Universe · Webb / Euclid / Roman</title>', '<defs>', *definitions, '</defs>', *sky]
    if mobile:
        for i in range(95):
            svg.append(f'<circle cx="{random.randrange(1200)}" cy="{random.randrange(611,930)}" r="2" fill="#a2bcdf" opacity=".46"/>')
    svg.append(f'<g font-family="Arial,sans-serif" font-size="{size}" text-anchor="middle" fill="#dae4f3" stroke="#0d1117" stroke-width="{size*.22}" paint-order="stroke">')
    for j,line in enumerate(lines):
        svg.append(f'<text x="600" y="{466+j*(46 if mobile else 28)}">{line}</text>')
    svg.append('</g></svg>')
    name = 'universe-mobile.svg' if mobile else 'universe.svg'
    (out / name).write_text(''.join(svg), encoding='utf8')
