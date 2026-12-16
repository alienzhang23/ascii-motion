# ASCII Motion

从文字或参考图创作人物、动物、物体、粒子、抽象图形和风景等题材的 Python 字符画或像素点阵动画。渲染器支持可调点阵密度、循环导出和匀速滚动的源码面板。

## 非风景示例

从仓库根目录运行，依赖见下方使用说明。

```powershell
py -3.11 scripts/render.py scripts/jellyfish.py jellyfish.mp4
py -3.11 scripts/render.py scripts/orbit.py orbit.mp4 --mode ascii
```

## 成片《枫庭 · 冬雪春芽》

[![《枫庭》24 秒循环动画预览](examples/maple/media/maple-preview.gif)](examples/maple/media/maple-courtyard.mp4)

[打开原画质 MP4](examples/maple/media/maple-courtyard.mp4) · [冬春对比图](examples/maple/media/winter-to-spring.png) · [场景源码](examples/maple/maple_seasons.py)

横向 162 点，竖屏 864 × 1536，24 fps，全长 24 秒。夏天有随水波闪动的阳光倒影，冬天灌木落叶、枝头积雪，入春后岸边的草和灌木逐渐返青。

## 使用

- [SKILL.md](SKILL.md) 说明如何从文字、单图或多图制作动画。
- [scripts/render.py](scripts/render.py) 渲染场景源码。默认使用横向 135 点，可用 `--columns` 调整。使用 `--mode ascii` 渲染真实字符。
- [scripts/image_scene.py](scripts/image_scene.py) 可作为参考图局部动画的起点。

从仓库根目录运行以下命令可复现上面的成片。需要 Python 3.11、NumPy、OpenCV、Pillow、Pygments 和带 libx264 的 FFmpeg。

```powershell
py -3.11 scripts/render.py examples/maple/maple_seasons.py maple-courtyard.mp4 --columns 162
```
