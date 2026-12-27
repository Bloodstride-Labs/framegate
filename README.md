<img src="site/logo.svg" width="72" alt="Framegate">

# Framegate

[![CI](https://github.com/Bloodstride-Labs/framegate/actions/workflows/check.yml/badge.svg)](https://github.com/Bloodstride-Labs/framegate/actions/workflows/check.yml) · [Releases](https://github.com/Bloodstride-Labs/framegate/releases/latest) · [API](API.md)

Framegate counts changed pixels and returns their tight bounding rectangle in one pass over two frames. The Blood kernel also reports counts and rectangles for an optional tile grid. The native library and browser module use the same source.

```python
import numpy as np
import framegate as fg

a = np.zeros((720, 1280, 3), np.uint8)
b = a.copy()
b[100:120, 200:205, 2] = 25
result = fg.compare(a, b, threshold=12, tile=(64, 64))
print(result.count, result.rect)  # 100 (200, 100, 5, 20)
```

A pixel counts once if any non-alpha channel differs by more than the threshold. Grayscale, RGB and BGR uint8 arrays can have independent row strides. Rectangles are full-frame (x, y, width, height). An empty result has four zeros. See [the API](API.md) for regions, buffers, streaming and C embedding.
