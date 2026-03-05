"""
夸克网盘转存并获取分享链接
使用已登录的 Chrome 浏览器获取 cookies，然后调用 API 完成转存和分享
"""
import asyncio
import json
import os
import random
import re
import sys
import time
from typing import Any, Union

import httpx
from playwright.async_api import async_playwright

# 配置路径
CONFIG_DIR = r'E:\VibeCoding\NiuMaAI\quark-wechat-article\.claude-attachments\QuarkPanTool-main\config'
COOKIES_FILE = os.path.join(CONFIG_DIR, 'cookies.txt')
CONFIG_FILE = os.path.join(CONFIG_DIR, 'config.json')

os.makedirs(CONFIG_DIR, exist_ok=True)


async def get_cookies_from_chrome():
    """从已打开的 Chrome 浏览器获取 cookies"""
    async with async_playwright() as p:
        # 连接到已运行的 Chrome
        try:
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        except Exception as e:
            print(f"无法连接到 Chrome: {e}")
            return None

        # 获取所有上下文
        for context in browser.contexts:
            for page in context.pages:
                if 'pan.quark.cn' in page.url:
                    cookies = context.cookies()
                    print(f"找到夸克网盘 cookies，共 {len(cookies)} 个")
                    await browser.close()
                    return cookies

        print("未找到夸克网盘的标签页")
        await browser.close()
        return None


def save_cookies(cookies):
    """保存 cookies 到文件"""
    with open(COOKIES_FILE, 'w', encoding='utf-8') as f:
        f.write(str(cookies))
    print(f"Cookies 已保存到 {COOKIES_FILE}")


def transfer_cookies(cookies_list):
    """转换 cookies 格式"""
    cookies_dict = {}
    for cookie in cookies_list:
        if 'quark' in cookie.get('domain', ''):
            cookies_dict[cookie['name']] = cookie['value']
    return cookies_dict


def dict_to_cookie_str(cookies_dict):
    """将字典转换为 cookie 字符串"""
    return '; '.join([f"{key}={value}" for key, value in cookies_dict.items()])


def get_timestamp(digits=13):
    """获取时间戳"""
    return str(int(time.time() * (10 ** (digits - 10))))


