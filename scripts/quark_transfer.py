#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
夸克网盘转存工具 - 完整版
功能：批量转存分享链接 + 获取用户分享链接
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import re
import json
import time
import asyncio
from pathlib import Path
from typing import List, Dict, Optional

# 夸克网盘相关配置
QUARK_URL = "https://pan.quark.cn"


class QuarkTransfer:
    """夸克网盘转存类"""

    def __init__(self, playwright_page):
        self.page = playwright_page

    async def check_login(self) -> bool:
        """检查是否已登录"""
        try:
            await self.page.goto(QUARK_URL, timeout=30000)
            await self.page.wait_for_load_state("domcontentloaded", timeout=15000)
            await asyncio.sleep(3)
        except Exception as e:
            print(f"Page load error: {e}")
            # 继续尝试

        # 检查 URL 是否包含 login
        if "login" not in self.page.url.lower():
            print("✓ 已检测到登录状态")
            return True
        return False

    async def wait_for_login(self):
        """等待用户登录"""
        print("请在浏览器中扫码登录夸克网盘...")
        await self.page.wait_for_url(lambda url: "login" not in url.lower(), timeout=300000)
        print("✓ 登录成功!")

    def parse_share_url(self, url: str) -> Dict[str, str]:
        """解析分享链接"""
        match = re.search(r'/s/([a-zA-Z0-9]+)', url)
        if not match:
            raise ValueError(f"无效的分享链接: {url}")

        file_id = match.group(1)
        pwd = ""

        pwd_match = re.search(r'pwd=([a-zA-Z0-9]+)', url)
        if pwd_match:
            pwd = pwd_match.group(1)

        return {"file_id": file_id, "pwd": pwd}

    async def transfer_share(self, share_url: str) -> Dict:
        """
        转存分享链接到网盘
        """
        parsed = self.parse_share_url(share_url)
        file_id = parsed["file_id"]
        pwd = parsed["pwd"]

        # 1. 打开分享链接
        await self.page.goto(share_url)
        await self.page.wait_for_load_state("networkidle", timeout=15000)
        await asyncio.sleep(2)

        # 2. 如果有密码，输入密码
        if pwd:
            pwd_input = await self.page.query_selector('input[name="pwd"], input[placeholder*="码"]')
            if pwd_input:
                await pwd_input.fill(pwd)
                await asyncio.sleep(0.5)
                # 找到确认按钮并点击
                submit_btn = await self.page.query_selector('button:has-text("确认"), button[type="submit"]')
                if submit_btn:
                    await submit_btn.click()
                    await self.page.wait_for_load_state("networkidle", timeout=15000)
                    await asyncio.sleep(2)

        # 3. 检查是否需要登录
        if "login" in self.page.url.lower():
            await self.wait_for_login()
            # 登录后重新加载页面
            await self.page.goto(share_url)
            await self.page.wait_for_load_state("networkidle", timeout=15000)
            await asyncio.sleep(2)

        # 4. 获取文件信息
        file_name = await self._get_file_name()

        # 5. 点击转存按钮
        save_success = await self._click_save_button()

        if not save_success:
            return {
                "success": False,
                "file_id": file_id,
                "file_name": file_name,
                "reason": "转存按钮点击失败"
            }

        return {
            "success": True,
            "file_id": file_id,
            "file_name": file_name,
            "original_url": share_url
        }

    async def _get_file_name(self) -> str:
        """获取文件名"""
        # 尝试多种选择器
        selectors = [
            '.file-name',
            '.name',
            '[class*="name"]',
            'h1',
            '.title'
        ]

        for selector in selectors:
            elem = await self.page.query_selector(selector)
            if elem:
                text = await elem.inner_text()
                if text and len(text.strip()) > 0:
                    return text.strip()

        return "未知文件"

    async def _click_save_button(self) -> bool:
        """点击转存按钮并判断是否成功"""
        max_attempts = 5

        for attempt in range(max_attempts):
            # 移除 iframe 和弹窗
            await self.page.evaluate('''
                () => {
                    document.querySelectorAll('iframe').forEach(el => el.remove());
                    document.querySelectorAll('.ant-modal').forEach(el => el.style.display = 'none');
                    document.querySelectorAll('[class*="modal"]').forEach(el => el.style.display = 'none');
                    document.querySelectorAll('[class*="popup"]').forEach(el => el.style.display = 'none');
                    document.querySelectorAll('[class*="VIP"]').forEach(el => el.style.display = 'none');
                }
            ''')

            # 尝试多种按钮选择器
            selectors = [
                'button:has-text("保存到网盘")',
                'button:has-text("转存")',
                'button:has-text("保存")',
                '[class*="save"]:not([class*="cancel"])',
                '[class*="transfer"]'
            ]

            for selector in selectors:
                btn = await self.page.query_selector(selector)
                if btn:
                    try:
                        await btn.click()
                        await asyncio.sleep(2)

                        # 检查弹窗
                        popup_text = await self._check_popup()
                        if popup_text:
                            print(f"  检测到弹窗: {popup_text[:50]}...")

                            # 判断是否成功
                            if "保存成功" in popup_text or "保存到网盘成功" in popup_text:
                                print("  ✓ 转存成功!")
                                # 点击"立即查看"或"查看详情"
                                await self._click_view_detail()
                                return True
                            elif "已被分享者删除" in popup_text or "已失效" in popup_text:
                                print("  ✗ 文件已被分享者删除")
                                return False
                            else:
                                # 其他弹窗，关闭后重试
                                await self.page.keyboard.press("Escape")
                                await asyncio.sleep(1)

                    except Exception as e:
                        continue

            await asyncio.sleep(1)

        return False

    async def _check_popup(self) -> str:
        """检查弹窗内容"""
        # 检查上的页面提示文本
        texts = await self.page.query_selector_all('[class*="message"], [class*="tip"], .ant-message, [class*="toast"]')
        for text_elem in texts:
            text = await text_elem.inner_text()
            if text and len(text.strip()) > 0:
                return text.strip()

        return ""

    async def _click_view_detail(self) -> bool:
        """点击查看详情按钮"""
        await asyncio.sleep(1)

        # 尝试点击"立即查看"或"查看详情"
        selectors = [
            'button:has-text("立即查看")',
            'button:has-text("查看详情")',
            'a:has-text("立即查看")',
            'a:has-text("查看详情")'
        ]

        for selector in selectors:
            btn = await self.page.query_selector(selector)
            if btn:
                try:
                    await btn.click()
                    await asyncio.sleep(2)
                    print("  ✓ 已进入文件页面")
                    return True
                except:
                    continue

        return False

    async def get_share_link(self, file_name: str) -> str:
        """
        获取网盘中文件的分享链接
        完整流程：右键文件 → 分享 → 创建分享 → 复制链接
        """
        await asyncio.sleep(2)

        # 1. 找到文件并右键点击
        # 尝试多种方式查找文件
        file_elem = await self._find_file(file_name)

        if not file_elem:
            print(f"  ✗ 未找到文件: {file_name}")
            return ""

        # 2. 右键点击文件
        try:
            await file_elem.click(button="right")
            await asyncio.sleep(1)
        except:
            # 如果右键失败，尝试左键点击
            await file_elem.click()
            await asyncio.sleep(1)
            # 再次尝试右键
            await file_elem.click(button="right")
            await asyncio.sleep(1)

        # 3. 选择"分享"选项
        share_btn = await self._find_share_button()
        if not share_btn:
            # 尝试键盘快捷键
            await self.page.keyboard.press("s")
            await asyncio.sleep(1)
            share_btn = await self._find_share_button()

        if share_btn:
            try:
                await share_btn.click()
                await asyncio.sleep(2)
            except:
                print("  ✗ 点击分享按钮失败")
                return ""
        else:
            print("  ✗ 未找到分享按钮")
            return ""

        # 4. 点击"创建分享"
        create_btn = await self.page.query_selector('button:has-text("创建分享"), button:has-text("生成链接")')
        if create_btn:
            try:
                await create_btn.click()
                await asyncio.sleep(2)
            except:
                pass

        # 5. 复制分享链接
        share_url = await self._copy_share_link()

        if share_url:
            print(f"  ✓ 获取到分享链接: {share_url[:50]}...")

        return share_url

    async def _find_file(self, file_name: str):
        """查找文件元素"""
        # 截取文件名（去掉扩展名等）
        search_name = file_name.split('.')[0] if '.' in file_name else file_name

        # 尝试通过文件名查找
        selectors = [
            f'text={file_name}',
            f'text={search_name}',
            f'[title*="{search_name}"]',
            f'[aria-label*="{search_name}"]'
        ]

        for selector in selectors:
            try:
                elem = await self.page.query_selector(selector)
                if elem:
                    return elem
            except:
                continue

        # 尝试查找列表中的第一个文件
        file_list = await self.page.query_selector_all('[class*="file"], [class*="item"], [class*="list"]')
        if file_list:
            return file_list[0]

        return None

    async def _find_share_button(self):
        """查找分享按钮"""
        selectors = [
            'text=分享',
            'text=Share',
            '[class*="share"]',
            '[class*="icon-share"]'
        ]

        for selector in selectors:
            try:
                btn = await self.page.query_selector(selector)
                if btn:
                    return btn
            except:
                continue

        return None

    async def _copy_share_link(self) -> str:
        """复制分享链接"""
        # 尝试从输入框获取链接
        link_input = await self.page.query_selector('input[readonly], input[class*="link"], input[class*="url"]')
        if link_input:
            url = await link_input.input_value()
            if url and "pan.quark.cn" in url:
                return url

        # 尝试点击复制按钮
        copy_btn = await self.page.query_selector('button:has-text("复制链接"), button:has-text("复制"), button:has-text("一键复制")')
        if copy_btn:
            try:
                await copy_btn.click()
                await asyncio.sleep(0.5)
                # 从剪贴板获取
                return await self.page.evaluate('() => navigator.clipboard.readText()')
            except:
                pass

        return ""

    async def batch_transfer(self, urls: List[str]) -> List[Dict]:
        """批量转存"""
        results = []

        for i, url in enumerate(urls):
            print(f"\n[{i+1}/{len(urls)}] 处理: {url}")

            try:
                result = await self.transfer_share(url)

                if result.get("success"):
                    # 转存成功后获取分享链接
                    file_name = result.get("file_name", "")
                    if file_name and file_name != "未知文件":
                        share_url = await self.get_share_link(file_name)
                        result["share_url"] = share_url
                    else:
                        result["share_url"] = ""

                    print(f"  ✓ 转存成功: {file_name}")
                else:
                    print(f"  ✗ 转存失败: {result.get('reason', '未知原因')}")

                results.append(result)

            except Exception as e:
                print(f"  ✗ 处理出错: {e}")
                results.append({
                    "success": False,
                    "original_url": url,
                    "error": str(e)
                })

            await asyncio.sleep(2)  # 避免请求过快

        return results


