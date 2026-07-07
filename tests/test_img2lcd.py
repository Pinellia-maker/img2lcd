"""
img2lcd 单元测试

测试覆盖:
  - 图像加载（正常/异常）
  - 基础属性（宽/高/像素）
  - 单色转换（二值化 + 阈值）
  - 灰度转换
  - RGB565 转换
  - 扫描方向
  - 图像裁剪/缩放
  - C数组/十六进制输出
"""

import pytest
from src.img2lcd import ImageConverter, ScanDirection


# ============================================================
# 1. 图像加载
# ============================================================

class TestImageLoading:

    def test_load_valid_image(self, white_2x2_path):
        """正常加载图像"""
        conv = ImageConverter(white_2x2_path)
        assert conv.width == 2
        assert conv.height == 2

    def test_file_not_found(self):
        """加载不存在的文件"""
        with pytest.raises(FileNotFoundError):
            ImageConverter("nonexistent_file.png")

    def test_load_rgb_test_image(self, rgb_test_2x2_path):
        """加载 RGB 测试图 — 验证像素值正确"""
        conv = ImageConverter(rgb_test_2x2_path)
        assert conv.get_pixel(0, 0) == (255, 0, 0)    # 红
        assert conv.get_pixel(1, 0) == (0, 255, 0)    # 绿
        assert conv.get_pixel(0, 1) == (0, 0, 255)    # 蓝
        assert conv.get_pixel(1, 1) == (255, 255, 255)  # 白


# ============================================================
# 2. 基础属性
# ============================================================

class TestProperties:

    def test_size(self, black_4x4_path):
        conv = ImageConverter(black_4x4_path)
        assert conv.size == (4, 4)
        assert conv.width == 4
        assert conv.height == 4

    def test_single_pixel(self, single_pixel_path):
        conv = ImageConverter(single_pixel_path)
        assert conv.size == (1, 1)

    def test_image_property_returns_copy(self, white_2x2_path):
        """image 属性返回副本，修改不影响原图"""
        conv = ImageConverter(white_2x2_path)
        copy1 = conv.image
        copy2 = conv.image
        assert copy1 is not copy2  # 两次获取不是同一对象


# ============================================================
# 3. 亮度计算
# ============================================================

class TestBrightness:

    def test_white_brightness(self, white_2x2_path):
        conv = ImageConverter(white_2x2_path)
        assert conv.to_brightness((255, 255, 255)) == 255

    def test_black_brightness(self, black_4x4_path):
        conv = ImageConverter(black_4x4_path)
        assert conv.to_brightness((0, 0, 0)) == 0

    def test_red_brightness(self, rgb_test_2x2_path):
        """红色亮度约 0.299*255 = 76"""
        conv = ImageConverter(rgb_test_2x2_path)
        b = conv.to_brightness((255, 0, 0))
        assert abs(b - 76) <= 1

    def test_green_brightness(self, rgb_test_2x2_path):
        """绿色亮度约 0.587*255 = 150"""
        conv = ImageConverter(rgb_test_2x2_path)
        b = conv.to_brightness((0, 255, 0))
        assert abs(b - 150) <= 1


# ============================================================
# 4. 单色（二值化）转换
# ============================================================

class TestMonoConversion:

    def test_mono_white_image(self, white_2x2_path):
        """纯白图，阈值128 → 全1 → 字节 0xFF"""
        conv = ImageConverter(white_2x2_path)
        data = conv.to_mono(threshold=128)
        # 2x2 = 4 bit = 1 byte
        assert len(data) == 1
        # 4个白像素, msb_first: 1111 0000 = 0xF0
        assert data[0] == 0xF0

    def test_mono_black_image(self, black_4x4_path):
        """纯黑图，阈值128 → 全0 → 字节 0x00"""
        conv = ImageConverter(black_4x4_path)
        data = conv.to_mono(threshold=128)
        # 4x4 = 16 bit = 2 bytes
        assert len(data) == 2
        assert all(b == 0x00 for b in data)

    def test_mono_threshold_all_black(self, white_2x2_path):
        """阈值=0 → 所有像素 ≥ 0 → 全1"""
        conv = ImageConverter(white_2x2_path)
        data = conv.to_mono(threshold=0)
        assert data[0] == 0xF0

    def test_mono_threshold_all_white(self, white_2x2_path):
        """阈值=255 → 255不 >= 255? → 需要检查

        to_brightness(255,255,255) = 255, threshold=255, 255>=255 → True
        所以都是1
        """
        conv = ImageConverter(white_2x2_path)
        data = conv.to_mono(threshold=255)
        assert data[0] == 0xF0

    def test_mono_threshold_half(self, gradient_4x4_path):
        """灰度渐变: 0,64,128,192, 阈值150 → 只有最后一列为1"""
        conv = ImageConverter(gradient_4x4_path)
        data = conv.to_mono(threshold=150)
        # 4x4=16bit=2byte, 每行4像素, 只有第4列(192≥150)是1
        # msb_first, 每行: 0001, 压缩为: 00010001 00010001 = 0x11 0x11
        assert len(data) == 2
        assert data[0] == 0x11

    def test_mono_lsb_first(self, white_2x2_path):
        """低位在前: 1111 → 0x0F"""
        conv = ImageConverter(white_2x2_path)
        data = conv.to_mono(threshold=128, msb_first=False)
        assert data[0] == 0x0F


