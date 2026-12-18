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
    return txt(label,24,30,14,'#aaa')+f'<path d="M1 46H{w-1}" stroke="#262626"/>'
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
    body=surface(880,500)+bar('~/eduardo')+txt('profile · br',736,30,14,'#aaa',120)+orb()
    body+=txt('São Paulo, Brazil',56,307,15,'#aaa')+txt('Eduardo Inocencio',56,353,42,'#f5f5f5',768)
    body+=txt('Tech Lead · AI Engineering · Automation',56,385,19,'#ddd',768)
    body+=txt('Software, data and AI solutions from design to deployment.',56,423,16,'#aaa',768)
    body+=txt('Python · FastAPI · React · TypeScript · SQL · Azure',56,460,15,'#aaa',768)
    body+=txt('$',56,486,16,'#aaa')+'<rect x="73" y="471" width="9" height="17" fill="#eee"><animate attributeName="opacity" values="1;1;0;0" dur="1.1s" repeatCount="indefinite"/></rect>'
    write('hero.svg',svg('Eduardo Inocencio · Tech Lead · AI Engineering · Automation · São Paulo, Brazil',880,500,body))
def button(label,name):
    write('btn-'+name+'.svg',svg(label,170,40,surface(170,40)+txt(label,12,26,15,'#ddd',146)))
def projects(data):
    for p in data:
        b=surface(880,158)+bar(f'[{p["index"]}] ~/{p["slug"]}')
        b+=txt(p['status'],730,30,13,'#ccc',130)
        b+='<rect x="24" y="66" width="70" height="68" rx="7" fill="#151515" stroke="#343434"/>'
        b+=txt(p['symbol'],33,105,16,'#ddd',54)
        b+=txt(p['title'],114,88,23,'#eee',730)+txt(p['description'],114,115,16,'#bbb',730)+txt(p['stack'],114,140,13,'#999',730)
        write('proj-'+p['slug']+'.svg',svg(p['title']+' · '+p['status']+' · '+p['description'],880,158,b))
def wrap(s,size,width):
    lines=[];line=''
    for word in s.split():
        candidate=(line+' '+word).strip()
        if line and measure(candidate,size)>width:lines.append(line);line=word
        else:line=candidate
    if line:lines.append(line)
    return lines

def stack(rows):
    entries=[(label,wrap(value,15,596)) for label,value in rows]
    heights=[max(48,22+len(lines)*20) for _,lines in entries]
    h=64+sum(heights);b=surface(880,h)+bar('~/technology-stack');y=76
    for i,((label,lines),height) in enumerate(zip(entries,heights)):
        b+=txt(label,24,y+13,15,'#eee',210)
        for j,line in enumerate(lines):b+=txt(line,248,y+13+j*20,15,'#bbb',606)
        y+=height
        if i<len(entries)-1:b+=f'<path d="M24 {y-5}H856" stroke="#252525"/>'
    write('stack.svg',svg('Technology stack',880,h,b))
def music(tracks):
    for i,p in enumerate(tracks,1):
        b=surface(880,124)+f'<image x="18" y="18" width="88" height="88" href="{p["art"]}"/>'
        b+=txt(f'[{i:02}] ~/listening',124,30,13,'#999')+txt(p['title'],124,58,22,'#eee',450)+txt(p['artist'],124,83,15,'#bbb',450)+txt(p['album'],124,106,12,'#999',450)
        for j in range(12):
            x=630+j*7;hi=8+(j*17+i*11)%36
            b+=f'<rect x="{x}" y="{62-hi/2}" width="3" height="{hi}" rx="1" fill="#aaa"><animate attributeName="height" values="{hi};{max(4,hi//3)};{hi}" dur="{.8+j*.04:.2f}s" begin="-{j*.1:.1f}s" repeatCount="indefinite"/></rect>'
        b+=txt('Spotify',754,68,15,'#ddd',104)
        write('music-'+str(i)+'.svg',svg(p['title']+' · '+p['artist']+' · '+p['album'],880,124,b))
def main():
    data=json.loads((HERE/'profile.json').read_text())
    hero();projects(data['projects']);stack(data['stack']);music(data['tracks'])
    for label,name in [('01 / Featured projects','featured'),('03 / GitHub activity','activity-heading'),('04 / Listening','listening-heading')]:
        write(name+'.svg',svg(label,880,42,txt(label,12,29,18,'#bbb',850)))

    for label,name in [('Portfolio · WIP','portfolio'),('LinkedIn','linkedin'),('Email','email'),('Medium','medium')]:button(label,name)
    write('contact.svg',svg('Let’s connect · LinkedIn, Email, Medium',880,80,surface(880,80)+txt("Let's connect",355,34,20,'#eee',170)+txt('Eduardo Inocencio · São Paulo, Brazil',262,61,15,'#aaa',356)))
if __name__=='__main__':main()