async def main():
    """测试入口"""
    from playwright.async_api import async_playwright
    import os
    import tempfile

    # 使用临时用户数据目录避免冲突
    temp_dir = tempfile.mkdtemp()
    chrome_path = temp_dir

    async with async_playwright() as p:
        # 使用 Chrome 用户数据目录
        try:
            browser = await p.chromium.launch_persistent_context(
                user_data_dir=chrome_path,
                headless=False,
                args=['--disable-blink-features=AutomationControlled']
            )
        except Exception as e:
            print(f"启动Chrome失败: {e}")
            return

        # 查找是否已有夸克页面
        page = None
        for p in browser.pages:
            if 'pan.quark.cn' in p.url:
                page = p
                print("✓ 找到已打开的夸克网盘页面")
                break

        if not page:
            page = await browser.new_page()
            print("✓ 创建新标签页")

        client = QuarkTransfer(page)

        # 检查登录
        is_logged_in = await client.check_login()
        if not is_logged_in:
            await client.wait_for_login()

        # 测试转存
        test_urls = sys.argv[1:] if len(sys.argv) > 1 else []
        if test_urls:
            results = await client.batch_transfer(test_urls)
            print("\n=== 转存结果 ===")
            print(json.dumps(results, ensure_ascii=False, indent=2))

        print("\n浏览器保持打开状态")


if __name__ == "__main__":
    asyncio.run(main())
