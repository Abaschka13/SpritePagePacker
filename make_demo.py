"""Generate twelve original industrial/fantasy game UI icons; no external artwork."""
from PIL import Image,ImageDraw
from pathlib import Path
import sys,math
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'sprites'
out.mkdir(exist_ok=False)
colors=[('battery','#20364b','#72dfc4'),('ore','#322c4b','#ad83e8'),('gear','#473a32','#edb277'),('crate','#31444b','#80b6c4'),('leaf','#284b41','#8dde80'),('beacon','#433540','#ff8d8d'),('chip','#31444c','#77c6fa'),('compass','#344052','#f3d171'),('bottle','#2f4a54','#7adbf3'),('star','#433d35','#f4e691'),('book','#344656','#84b8e3'),('clock','#3d4055','#c1a6ff')]
for i,(name,bg,fg) in enumerate(colors):
    w=32 if i%3==0 else 40 if i%3==1 else 48;h=32 if i%4==0 else 40 if i%4==1 else 48 if i%4==2 else 36
    # Draw supersampled so border alpha and corners are visibly antialiased.
    s=4;im=Image.new('RGBA',(w*s,h*s));d=ImageDraw.Draw(im);cx=w*s/2;cy=h*s/2;rr=min(w,h)*s*.36
    d.rounded_rectangle((2*s,2*s,(w-2)*s,(h-2)*s),radius=6*s,fill='#131c2a',outline=bg,width=2*s)
    d.rounded_rectangle((5*s,5*s,(w-5)*s,(h-5)*s),radius=4*s,fill=bg)
    def poly(pts,color=fg):d.polygon([(cx+x*rr,cy+y*rr) for x,y in pts],fill=color)
    def ellipse(x,y,r,color=fg):d.ellipse((cx+(x-r)*rr,cy+(y-r)*rr,cx+(x+r)*rr,cy+(y+r)*rr),fill=color)
    def line(pts,color=fg,width=.1):d.line([(cx+x*rr,cy+y*rr) for x,y in pts],fill=color,width=max(1,int(width*rr)))
    if name=='battery':
        poly([(-.58,-.6),(.58,-.6),(.58,.65),(-.58,.65)]);poly([(-.25,-.78),(.25,-.78),(.25,-.52),(-.25,-.52)]);poly([(-.1,-.4),(.38,-.4),(.02,.04),(.24,.04),(-.3,.52),(-.16,.0),(-.36,.0)],bg)
    elif name=='ore':poly([(-.75,.28),(-.42,-.45),(.12,-.79),(.62,-.23),(.78,.28),(.17,.72),(-.45,.62)]);poly([(.12,-.79),(.05,.12),(.78,.28)],'#e4cef7');poly([(.05,.12),(.17,.72),(-.45,.62)],'#8363af')
    elif name=='gear':
        poly([(math.cos(j*math.pi/12)*(.75 if j%3!=1 else .93),math.sin(j*math.pi/12)*(.75 if j%3!=1 else .93)) for j in range(24)]);ellipse(0,0,.37,bg);ellipse(0,0,.21)
    elif name=='crate':poly([(-.72,-.45),(.08,-.76),(.74,-.3),(.72,.53),(-.08,.75),(-.72,.35)]);line([(-.72,-.45),(-.08,-.03),(.74,-.3)],bg,.085);line([(-.08,-.03),(-.08,.75)],bg,.08)
    elif name=='leaf':poly([(-.75,.68),(-.6,-.04),(-.1,-.63),(.76,-.8),(.61,.05),(.04,.62)]);line([(-.75,.68),(.48,-.48)],bg,.1);line([(-.18,.1),(-.38,-.28)],bg,.05)
    elif name=='beacon':poly([(-.57,.62),(.57,.62),(.47,.35),(-.47,.35)]);ellipse(0,-.08,.47);line([(-.7,-.46),(-.48,-.3)]);line([(.65,-.5),(.48,-.3)])
    elif name=='chip':poly([(-.55,-.55),(.55,-.55),(.55,.55),(-.55,.55)]);poly([(-.33,-.33),(.33,-.33),(.33,.33),(-.33,.33)],bg);ellipse(0,0,.18)
    elif name=='compass':ellipse(0,0,.74);ellipse(0,0,.57,bg);poly([(-.3,.35),(-.02,-.58),(.3,-.03),(.0,.56)]);ellipse(0,0,.09,bg)
    elif name=='bottle':poly([(-.21,-.74),(.21,-.74),(.21,-.4),(.5,-.05),(.5,.62),(-.5,.62),(-.5,-.05),(-.21,-.4)]);poly([(-.43,.04),(.43,.04),(.43,.54),(-.43,.54)],'#2e8798');ellipse(-.23,-.03,.12,'#dcfff7')
    elif name=='star':poly([(math.cos(j*math.pi/5-math.pi/2)*(.86 if j%2==0 else .38),math.sin(j*math.pi/5-math.pi/2)*(.86 if j%2==0 else .38)) for j in range(10)])
    elif name=='book':poly([(-.72,-.58),(-.03,-.39),(.72,-.58),(.72,.57),(-.03,.69),(-.72,.57)]);line([(-.03,-.39),(-.03,.69)],bg,.07);line([(-.5,-.2),(-.16,-.1)],bg,.07);line([(.13,-.1),(.5,-.2)],bg,.07)
    else:ellipse(0,0,.74);ellipse(0,0,.54,bg);line([(0,-.41),(0,0),(.38,.19)],fg,.11);ellipse(0,0,.09)
    im.resize((w,h),Image.Resampling.LANCZOS).save(out/(name+'.png'))
