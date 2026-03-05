import os
import time
from typing import Dict, Union, List
from playwright.sync_api import sync_playwright


CONFIG_DIR = './config'
os.makedirs(CONFIG_DIR, exist_ok=True)


class QuarkLogin:
    def __init__(self, headless: bool = False, slow_mo: int = 0):
        self.headless = headless
        self.slow_mo = slow_mo
        self.context = None

    @staticmethod
    def save_cookies(page) -> None:
        cookie = page.context.cookies()
        with open(f'{CONFIG_DIR}/cookies.txt', 'w', encoding='utf-8') as f:
            f.write(str(cookie))

    def login(self) -> None:
        """登录夸克网盘"""
        with sync_playwright() as p:
            self.context = p.firefox.launch_persistent_context(
                './web_browser_data',
                headless=self.headless,
                slow_mo=self.slow_mo,
                args=['--start-maximized'],
                no_viewport=True
            )
            page = self.context.pages[0]
            page.goto('https://pan.quark.cn/')

            input("请在弹出的浏览器中登录夸克，登录成功后请勿手动关闭浏览器，回到本界面按 Enter 键继续...")
            self.save_cookies(page)

    @staticmethod
    def transfer_cookies(cookies_list: List[Dict[str, Union[str, int]]]) -> Dict[str, str]:
        cookies_dict = {}
        for cookie in cookies_list:
            if 'quark' in cookie['domain']:
                cookies_dict[cookie['name']] = cookie['value']
        return cookies_dict

    @staticmethod
    def dict_to_cookie_str(cookies_dict: Dict[str, str]) -> str:
        cookie_str = '; '.join([f"{key}={value}" for key, value in cookies_dict.items()])
        return cookie_str

    def check_cookies(self) -> Union[None, Union[Dict[str, str], str]]:
        """检查保存的cookie"""
        try:
            with open(f'{CONFIG_DIR}/cookies.txt', 'r') as f:
                content = f.read()

            if content and '[' in content:
                saved_cookies = eval(content)
                cookies_dict = self.transfer_cookies(saved_cookies)
                return cookies_dict
            else:
                return content.strip()
        except Exception as e:
            print(f"Error checking cookies: {e}")
            return None

    def get_cookies(self) -> str:
        """获取cookie"""
        cookie = self.check_cookies()
        if not cookie:
            self.login()
            with open(f'{CONFIG_DIR}/cookies.txt', 'r') as f:
                content = f.read()
                if not content:
                    return
                saved_cookies = eval(content)
            cookies_dict = self.transfer_cookies(saved_cookies)
            return self.dict_to_cookie_str(cookies_dict)
        elif isinstance(cookie, dict):
            return self.dict_to_cookie_str(cookie)
        elif isinstance(cookie, str):
            return cookie


if __name__ == '__main__':
    quark_login = QuarkLogin(headless=False, slow_mo=500)
    quark_login.login()
    print('登录完成！')