# ============================================================
# 5. 灰度转换
# ============================================================

class TestGrayscaleConversion:

    def test_grayscale_size(self, black_4x4_path):
        """灰度数据长度 = width * height"""
        conv = ImageConverter(black_4x4_path)
        data = conv.to_grayscale()
        assert len(data) == 16

    def test_grayscale_black_values(self, black_4x4_path):
        """纯黑 → 全 0"""
        conv = ImageConverter(black_4x4_path)
        data = conv.to_grayscale()
        assert all(b == 0 for b in data)

    def test_grayscale_white_values(self, white_2x2_path):
        """纯白 → 全 255"""
        conv = ImageConverter(white_2x2_path)
        data = conv.to_grayscale()
        assert all(b == 255 for b in data)

    def test_grayscale_range(self, gradient_4x4_path):
        """灰度值在 0~255 范围内"""
        conv = ImageConverter(gradient_4x4_path)
        data = conv.to_grayscale()
        assert all(0 <= b <= 255 for b in data)


# ============================================================
# 6. RGB565 转换
# ============================================================

class TestRGB565Conversion:

    def test_rgb565_size(self, black_4x4_path):
        """RGB565 数据长度 = width * height * 2"""
        conv = ImageConverter(black_4x4_path)
        data = conv.to_rgb565()
        assert len(data) == 4 * 4 * 2  # 32

    def test_rgb565_black(self, black_4x4_path):
        """黑色 → 0x00"""
        conv = ImageConverter(black_4x4_path)
        data = conv.to_rgb565()
        assert all(b == 0x00 for b in data)

    def test_rgb565_white(self, white_2x2_path):
        """白色 → 0xFFFF (R=31,G=63,B=31 → 全1)"""
        conv = ImageConverter(white_2x2_path)
        data = conv.to_rgb565()
        assert all(b == 0xFF for b in data)

    def test_rgb565_byte_swap(self, white_2x2_path):
        """字节交换: 大端 vs 小端"""
        conv = ImageConverter(white_2x2_path)
        data_normal = conv.to_rgb565(byte_swap=False)
        data_swap = conv.to_rgb565(byte_swap=True)
        # 白色在两模式下第一个像素都是 0xFF 0xFF
        assert data_normal[:2] == bytes([0xFF, 0xFF])
        assert data_swap[:2] == bytes([0xFF, 0xFF])


# ============================================================
# 7. 扫描方向
# ============================================================

class TestScanDirection:

    def test_horizontal_vs_vertical(self, rgb_test_2x2_path):
        """
        2x2 图像:
          红 绿
          蓝 白

        水平: 红 绿 蓝 白
        垂直: 红 蓝 绿 白
        """
        conv = ImageConverter(rgb_test_2x2_path)
        h = conv.to_grayscale(ScanDirection.HORIZONTAL)
        v = conv.to_grayscale(ScanDirection.VERTICAL)

        # 前两个像素不同
        assert h[0] != v[0] or h[1] != v[1]

    def test_horizontal_reverse(self, gradient_4x4_path):
        """左右翻转扫描"""
        conv = ImageConverter(gradient_4x4_path)
        normal = conv.to_grayscale(ScanDirection.HORIZONTAL)
        reverse = conv.to_grayscale(ScanDirection.HORIZONTAL_REVERSE)
        # 每行第一个像素值被反转
        # 4x4, 正常行: 0,64,128,192 → 颠倒: 192,128,64,0
        assert normal[0] == 0
        assert reverse[0] == 192


