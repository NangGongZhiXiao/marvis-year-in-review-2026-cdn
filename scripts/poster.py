from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import os,sys,re,json,datetime
if len(sys.argv)!=4:sys.exit('用法：python3 scripts/poster.py <card.json> <输出目录> <已下载底图目录>')
data=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
target=Path(sys.argv[2])
if not data.get('night'):data.pop('night',None)
def compact(t):return re.sub(r'\s+','',t)
raw=compact(Path(sys.argv[1]).with_name("report.md").read_text(encoding="utf-8-sig"))
def original(k,t):
 if not isinstance(t,str) or compact(t) not in raw:raise ValueError(k+" 请选原报告连续原文")
for k in ("intro","bio","truth","quote","slot","rhythm"):
 if data.get(k):original(k,data[k])
original("title",data["title"])
data['finds']=[('',v) if isinstance(v,str) else v for v in data['finds']]
for h,t in data['finds']:
 if h:original('finds',h)
 original('finds',t)
for k in ("what","line"):
 if data.get("night",{}).get(k):original("night."+k,data["night"][k])
base=Path(sys.argv[3])
def safe(t):
 if not isinstance(t,str) or not t.strip() or re.search(r'/Users/|/home/|[a-zA-Z]:\\|https?://|[\w.+-]+@[\w.-]+|(?<!\d)1[3-9]\d{9}(?!\d)',t):raise ValueError('请核对原稿和脱敏')
 return t.strip()
from functools import lru_cache
paths=[(os.getenv('MARVIS_FONT',''),0),('/System/Library/Fonts/PingFang.ttc',0),('C:/Windows/Fonts/msyh.ttc',0),('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',2),('/System/Library/Fonts/STHeiti Light.ttc',0)]
if sys.platform=='darwin':
 import glob
 more=glob.glob('/System/Library/AssetsV2/*Font*/*/AssetData/**/PingFang*.ttc',recursive=True)
 paths[2:2]=[(p,0) for p in sorted(more)]+[('/System/Library/Fonts/Supplemental/PingFang.ttc',0)]
fontpath,idx=next(((p,i) for p,i in paths if Path(p).is_file()),('',0))
if not fontpath:sys.exit('请用 MARVIS_FONT 指定中文字体')
if 'pingfang' in Path(fontpath).name.lower():
 for i in range(64):
  try:family,style=ImageFont.truetype(fontpath,40,index=i).getname()
  except OSError:break
  if family in ('PingFang SC','苹方-简','苹方 简') and style.lower() in ('regular','常规体','常规'):
   idx=i
   break
@lru_cache(128)
def font(z):return ImageFont.truetype(fontpath,z,index=idx)
n=data['count'];dt=datetime.date.fromisoformat(data['date'])
if dt.year!=2026 or dt>datetime.date.today():raise ValueError('统计截止日期')
types=data['types']
if set(types)!={'图片','文档','视频','其他'}:raise ValueError('请对照原报告填写图片、文档、视频、其他四类')
if types and (sum(types.values())!=n or any(type(i)!=int or i<0 for i in types.values())):raise ValueError('分类合计错误')
months=data['months']
count=n
if len(months)!=12 or any(type(v)!=int or v<0 for v in months) or sum(months)!=n or any(months[dt.month:]):raise ValueError('月份合计错误')
for k in ('weekday','hour'):
    if data.get(k):original(k,data[k])
night=data.get('night')
if night:
    stamp=datetime.datetime.fromisoformat(night['time'])
    if stamp.hour>=6 or stamp.year!=2026 or stamp.date()>dt or not months[stamp.month-1]:raise ValueError('深夜记录冲突')
tags=data['labels']
if len(tags)!=6:raise ValueError('需要六个标签')
for tag in tags:original('标签',safe(tag))
if len(data['finds'])!=3:raise ValueError('需三条发现')

# 长图同款：单一常规字形，标题只加一像素描边。
print('Font:',*font(45).getname(), 'index',idx)
pages=[]
def page(number):
    path=base/f'page{number}.png'
    try:
        with Image.open(path) as template:
            if template.format!='PNG' or template.size!=(1080,1920):
                raise ValueError('底图必须为 1080×1920 的 PNG')
            image=template.convert('RGB')
    except (OSError, ValueError) as exc:
        raise ValueError(f'{path.name} 无法用作底图：{exc}') from exc
    pages.append(image)
    return ImageDraw.Draw(image)

def text(x,y,t,z,color,strong=False,anchor='lt'):
    d.text((x,y),t,font=font(z),fill=color,anchor=anchor,stroke_width=int(strong and z>=45))

def fit(x,y,t,z,width,color,strong=False,anchor='lt'):
    while z>10 and font(z).getlength(t)>width:
        z-=1
    text(x,y,t,z,color,strong,anchor)

def lines(t,f,width):
    # 仅按实际宽度折行，保留英文词和扩展名。
    line=''
    for token in re.findall(r'[.]?[a-zA-Z0-9]+(?:[.:][a-zA-Z0-9]+)*|.',t):
        for part in ([token] if f.getlength(token)<=width else token):
            if line and f.getlength(line+part)>width:
                if part in '，。！？：、）”》」…；' or line[-1] in '「（《“':
                    yield line[:-1].rstrip()
                    line=line[-1]
                else:
                    yield line.rstrip()
                    line=''
            line=(line+part).lstrip()
    if line:yield line

