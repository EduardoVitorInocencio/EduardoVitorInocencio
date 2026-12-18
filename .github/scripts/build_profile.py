"""Build the GitHub profile SVGs. Uses only Python's standard library."""
from pathlib import Path
from html import escape
import json, math, sys

ROOT=Path(__file__).resolve().parents[2] if Path(__file__).parent.name=='scripts' else Path(__file__).resolve().parent
HERE=Path(__file__).resolve().parent
FONT=json.loads((HERE/'geist-pixel-glyphs.json').read_text())
GLYPHS=FONT['glyphs']
OUT=ROOT/'src'/'ascii'
OUT.mkdir(parents=True,exist_ok=True)

def esc(s):return escape(str(s),quote=True)
def measure(s,size):return sum(GLYPHS.get(c,GLYPHS['?'])[0] for c in s)*size/FONT['units']
def txt(s,x,y,size=16,color='#ddd',max_width=None):
    if max_width and measure(s,size)>max_width:size*=max_width/measure(s,size)
    scale=size/FONT['units'];pos=0;parts=[]
    for c in s:
        width,d=GLYPHS.get(c,GLYPHS['?'])
        if d:parts.append(f'<path transform="translate({pos} 0)" d="{d}"/>')
        pos+=width
    return f'<g fill="{color}" transform="translate({x} {y}) scale({scale:.6f})">{"".join(parts)}</g>'
