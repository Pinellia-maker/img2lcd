"""
pytest fixtures — 程序化生成测试用图像

使用 Pillow 创建各种尺寸和颜色的图像，存为临时 PNG 文件。
所有图像在测试结束后自动清理。
"""

import os
import tempfile
import pytest
from PIL import Image


def _save_temp(img: Image.Image) -> str:
    """保存 PIL Image 为临时 PNG 文件，返回路径"""
    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    img.save(path, "PNG")
    return path


def _cleanup(path: str):
    """删除临时文件"""
    try:
        os.unlink(path)
    except OSError:
        pass


# ============================================================
# 测试图像 fixtures
# ============================================================

@pytest.fixture
def white_2x2_path():
    """2x2 纯白图像"""
    img = Image.new("RGB", (2, 2), color=(255, 255, 255))
    path = _save_temp(img)
    yield path
    _cleanup(path)


@pytest.fixture
def black_4x4_path():
    """4x4 纯黑图像"""
    img = Image.new("RGB", (4, 4), color=(0, 0, 0))
    path = _save_temp(img)
    yield path
    _cleanup(path)


@pytest.fixture
def checker_4x4_path():
    """4x4 棋盘格（左上白右下黑交替）"""
    img = Image.new("RGB", (4, 4))
    for y in range(4):
        for x in range(4):
            if (x + y) % 2 == 0:
                img.putpixel((x, y), (255, 255, 255))
            else:
                img.putpixel((x, y), (0, 0, 0))
    path = _save_temp(img)
    yield path
    _cleanup(path)


@pytest.fixture
def gradient_4x4_path():
    """4x4 灰度渐变（从左到右: 0, 64, 128, 192）"""
    img = Image.new("RGB", (4, 4))
    for y in range(4):
        for x in range(4):
            val = x * 64
            img.putpixel((x, y), (val, val, val))
    path = _save_temp(img)
    yield path
    _cleanup(path)


@pytest.fixture
def rgb_test_2x2_path():
    """2x2 RGB 测试图 (红, 绿, 蓝, 白)"""
    img = Image.new("RGB", (2, 2))
    img.putpixel((0, 0), (255, 0, 0))
    img.putpixel((1, 0), (0, 255, 0))
    img.putpixel((0, 1), (0, 0, 255))
    img.putpixel((1, 1), (255, 255, 255))
    path = _save_temp(img)
    yield path
    _cleanup(path)


@pytest.fixture
def single_pixel_path():
    """1x1 红色像素"""
    img = Image.new("RGB", (1, 1), color=(255, 0, 0))
    path = _save_temp(img)
    yield path
    _cleanup(path)


@pytest.fixture
def wide_8x2_path():
    """8x2 测试图像（刚好一字节对齐的位图宽度）"""
    img = Image.new("RGB", (8, 2))
    # 第一行全白，第二行全黑
    for x in range(8):
        img.putpixel((x, 0), (255, 255, 255))
        img.putpixel((x, 1), (0, 0, 0))
    path = _save_temp(img)
    yield path
    _cleanup(path)
