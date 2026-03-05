#!/usr/bin/env python3
"""
夸克网盘转存工具 - 基于 QuarkPanTool 实现
功能：批量转存分享链接 + 批量生成分享链接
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

# 夸克网盘相关配置
QUARK_URL = "https://pan.quark.cn"
API_BASE = "https://drive-pc.quark.cn"
CONFIG_DIR = "./config"


def get_timestamp(digits: int = 13) -> str:
    """获取时间戳"""
    if digits == 13:
        return str(int(time.time() * 1000))
    return str(int(time.time()))


def generate_random_code(length: int = 4) -> str:
    """生成随机提取码"""
    return ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=length))


class QuarkClient:
    """夸克网盘客户端"""

    def __init__(self, cookies: str = None, headless: bool = False):
        self.cookies = cookies
        self.headless = headless
        self.folder_id = "0"  # 默认保存到根目录
        self.headers = {
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/94.0.4606.71 Safari/537.36',
            'origin': 'https://pan.quark.cn',
            'referer': 'https://pan.quark.cn/',
            'cookie': self.cookies or "",
        }

    def get_cookies(self) -> str:
        """获取cookie"""
        if not self.cookies:
            from quark_login import QuarkLogin
            login = QuarkLogin(headless=self.headless)
            self.cookies = login.get_cookies()
            self.headers['cookie'] = self.cookies
        return self.cookies

    @staticmethod
    def get_pwd_id(share_url: str) -> str:
        """提取分享链接的pwd_id"""
        return share_url.split('?')[0].split('/s/')[-1]

    async def get_stoken(self, pwd_id: str, password: str = '') -> str:
        """获取stoken"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
            '__dt': random.randint(100, 9999),
            '__t': get_timestamp(13),
        }
        api = f"{API_BASE}/clouddrive/share/sharepage/token"
        data = {"pwd_id": pwd_id, "passcode": password}

        async with httpx.AsyncClient() as client:
            timeout = httpx.Timeout(60.0, connect=60.0)
            response = await client.post(api, json=data, params=params, headers=self.headers, timeout=timeout)
            json_data = response.json()
            if json_data['status'] == 200 and json_data['data']:
                return json_data["data"]["stoken"]
            return ""

    async def get_detail(self, pwd_id: str, stoken: str, pdir_fid: str = '0') -> tuple:
        """获取分享文件详情"""
        api = f"{API_BASE}/clouddrive/share/sharepage/detail"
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
                    "pdir_fid": pdir_fid,
                    'force': '0',
                    "_page": str(page),
                    '_size': '50',
                    '_sort': 'file_type:asc,updated_at:desc',
                    '__dt': random.randint(200, 9999),
                    '__t': get_timestamp(13),
                }

                timeout = httpx.Timeout(60.0, connect=60.0)
                response = await client.get(api, headers=self.headers, params=params, timeout=timeout)
                json_data = response.json()

                is_owner = json_data['data']['is_owner']
                _total = json_data['metadata']['_total']
                if _total < 1:
                    return is_owner, file_list

                _size = json_data['metadata']['_size']
                _count = json_data['metadata']['_count']
                _list = json_data["data"]["list"]

                for file in _list:
                    d = {
                        "fid": file["fid"],
                        "file_name": file["file_name"],
                        "file_type": file["file_type"],
                        "dir": file["dir"],
                        "pdir_fid": file["pdir_fid"],
                        "include_items": file.get("include_items", ''),
                        "share_fid_token": file["share_fid_token"],
                        "status": file["status"]
                    }
                    file_list.append(d)

                if _total <= _size or _count < _size:
                    return is_owner, file_list
                page += 1

    async def get_share_save_task_id(self, pwd_id: str, stoken: str, first_ids: list,
                                     share_fid_tokens: list, to_pdir_fid: str = '0') -> str:
        """获取转存任务ID"""
        task_url = f"{API_BASE}/clouddrive/share/sharepage/save"
        params = {
            "pr": "ucpro",
            "fr": "pc",
            "uc_param_str": "",
            "__dt": random.randint(600, 9999),
            "__t": get_timestamp(13),
        }
        data = {
            "fid_list": first_ids,
            "fid_token_list": share_fid_tokens,
            "to_pdir_fid": to_pdir_fid,
            "pwd_id": pwd_id,
            "stoken": stoken,
            "pdir_fid": "0",
            "scene": "link"
        }

        async with httpx.AsyncClient() as client:
            timeout = httpx.Timeout(60.0, connect=60.0)
            response = await client.post(task_url, json=data, headers=self.headers, params=params, timeout=timeout)
            json_data = response.json()
            return json_data['data']['task_id']

    async def submit_task(self, task_id: str, retry_count: int = 50) -> dict:
        """提交并等待转存任务完成"""
        for i in range(retry_count):
            await asyncio.sleep(random.randint(500, 1000) / 1000)
            submit_url = (f"{API_BASE}/clouddrive/task?pr=ucpro&fr=pc&uc_param_str=&task_id={task_id}"
                          f"&retry_index={i}&__dt=21192&__t={get_timestamp(13)}")

            async with httpx.AsyncClient() as client:
                timeout = httpx.Timeout(60.0, connect=60.0)
                response = await client.get(submit_url, headers=self.headers, timeout=timeout)
                json_data = response.json()

            if json_data['message'] == 'ok':
                if json_data['data']['status'] == 2:
                    return json_data['data']
        raise Exception(f"转存任务超时: {task_id}")

    async def transfer_share(self, share_url: str, save_dir: str = None) -> dict:
        """转存单个分享链接"""
        if save_dir:
            self.folder_id = save_dir

        share_url = share_url.strip()
        match_password = re.search("pwd=(.*?)(?=$|&)", share_url)
        password = match_password.group(1) if match_password else ""
        pwd_id = self.get_pwd_id(share_url).split("#")[0]

        if not pwd_id:
            raise ValueError("分享链接无效")

        stoken = await self.get_stoken(pwd_id, password)
        if not stoken:
            raise Exception("获取stoken失败")

        is_owner, data_list = await self.get_detail(pwd_id, stoken)

        if is_owner == 1:
            return {"status": "already_exists", "message": "文件已存在"}

        files_count = sum(1 for d in data_list if not d['dir'])
        folders_count = sum(1 for d in data_list if d['dir'])

        fid_list = [d["fid"] for d in data_list]
        share_fid_token_list = [d["share_fid_token"] for d in data_list]

        task_id = await self.get_share_save_task_id(pwd_id, stoken, fid_list, share_fid_token_list, self.folder_id)
        result = await self.submit_task(task_id)

        return {
            "success": True,
            "file_count": files_count,
            "folder_count": folders_count,
            "files": [d["file_name"] for d in data_list]
        }

    async def batch_transfer(self, urls: list) -> list:
        """批量转存"""
        results = []

        for i, url in enumerate(urls):
            print(f"[{i+1}/{len(urls)}] 转存: {url}")
            try:
                result = await self.transfer_share(url)
                results.append({
                    "url": url,
                    "success": result.get("success", False),
                    "files": result.get("files", []),
                    "message": result.get("message", "转存成功")
                })
                print(f"  ✓ 成功: {result.get('files', [])}")
            except Exception as e:
                results.append({
                    "url": url,
                    "success": False,
                    "error": str(e)
                })
                print(f"  ✗ 失败: {e}")

            await asyncio.sleep(1)

        return results

    # ===== 分享相关方法 =====

    async def get_share_task_id(self, fid: str, file_name: str, url_type: int = 1,
                                expired_type: int = 2, password: str = '') -> str:
        """创建分享任务"""
        json_data = {
            "fid_list": [fid],
            "title": file_name,
            "url_type": url_type,
            "expired_type": expired_type
        }
        if url_type == 2:
            json_data["passcode"] = password or generate_random_code()

        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
        }

        async with httpx.AsyncClient() as client:
            timeout = httpx.Timeout(60.0, connect=60.0)
            response = await client.post(f'{API_BASE}/clouddrive/share', params=params,
                                         json=json_data, headers=self.headers, timeout=timeout)
            json_data = response.json()
            return json_data['data']['task_id']

    async def get_share_id(self, task_id: str) -> str:
        """获取分享ID"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
            'task_id': task_id,
            'retry_index': '0',
        }
        async with httpx.AsyncClient() as client:
            timeout = httpx.Timeout(60.0, connect=60.0)
            response = await client.get(f'{API_BASE}/clouddrive/task', params=params,
                                        headers=self.headers, timeout=timeout)
            json_data = response.json()
            return json_data['data']['share_id']

    async def submit_share(self, share_id: str) -> tuple:
        """提交分享并获取链接"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
        }

        json_data = {
            'share_id': share_id,
        }
        async with httpx.AsyncClient() as client:
            timeout = httpx.Timeout(60.0, connect=60.0)
            response = await client.post(f'{API_BASE}/clouddrive/share/password', params=params,
                                         json=json_data, headers=self.headers, timeout=timeout)
            json_data = response.json()
            share_url = json_data['data']['share_url']
            if 'passcode' in json_data['data']:
                share_url = share_url + f"?pwd={json_data['data']['passcode']}"
            return share_url, json_data['data']['title']

    async def create_share_link(self, fid: str, file_name: str, password: str = None) -> dict:
        """为文件生成分享链接"""
        # url_type=1: 公开链接, url_type=2: 加密链接
        url_type = 2 if password else 1
        task_id = await self.get_share_task_id(fid, file_name, url_type=url_type, password=password)
        share_id = await self.get_share_id(task_id)
        share_url, title = await self.submit_share(share_id)

        return {
            "fid": fid,
            "file_name": file_name,
            "share_url": share_url
        }

    async def get_file_list(self, pdir_fid: str = '0') -> list:
        """获取网盘文件列表"""
        params = {
            'pr': 'ucpro',
            'fr': 'pc',
            'uc_param_str': '',
            'pdir_fid': pdir_fid,
            '_page': '1',
            '_size': '100',
            '_fetch_total': 'true',
            '_fetch_sub_dirs': '1',
            '__dt': random.randint(100, 9999),
            '__t': get_timestamp(13),
        }

        async with httpx.AsyncClient() as client:
            timeout = httpx.Timeout(60.0, connect=60.0)
            response = await client.get(f'{API_BASE}/clouddrive/file/sort', params=params,
                                        headers=self.headers, timeout=timeout)
            json_data = response.json()
            if json_data.get("data") and json_data["data"].get("list"):
                return json_data["data"]["list"]
            return []

    async def batch_share(self, pdir_fid: str = None) -> list:
        """批量分享指定目录下的所有文件/文件夹"""
        if pdir_fid:
            self.folder_id = pdir_fid

        file_list = await self.get_file_list(self.folder_id)

        results = []
        for i, file in enumerate(file_list):
            print(f"[{i+1}/{len(file_list)}] 分享: {file['file_name']}")
            try:
                share_result = await self.create_share_link(
                    file['fid'],
                    file['file_name']
                )
                results.append({
                    "file_name": file['file_name'],
                    "success": True,
                    **share_result
                })
                print(f"  ✓ {share_result['share_url']}")
            except Exception as e:
                results.append({
                    "file_name": file['file_name'],
                    "success": False,
                    "error": str(e)
                })
                print(f"  ✗ {e}")

            await asyncio.sleep(0.5)

        return results


async def main():
    """测试入口"""
    client = QuarkClient(headless=False)
    client.get_cookies()

    # 测试转存
    test_urls = [
        "https://pan.quark.cn/s/xxxxx?pwd=xxxx"
    ]

    results = await client.batch_transfer(test_urls)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
