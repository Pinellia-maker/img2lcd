"""
img2lcd — 图像取模工具

将 PNG/JPG/BMP 等图像转换为 LCD 可用的像素数组，
支持单色、灰度、RGB565 三种取模模式，以及自定义扫描方向。

输出格式: C语言数组、十六进制字符串

核心类:
  ImageConverter — 图像加载与转换
  ScanDirection   — 扫描方向枚举
"""

from enum import Enum, auto
from typing import Optional, Tuple
from PIL import Image
import struct


# ============================================================
# 扫描方向
# ============================================================

class ScanDirection(Enum):
    """
    LCD 扫描方向

    水平扫描(HORIZONTAL): 逐行从左到右，行间从上到下 (最常用)
    垂直扫描(VERTICAL):   逐列从上到下，列间从左到右

    REVERSE 变体用于兼容不同 LCD 面板的接线顺序
    """
    HORIZONTAL = auto()            # 左→右，上→下
    HORIZONTAL_REVERSE = auto()    # 右→左，上→下
    VERTICAL = auto()              # 上→下，左→右
    VERTICAL_REVERSE = auto()      # 上→下，右→左


# ============================================================
# 图像转换器
# ============================================================

class ImageConverter:
    """
    图像取模转换器

    用法:
        conv = ImageConverter("logo.png")
        data = conv.to_mono(threshold=128)
        print(conv.to_c_array(data, name="logo"))
    """

    def __init__(self, filepath: str):
        """
        加载图像文件

        Args:
            filepath: 图像文件路径 (PNG/JPG/BMP 等)

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 无法解析图像
        """
        self.filepath = filepath
        self._img: Image.Image = Image.open(filepath)
        # 统一转为 RGB 模式以便处理
        if self._img.mode != "RGB":
            self._img = self._img.convert("RGB")

    # ============================================================
    # 基础属性
    # ============================================================

    @property
    def width(self) -> int:
        """图像宽度（像素）"""
        return self._img.width

    @property
    def height(self) -> int:
        """图像高度（像素）"""
        return self._img.height

    @property
    def size(self) -> Tuple[int, int]:
        """图像尺寸 (width, height)"""
        return (self._img.width, self._img.height)

    @property
    def image(self) -> Image.Image:
        """原始 PIL Image 对象（只读）"""
        return self._img.copy()

    # ============================================================
    # 像素访问
    # ============================================================

    def get_pixel(self, x: int, y: int) -> Tuple[int, int, int]:
        """获取指定坐标的 RGB 值"""
        return self._img.getpixel((x, y))

    def get_pixels_flat(self, direction: ScanDirection = ScanDirection.HORIZONTAL
                         ) -> list[Tuple[int, int, int]]:
        """按指定扫描方向展开像素列表"""
        w, h = self.width, self.height

        if direction == ScanDirection.HORIZONTAL:
            return [self._img.getpixel((x, y))
                    for y in range(h) for x in range(w)]
        elif direction == ScanDirection.HORIZONTAL_REVERSE:
            return [self._img.getpixel((x, y))
                    for y in range(h) for x in range(w - 1, -1, -1)]
        elif direction == ScanDirection.VERTICAL:
            return [self._img.getpixel((x, y))
                    for x in range(w) for y in range(h)]
        elif direction == ScanDirection.VERTICAL_REVERSE:
            return [self._img.getpixel((x, y))
                    for x in range(w - 1, -1, -1) for y in range(h)]
        return []

    # ============================================================
    # 转换模式
    # ============================================================

    def to_brightness(self, pixel: Tuple[int, int, int]) -> int:
        """
        RGB → 亮度 (0-255)，加权公式

        Y = 0.299*R + 0.587*G + 0.114*B
        """
        r, g, b = pixel
        return int(0.299 * r + 0.587 * g + 0.114 * b)

    def to_mono(self, threshold: int = 128,
                direction: ScanDirection = ScanDirection.HORIZONTAL,
                msb_first: bool = True) -> bytearray:
        """
        转换为单色位图（1 bit/像素）

        每 8 个像素打包为 1 字节。

        Args:
            threshold: 二值化阈值 (0~255)，亮度 >= 阈值为 1
            direction: 扫描方向
            msb_first: True=高位在前(0x80先), False=低位在前(0x01先)

        Returns:
            bytearray，长度为 ceil(width*height/8)
        """
        pixels = self.get_pixels_flat(direction)
        data = bytearray()
        byte_val = 0
        bit_pos = 0

        for px in pixels:
            brightness = self.to_brightness(px)
            bit = 1 if brightness >= threshold else 0

            if msb_first:
                byte_val = (byte_val << 1) | bit
            else:
                byte_val = byte_val | (bit << bit_pos)

            bit_pos += 1
            if bit_pos == 8:
                data.append(byte_val)
                byte_val = 0
                bit_pos = 0

        # 不足 8 位的最后剩余位
        if bit_pos > 0:
            if msb_first:
                byte_val = byte_val << (8 - bit_pos)
            data.append(byte_val)

        return data

    def to_grayscale(self,
                     direction: ScanDirection = ScanDirection.HORIZONTAL
                     ) -> bytearray:
        """
        转换为灰度数组（8 bit/像素），每个像素 1 字节

        Args:
            direction: 扫描方向

        Returns:
            bytearray，长度为 width * height
        """
        pixels = self.get_pixels_flat(direction)
        return bytearray(self.to_brightness(px) for px in pixels)

    def to_rgb565(self,
                  direction: ScanDirection = ScanDirection.HORIZONTAL,
                  byte_swap: bool = False) -> bytearray:
        """
        转换为 RGB565 格式（16 bit/像素）

        RGB565: RRRRRGGGGGGBBBBB (5+6+5 bits)
        每像素 2 字节。

        Args:
            direction: 扫描方向
            byte_swap: True=交换高低字节 (大端 vs 小端)

        Returns:
            bytearray，长度为 width * height * 2
        """
        pixels = self.get_pixels_flat(direction)
        data = bytearray()

        for r, g, b in pixels:
            r5 = (r >> 3) & 0x1F
            g6 = (g >> 2) & 0x3F
            b5 = (b >> 3) & 0x1F
            val = (r5 << 11) | (g6 << 5) | b5

            if byte_swap:
                data.append(val & 0xFF)         # 低字节
                data.append((val >> 8) & 0xFF)  # 高字节
            else:
                data.append((val >> 8) & 0xFF)  # 高字节
                data.append(val & 0xFF)         # 低字节

        return data

    # ============================================================
    # 图像变换
    # ============================================================

    def crop(self, left: int, top: int, right: int, bottom: int):
        """
        裁剪图像（原地修改）

        Args:
            left, top, right, bottom: 裁剪区域

        Raises:
            ValueError: 裁剪区域越界
        """
        w, h = self.width, self.height
        if left < 0 or top < 0 or right > w or bottom > h:
            raise ValueError(
                f"裁剪区域 ({left},{top},{right},{bottom}) "
                f"超出图像范围 ({w}x{h})"
            )
        if left >= right or top >= bottom:
            raise ValueError("裁剪区域无效: 左>=右 或 上>=下")

        self._img = self._img.crop((left, top, right, bottom))

    def resize(self, width: int, height: int):
        """缩放图像（原地修改）"""
        if width <= 0 or height <= 0:
            raise ValueError(f"尺寸无效: {width}x{height}")
        self._img = self._img.resize((width, height), Image.LANCZOS)

    # ============================================================
    # 输出格式
    # ============================================================

    @staticmethod
    def to_c_array(data: bytearray, name: str = "image_data",
                   bytes_per_line: int = 16,
                   include_size_comment: bool = True) -> str:
        """
        将字节数组格式化为 C 语言数组

        Args:
            data: 字节数组
            name: 数组变量名
            bytes_per_line: 每行字节数
            include_size_comment: 是否包含尺寸注释

        Returns:
            C 数组字符串，如:
            // Size: 128 bytes
            const unsigned char logo[] = {
                0x00, 0xFF, ...
            };
        """
        lines = []
        if include_size_comment:
            lines.append(f"// Size: {len(data)} bytes")

        lines.append(f"const unsigned char {name}[] = {{")

        for i in range(0, len(data), bytes_per_line):
            chunk = data[i:i + bytes_per_line]
            hex_str = ", ".join(f"0x{b:02X}" for b in chunk)
            lines.append(f"    {hex_str},")

        lines.append("};")
        return "\n".join(lines)

    @staticmethod
    def to_hex(data: bytearray, bytes_per_line: int = 16) -> str:
        """
        将字节数组格式化为十六进制字符串

        Returns:
            "FF 00 AB ..." 格式
        """
        lines = []
        for i in range(0, len(data), bytes_per_line):
            chunk = data[i:i + bytes_per_line]
            lines.append(" ".join(f"{b:02X}" for b in chunk))
        return "\n".join(lines)