def block(t,x,y,w,h,z,color,gap=1.49,strong=False):
    t=safe(t).replace('\r','').replace('\n','')
    for size in range(z,9,-1):
        f=font(size)
        rows=list(lines(t,f,w))
        step=round(size*gap)
        height=(len(rows)-1)*step+size
        if height<=h and all(f.getlength(l)<=w for l in rows):break
    else:raise ValueError('原稿超出海报可容纳长度')
    # 末行过短时只调行宽，保持字号。
    if len(rows)>1 and f.getlength(rows[-1])<w*.24:
        for width in range(w-size//2,w*2//3,-max(1,size//2)):
            trial=list(lines(t,f,width))
            if len(trial)!=len(rows):break
            rows=trial
            if f.getlength(rows[-1])>=w*.45:break
    if strong and len(rows)==2:
        for i,c in enumerate(t):
            if c in '，；。！？' and max(f.getlength(t[:i+1]),f.getlength(t[i+1:]))<=w:
                rows=[t[:i+1],t[i+1:].strip()]
                break
    top=y+(h-height)//2
    for i,l in enumerate(rows):text(x,top+i*step,l,size,color,strong)

d=page(1)
title=safe(data['title'])
rows=title.splitlines()
if len(rows)==1 and font(92).getlength(title)>493:
    cut=len(title)//2
    rows=[title[:cut],title[cut:]]
if len(rows)>2:raise ValueError('标题最多两行')
if len(rows)==2 and rows[0].endswith('自') and rows[1].startswith('家'):
    rows=[rows[0][:-1],'自'+rows[1]]
z=next(i for i in range(92,10,-1) if max(font(i).getlength(l) for l in rows)<=493)
for i,l in enumerate(rows):
    text(70,round(503-z/2+(i-(len(rows)-1)/2)*1.23*z),l,z,['#362640','#705187'][i],True)
block(data['bio'],108,852,864,236,45,'#392e47',1.56)
text(104,1101,'“',86,'#ad92bf')
block(data['truth'],172,1106,794,180,46,'#54386a',1.47)
z=next(i for i in range(42,9,-1) if max(font(i).getlength(t) for t in tags)<=266)
for i,t in enumerate(tags):text(220+i%3*320,1431+i//3*126,t,z,'#49336b',anchor='mm')

d=page(2)
purple='#412e69'
text(70,201,'今年一共修改了',46,purple)
text(1004,215,'截至 '+dt.isoformat(),34,purple,anchor='rt')
fit(70,300,f'{n:,} 个文件',80,482,purple,True)
fit(586,317,safe(data['size']),55,345,purple)
k=max(types,key=types.get)
summary=f'「{k}」类最多，共 {types[k]:,} 个。' if list(types.values()).count(types[k])==1 else '  ·  '.join(f'{a} {b:,}' for a,b in types.items())
fit(62,423,summary,45,849,purple)
peak='—'
if count:
    active=months[:dt.month]
    ranks=sorted(set(active))
    hi,lo=max(active),min(active)
    peak=str(active.index(hi)+1)+' 月' if active.count(hi)==1 else '并列'
    for j,v in enumerate(months):
        x=94+round(892*j/11)
        if j<dt.month:
            h=14+round(140*ranks.index(v)/max(1,len(ranks)-1))
            c='#7542ba' if v==hi else '#cd5078' if v==lo else '#bfa9e7'
            if v:d.rounded_rectangle((x-21,697-h,x+21,697),radius=min(21,h//2),fill=c)
            if v in (hi,lo) and active.count(v)==1:
                fit(x,664-h,f'{v:,} 个',30,118,c,anchor='mm')
        text(x,735,str(j+1),32,purple,anchor='mm')
    text(540,798,'每月文件数 · 柱高按数量排名',31,'#756487',anchor='mm')
else:text(540,600,'暂无可统计的月度记录',36,purple,anchor='mm')
for j,(v,label) in enumerate([(peak,'高峰月份'),(data.get('weekday'),'高峰星期'),(data.get('hour'),'高峰时段')]):
    x=226+j*313
    fit(x,894,str(v or '—'),62,300,purple,anchor='mm')
    text(x,968,label,37,'#634f88',anchor='mm')
d.line((70,1045,1010,1045),fill='#d7cbea',width=2)
if data.get('rhythm'):block(data['rhythm'],70,1072,940,133,41,purple)
text(70,1390,'深夜记录',47,'#fff8eb',True)
if night:
    text(288,1397,f'{stamp.month} 月 {stamp.day} 日',40,'#fff4f0')
    text(70,1462,stamp.strftime('%H:%M'),122,'#ffeda8',True)
    block(night['what'],70,1611,920,126,49,'#ffeda8')
    block(night['line'],70,1748,920,127,43,'#fffaf4')
else:text(70,1650,'暂无可展示的凌晨文件修改记录',44,'#ffeda8')

d=page(3)
for j,(heading,body) in enumerate(data['finds']):
    block((heading+' ' if heading else '')+body,337 if j==1 else 78,320+j*280,665,217,43,'#403533',1.65)
block(data['quote'],74,1298,930,216,64,'#96364a',1.47,True)
from report_html import write_report
target.mkdir(parents=True,exist_ok=True)
paths=[target/f'{i:02d}.png' for i in range(1,4)]
if any(p.exists() for p in paths):raise ValueError('请用新目录')
write_report(Path(sys.argv[1]).with_name('report.md'),target)
for p,im in zip(paths,pages):im.save(p);print(p,im.size)
