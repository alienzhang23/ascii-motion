"""A pulsing moon jelly with trailing filaments."""
import math
import cv2
import numpy as np

LENGTH = 8
Y, X = np.mgrid[:600, :432]
DEPTH = np.exp(-((X-180)/240)**2 - (Y/420)**2)
SEA = np.array([4, 6, 26]) + DEPTH[..., None]*[6, 44, 68]
DUST = np.random.default_rng(14).random((150, 3))


def frame(t):
    phase = math.tau*t/LENGTH
    pulse = 4*phase
    cx = 216 + 29*math.sin(phase)
    cy = 219 + 22*math.cos(phase) - 10*math.sin(pulse)
    radius = 117 + 14*math.cos(pulse)
    height = 113 - 15*math.cos(pulse)
    image = SEA.copy()
    for x, y, size in DUST:
        point = (int(x*432), int((y-t/LENGTH)%1*600))
        cv2.circle(image, point, 1+int(size*1.2), (35, 84, 116), -1)

    u = np.linspace(0, 1, 120)
    for i in range(23):
        anchor = (i-11)/12
        length = 205 + 63*math.sin(4.2*i)
        sway = 25*np.sin(phase*2-7*u+i*.24) + 9*np.sin(pulse-17*u+i)
        x = cx + radius*anchor*(1-.55*u) + sway*u
        y = cy + 14*(1-anchor**2) + u*length
        strand = np.column_stack((x,y)).astype(np.int32)
        color = (173, 116, 245) if i%3 else (53, 221, 230)
        cv2.polylines(image, [strand], False, color, 1+i%3)

    x = (X-cx)/radius
    y = (Y-cy)/height
    shell = x*x + y*y
    rim = .14*(1-x*x) + .028*np.cos(27*x)
    inside = (shell <= 1) & (y <= rim)
    ribs = np.cos(24*np.arctan2(x,.13-y))**12
    shine = np.exp(-((x+.38)**2+(y+.62)**2)*11)
    light = .24 + .44*shell + .25*ribs + .53*shine
    image[inside] = light[inside,None]*[88, 224, 255] + [10, 3, 58]
    image[inside & ((shell > .94) | (rim-y < .06))] = (185, 255, 255)
    image += cv2.GaussianBlur(np.maximum(image-95,0),(31,31),7)*.65
    return np.clip(image,0,255).astype(np.uint8)
