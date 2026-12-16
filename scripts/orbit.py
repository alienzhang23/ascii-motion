"""Rotating torus sampled in 3D and projected back to front."""
import math
import cv2
import numpy as np

LENGTH = 8
U, V = np.mgrid[:math.tau:110j, :math.tau:38j]
RADIUS = 1 + .37*np.cos(V)
POINTS = np.stack((RADIUS*np.cos(U), RADIUS*np.sin(U), .37*np.sin(V)), axis=-1)
COLORS = .55 + .45*np.cos(U[..., None] + [0, 2.1, 4.2])


def frame(t):
    phase = math.tau*t/LENGTH
    tilt = 1.08 + .65*math.sin(phase)
    x, y, z = POINTS.reshape(-1,3).T
    depth = y*math.sin(tilt) + z*math.cos(tilt)
    vertical = y*math.cos(tilt) - z*math.sin(tilt)
    scale = 122/(1-depth*.19)
    px = 216 + scale*(x*math.cos(phase)-vertical*math.sin(phase))
    py = 300 + scale*(x*math.sin(phase)+vertical*math.cos(phase))
    image = np.full((600,432,3), (5, 7, 23), np.uint8)
    colors = (COLORS.reshape(-1,3)*192+60)*(.66+.24*depth[:,None])
    for i in np.argsort(depth):
        cv2.circle(image, (round(px[i]), round(py[i])), 2+int(depth[i]>.4),
                   colors[i].tolist(), -1, cv2.LINE_AA)
    return image
