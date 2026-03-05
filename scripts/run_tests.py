# CI/CD 测试脚本 - quark-wechat-article
# 运行方式: python run_tests.py

import os
import sys
import io
import codecs

# 设置 UTF-8 编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def run_tests():
    """运行所有单元测试"""
    print("=" * 60)
    print("quark-wechat-article Automation Test")
    print("=" * 60)
    print()

    # 切换到脚本目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    # 测试文件列表
    tests = [
        ("quark_save.py 单元测试", "test_quark_save.py"),
        ("cover_generator.py 单元测试", "test_cover_generator.py"),
    ]

    all_passed = True

    for name, test_file in tests:
        print(f"运行: {name}")
        print("-" * 40)
        result = os.system(f"python {test_file}")
        print("-" * 40)

        if result != 0:
            print(f"❌ {name} 失败!")
            all_passed = False
        else:
            print(f"✓ {name} 通过")
        print()

    print("=" * 60)
    if all_passed:
        print("🎉 所有测试通过!")
    else:
        print("❌ 部分测试失败")
        sys.exit(1)
    print("=" * 60)


if __name__ == "__main__":
    run_tests()
