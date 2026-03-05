---
name: quark-wechat-article
description: 批量转存夸克网盘资源到用户网盘，获取用户自己的分享链接，使用PIL生成封面图片并嵌入HTML，以图文方式发布到公众号。使用场景：(1) 用户提供夸克分享链接 (2) 使用 Google Chrome 自动化转存 (3) 获取用户网盘的分享链接 (4) 使用PIL本地生成封面图片 (5) 生成带Base64图片的HTML图文 (6) 调用 baoyu-post-to-wechat 发布。适用于公众号运营者赚取拉新收益。
---

# 夸克网盘转存文章生成器

## 快速开始

1. **启动 Chrome**：用户需要先用以下命令启动 Chrome（带远程调试端口）：
   ```bash
   "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\Users\Administrator\AppData\Local\Google\Chrome\User Data\Default"
   ```

2. 启用技能：点击「技能」按钮，勾选 quark-wechat-article
3. 提供资源：把夸克分享链接发给技能
4. 自动执行：转存 → 获取分享链接 → PIL生成封面 → 生成HTML图文 → 发布

## 完整工作流程

```
用户提供夸克链接
       ↓
使用 playwright 连接本地 Chrome (localhost:9222)
       ↓
从 Chrome 获取夸克网盘 cookies
       ↓
调用夸克 API 获取 stoken 和文件列表
       ↓
确保【对外转存】文件夹存在
       ↓
在【对外转存】下查找或创建当天日期文件夹
       ↓
调用 API 转存文件到目标文件夹
       ↓
调用 API 创建分享链接（本次转存的具体文件夹）
       ↓
使用 Python PIL 本地生成封面图片
       ↓
生成 HTML 图文（链接用纯文本+特殊样式，更醒目）
       ↓
使用 UTF-8 编码发布到公众号
```

## 关键实现要点

### 1. Chrome 启动要求

**重要**：用户需要先手动启动 Chrome：
```bash
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\Users\Administrator\AppData\Local\Google\Chrome\User Data\Default"
```

- 必须使用 Google Chrome
- 必须带 `--remote-debugging-port=9222` 参数
- 使用用户日常登录的 Chrome 配置文件

### 2. 转存目录结构

文件转存到以下目录结构：
```
夸克网盘根目录
└── 【对外转存】
    └── 【2026-03-05】  ← 当天日期
        └── 赚钱思路课（必看系列）(1)  ← 本次转存的具体文件夹
```

### 3. API 获取分享链接

调用夸克 API：
- `get_share_task_id()` - 创建分享任务
- `get_share_id()` - 获取分享 ID
- `submit_share()` - 获取分享链接

**重要**：分享的是本次转存的具体文件夹（子文件夹），而不是当天日期文件夹（父文件夹）

### 4. 失败处理
- Chrome 未启动：提示用户启动 Chrome
- Cookies 失效：提示用户重新登录
- 转存失败：记录日志并报告错误

### 5. PIL 图片生成与嵌入

**PIL 图片生成要求：**
- 使用 `Pillow` 库本地生成，无需 API key
- 图片尺寸：900x383 像素（公众号封面推荐比例）
- 黑色背景 + 白色字体 + @微凉

### 6. 微信公众号链接显示问题

**问题**：公众号对 a 标签有限制，链接可能无法点击

**解决方案**：使用纯文本+特殊样式展示链接，更醒目
```html
<!-- 不只使用 a 标签，还用 div 包裹纯文本链接 -->
<div style="word-break:break-all;font-size:14px;color:#1976d2;background:#f0f0f0;padding:15px;border-radius:8px;border:2px solid #1976d2;">
    https://pan.quark.cn/s/xxxxx
</div>
```

## 文章结构

采用强烈钩子结构：

```
1. 开头（Hook）- 痛点+情绪共鸣 + 数字吸睛
2. 痛点放大 - 问题严重性 + 为什么大多数人失败
3. 解决方案 - 这次你想要的都给你
4. 资源介绍 - 资源亮点 + 价值说明
5. 行动号召 - "聪明的你肯定知道怎么做"
6. 结尾 - 引导关注 + 福利暗示
```