# ============================================================
# 8. 图像变换（裁剪/缩放）
# ============================================================

class TestImageTransform:

    def test_crop_valid(self, black_4x4_path):
        """裁剪 4x4 → 2x2"""
        conv = ImageConverter(black_4x4_path)
        conv.crop(1, 1, 3, 3)
        assert conv.size == (2, 2)

    def test_crop_out_of_bounds(self, black_4x4_path):
        """裁剪越界"""
        conv = ImageConverter(black_4x4_path)
        with pytest.raises(ValueError, match="超出图像范围"):
            conv.crop(0, 0, 5, 5)

    def test_crop_invalid_region(self, black_4x4_path):
        """无效裁剪区域"""
        conv = ImageConverter(black_4x4_path)
        with pytest.raises(ValueError, match="无效"):
            conv.crop(3, 3, 1, 1)

    def test_resize_down(self, black_4x4_path):
        """缩小"""
        conv = ImageConverter(black_4x4_path)
        conv.resize(2, 2)
        assert conv.size == (2, 2)

    def test_resize_up(self, black_4x4_path):
        """放大"""
        conv = ImageConverter(black_4x4_path)
        conv.resize(8, 8)
        assert conv.size == (8, 8)

    def test_resize_invalid(self, black_4x4_path):
        """无效尺寸"""
        conv = ImageConverter(black_4x4_path)
        with pytest.raises(ValueError):
            conv.resize(-1, 10)


# ============================================================
# 9. 输出格式
# ============================================================

class TestOutputFormat:

    @pytest.fixture
    def sample_data(self):
        return bytearray([0x00, 0xFF, 0x55, 0xAA, 0x42])

    def test_c_array_basic(self, sample_data):
        """C数组基本格式"""
        result = ImageConverter.to_c_array(
            sample_data, name="test_img", bytes_per_line=16
        )
        assert "const unsigned char test_img[]" in result
        assert "0x00, 0xFF, 0x55, 0xAA, 0x42" in result
        assert "};" in result

    def test_c_array_no_size_comment(self, sample_data):
        """不包含尺寸注释"""
        result = ImageConverter.to_c_array(
            sample_data, include_size_comment=False
        )
        assert "// Size" not in result

    def test_c_array_wrap_lines(self):
        """换行测试"""
        # 20 字节数据，每行 8 字节 → 3 行
        data = bytearray(range(20))
        result = ImageConverter.to_c_array(
            data, bytes_per_line=8
        )
        lines = result.split("\n")
        # 每行 8 个 0xXX, 有逗号
        assert len(lines) >= 3

    def test_hex_basic(self, sample_data):
        """十六进制输出"""
        result = ImageConverter.to_hex(sample_data)
        assert "00 FF 55 AA 42" in result

    def test_hex_wrap_lines(self):
        """十六进制换行"""
        data = bytearray(range(20))
        result = ImageConverter.to_hex(data, bytes_per_line=10)
        assert len(result.split("\n")) == 2


# ============================================================
# 10. 端到端集成测试
# ============================================================

class TestEndToEnd:

    def test_checker_to_mono_to_c_array(self, checker_4x4_path):
        """棋盘格 → 单色取模 → C数组 完整流程"""
        conv = ImageConverter(checker_4x4_path)

        # 单色取模
        mono_data = conv.to_mono(threshold=128)
        assert len(mono_data) == 2  # 4x4 = 16bit = 2byte

        # 导出为C数组
        c_code = conv.to_c_array(mono_data, name="checker")
        assert "const unsigned char checker[]" in c_code
        assert "0x" in c_code

    def test_wide_to_mono(self, wide_8x2_path):
        """8x2 图像 → 单色，验证字节对齐"""
        conv = ImageConverter(wide_8x2_path)

        # 第一行全白(11111111=0xFF)，第二行全黑(00000000=0x00)
        mono = conv.to_mono(threshold=128)
        assert len(mono) == 2  # 16 bit = 2 byte
        assert mono[0] == 0xFF  # 第一行白
        assert mono[1] == 0x00  # 第二行黑
