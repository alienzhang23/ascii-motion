"""Original garden scene for render.py."""
import math
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw

W, H = 216, 300
LENGTH = 24
TAU = math.tau
sin, cos = math.sin, math.cos
Y, X = np.mgrid[:H, :W].astype('float32')
rng = np.random.default_rng(42)
grain = rng.normal(size=X.shape).astype('float32')
cloud = cv2.resize(rng.normal(size=(35, 27)).astype('float32'), (W,H), interpolation=cv2.INTER_CUBIC)


def ease(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)


def seasons(t):
    amber = ease((t-4)/5) - ease((t-13)/4)
    snow = ease((t-13)/4) - ease((t-20)/3.8)
    bare = ease((t-9)/6) - ease((t-20)/4)
    return amber, snow, bare


def mix(a, b, k):
    return tuple(round(i+(j-i)*k) for i,j in zip(a,b))


def tint(rgb, factor):
    return tuple(min(255, max(0,round(c*factor))) for c in rgb)


def summer_light(water, t, wave):
    strength = ease(t/1.95)*(1-ease((t-4.6)/2.5))
    if not strength:
        return
    x, y = X[185:], Y[185:]
    # Horizontal facets below the sun, riding the same waves as the reflection.
    dx = x-131-3*wave-2*np.sin(.24*y+2*t)
    dy = y-265-2*sin(2*t)
    glow = np.exp(-(dx/30)**2-(dy/24)**2)
    core = np.exp(-(dx/18)**2-(dy/13)**2)
    facets = (.48*wave + .32*np.sin(y*1.7-x*.13+t*4.6)
              + .2*np.cos(y*2.3+x*.25-t*3.2) + .13*grain[185:])
    glints = np.clip((facets+.43*core-.32)*2.6,0,1)
    trail = np.exp(-(dx/27)**2-((y-251)/43)**2)
    water += strength*(glow*56+core*55)[:,:,None]*np.array([.75,1,.88])
    water += strength*((trail+core)*glints*240)[:,:,None]*np.array([1,.98,.79])


