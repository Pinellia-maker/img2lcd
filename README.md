# img2lcd — 图像取模工具

将 PNG/JPG/BMP 等图像转换为 LCD 可用的像素数组。

## 功能

- **单色取模** — 1 bit/像素，可调阈值，支持 MSB/LSB 位序
- **灰度取模** — 8 bit/像素，加权亮度公式
- **RGB565 取模** — 16 bit/像素，支持字节交换
- **四种扫描方向** — 水平/垂直 + 正向/反向
- **图像变换** — 裁剪、缩放
- **输出格式** — C语言数组、十六进制字符串

## 用法

```python
from src.img2lcd import ImageConverter, ScanDirection

conv = ImageConverter("logo.png")
data = conv.to_mono(threshold=128)
print(conv.to_c_array(data, name="logo"))
```

## 项目结构

```
img2lcd/
├── src/img2lcd.py          # 核心取模模块
├── tests/
│   ├── conftest.py          # 测试图像夹具
│   └── test_img2lcd.py      # 39 个单元测试
├── .github/workflows/ci.yml # GitHub Actions CI
├── requirements.txt
└── pyproject.toml
```

## 运行测试

```bash
pip install -r requirements.txt
pytest tests/ -v
```
