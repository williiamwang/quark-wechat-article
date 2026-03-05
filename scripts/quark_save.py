"""
夸克网盘转存并获取分享链接 - 从 Chrome 获取 cookies
"""
import asyncio
import json
import os
import random
import re
import sys
import time

import httpx

# 配置路径
CONFIG_DIR = r'E:\VibeCoding\NiuMaAI\quark-wechat-article\.claude-attachments\QuarkPanTool-main\config'
COOKIES_FILE = os.path.join(CONFIG_DIR, 'cookies.txt')


async def get_cookies_from_chrome():
    """从已打开的 Chrome 浏览器获取 cookies"""
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            for context in browser.contexts:
                for page in context.pages:
                    if 'pan.quark.cn' in page.url:
                        cookies = await context.cookies()
                        print(f"从 Chrome 获取到夸克网盘 cookies，共 {len(cookies)} 个")
                        await browser.close()
                        return cookies
            print("未找到夸克网盘的标签页，请确保 Chrome 已登录夸克网盘")
            await browser.close()
            return None
    except Exception as e:
        print(f"无法连接到 Chrome: {e}")
        return None

def get_timestamp(digits=13):
    return str(int(time.time() * (10 ** (digits - 10))))

def load_cookies():
    '''从文件加载 cookies'''
    with open(COOKIES_FILE, 'r') as f:
        content = f.read()
    if content and content != '[]':
        # 解析 cookies 列表
        cookies_list = eval(content)
        # 转换为 cookie 字符串
        cookie_str = '; '.join([f"{c['name']}={c['value']}" for c in cookies_list])
        return cookie_str
    return None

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
        params = {'fr': 'pc', 'platform': 'pc'}
        async with httpx.AsyncClient() as client:
            response = await client.get('https://pan.quark.cn/account/info', params=params, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data['data']:
                nickname = json_data['data']['nickname']
                print(f'当前登录用户: {nickname}')
                return nickname
        return None

    async def get_stoken(self, pwd_id, password=''):
        params = {'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': '', '__dt': random.randint(100, 9999), '__t': get_timestamp(13)}
        api = 'https://drive-pc.quark.cn/1/clouddrive/share/sharepage/token'
        data = {'pwd_id': pwd_id, 'passcode': password}
        async with httpx.AsyncClient() as client:
            response = await client.post(api, json=data, params=params, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data['status'] == 200 and json_data['data']:
                return json_data['data']['stoken']
        return ''

    async def get_detail(self, pwd_id, stoken, pdir_fid='0'):
        api = 'https://drive-pc.quark.cn/1/clouddrive/share/sharepage/detail'
        async with httpx.AsyncClient() as client:
            params = {
                'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': '', 'pwd_id': pwd_id, 'stoken': stoken,
                'pdir_fid': pdir_fid, 'force': '0', '_page': '1', '_size': '50', '_sort': 'file_type:asc,updated_at:desc',
                '__dt': random.randint(200, 9999), '__t': get_timestamp(13),
            }
            response = await client.get(api, headers=self.headers, params=params, timeout=30)
            json_data = response.json()
            is_owner = json_data['data']['is_owner']
            file_list = []
            for file in json_data['data']['list']:
                d = {'fid': file['fid'], 'file_name': file['file_name'], 'file_type': file['file_type'],
                     'dir': file['dir'], 'pdir_fid': file['pdir_fid'], 'share_fid_token': file['share_fid_token'], 'status': file['status']}
                file_list.append(d)
            return is_owner, file_list

    async def create_dir(self, pdir_name, pdir_fid='0'):
        params = {'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': '', '__dt': random.randint(100, 9999), '__t': get_timestamp(13)}
        json_data = {'pdir_fid': pdir_fid, 'file_name': pdir_name, 'dir_path': '', 'dir_init_lock': False}
        async with httpx.AsyncClient() as client:
            response = await client.post('https://drive-pc.quark.cn/1/clouddrive/file', params=params, json=json_data, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data['code'] == 0:
                return json_data['data']['fid']
        return None

    async def get_share_save_task_id(self, pwd_id, stoken, first_ids, share_fid_tokens, to_pdir_fid='0'):
        task_url = 'https://drive.quark.cn/1/clouddrive/share/sharepage/save'
        params = {'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': '', '__dt': random.randint(600, 9999), '__t': get_timestamp(13)}
        data = {'fid_list': first_ids, 'fid_token_list': share_fid_tokens, 'to_pdir_fid': to_pdir_fid, 'pwd_id': pwd_id, 'stoken': stoken, 'pdir_fid': '0', 'scene': 'link'}
        async with httpx.AsyncClient() as client:
            response = await client.post(task_url, json=data, headers=self.headers, params=params, timeout=30)
            json_data = response.json()
            if json_data.get('data') and json_data['data'].get('task_id'):
                return json_data['data']['task_id']
        return None

    async def submit_task(self, task_id, retry_count=50):
        for i in range(retry_count):
            await asyncio.sleep(random.randint(500, 1000) / 1000)
            submit_url = f'https://drive-pc.quark.cn/1/clouddrive/task?pr=ucpro&fr=pc&uc_param_str=&task_id={task_id}&retry_index={i}&__dt=21192&__t={get_timestamp(13)}'
            async with httpx.AsyncClient() as client:
                response = await client.get(submit_url, headers=self.headers, timeout=30)
                json_data = response.json()
            if json_data['message'] == 'ok' and json_data['data']['status'] == 2:
                folder_name = json_data['data']['save_as'].get('to_pdir_name', '根目录')
                print(f'文件保存位置：{folder_name} 文件夹')
                return True
        return False

    async def get_sorted_file_list(self, pdir_fid='0'):
        params = {'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': '', 'pdir_fid': pdir_fid, '_page': '1', '_size': '100', '_fetch_total': 'false', '_fetch_sub_dirs': '1', '_sort': '', '__dt': random.randint(100, 9999), '__t': get_timestamp(13)}
        async with httpx.AsyncClient() as client:
            response = await client.get('https://drive-pc.quark.cn/1/clouddrive/file/sort', params=params, headers=self.headers, timeout=30)
            return response.json()

    async def get_share_task_id(self, fid, file_name, url_type=1, expired_type=4, password=''):
        json_data = {'fid_list': [fid], 'title': file_name, 'url_type': url_type, 'expired_type': expired_type}
        if url_type == 2:
            json_data['passcode'] = password
        params = {'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': ''}
        async with httpx.AsyncClient() as client:
            response = await client.post('https://drive-pc.quark.cn/1/clouddrive/share', params=params, json=json_data, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data.get('data') and json_data['data'].get('task_id'):
                return json_data['data']['task_id']
        return None

    async def get_share_id(self, task_id):
        params = {'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': '', 'task_id': task_id, 'retry_index': '0'}
        async with httpx.AsyncClient() as client:
            response = await client.get('https://drive-pc.quark.cn/1/clouddrive/task', params=params, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data.get('data') and json_data['data'].get('share_id'):
                return json_data['data']['share_id']
        return None

    async def submit_share(self, share_id):
        params = {'pr': 'ucpro', 'fr': 'pc', 'uc_param_str': ''}
        json_data = {'share_id': share_id}
        async with httpx.AsyncClient() as client:
            response = await client.post('https://drive-pc.quark.cn/1/clouddrive/share/password', params=params, json=json_data, headers=self.headers, timeout=30)
            json_data = response.json()
            if json_data.get('data'):
                share_url = json_data['data']['share_url']
                passcode = json_data['data'].get('passcode', '')
                if passcode:
                    share_url = share_url + f'?pwd={passcode}'
                return share_url, json_data['data']['title']
        return None, None


async def save_and_share(share_url, folder_name=None, cookie_str=None):
    print(f'开始处理: {share_url}')

    # 优先使用传入的 cookie_str，否则从文件加载
    if not cookie_str:
        cookie_str = load_cookies()
    if not cookie_str:
        print('无法加载 cookies')
        return None

    api = QuarkAPI(cookie_str)
    await api.get_user_info()

    # 解析分享链接
    pwd_id = share_url.split('?')[0].split('/s/')[-1]
    match_password = re.search(r'pwd=(.*?)(?=&|$)', share_url)
    password = match_password.group(1) if match_password else ''
    print(f'PWD ID: {pwd_id}')

    stoken = await api.get_stoken(pwd_id, password)
    if not stoken:
        print('获取 stoken 失败')
        return None
    print('获取 stoken 成功')

    is_owner, data_list = await api.get_detail(pwd_id, stoken)
    if not data_list:
        print('获取文件列表失败')
        return None
    print(f'文件数量: {len(data_list)}')

    # 获取根目录文件列表
    root_list = await api.get_sorted_file_list('0')
    folder_map = {}  # 文件夹名 -> fid 映射

    if root_list.get('data') and root_list['data'].get('list'):
        for item in root_list['data']['list']:
            if item.get('dir'):
                folder_map[item['file_name']] = item['fid']

    # 1. 确保【对外转存】文件夹存在
    outer_folder_name = '对外转存'
    if outer_folder_name in folder_map:
        outer_dir_id = folder_map[outer_folder_name]
        print(f'找到【{outer_folder_name}】文件夹: {outer_dir_id}')
    else:
        outer_dir_id = await api.create_dir(outer_folder_name, '0')
        if not outer_dir_id:
            print('创建【对外转存】文件夹失败')
            return None
        print(f'创建【{outer_folder_name}】文件夹成功: {outer_dir_id}')

    # 2. 在【对外转存】下查找或创建当天日期文件夹
    today = time.strftime('%Y-%m-%d')
    target_folder = folder_name or today

    # 获取【对外转存】下的文件列表
    outer_folder_list = await api.get_sorted_file_list(outer_dir_id)
    sub_folder_map = {}
    if outer_folder_list.get('data') and outer_folder_list['data'].get('list'):
        for item in outer_folder_list['data']['list']:
            if item.get('dir'):
                sub_folder_map[item['file_name']] = item['fid']

    if target_folder in sub_folder_map:
        target_dir_id = sub_folder_map[target_folder]
        print(f'找到当天日期文件夹【{target_folder}】: {target_dir_id}')
    else:
        target_dir_id = await api.create_dir(target_folder, outer_dir_id)
        if not target_dir_id:
            print(f'创建日期文件夹【{target_folder}】失败')
            return None
        print(f'创建日期文件夹【{target_folder}】成功: {target_dir_id}')

    # 转存
    fid_list = [i['fid'] for i in data_list]
    share_fid_token_list = [i['share_fid_token'] for i in data_list]
    task_id = await api.get_share_save_task_id(pwd_id, stoken, fid_list, share_fid_token_list, target_dir_id)
    if not task_id:
        print('获取转存任务 ID 失败')
        return None

    print('等待转存完成...')
    success = await api.submit_task(task_id)
    if not success:
        print('转存失败')
        return None
    print('转存成功!')

    # 获取分享链接 - 分享本次转存的具体文件夹，而不是整个当天日期文件夹
    async def share_folder(pdir_fid, folder_name):
        """分享整个文件夹"""
        print(f'  正在分享文件夹: {folder_name}')
        task_id = await api.get_share_task_id(pdir_fid, folder_name, url_type=1, expired_type=4)
        if task_id:
            share_id = await api.get_share_id(task_id)
            if share_id:
                share_link, title = await api.submit_share(share_id)
                if share_link:
                    print(f'分享链接: {share_link}')
                    return share_link
        return None

    # 获取当天日期文件夹的文件列表，找到最新创建的那个（本次转存的文件夹）
    file_list_data = await api.get_sorted_file_list(target_dir_id)
    target_share_folder_id = None
    folder_name = "分享资源"
    if file_list_data.get('data') and file_list_data['data'].get('list'):
        files = file_list_data['data']['list']
        if files:
            # 找到最新的文件夹（本次转存的）
            for f in files:
                if f.get('dir'):
                    target_share_folder_id = f['fid']
                    folder_name = f['file_name']
                    break  # 取第一个就是最新的

    if not target_share_folder_id:
        print('未找到可分享的文件夹')
        return None

    print(f'开始获取分享链接...')
    print(f'本次转存的文件夹: {folder_name}')
    # 分享本次转存的具体文件夹
    share_link = await share_folder(target_share_folder_id, folder_name)

    if share_link:
        return share_link

    print('未找到可分享的文件')
    return None


async def main():
    # 从命令行参数获取分享链接
    if len(sys.argv) < 2:
        print('用法: python quark_save.py <分享链接>')
        print('示例: python quark_save.py https://pan.quark.cn/s/xxxxx')
        sys.exit(1)

    share_url = sys.argv[1]
    print(f'使用分享链接: {share_url}')

    # 从 Chrome 获取 cookies
    print('从 Chrome 获取 cookies...')
    cookies = await get_cookies_from_chrome()
    if not cookies:
        print('无法获取 cookies，请确保 Chrome 已启动并登录夸克网盘')
        sys.exit(1)

    # 转换 cookies 格式并保存（供 API 使用）
    cookie_str = '; '.join([f"{c['name']}={c['value']}" for c in cookies])

    # 直接传入 cookie 字符串
    result = await save_and_share(share_url, cookie_str=cookie_str)
    if result:
        print(f'\n成功: {result}')
    else:
        print('\n失败')

if __name__ == '__main__':
    asyncio.run(main())
