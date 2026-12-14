"""Render a trusted, locally authored scene with frame(seconds) -> RGB uint8."""
import argparse
import math
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, String


def font(size):
    for face in (os.getenv("ASCII_FONT"), "consola.ttf", "DejaVuSansMono.ttf",
                 "C:/Windows/Fonts/consola.ttf", "/System/Library/Fonts/Menlo.ttc"):
        if face:
            try:
                return ImageFont.truetype(face, size)
            except OSError:
                pass
    raise OSError("Set ASCII_FONT to a monospaced TTF file")


def atlas(w, h):
    masks = []
    face = font(round(h*.96))
    for char in " .,:;-~=+!il*oxzOS8%#@MW":
        glyph = Image.new("L", (w,h))
        ImageDraw.Draw(glyph).text((w/2,h/2),char,font=face,anchor="mm",fill=255)
        masks.append(np.asarray(glyph))
    return np.array(sorted(masks,key=np.mean),dtype=np.float32)/255


class Screen:
    def __init__(self, width, height, mode, columns=135):
        self.width, self.height, self.mode = width, height, mode
        if mode == "ascii":
            cell = max(4, min(10, round(width/144)))
            self.dx, self.dy = cell, cell*2
            self.cols = math.ceil(width/self.dx)
            self.rows = math.ceil(height/self.dy)
            self.glyphs = atlas(self.dx,self.dy)
        else:
            self.cols = columns
            self.rows = max(1,round(height*columns/width))
            self.dx = self.dy = 4
            self.dot = np.array([[.42,.9,.9,.42],[.9,1,1,.9],
                                 [.9,1,1,.9],[.42,.9,.9,.42]],np.float32)

    def draw(self, rgb):
        cells = cv2.resize(rgb,(self.cols,self.rows),interpolation=cv2.INTER_AREA)
        if self.mode == "ascii":
            level = cv2.cvtColor(cells,cv2.COLOR_RGB2GRAY).astype(np.float32)
            index = np.minimum((np.sqrt(level/255)*len(self.glyphs)).astype(int),
                               len(self.glyphs)-1)
            mask = .39 + 1.55*self.glyphs[index]
        else:
            mask = 1.12*self.dot[None,None,:,:]
        pixels = cells[:,:,None,None,:]*mask[...,None]
        pixels = pixels.transpose(0,2,1,3,4).reshape(self.rows*self.dy,self.cols*self.dx,3)
        if self.mode == "dots":
            # Scale the entire grid so fractional pitches keep every column.
            pixels = cv2.resize(pixels,(self.width,self.height),interpolation=cv2.INTER_LINEAR)
        result = np.clip(pixels[:self.height,:self.width],0,255).astype(np.uint8)
        halo = cv2.GaussianBlur(cv2.subtract(cells,(155,155,155,0)),(5,5),1)
        return cv2.addWeighted(result,1,cv2.resize(halo,(self.width,self.height)),.35,0)


def panel(source, width, height, frames, fps):
    face = font(max(13,round(width/45)))
    row = face.size+5
    top = row*2
    view = height-top
    code = source.read_text(encoding="utf-8-sig").expandtabs(4)
    lines = code.splitlines()
    if not lines:
        raise ValueError("Empty scene source")
    # Exactly one pass through an integral number of lines per loop.
    count = min(len(lines), max(1, round(frames/fps*4)))
    start = next((i for i,s in enumerate(lines) if s.startswith("def ")),0)
    start = min(start,len(lines)-count)
    cycle = count*row
    strip = Image.new("RGB",(width,cycle+view),"#0c1619")
    draw = ImageDraw.Draw(strip)
    colors = [(Comment,"#789583"),(Keyword,"#e5a2ca"),(Name.Function,"#ffd181"),
              (String,"#afd790"),(Number,"#8acaca")]
    for i in range(math.ceil(strip.height/row)):
        n = start+i%count
        y = i*row
        draw.text((10,y),f"{n+1:4}",font=face,fill="#64817e")
        x = face.size*3.5
        for kind, value in lex(lines[n],PythonLexer(stripnl=False,ensurenl=False)):
            shade = next((color for token,color in colors if kind in token),"#c2d6cf")
            draw.text((x,y),value,font=face,fill=shade)
            x += face.getlength(value)
    header = Image.new("RGB",(width,top),"#172829")
    draw = ImageDraw.Draw(header)
    draw.text((12,row),source.name,font=face,fill="#e5eadc",anchor="lm")
    draw.text((width-12,row),f"RUNNING   {fps} FPS",font=face,fill="#88d5ad",anchor="rm")
    strip = np.asarray(strip)
    header = np.asarray(header)

    def scroll(n):
        offset = n*cycle//frames
        return np.vstack((header,strip[offset:offset+view]))
    return scroll


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--mode",choices=["ascii","dots"],default="dots")
    parser.add_argument("--columns",type=int,help="Horizontal dot count (default 135)")
    parser.add_argument("--size",default="864x1536")
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--no-code",action="store_true")
    parser.add_argument("--still",type=float,help="PNG at second T")
    args = parser.parse_args()
    width,height = map(int,args.size.lower().split("x"))
    if min(width,height)<320 or width%2 or height%2 or args.fps<=0:
        parser.error("Use even dimensions >=320 and positive fps")
    if args.columns is not None and (args.mode != "dots" or not 1 <= args.columns <= width//2):
        parser.error("--columns requires dots mode and at least two pixels per dot")
    ext = ".mp4" if args.still is None else ".png"
    if args.output.suffix.lower()!=ext or args.output.exists():
        parser.error(f"Choose a new {ext} path")
    scene = runpy.run_path(str(args.scene.resolve()))
    frames = round(scene["LENGTH"]*args.fps)
    if frames<1:
        parser.error("LENGTH must cover a frame")
    ph = 0 if args.no_code else round(height*7/32)
    screen = Screen(width,height-ph,args.mode,args.columns or 135)
    if ph:
        scroll = panel(args.scene,width,ph,frames,args.fps)

    def picture(n):
        raw = np.asarray(scene["frame"](n/args.fps))
        if raw.dtype!=np.uint8 or raw.ndim!=3 or raw.shape[2]!=3:
            raise ValueError("frame(t) must return H x W x 3 RGB uint8")
        view = screen.draw(raw)
        return np.vstack((view,scroll(n))) if ph else view

    args.output.parent.mkdir(parents=True,exist_ok=True)
    if args.still is not None:
        Image.fromarray(picture(round(args.still*args.fps)%frames)).save(args.output)
        return
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        target = Path(tmp)/"out.mp4"
        cmd = ["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24",
               "-s",args.size.lower(),"-r",str(args.fps),"-i","-","-c:v","libx264",
               "-preset","veryfast","-crf","15","-pix_fmt","yuv420p","-movflags",
               "+faststart",str(target)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for n in range(frames):
                proc.stdin.write(picture(n).tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg failed")
        target.rename(args.output)


if __name__ == "__main__":
    main()