def svg(label,w,h,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title"><title id="title">{esc(label)}</title>{body}</svg>\n'
def surface(w,h):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="9" fill="#0a0a0a" stroke="#303030"/>'
def write(name,s): (OUT/name).write_text(s,encoding='utf-8')
def bar(label,w=880):
    return txt(label,18,22,13,'#aaa')+f'<path d="M1 32H{w-1}" stroke="#262626"/>'
def orb():
    out=[];frames=14;count=560
    for frame in range(frames+1):
        t=frame/frames*math.tau;points=[]
        for i in range(count):
            v=1-2*(i+.5)/count;lat=math.acos(v);lon=i*2.3999632297
            r=76*(1+.075*math.sin(5*lat+3*lon+t)+.03*math.cos(8*lat-t*2))
            x=r*math.sin(lat)*math.cos(lon+t);y=r*math.cos(lat);z=r*math.sin(lat)*math.sin(lon+t)
            f=460/(460-z);px=440+x*f;py=165+y*f
            points.append(f'M{px:.1f} {py:.1f}h1.8v1.8h-1.8z')
        out.append(''.join(points))
    anim=';'.join(out)
    body=f'<path fill="#d0d0d0" opacity=".7" d="{out[0]}"><animate attributeName="d" dur="9s" repeatCount="indefinite" values="{anim}"/></path>'
    for k,ang in enumerate([-27,13,43]):
        body+=f'<g transform="translate(440 165) rotate({ang})"><ellipse rx="{133+k*10}" ry="{29+k*7}" fill="none" stroke="#999" stroke-opacity=".65" stroke-width="1"/><circle r="2.5" fill="#eee"><animateMotion dur="{7+k*2}s" repeatCount="indefinite" path="M{133+k*10} 0 A{133+k*10} {29+k*7} 0 1 1 -{133+k*10} 0 A{133+k*10} {29+k*7} 0 1 1 {133+k*10} 0"/></circle></g>'
    return body
def hero():
    # The contact strip follows this panel in README.md. Its four images
    # are separate links, so each destination stays independently clickable.
    body='<path d="M.5 199 V9 Q.5 .5 9 .5 H871 Q879.5 .5 879.5 9 V199" fill="#0a0a0a" stroke="#303030"/>'
    body+=bar('~/eduardo')+txt('São Paulo, Brazil',724,22,13,'#aaa',138)
    body+='<g transform="translate(688 110) scale(.74) translate(-440 -165)">'+orb()+'</g>'
    body+=txt('Eduardo Inocencio',24,76,38,'#f5f5f5',510)
    body+=txt('Tech Lead · AI Engineering · Automation',24,106,19,'#ddd',515)
    body+=txt('Software, data and AI solutions from design to deployment.',24,140,16,'#bbb',510)
    body+=txt('Python · FastAPI · React · TypeScript · SQL · Azure',24,173,15,'#aaa',510)
    write('hero.svg',svg('Eduardo Inocencio · Tech Lead · AI Engineering · Automation · São Paulo, Brazil',880,200,body))
def button(label,name):
    left=name=='portfolio';right=name=='medium'
    d='M.5 .5 H219.5 V32 Q219.5 41.5 210 41.5 H9 Q.5 41.5 .5 32 Z' if left else ('M.5 .5 H219.5 V32 Q219.5 41.5 210 41.5 H.5 Z' if right else 'M.5 .5 H219.5 V41.5 H.5 Z')
    if left:d='M.5 .5 H219.5 V41.5 H9 Q.5 41.5 .5 33 Z'
    body=f'<path d="{d}" fill="#141414" stroke="#303030"/>'
    x=round((220-measure(label,15))/2,2)
    body+=txt(label,x,26,15,'#ddd',200)
    write('btn-'+name+'.svg',svg(label,220,42,body))
def projects(data):
    for p in data:
        b=surface(880,112)+bar(f'[{p["index"]}] ~/{p["slug"]}')
        b+=txt(p['status'],730,22,13,'#ccc',130)
        b+='<rect x="18" y="44" width="50" height="50" rx="6" fill="#151515" stroke="#343434"/>'
        b+=txt(p['symbol'],23,73,14,'#ddd',40)
        b+=txt(p['title'],82,54,22,'#eee',760)+txt(p['description'],82,77,15,'#bbb',760)+txt(p['stack'],82,98,13,'#999',760)
        write('proj-'+p['slug']+'.svg',svg(p['title']+' · '+p['status']+' · '+p['description'],880,112,b))
def wrap(s,size,width):
    lines=[];line=''
    for word in s.split():
        candidate=(line+' '+word).strip()
        if line and measure(candidate,size)>width:lines.append(line);line=word
        else:line=candidate
    if line:lines.append(line)
    return lines

def stack(rows):
    entries=[(label,wrap(value,15,620)) for label,value in rows]
    heights=[max(30,10+len(lines)*18) for _,lines in entries]
    h=43+sum(heights);b=surface(880,h)+bar('~/technology-stack');y=35
    for i,((label,lines),height) in enumerate(zip(entries,heights)):
        b+=txt(label,18,y+16,15,'#eee',220)
        for j,line in enumerate(lines):b+=txt(line,244,y+16+j*18,15,'#bbb',620)
        y+=height
        if i<len(entries)-1:b+=f'<path d="M18 {y-2}H862" stroke="#252525"/>'
    write('stack.svg',svg('Technology stack',880,h,b))
def music(tracks):
    for i,p in enumerate(tracks,1):
        b=surface(880,88)+f'<image x="12" y="12" width="64" height="64" href="{p["art"]}"/>'
        b+=txt(f'[{i:02}]',88,21,12,'#999')+txt(p['title'],88,42,20,'#eee',470)+txt(p['artist'],88,59,14,'#bbb',470)+txt(p['album'],88,76,12,'#999',470)
        for j in range(12):
            x=630+j*7;hi=8+(j*17+i*11)%28
            b+=f'<rect x="{x}" y="{44-hi/2}" width="3" height="{hi}" rx="1" fill="#aaa"><animate attributeName="height" values="{hi};{max(4,hi//3)};{hi}" dur="{.8+j*.04:.2f}s" begin="-{j*.1:.1f}s" repeatCount="indefinite"/></rect>'
        b+=txt('Spotify',754,49,15,'#ddd',104)
        write('music-'+str(i)+'.svg',svg(p['title']+' · '+p['artist']+' · '+p['album'],880,88,b))
def main():
    data=json.loads((HERE/'profile.json').read_text())
    hero();projects(data['projects']);stack(data['stack']);music(data['tracks'])
    for label,name in [('01 / Featured projects','featured'),('03 / GitHub activity','activity-heading'),('04 / Listening','listening-heading')]:
        write(name+'.svg',svg(label,880,30,txt(label,12,22,16,'#bbb',850)))

    for label,name in [('Portfolio · WIP','portfolio'),('LinkedIn','linkedin'),('Email','email'),('Medium','medium')]:button(label,name)
    write('contact.svg',svg('Let’s connect · LinkedIn, Email, Medium',880,80,surface(880,80)+txt("Let's connect",355,34,20,'#eee',170)+txt('Eduardo Inocencio · São Paulo, Brazil',262,61,15,'#aaa',356)))
if __name__=='__main__':main()
