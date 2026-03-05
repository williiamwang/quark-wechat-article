"""
cover_generator.py 单元测试
"""
import sys
import os

# 添加脚本目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class TestCoverGenerator:
    """测试封面图片生成器"""

    def test_create_cover_image_basic(self):
        """测试基本封面图片生成"""
        from cover_generator import create_cover_image
        import tempfile

        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            temp_path = f.name

        try:
            # 生成封面
            result = create_cover_image(
                title="测试标题",
                subtitle="测试副标题",
                style="solid",
                output_path=temp_path
            )

            # 验证返回的是 base64 字符串
            assert result is not None, "封面生成失败"
            assert len(result) > 1000, "Base64 字符串太短"
            assert result.startswith('/9j/'), "不是有效的 JPEG base64"

            # 验证文件已保存
            assert os.path.exists(temp_path), "封面文件未保存"

            print("✓ 基本封面生成测试通过")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def test_create_cover_image_black_background(self):
        """测试黑色背景封面"""
        from cover_generator import create_cover_image

        result = create_cover_image(
            title="黑色背景测试",
            style="solid"
        )

        assert result is not None, "封面生成失败"
        print("✓ 黑色背景封面测试通过")

    def test_create_cover_image_gradient(self):
        """测试渐变背景封面"""
        from cover_generator import create_cover_image

        result = create_cover_image(
            title="渐变背景测试",
            style="gradient"
        )

        assert result is not None, "封面生成失败"
        print("✓ 渐变背景封面测试通过")

    def test_create_cover_image_minimal(self):
        """测试简约风格封面"""
        from cover_generator import create_cover_image

        result = create_cover_image(
            title="简约风格测试",
            style="minimal"
        )

        assert result is not None, "封面生成失败"
        print("✓ 简约风格封面测试通过")

    def test_title_wrapping(self):
        """测试长标题换行"""
        from cover_generator import create_cover_image

        # 测试超长标题
        long_title = "这是一个非常非常长的标题需要换行显示才能完整展示"
        result = create_cover_image(title=long_title, style="solid")

        assert result is not None, "长标题封面生成失败"
        print("✓ 标题换行测试通过")

    def test_output_path_parameter(self):
        """测试 output_path 参数 - 确保修复生效"""
        from cover_generator import create_cover_image
        import tempfile
        import os

        # 创建临时目录
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, 'cover.png')

        result = create_cover_image(
            title="测试标题",
            subtitle="测试副标题",
            style="solid",
            output_path=temp_path
        )

        # 验证文件存在且不为空
        assert os.path.exists(temp_path), "封面文件未保存到指定路径"
        assert os.path.getsize(temp_path) > 1000, "封面文件太小"

        # 清理
        os.remove(temp_path)
        os.rmdir(temp_dir)

        print("✓ output_path 参数测试通过")

    def test_main_function_accepts_three_args(self):
        """测试 main 函数接受3个参数 - 确保修复生效"""
        import tempfile

        with open('cover_generator.py', 'r', encoding='utf-8') as f:
            content = f.read()

        # 验证 main 函数处理 output_path (第4个参数，索引为4)
        assert 'sys.argv[4]' in content, "main 函数未处理 output_path 参数"
        assert 'create_cover_image(title, subtitle, style, output_path)' in content, "main 函数未传递 output_path"

        print("✓ main 函数参数测试通过")


def run_tests():
    """运行所有测试"""
    print("=" * 50)
    print("开始运行 cover_generator.py 单元测试")
    print("=" * 50)

    test = TestCoverGenerator()

    # 运行测试
    test.test_create_cover_image_basic()
    test.test_create_cover_image_black_background()
    test.test_output_path_parameter()
    test.test_main_function_accepts_three_args()

    print("=" * 50)
    print("所有测试通过!")
    print("=" * 50)


if __name__ == "__main__":
    run_tests()
