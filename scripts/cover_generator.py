#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公众号文章封面图片生成器 - 使用 PIL 本地生成
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import base64
import textwrap
from PIL import Image, ImageDraw, ImageFont


def create_cover_image(title: str, subtitle: str = "", style: str = "solid", output_path: str = None) -> str:
    """
    使用 PIL 生成公众号封面图片

    Args:
        title: 主标题
        subtitle: 副标题
        style: 风格 (gradient/solid/minimal)
        output_path: 可选，保存图片的路径

    Returns:
        Base64 编码的图片字符串
    """
    # 封面尺寸 900x383 (公众号推荐比例)
    width, height = 900, 383

    if style == "gradient":
        # 渐变背景
        img = Image.new('RGB', (width, height))
        draw = ImageDraw.Draw(img)

        # 创建渐变背景 (深蓝到紫色)
        for y in range(height):
            ratio = y / height
            r = int(30 + ratio * 60)
            g = int(60 + ratio * 40)
            b = int(140 + ratio * 80)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

    elif style == "solid":
        # 纯色背景 - 黑色
        img = Image.new('RGB', (width, height), color=(0, 0, 0))
        draw = ImageDraw.Draw(img)

    else:
        # 简约风格 - 浅色背景
        img = Image.new('RGB', (width, height), color=(250, 250, 252))
        draw = ImageDraw.Draw(img)

    # 尝试加载字体，如果没有则使用默认字体
    try:
        # Windows 常用字体路径
        title_font = ImageFont.truetype("msyh.ttc", 52)
        subtitle_font = ImageFont.truetype("msyh.ttc", 28)
        small_font = ImageFont.truetype("msyh.ttc", 20)
    except:
        try:
            title_font = ImageFont.truetype("simhei.ttf", 52)
            subtitle_font = ImageFont.truetype("simhei.ttf", 28)
            small_font = ImageFont.truetype("simhei.ttf", 20)
        except:
            # 使用默认字体
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
            small_font = ImageFont.load_default()

    # 绘制标题 (居中)
    # 处理标题换行
    max_chars_per_line = 12
    if len(title) > max_chars_per_line:
        lines = textwrap.wrap(title, width=max_chars_per_line)
    else:
        lines = [title]

    # 计算起始Y位置使内容垂直居中
    line_height = 60
    total_height = len(lines) * line_height + 40
    start_y = (height - total_height) // 2

    # 文字颜色 - solid和gradient用白色, minimal用深色
    text_color = (255, 255, 255)

    # 绘制主标题
    y_offset = start_y
    for line in lines:
        # 计算文字宽度并居中
        bbox = draw.textbbox((0, 0), line, font=title_font)
        text_width = bbox[2] - bbox[0]
        x = (width - text_width) // 2
        draw.text((x, y_offset), line, font=title_font, fill=text_color)
        y_offset += line_height

    # 绘制副标题
    if subtitle:
        y_offset += 20
        bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
        text_width = bbox[2] - bbox[0]
        x = (width - text_width) // 2
        draw.text((x, y_offset), subtitle, font=subtitle_font, fill=text_color)

    # 底部添加装饰线
    line_y = height - 50
    draw.line([(100, line_y), (width - 100, line_y)], fill=(100, 100, 100), width=2)

    # 底部文字 - @微凉
    bottom_text = "@微凉"
    bbox = draw.textbbox((0, 0), bottom_text, font=small_font)
    text_width = bbox[2] - bbox[0]
    x = (width - text_width) // 2
    draw.text((x, height - 30), bottom_text, font=small_font, fill=(180, 180, 180))

    # 保存到文件（如果提供了 output_path）
    if output_path:
        img.save(output_path, 'PNG')
        print(f"封面图片已保存到: {output_path}")

    # 转换为 Base64
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='JPEG', quality=85)
    img_bytes = img_buffer.getvalue()
    base64_str = base64.b64encode(img_bytes).decode('utf-8')

    return base64_str


def create_html_article(title: str, content: str, cover_base64: str, share_url: str) -> str:
    """
    生成 HTML 图文消息

    Args:
        title: 文章标题
        content: 文章正文
        cover_base64: 封面图片 Base64
        share_url: 分享链接

    Returns:
        HTML 字符串
    """
    html = f'''
<div>
    <img src="data:image/jpeg;base64,{cover_base64}" style="width:900px;height:383px;object-fit:cover;" />

    <h2 style="margin:20px 0 10px;font-size:24px;color:#1a1a1a;">{title}</h2>

    <div style="line-height:1.8;font-size:16px;color:#333;">
        {content}
    </div>

    <div style="margin-top:30px;padding:20px;background:#f5f5f5;border-radius:8px;">
        <p style="font-size:18px;font-weight:bold;color:#e65100;margin-bottom:10px;">
            📁 资源领取
        </p>
        <p style="font-size:14px;color:#666;margin-bottom:10px;">
            复制链接到夸克网盘APP打开：
        </p>
        <p style="word-break:break-all;font-size:14px;color:#1976d2;">
            {share_url}
        </p>
    </div>

    <p style="margin-top:20px;text-align:center;color:#999;font-size:14px;">
        ———— 聪明的你，肯定知道怎么做 ————
    </p>
</div>
'''
    return html


def main():
    """测试入口"""
    import json

    # 测试生成图片
    title = sys.argv[1] if len(sys.argv) > 1 else "2025年最值钱的投资认知"
    subtitle = sys.argv[2] if len(sys.argv) > 2 else "段永平投资问答录"
    style = sys.argv[3] if len(sys.argv) > 3 else "solid"
    output_path = sys.argv[4] if len(sys.argv) > 4 else None

    print(f"生成封面图片: {title}")
    print(f"保存路径: {output_path}")
    cover_base64 = create_cover_image(title, subtitle, style, output_path)

    # 测试生成 HTML
    content = """
    <p>你是否也曾为找不到好的学习资源而发愁？</p>
    <p>市面上的资料要么太贵，要么质量太差，要么根本不适合自己。</p>
    <p>别担心！今天我给你带来了一份超值的资源清单...</p>
    """

    html = create_html_article(title, content, cover_base64, "https://pan.quark.cn/s/test")

    # 输出结果
    result = {
        "cover_base64": cover_base64[:100] + "...",  # 截断显示
        "html_length": len(html)
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("\n封面图片生成成功!")
    print(f"Base64 长度: {len(cover_base64)} 字符")


if __name__ == "__main__":
    main()
