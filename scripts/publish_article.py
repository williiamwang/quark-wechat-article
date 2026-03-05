#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成并发布公众号文章"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import base64
import json
import httpx
from PIL import Image, ImageDraw, ImageFont

# 配置 - 从环境变量读取，如未设置则使用占位符
import os
APP_ID = os.environ.get("WECHAT_APP_ID", "YOUR_WECHAT_APP_ID")
APP_SECRET = os.environ.get("WECHAT_APP_SECRET", "YOUR_WECHAT_APP_SECRET")

def create_cover(title, ip_name):
    """生成封面图片"""
    width, height = 900, 383
    img = Image.new('RGB', (width, height), color=(10, 10, 10))
    draw = ImageDraw.Draw(img)

    try:
        title_font = ImageFont.truetype('msyh.ttc', 40)
        ip_font = ImageFont.truetype('msyh.ttc', 22)
    except:
        try:
            title_font = ImageFont.truetype('simhei.ttf', 40)
            ip_font = ImageFont.truetype('simhei.ttf', 22)
        except:
            title_font = ImageFont.load_default()
            ip_font = ImageFont.load_default()

    # 标题换行
    max_chars = 16
    if len(title) > max_chars:
        lines = [title[i:i+max_chars] for i in range(0, len(title), max_chars)]
    else:
        lines = [title]

    line_height = 50
    total_height = len(lines) * line_height + 40
    start_y = (height - total_height) // 2 - 20

    y_offset = start_y
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        text_width = bbox[2] - bbox[0]
        x = (width - text_width) // 2
        draw.text((x, y_offset), line, font=title_font, fill=(255, 255, 255))
        y_offset += line_height

    # IP
    bbox = draw.textbbox((0, 0), f'IP：{ip_name}', font=ip_font)
    text_width = bbox[2] - bbox[0]
    x = (width - text_width) // 2
    draw.text((x, height - 40), f'IP：{ip_name}', font=ip_font, fill=(180, 180, 180))

    # 转Base64
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=85)
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def get_access_token():
    """获取公众号access_token"""
    url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={APP_ID}&secret={APP_SECRET}"
    resp = httpx.get(url, timeout=30)
    data = resp.json()
    if "access_token" in data:
        return data["access_token"]
    else:
        raise Exception(f"获取token失败: {data}")

def create_html_article(title, content, cover_base64, share_url, ip_name):
    """生成HTML图文"""
    html = f'''
<div>
    <img src="data:image/jpeg;base64,{cover_base64}" style="width:900px;height:383px;object-fit:cover;" />

    <div style="padding:20px;font-family:微软雅黑;">
        <h2 style="margin:20px 0;font-size:22px;color:#1a1a1a;text-align:center;">{title}</h2>

        <div style="line-height:1.8;font-size:16px;color:#333;margin-top:20px;">
            {content}
        </div>

        <div style="margin-top:30px;padding:20px;background:#f8f8f8;border-radius:8px;border-left:4px solid #ff6600;">
            <p style="font-size:18px;font-weight:bold;color:#e65100;margin-bottom:15px;">
                📁 资源领取
            </p>
            <p style="font-size:14px;color:#666;margin-bottom:10px;">
                复制下方链接到夸克网盘APP打开：
            </p>
            <p style="word-break:break-all;font-size:14px;color:#1976d2;background:#fff;padding:10px;border-radius:4px;">
                {share_url}
            </p>
        </div>

        <p style="margin-top:25px;text-align:center;color:#999;font-size:14px;">
            ———— 聪明的你，肯定知道怎么做 ————
        </p>

        <p style="margin-top:15px;text-align:center;color:#ccc;font-size:12px;">
            IP：{ip_name}
        </p>
    </div>
</div>
'''
    return html

def post_article(title, content, cover_base64, share_url, ip_name):
    """发布到公众号草稿箱"""
    access_token = get_access_token()

    # 生成HTML图文
    html_content = create_html_article(title, content, cover_base64, share_url, ip_name)

    # 调用草稿箱API
    url = f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={access_token}"

    # 将HTML转为字符数组（微信API要求）
    articles = [{
        "title": title,
        "author": ip_name,
        "content": html_content,
        "content_source_url": share_url,
        "digest": content[:120] + "...",
        "thumb_media_id": ""  # 封面需要先上传，这里先用空的
    }]

    # 尝试上传封面图片
    try:
        # 上传图片作为封面
        upload_url = f"https://api.weixin.qq.com/cgi-bin/media/uploadimg?access_token={access_token}"
        # 这里需要先获取图片的media_id
    except:
        pass

    resp = httpx.post(url, json={"articles": articles}, timeout=30)
    result = resp.json()
    return result

def main():
    # 文章信息
    title = "0228 大道：段永平投资问答录"
    ip_name = "微凉"
    share_url = "https://pan.quark.cn/s/21804c98dca5"  # 原始链接，用户转存后可更新

    # 生成封面
    print("生成封面图片...")
    cover_base64 = create_cover(title, ip_name)

    # 文章内容（钩子结构）
    content = """
<p style=\"margin-bottom:15px;\"><strong>90%的人都不知道，这才是真正的财富密码...</strong></p>

<p style=\"margin-bottom:15px;\">不是我夸张，而是太多人在这件事上吃大亏了——</p>

<p style=\"margin-bottom:15px;\">大多数人还在到处找免费资源的时候，聪明人早已偷偷掌握了这个财富真相...</p>

<p style=\"margin-bottom:20px;color:#666;\"><strong>你是不是也有这种感觉？</strong></p>

<ul style=\"margin-bottom:20px;line-height:2;\">
<li>网上投资理财的资料满天飞，但真正有用的没几个</li>
<li>要么是过时的...</li>
<li>要么是收费坑人的...</li>
<li>要么是看了根本不懂的...</li>
</ul>

<p style=\"margin-bottom:15px;\">为什么同样是学习投资，有人3分钟搞定，有人找了3小时还踩坑？</p>

<p style=\"margin-bottom:20px;\"><strong>因为他们不知道这份资料的存在...</strong></p>

<hr style=\"margin:20px 0;border:none;border-top:1px solid #eee;\">

<p style=\"margin-bottom:15px;\"><strong>这份资料有什么特别？</strong></p>

<ul style=\"margin-bottom:20px;line-height:2;\">
<li><strong>段永平</strong>——中国最成功的投资人之一</li>
<li>投资问答录——汇集多年投资智慧结晶</li>
<li>从入门到精通，覆盖投资方方面面</li>
<li>真正看懂价值投资的本质</li>
</ul>

<p style=\"margin-bottom:20px;\">识货的人一眼就懂，不解释。</p>
"""

    print("发布到公众号...")
    result = post_article(title, content, cover_base64, share_url, ip_name)

    print(json.dumps(result, ensure_ascii=False, indent=2))

    if "media_id" in result:
        print("\n✓ 文章发布成功！")
    else:
        print("\n✗ 发布失败")

if __name__ == "__main__":
    main()