def frame(t):
    amber, snow, bare = seasons(t)
    phase = TAU*t/LENGTH
    rand = random.Random(38)
    pick = rand.uniform
    def color(green, red, white):
        return mix(mix(green, red, amber), white, snow)

    sky = color((122,201,195),(246,161,100),(101,137,176))
    horizon = color((255,249,191),(255,228,155),(234,232,219))
    img = Image.new('RGB',(W,H))
    pen = ImageDraw.Draw(img)
    line, poly, box = pen.line, pen.polygon, pen.rectangle
    def oval(x,y,w,h,c):
        pen.ellipse((x-w,y-h,x+w,y+h),c)

    for y in range(175):
        line((0,y,W,y),mix(sky,horizon,ease(y/122)))
    oval(131,88,15,15,(255,252,210))
    for n in range(3):
        ridge = color((120,163,148),(176,110,81),(116,141,165))
        for x in range(W):
            y = 99+12*n+12*sin(x*.041+n*3)+3*cos(x*.11)+pick(-2,2)
            line((x,y,x,182),tint(ridge,1.08-.17*n))
    for i in range(63):
        x = pick(-4,220)
        y = pick(102,137)
        c = tint(color((37,89,70),(122,60,39),(56,84,101)),pick(.7,1.2))
        for j in range(7):
            poly([(x,y+5*j),(x-2-j,y+10+5*j),(x+3+j,y+10+5*j)],c)
    # Tea house behind the pond
    ink = (31,29,34)
    wood = (89,50,35)
    box((105,126,216,167),ink)
    for x in range(113,218,17):
        box((x,129,x+14,153),color((245,202,123),(255,179,76),(255,188,91)))
        for j in range(4):
            line((x,133+j*6,x+14,133+j*6),wood)
        line((x+7,128,x+7,154),wood)
        box((x-3,127,x-1,160),wood)
    for y in (155,159,164):
        line((99,y,216,y),(158,94,57),2)
    for x in range(89,216):
        u = (x-89)/127
        edge = 120+7*sin(u*2.9)**.5
        top = 95 + max(0,1-u*2.9)**.65*24
        roof = tint((48,59,66),1+.18*sin(x*1.6))
        line((x,top,x,edge),mix(roof,(205,225,235),snow*.85))
        line((x,edge,x,edge+3),ink)
        if x%5==0:
            oval(x,edge,1,1,(117,115,108))
    line((130,94,217,94),mix(ink,(244,247,247),snow),4)
    for x in (108,144,196):
        box((x,126,x+4,162),ink)
        line((x+1,128,x+1,159),wood)
    moss = color((102,157,49),(175,102,31),(182,204,222))
    def stone(x,y,w,h):
        rock = color((50,67,59),(76,60,54),(62,80,101))
        poly([(x-w,y),(x-w*.8,y-h*.7),(x-w*.25,y-h),
              (x+w*.62,y-h*.86),(x+w,y-h*.35),(x+w,y)],rock)
        poly([(x-w,y),(x-w*.8,y-h*.7),(x+w*.3,y-h*.82),
              (x-w*.3,y-h*.46)],tint(rock,1.48))
        for j in range(int(w*4)):
            v = pick(-.82,.81)
            c = mix(moss,(236,244,251),snow)
            oval(x+v*w,y-h*(.96-v*v*.42)+pick(-2,2),2,1,tint(c,pick(.72,1.14)))
    box((0,165,W,185),mix((33,47,44),(147,175,201),snow))
    # The roots stay in place as the foliage recedes and buds return.
    shrubs = random.Random(347)
    canopy = 1-ease((t-10)/5)+ease((t-21)/3)
    bark = (53,43,48)
    for root in range(5,W+10,21):
        x0 = root+shrubs.uniform(-4,4)
        y0 = 177
        height = shrubs.uniform(21,35)
        for side in (-1,-.48,.12,.6,1):
            dx = side*shrubs.uniform(11,18)
            tip = y0-height*(1-.38*abs(side))+shrubs.uniform(-3,3)
            x1 = x0+dx*.32
            y1 = y0-(y0-tip)*.56
            x2 = x0+dx
            line((x0,y0,x1,y1),bark,2)
            line((x1,y1,x2,tip),bark)
            for direction in (-1,1):
                fork = x2+direction*shrubs.uniform(3,8)
                end = tip-shrubs.uniform(3,8)
                line((x2,tip,fork,end),bark)
                reach = direction*shrubs.uniform(3,9)
                rise = shrubs.uniform(3,8)
                line((x1,y1,x1+reach,y1-rise),bark)
                if snow > shrubs.random()*.85:
                    line((x2,tip-1,fork,end-1),(237,246,255))
                    line((x1,y1-1,x1+reach,y1-rise-1),(213,231,248))
            if snow > .35 and abs(side)>.4:
                line((x1,y1-1,x2,tip-1),mix(bark,(242,249,255),snow),2)
    buds = random.Random(19)
    for i in range(43):
        x = pick(-6,225)
        y = pick(151,174)
        w = pick(7,23)
        for j in range(45):
            a,b = pick(-1,1),pick(-1,1)
            if a*a+b*b<1:
                shade = .58-.32*b+pick(-.17,.17)
                growth = ease((canopy-.78*buds.random())/.22)
                if growth > .1:
                    leaf = mix((160,201,62),moss,growth)
                    oval(x+w*a,y+w*b*.65,3*growth,2*growth,tint(leaf,shade))
    for x in range(0,233,11):
        stone(x,184+pick(-2,2),pick(8,16),pick(6,15))
    # A broad stone lantern above the right bank
    def lantern():
        slate = (53,60,65)
        cap = mix((135,145,121),(248,250,255),snow)
        for x,y,w,h in [(95,176,13,4),(95,171,6,22),(95,151,13,4),
                        (95,147,9,14),(95,134,11,3)]:
            box((x-w,y-h,x+w,y),slate)
            box((x-w,y-h,x-w//3,y),tint(slate,1.5))
            line((x-w,y-h,x+w,y-h),cap,2)
        box((89,136,100,146),(255,177,58))
        box((91,137,98,145),(255,243,160))
        line((95,136,95,146),wood)
        line((89,141,100,141),wood)
        for i in range(-22,23):
            y = 119+12*(abs(i)/22)**.6
            line((95+i,y,95+i,132-3*(abs(i)/22)**4),slate)
            line((95+i,y-1-snow*2,95+i,y+1),cap)
        oval(95,117,4,4,slate)
        poly([(91,116),(95,109),(99,116)],cap)
    lantern()
    # Twisting maple and finer forks
    bark = color((43,34,32),(46,26,34),(40,43,57))
    def limb(points, widths):
        for (x,y),(u,v),a,b in zip(points,points[1:],widths,widths[1:]):
            steps = int(math.hypot(u-x,v-y))+1
            for j in range(steps):
                k = j/steps
                r = a+(b-a)*k
                cx,cy = x+(u-x)*k,y+(v-y)*k
                oval(cx,cy,r,r,bark)
                oval(cx+r*.56,cy-r*.28,r*.33,r*.52,tint(bark,1.58))
                if snow>.1:
                    oval(cx,cy-r,r*.6,snow*1.4,mix(bark,(235,243,250),snow))
    limb([(11,194),(22,161),(19,138),(34,107),(43,72),(28,43),(14,0)],[23,16,14,12,9,6,3])
    limb([(26,121),(52,91),(82,81),(99,62),(137,49),(167,22)],[10,8,5,4,2,1])
    limb([(33,102),(13,79),(-7,71)],[7,4,2])
    limb([(42,79),(58,50),(85,32),(99,-4)],[7,4,2,1])
    limb([(94,70),(126,69),(160,57),(198,59)],[3,2,1,1])
    detail = random.Random(5)
    for j in range(165):
        y = detail.uniform(112,180)
        x = 20+max(0,137-y)*.46+detail.uniform(-10,10)
        line((x,y,x-1,y+detail.uniform(2,8)),tint(bark,detail.uniform(.6,1.6)))
    tips = []
    def twig(x,y,a,length,depth):
        u,v = x+length*cos(a),y+length*sin(a)
        line((x,y,u,v),bark,1+int(depth==3))
        if depth:
            twig(u,v,a-pick(.18,.72),length*.7,depth-1)
            twig(u,v,a+pick(.24,.74),length*.68,depth-1)
        else:
            tips.append((u,v))
    for x,y in [(13,80),(42,76),(57,51),(82,81),(98,63),(128,68),(135,50),(162,28),(177,58),(26,38),(84,32)]:
        for i in range(4):
            twig(x,y,pick(-2.9,.55),pick(11,26),3)
    for x,y in sorted(tips,key=lambda p:-p[1]):
        light = pick(.55,1.28)
        for j in range(40):
            dx,dy = pick(-14,14),pick(-8,8)
            seed = rand.random()
            lum = light+pick(-.23,.22)-dy*.036
            if seed<bare or dx*dx/196+dy*dy/64>1:
                continue
            red = ease(amber*1.6-.3+dx*.024)
            leaf = mix((94,165,35),(216,46,13),red)
            if lum>1:
                leaf = mix(leaf,mix((230,245,83),(255,163,18),red),min(1,(lum-1)*1.8))
            px = x+dx+sin(phase*7+y*.11+x*.04)*1.3
            py = y+dy+sin(phase*9+x*.12)*.7
            c = tint(leaf,min(1,lum**2))
            line((px-1,py,px+1,py),c)
            line((px,py-1,px,py+1),c)
    # Reflections sample the finished shore
    pixels = np.asarray(img).astype('float32')
    depth = Y[185:]-185
    wave = np.sin(depth*.72+phase*15+X[185:]*.065)
    ripple = wave*(1+depth*.041)+grain[185:]*.52
    source = np.clip(184-depth*.96+ripple,0,184).astype(int)
    mirror = pixels[source,np.arange(W)]
    pond = color((9,95,94),(34,68,73),(28,57,88))
    pixels[185:] = mirror*.54+np.array(pond)*.61+ripple[:,:,None]*2
    summer_light(pixels[185:],t,wave)
    img = Image.fromarray(np.clip(pixels,0,255).astype('uint8'))
    pen = ImageDraw.Draw(img)
    line, poly, box = pen.line, pen.polygon, pen.rectangle
    for i in range(180):
        x,y = pick(0,W),pick(186,290)
        if sin(phase*13+i*74)>.78:
            line((x,y,x+pick(1,6),y),(169,199,169) if abs(x-132)<27 else (93,148,147))
    def koi(x,y,a,scale):
        for i in reversed(range(20)):
            side = sin(phase*22-i*.33)*i*i*.009
            u = x+scale*(i*cos(a)-side*sin(a))
            v = y+scale*(i*sin(a)+side*cos(a))*.55
            r = scale*(3.7-i*.18 if i<16 else (i-15)*.62)
            oval(u,v,r,r*.68,(230,96,35) if i<4 or 8<i<13 else (229,218,178))
    for j in range(2):
        a = phase+j*2.25
        koi(104+55*cos(a),234+21*sin(a),a-math.pi/2,1-j*.23)
    release = (5.3, 5.92, 6.13, 6.95, 7.42, 7.68, 8.35, 8.86, 9.1, 9.72)
    for i in range(32):
        x,y = pick(47,194),pick(191,260)
        # Keep the shoreline's random sequence stable.
        if i >= len(release):
            continue
        x,y = (95,228) if i == 0 else (x,191+(y-191)*.46)
        age = t-release[i]
        if age < 0:
            continue
        start = 59 + 8*sin(i*2.1)
        speed = 15.8 + 1.2*sin(i*1.7)
        # Ease into a steady descent over the first half second.
        duration = (y-start)/speed + .25
        if age >= duration+1.65:
            continue
        elapsed = min(age,duration)
        distance = elapsed**2 if elapsed < .5 else elapsed-.25
        py = start + speed*distance
        wind = .85 + .13*cos(i*1.4)
        angle = wind*elapsed+i
        landing = wind*duration+i
        px = x + 7*(sin(angle)-sin(landing)) + .65*(elapsed-duration)
        bend = 1.8*cos(angle) + .2*sin(2*elapsed)
        poly([(px-2,py-1),(px,py),(px+bend,py-2),(px+2,py-1),
              (px+1,py+1),(px-1,py+1)],(255,97,12))
        line((px,py,px-bend,py+2),(255,177,32))
        if duration < age < duration+1.45:
            r = (age-duration)*11
            pen.ellipse((x-r,y-r*.32,x+r,y+r*.32),outline=(184,169,123))
    for x,y,w,h in [(-2,218,44,49),(30,206,24,24),(53,195,16,14),
                    (215,199,34,25),(211,222,17,25),(207,279,25,15),
                    (4,283,38,27),(37,299,33,24),(179,308,36,23),
                    (92,311,33,14),(144,318,36,24)]:
        stone(x,y,w,h)
    for i in range(115):
        x = pick(0,48)
        y = pick(278,314)+x*.22
        lean, length, shade = pick(-13,17),pick(9,36),pick(.45,1.3)
        delay = (i*37%115)/115
        growth = 1-ease((t-11-delay)/3.8)+ease((t-21.1-delay*.8)/2.1)
        if growth > .04:
            green = mix((162,209,63),moss,growth)
            poly([(x,y),(x+lean*growth,y-length*growth),(x+3*growth,y)],tint(green,shade))
    for i in range(315):
        x = (pick(0,W)+7*sin(phase*4+i)+t*9)%W
        y = (pick(0,H)+t*H/8)%H
        if i<310*snow:
            oval(x,y,int(i%6==0),int(i%6==0),(244,250,255))
        elif i<26*(1-bare)*(1-amber) and y>137 and sin(phase*6+i)>.2:
            oval(x,y,1,1,(255,252,118))
    pixels = np.asarray(img).astype('float32')
    glow = np.exp(-((X-95)**2+(Y-141)**2)/136)
    pixels += glow[:,:,None]*np.array([95,48,8])
    pixels += (grain*5+cloud*3)[:,:,None]
    return np.clip(pixels,0,255).astype('uint8')
