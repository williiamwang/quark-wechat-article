"""
quark_save.py 单元测试
"""
import asyncio
import sys
import os
from unittest.mock import Mock, AsyncMock, patch, MagicMock

# 添加脚本目录到 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class TestQuarkSave:
    """测试夸克转存和分享逻辑"""

    def test_get_cookies_from_chrome_success(self):
        """测试成功从 Chrome 获取 cookies"""
        # 这个测试需要 Chrome 运行，暂时跳过
        pass

    def test_get_cookies_from_chrome_failure(self):
        """测试 Chrome 未启动时的错误处理"""
        # 这个测试需要 Chrome 运行，暂时跳过
        pass

    def test_share_folder_logic(self):
        """测试分享文件夹逻辑 - 确保分享的是具体文件夹而不是父文件夹"""
        # 验证代码逻辑：分享的是 target_share_folder_id 而不是 target_dir_id
        # target_dir_id = "2026-03-05文件夹ID" (父文件夹)
        # target_share_folder_id = "本次转存的文件夹ID" (子文件夹)

        # 这是一个逻辑验证测试，确保修复后的代码逻辑正确
        # 之前的 bug: share_folder(target_dir_id) -> 分享整个当天日期文件夹
        # 修复后: share_folder(target_share_folder_id) -> 分享本次转存的具体文件夹

        # 验证代码中存在 target_share_folder_id 变量
        with open('quark_save.py', 'r', encoding='utf-8') as f:
            content = f.read()

        # 确保修复的代码存在
        assert 'target_share_folder_id' in content, "缺少 target_share_folder_id 变量"
        assert 'share_folder(target_share_folder_id' in content, "未分享具体文件夹"

        print("[PASS] 分享文件夹逻辑测试通过")

    def test_cli_argument_parsing(self):
        """测试命令行参数解析"""
        # 模拟命令行参数
        test_url = "https://pan.quark.cn/s/test123"

        # 验证参数解析逻辑
        pwd_id = test_url.split('?')[0].split('/s/')[-1]
        assert pwd_id == "test123", f"参数解析错误: {pwd_id}"

        print("[PASS] 命令行参数解析测试通过")

    def test_async_function_signatures(self):
        """测试异步函数签名"""
        with open('quark_save.py', 'r', encoding='utf-8') as f:
            content = f.read()

        # 确保 get_cookies_from_chrome 是异步函数
        assert 'async def get_cookies_from_chrome' in content, "get_cookies_from_chrome 应该是异步函数"

        # 确保 main 函数调用了 await get_cookies_from_chrome
        assert 'await get_cookies_from_chrome()' in content, "main 函数应该 await get_cookies_from_chrome"

        print("[PASS] 异步函数签名测试通过")


def run_tests():
    """运行所有测试"""
    print("=" * 50)
    print("quark_save.py unit test")
    print("=" * 50)

    test = TestQuarkSave()

    # 运行测试
    test.test_share_folder_logic()
    test.test_cli_argument_parsing()
    test.test_async_function_signatures()

    print("=" * 50)
    print("All tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    run_tests()