class QuarkAPI:
    def __init__(self, cookies_str):
        self.cookies = cookies_str
        self.headers = {
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.71 Safari/537.36 Core/1.94.225.400 QQBrowser/12.2.5544.400',
            'origin': 'https://pan.quark.cn',
            'referer': 'https://pan.quark.cn/',
            'accept-language': 'zh-CN,zh;q=0.9',
            'cookie': self.cookies,
        }

    async def get_user_info(self):
        """获取用户信息"""
        params = {
            'fr': 'pc',
            'platform': 'pc',
        }
        async with httpx.AsyncClient() as client:
            response = await client.get('https://pan.quark.cn/account/info', params=params,
                                        headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data['data']:
                nickname = json_data['data']['nickname']
                print(f"当前登录用户: {nickname}")
                return nickname
            return None

    async def get_stoken(self, pwd_id: str, password: str = '') -> str:
        """获取 stoken"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
            '__dt': random.randint(100, 9999),
            '__t': get_timestamp(13),
        }
        api = "https://drive-pc.quark.cn/1/clouddrive/share/sharepage/token"
        data = {"pwd_id": pwd_id, "passcode": password}

        async with httpx.AsyncClient() as client:
            response = await client.post(api, json=data, params=params, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data['status'] == 200 and json_data['data']:
                stoken = json_data["data"]["stoken"]
                return stoken
            return ''

    async def get_detail(self, pwd_id: str, stoken: str, pdir_fid: str = '0'):
        """获取分享文件详情"""
        api = "https://drive-pc.quark.cn/1/clouddrive/share/sharepage/detail"
        page = 1
        file_list = []

        async with httpx.AsyncClient() as client:
            while True:
                params = {
                    'pr': 'ucpro',
                    'fr': 'pc',
                    'uc_param_str': "",
                    "pwd_id": pwd_id,
                    "stoken": stoken,
                    'pdir_fid': pdir_fid,
                    'force': '0',
                    "_page": str(page),
                    '_size': '50',
                    '_sort': 'file_type:asc,updated_at:desc',
                    '__dt': random.randint(200, 9999),
                    '__t': get_timestamp(13),
                }

                response = await client.get(api, headers=self.headers, params=params, timeout=30)
                json_data = response.json()

                is_owner = json_data['data']['is_owner']
                _total = json_data['metadata']['_total']
                if _total < 1:
                    return is_owner, file_list

                _list = json_data["data"]["list"]
                for file in _list:
                    d = {
                        "fid": file["fid"],
                        "file_name": file["file_name"],
                        "file_type": file["file_type"],
                        "dir": file["dir"],
                        "pdir_fid": file["pdir_fid"],
                        "share_fid_token": file["share_fid_token"],
                        "status": file["status"]
                    }
                    file_list.append(d)
                return is_owner, file_list

    async def get_share_save_task_id(self, pwd_id: str, stoken: str, first_ids: list, share_fid_tokens: list,
                                     to_pdir_fid: str = '0') -> str:
        """获取转存任务 ID"""
        task_url = "https://drive.quark.cn/1/clouddrive/share/sharepage/save"
        params = {
            "pr": "ucpro",
            "fr": "pc",
            "uc_param_str": "",
            "__dt": random.randint(600, 9999),
            "__t": get_timestamp(13),
        }
        data = {"fid_list": first_ids,
                "fid_token_list": share_fid_tokens,
                "to_pdir_fid": to_pdir_fid, "pwd_id": pwd_id,
                "stoken": stoken, "pdir_fid": "0", "scene": "link"}

        async with httpx.AsyncClient() as client:
            response = await client.post(task_url, json=data, headers=self.headers, params=params, timeout=30)
            json_data = response.json()
            if json_data.get('data') and json_data['data'].get('task_id'):
                return json_data['data']['task_id']
            return None

    async def submit_task(self, task_id: str, retry_count: int = 50) -> bool:
        """提交并等待任务完成"""
        for i in range(retry_count):
            await asyncio.sleep(random.randint(500, 1000) / 1000)
            submit_url = (f"https://drive-pc.quark.cn/1/clouddrive/task?pr=ucpro&fr=pc&uc_param_str=&task_id={task_id}"
                          f"&retry_index={i}&__dt=21192&__t={get_timestamp(13)}")

            async with httpx.AsyncClient() as client:
                response = await client.get(submit_url, headers=self.headers, timeout=30)
                json_data = response.json()

            if json_data['message'] == 'ok':
                if json_data['data']['status'] == 2:
                    if 'to_pdir_name' in json_data['data']['save_as']:
                        folder_name = json_data['data']['save_as']['to_pdir_name']
                    else:
                        folder_name = '根目录'
                    print(f"文件保存位置：{folder_name} 文件夹")
                    return True
            else:
                print(f"任务错误: {json_data}")
                return False
        return False

    async def create_dir(self, pdir_name='新建文件夹', pdir_fid='0') -> str:
        """创建文件夹"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
            '__dt': random.randint(100, 9999),
            '__t': get_timestamp(13),
        }

        json_data = {
            'pdir_fid': pdir_fid,
            'file_name': pdir_name,
            'dir_path': '',
            'dir_init_lock': False,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post('https://drive-pc.quark.cn/1/clouddrive/file', params=params,
                                         json=json_data, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data["code"] == 0:
                fid = json_data["data"]["fid"]
                print(f"创建文件夹 '{pdir_name}' 成功，FID: {fid}")
                return fid
            else:
                print(f"创建文件夹失败: {json_data['message']}")
                return None

    async def get_sorted_file_list(self, pdir_fid='0', page='1', size='100'):
        """获取文件列表"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
            'pdir_fid': pdir_fid,
            '_page': page,
            '_size': size,
            '_fetch_total': 'false',
            '_fetch_sub_dirs': '1',
            '_sort': '',
            '__dt': random.randint(100, 9999),
            '__t': get_timestamp(13),
        }

        async with httpx.AsyncClient() as client:
            response = await client.get('https://drive-pc.quark.cn/1/clouddrive/file/sort', params=params,
                                        headers=self.headers, timeout=30)
            json_data = response.json()
            return json_data

    async def get_share_task_id(self, fid: str, file_name: str, url_type: int = 1, expired_type: int = 2,
                                password: str = '') -> str:
        """创建分享任务"""
        json_data = {
            "fid_list": [fid],
            "title": file_name,
            "url_type": url_type,
            "expired_type": expired_type
        }
        if url_type == 2:
            json_data["passcode"] = password if password else ''

        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
        }

        async with httpx.AsyncClient() as client:
            response = await client.post('https://drive-pc.quark.cn/1/clouddrive/share', params=params,
                                         json=json_data, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data.get('data') and json_data['data'].get('task_id'):
                return json_data['data']['task_id']
            return None

    async def get_share_id(self, task_id: str) -> str:
        """获取分享 ID"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
            'task_id': task_id,
            'retry_index': '0',
        }
        async with httpx.AsyncClient() as client:
            response = await client.get('https://drive-pc.quark.cn/1/clouddrive/task', params=params,
                                        headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data.get('data') and json_data['data'].get('share_id'):
                return json_data['data']['share_id']
            return None

    async def submit_share(self, share_id: str) -> tuple:
        """获取分享链接"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
        }

        json_data = {
            'share_id': share_id,
        }
        async with httpx.AsyncClient() as client:
            response = await client.post('https://drive-pc.quark.cn/1/clouddrive/share/password', params=params,
                                         json=json_data, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data.get('data'):
                share_url = json_data['data']['share_url']
                title = json_data['data']['title']
                passcode = json_data['data'].get('passcode', '')
                if passcode:
                    share_url = share_url + f"?pwd={passcode}"
                return share_url, title
        return None, None


async def save_and_share(share_url: str, folder_name: str = None):
    """转存并获取分享链接"""
    print(f"\n开始处理分享链接: {share_url}")

    # 1. 获取 cookies
    cookies_list = await get_cookies_from_chrome()
    if not cookies_list:
        print("无法获取 Chrome 中的 cookies")
        return None

    # 2. 保存 cookies
    save_cookies(cookies_list)
    cookies_dict = transfer_cookies(cookies_list)
    cookies_str = dict_to_cookie_str(cookies_dict)

    # 3. 创建 API 实例
    api = QuarkAPI(cookies_str)

    # 4. 获取用户信息
    await api.get_user_info()

    # 5. 解析分享链接
    pwd_id = share_url.split('?')[0].split('/s/')[-1]
    match_password = re.search(r"pwd=(.*?)(?=&|$)", share_url)
    password = match_password.group(1) if match_password else ""
    print(f"PWD ID: {pwd_id}, 密码: {password}")

    # 6. 获取 stoken
    stoken = await api.get_stoken(pwd_id, password)
    if not stoken:
        print("获取 stoken 失败")
        return None
    print("获取 stoken 成功")

    # 7. 获取文件列表
    is_owner, data_list = await api.get_detail(pwd_id, stoken)
    if not data_list:
        print("获取文件列表失败")
        return None
    print(f"文件数量: {len(data_list)}")

    # 8. 创建目标文件夹（以当前日期命名）
    today = time.strftime("%Y-%m-%d")
    target_folder = folder_name or today
    target_dir_id = await api.create_dir(target_folder)
    if not target_dir_id:
        print("创建文件夹失败，使用根目录")
        target_dir_id = '0'

    # 9. 转存文件
    fid_list = [i["fid"] for i in data_list]
    share_fid_token_list = [i["share_fid_token"] for i in data_list]
    task_id = await api.get_share_save_task_id(pwd_id, stoken, fid_list, share_fid_token_list, target_dir_id)
    if not task_id:
        print("获取转存任务 ID 失败")
        return None

    print("等待转存完成...")
    success = await api.submit_task(task_id)
    if not success:
        print("转存失败")
        return None
    print("转存成功!")

    # 10. 获取分享链接 - 找到刚转存的文件
    # 遍历目标文件夹查找文件
    file_list_data = await api.get_sorted_file_list(target_dir_id)
    if file_list_data.get('data') and file_list_data['data'].get('list'):
        files = file_list_data['data']['list']
        print(f"目标文件夹中有 {len(files)} 个文件/文件夹")

        # 找到今天转存的文件
        for file in files:
            if not file.get('dir'):  # 只处理文件，不处理文件夹
                fid = file['fid']
                file_name = file['file_name']
                print(f"正在分享文件: {file_name}")

                # 创建分享
                task_id = await api.get_share_task_id(fid, file_name, url_type=1, expired_type=4)
                if task_id:
                    share_id = await api.get_share_id(task_id)
                    if share_id:
                        share_link, title = await api.submit_share(share_id)
                        if share_link:
                            print(f"分享链接: {share_link}")
                            return share_link

        # 如果没有找到文件，尝试分享第一个文件
        if files:
            file = files[0]
            fid = file['fid']
            file_name = file['file_name']
            print(f"尝试分享第一个文件: {file_name}")
            task_id = await api.get_share_task_id(fid, file_name, url_type=1, expired_type=4)
            if task_id:
                share_id = await api.get_share_id(task_id)
                if share_id:
                    share_link, title = await api.submit_share(share_id)
                    if share_link:
                        print(f"分享链接: {share_link}")
                        return share_link

    print("未找到可分享的文件")
    return None


if __name__ == '__main__':
    # 测试链接
    test_url = "https://pan.quark.cn/s/47636a4c3d75"
    result = asyncio.run(save_and_share(test_url))
    if result:
        print(f"\n成功获取分享链接: {result}")
    else:
        print("\n获取分享链接失败")
