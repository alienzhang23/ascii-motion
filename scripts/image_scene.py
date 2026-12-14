"""Copy to the output project. Configure after inspecting the user's references."""
from pathlib import Path
import math
import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
IMAGES = ["scene.jpg"]
LENGTH = 24
SIZE = (432,600)  # Match the upper viewport, excluding the code panel.
FOCUS = (.5,.5)
USE_ALIGNED_STATES = False
WATER = []  # Polygon of normalized coordinates, e.g. [(0,.7),(1,.7),(1,1),(0,1)]
LIGHTS = []  # (x, y, radius) normalized; radius is a fraction of width
SNOW = 0  # Number of particles
W,H = SIZE
Y,X = np.mgrid[:H,:W].astype(np.float32)
TAU = math.tau


def load(path):
    with Image.open(ROOT/path) as source:
        rgb = ImageOps.exif_transpose(source).convert("RGB")
        return np.asarray(ImageOps.fit(rgb,SIZE,Image.Resampling.LANCZOS,centering=FOCUS),
                          dtype=np.float32)


def match_colors(base, reference):
    # Preserve geometry when a second picture only specifies the palette.
    axes = (0,1)
    gain = np.clip(reference.std(axes)/np.maximum(base.std(axes),1),.65,1.45)
    mapped = (base-base.mean(axes))*gain+reference.mean(axes)
    return np.clip(.18*base+.82*mapped,0,255)


base = load(IMAGES[0])
states = [base]
for filename in IMAGES[1:]:
    ref = load(filename)
    states.append(ref if USE_ALIGNED_STATES else match_colors(base,ref))
mask = np.zeros((H,W),np.float32)
if WATER:
    points = np.int32(np.array(WATER)*[W-1,H-1])
    cv2.fillPoly(mask,[points],1)
    mask = cv2.GaussianBlur(mask,(7,7),1.5)
glows = [np.exp(-((X-x*W)**2+(Y-y*H)**2)/(r*W)**2) for x,y,r in LIGHTS]
flakes = np.random.default_rng(12).random((SNOW,3))


def frame(t):
    phase = TAU*t/LENGTH
    position = t/LENGTH*len(states)
    i = math.floor(position)
    blend = .5-.5*math.cos(TAU*.5*(position-i))
    image = cv2.addWeighted(states[i%len(states)],1-blend,states[(i+1)%len(states)],blend,0)
    if WATER:
        wave = np.sin(Y*.36+phase*12+X*.04)+.35*np.sin(Y*.8-phase*17)
        reflected = cv2.remap(image,X,Y+wave*1.7,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        image += (reflected-image)*mask[:,:,None]
    for j,glow in enumerate(glows):
        intensity = 30+16*math.sin(phase*4+j)
        image += glow[:,:,None]*intensity*np.array([1,.67,.26],np.float32)
    for x,y,z in flakes:
        drift = .035*math.sin(phase*3+z*TAU)
        px = int(((x+drift)%1)*W)
        py = int(((y+t/LENGTH*(1+int(z*3)))%1)*H)
        cv2.circle(image,(px,py),1+int(z*2),(239,246,255),-1)
    return np.clip(image,0,255).astype(np.uint8)
