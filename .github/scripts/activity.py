"""Update the public GitHub contribution calendar as an SVG."""
from build_profile import svg,surface,txt,write
import json,os,sys,urllib.request
from datetime import date

def placeholder():
    body=surface(880,120)+txt('GitHub activity',24,32,16,'#aaa')+txt('Calendar updates daily via GitHub Actions.',24,75,18,'#ddd',830)
    write('contributions.svg',svg('GitHub activity · updates via GitHub Actions',880,120,body))

def update():
    token=os.environ.get('GITHUB_TOKEN')
    if not token:raise RuntimeError('GITHUB_TOKEN is required')
    query='''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
    data=json.dumps({'query':query,'variables':{'login':'EduardoVitorInocencio'}}).encode()
    req=urllib.request.Request('https://api.github.com/graphql',data=data,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'profile-activity'})
    with urllib.request.urlopen(req,timeout=40) as res:payload=json.load(res)
    if payload.get('errors'):raise RuntimeError(str(payload['errors']))
    cal=payload['data']['user']['contributionsCollection']['contributionCalendar']
    weeks=cal['weeks'];w=880;h=240
    body=surface(w,h)+txt('~/contributions',24,30,14,'#aaa')+f'<path d="M1 46H879" stroke="#262626"/>'
    body+=txt(f'{cal["totalContributions"]:,} contributions in the last year',24,76,17,'#eee',830)
    colors=['#202020','#484848','#747474','#aaa','#eee']
    cell=min(14,790/max(1,len(weeks))-2)
    for i,week in enumerate(weeks):
        for j,day in enumerate(week['contributionDays']):
            d=date.fromisoformat(day['date']);row=(d.weekday()+1)%7
            n=day['contributionCount'];level=0 if n==0 else 1 if n<3 else 2 if n<6 else 3 if n<10 else 4
            x=64+i*(cell+2);y=94+row*(cell+2)
            body+=f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2" fill="{colors[level]}"><title>{day["date"]}: {n}</title></rect>'
    body+=txt('Updated '+date.today().isoformat(),24,226,13,'#999')
    write('contributions.svg',svg(f'{cal["totalContributions"]} GitHub contributions in the last year',w,h,body))
if __name__=='__main__':
    if '--placeholder' in sys.argv:placeholder()
    else:update()