## 配置项

技能需要公众号凭据（用户需要自行配置，详见 README.md）：
- AppID: 从 .env 文件读取或使用环境变量 WECHAT_APP_ID
- AppSecret: 从 .env 文件读取或使用环境变量 WECHAT_APP_SECRET

## 依赖

- Python 3.8+
- playwright: `pip install playwright`
- Pillow: `pip install Pillow`
- httpx: `pip install httpx`
- requests: `pip install requests`

## 脚本位置

- 转存脚本：`${SKILL_DIR}/scripts/quark_save.py`
- 封面生成：`${SKILL_DIR}/scripts/cover_generator.py`
- 单元测试：`${SKILL_DIR}/scripts/test_quark_save.py`
- 单元测试：`${SKILL_DIR}/scripts/test_cover_generator.py`
- CI 测试脚本：`${SKILL_DIR}/scripts/run_tests.py`

## 稳定性保障（重要）

### 1. 代码修改规范

**每次修改代码后，必须执行以下步骤：**

1. **运行单元测试**
   ```bash
   cd "C:\Users\Administrator\.claude\skills\quark-wechat-article\scripts"
   python run_tests.py
   ```

2. **检查测试结果**
   - 如果测试失败，修复代码后重新测试
   - 只有所有测试通过后才能进行实际测试

3. **回归测试**
   - 验证修改没有破坏已有功能
   - 检查关键变量和函数调用是否正确

### 2. 单元测试清单

**quark_save.py 必须测试：**
- [ ] `get_cookies_from_chrome()` - 从 Chrome 获取 cookies
- [ ] `save_and_share()` - 转存并分享逻辑
- [ ] 分享的是具体文件夹（target_share_folder_id）而不是父文件夹
- [ ] 命令行参数解析
- [ ] 异步函数签名正确

**cover_generator.py 必须测试：**
- [ ] `create_cover_image()` 基本功能
- [ ] 黑色背景生成
- [ ] output_path 参数保存文件
- [ ] main 函数参数解析

### 3. 已修复的问题

#### 3.1 baoyu-markdown-to-html 依赖修复

**问题**：工具依赖 `unist-util-visit-parents` v6 版本存在缓存 bug

**解决方案**：降级到 v5

#### 3.2 公众号 API 编码问题

**问题**：发布文章后显示 Unicode 转义编码

**解决方案**：使用 UTF-8 编码发送 JSON
```python
headers = {'Content-Type': 'application/json; charset=utf-8'}
data = json.dumps({...}, ensure_ascii=False).encode('utf-8')
resp = requests.post(url, data=data, headers=headers)
```

#### 3.3 分享文件夹逻辑修复

**问题**：分享的是整个当天日期文件夹，而不是本次转存的具体文件夹

**解决方案**：使用 `target_share_folder_id` 而不是 `target_dir_id`

#### 3.4 封面图片生成修复

**问题**：main 函数不保存图片到文件

**解决方案**：添加 `output_path` 参数支持

### 4. 调试清单

发布前必须验证：
- [ ] Markdown 文件中包含正确的分享链接
- [ ] HTML 文件中链接是可见的（非隐藏）
- [ ] 封面图片使用夸克网盘资源名称
- [ ] 封面样式：黑色背景 + 白色字体 + @微凉
- [ ] 中文编码正确（不是 Unicode 转义）

## 使用示例

用户发送：
```
我用夸克网盘给你分享了「0228 大道：段永平投资问答录」，点击链接即可保存。
链接： https://pan.quark.cn/s/21804c98dca5
```

技能自动：
1. 连接 Chrome 获取 cookies
2. 用 API 转存到【对外转存】/【当天日期】/【本次转存的具体文件夹】
3. 用 API 获取用户网盘的分享链接
4. 用 PIL 生成封面图片（黑色背景+白色字+@微凉）
5. 生成 HTML 图文（链接用纯文本+特殊样式）
6. 使用 UTF-8 编码发布到公众号草稿箱
