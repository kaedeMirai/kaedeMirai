from pathlib import Path
from base64 import b64encode
from io import BytesIO
from PIL import Image, ImageOps

root = Path(__file__).parent
(root/'assets').mkdir(exist_ok=True)
shots = [
    ('euclid','Abell 3128','EUCLID', ['ESA/Euclid/Euclid Consortium/NASA,','image processing by J.-C. Cuillandre and E. Bertin']),
    ('roman','Fornax A','ROMAN  /  WFI', ['NASA, STScI, Caltech/IPAC;','Image Processing: Alyssa Pagan (STScI), Joseph DePasquale (STScI),',
     'Robert Hurt (Caltech/IPAC), Dario Fadda (STScI), Maxime Rizzo (NASA-GSFC)']),
    ('webb','COSMOS Field','WEBB  /  NIRCam', ['NASA, ESA, CSA, STScI, R. Naidu (MIT),','Image Processing: J. DePasquale (STScI)']),
    ('nebula','NGC 602','WEBB  /  MIRI', ['ESA/Webb, NASA &amp; CSA, P. Zeidler, E. Sabbi, A. Nota'])]


def gradient(name, stops, color='white', vertical=True):
    points = ''.join(f'<stop offset="{x}%" stop-color="{color}" stop-opacity="{v}"/>' for x,v in stops)
    axis = 'x2="0" y2="1"' if vertical else 'x2="1" y2="0"'
    return f'<linearGradient id="{name}" {axis}>{points}</linearGradient>'


def animation(values, times, attr='opacity'):
    return f'<animate attributeName="{attr}" values="{values}" keyTimes="{times}" dur="60s" repeatCount="indefinite"/>'


for mobile in (False, True):
    w,h = (760,950) if mobile else (1200,820)
    x = w - (42 if mobile else 66)
    rect = f'<rect width="{w}" height="{h}"'
    defs = [gradient('shade',[(0,0),(44,0),(65,.24),(82,.73),(100,.94)],'#080d15')]
    for axis,fade in [('x',8),('y',9)]:
        stops = [(0,0),(fade*.35,.27),(fade,1),(100-fade,1),(100-fade*.35,.27),(100,0)]
        defs.append(gradient(axis,stops,vertical=axis=='y'))
        defs.append(f'<mask id="m{axis}">{rect} fill="url(#{axis})"/></mask>')
    layers, captions = [], []
    for i,(name,title,scope,credit) in enumerate(shots):
        im = Image.open(root/'sources'/f'{name}.jpg')
        size = (1280,1600) if mobile else (2040,1394)
        im = ImageOps.fit(im, size, Image.Resampling.LANCZOS, centering=(.5,.46))
        buf = BytesIO()
        im.save(buf,'JPEG',quality=94,optimize=True)
        data = b64encode(buf.getvalue()).decode()
        defs.append(f'<image id="p{i}" width="{w}" height="{h}" href="data:image/jpeg;base64,{data}"/>')
        if mobile:
            import textwrap
            credit = [s for row in credit for s in textwrap.wrap(row,45)]
        step = 32 if mobile else 26
        baseline = h - (84 if mobile else 78)
        y = baseline - (len(credit) - 1) * step
        text = f'<text x="{x}" y="{y - 62}" fill="#b9d8fa" font-size="{20 if mobile else 16}" letter-spacing="4">{scope}</text>'
        text += f'<text x="{x}" y="{y - 26}" font-size="{42 if mobile else 38}" font-weight="400">{title}</text>'
        for line in credit:
            text += f'<text x="{x}" y="{y}" font-size="{26 if mobile else 21}">{line}</text>'
            y += step
        if i==0:
            op = animation('1;1;0;0;1;1','0;.192;.213;.963;.986;1')
        else:
            a = i*.25
            op = animation('0;0;1;1;0;0',f'0;{a-.037};{a-.014};{a+.192};{a+.213};1')
        captions.append(f'<g opacity="{int(i==0)}">{op}{text}</g>')
    for i in range(5):
        a = i/4
        start = a-.05
        end = a+.25
        times = sorted({0,1,max(0,start),min(1,end)})
        kt = ';'.join(map(str,times))
        phases = [(t-start)/.30 for t in times]
        zoom = ';'.join(str(1.035+.13*t) for t in phases)
        if i==0:
            op = animation('1;1;0;0','0;.25;.26;1')
        elif i==4:
            op = animation('0;0;1','0;.95;1')
        elif i==3:
            op = animation('0;0;1;1','0;.70;.75;1')
        else:
            op = animation('0;0;1;1;0;0',f'0;{start};{a};{end};{end+.01};1')
        cx = w*(.45 if i%2 else .57)
        cy = h*.41
        layers.append(f'<g opacity="{int(i==0)}">{op}<g transform="translate({cx} {cy})"><g>'
                      f'<animateTransform attributeName="transform" type="scale" values="{zoom}" keyTimes="{kt}" dur="60s" repeatCount="indefinite"/>'
                      f'<use href="#p{i%4}" x="{-cx}" y="{-cy}"/></g></g></g>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<title>Deep Field · Abell 3128, Fornax A, COSMOS Field, NGC 602</title>
<defs>{''.join(defs)}</defs><g mask="url(#mx)"><g mask="url(#my)">{''.join(layers)}
{rect} fill="url(#shade)"/></g></g>
<g text-anchor="end" font-family="Arial,sans-serif" fill="#f3f6fb">{''.join(captions)}</g></svg>'''
    filename = 'field-mobile.svg' if mobile else 'field.svg'
    (root/'assets'/filename).write_text(svg,encoding='utf8')
