# quark-wechat-article

夸克网盘转存文章生成器 - 将夸克网盘资源转存到用户网盘并发布到公众号。

**版本**: 1.0.0
**状态**: 基本可用

## 功能特性

- 夸克网盘自动转存（通过 Chrome CDP 获取 cookies）
- 获取用户网盘分享链接（分享本次转存的具体文件夹）
- PIL 本地生成封面图片（无需 API Key）
- 支持公众号 API 发布（草稿箱）
- 完整的单元测试和 CI 流程

## 目录结构

```
quark-wechat-article/
├── SKILL.md                    # 技能说明文档
├── README.md                   # 本文件
├── .gitignore                  # Git 忽略配置
├── scripts/
│   ├── quark_save.py           # 夸克网盘转存脚本
│   ├── cover_generator.py      # 封面图片生成
│   ├── publish_article.py      # 文章发布脚本
│   ├── test_quark_save.py     # 转存脚本单元测试
│   ├── test_cover_generator.py # 封面生成单元测试
│   ├── run_tests.py           # CI 测试入口
│   ├── config.yaml.example     # 配置文件示例
│   ├── requirements.txt        # Python 依赖
│   └── web_browser_data/      # Chrome 数据目录（已忽略）
└── tests/                      # 测试文件
```

## 快速开始

### 1. 安装依赖

```bash
cd scripts
pip install -r requirements.txt
playwright install chromium
```

### 2. 配置环境变量

**方式一：环境变量（推荐）**

```bash
# Windows
set WECHAT_APP_ID=your_app_id
set WECHAT_APP_SECRET=your_app_secret

# macOS / Linux
export WECHAT_APP_ID=your_app_id
export WECHAT_APP_SECRET=your_app_secret
```

**方式二：.env 文件**

在项目根目录创建 `.env` 文件：

```bash
# .env 文件（不要提交到版本控制！）
WECHAT_APP_ID=your_app_id
WECHAT_APP_SECRET=your_app_secret
```

### 3. 启动 Chrome

```bash
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\Users\Administrator\AppData\Local\Google\Chrome\User Data\Default"
```

**注意**：
- 必须使用 Google Chrome
- 必须带 `--remote-debugging-port=9222` 参数
- 使用已登录夸克网盘的 Chrome 配置文件

### 4. 运行测试

```bash
cd scripts
python run_tests.py
```

### 5. 使用示例

```bash
# 转存并发布
python quark_save.py "https://pan.quark.cn/s/xxxxx"
```

## 配置说明

### 微信公众号配置

| 参数 | 说明 | 获取方式 |
|------|------|----------|
| `WECHAT_APP_ID` | 公众号 AppID | 公众号后台 → 开发 → 基本配置 |
| `WECHAT_APP_SECRET` | 公众号 AppSecret | 公众号后台 → 开发 → 基本配置 |

### 夸克网盘配置

夸克网盘 cookies 从 Chrome 运行时自动获取，**无需手动配置**。

脚本会通过 Chrome DevTools Protocol (CDP) 连接到本地 Chrome 浏览器，自动获取已登录用户的 cookies。

### 配置文件（可选）

如需使用配置文件（替代环境变量）：

```bash
# 复制配置示例文件
cp scripts/config.yaml.example scripts/config.yaml

# 编辑配置文件，填入你的凭据
```

## 依赖项目致谢

本项目在开发过程中参考或使用了以下开源项目的代码和思路：

### 夸克网盘相关
- **[QuarkPanTool](https://github.com/QuarkShareEnv/QuarkPanTool)** - 夸克网盘 API 调用封装
- **[QuarkDrive](https://github.com/Alice-2099/QuarkDrive)** - 夸克网盘文件操作 Python 封装

### 公众号相关
- **[baoyu-post-to-wechat](https://github.com/baoyu-pro/baoyu-skills)** - 公众号发布技能
- **[wechat-php-sdk](https://github.com/mgdg-org/wechat-php-sdk)** - 微信公众号 API PHP SDK（参考 API 设计）

### 其他工具
- **[playwright](https://github.com/microsoft/playwright)** - 浏览器自动化
- **[Pillow](https://github.com/python-pillow/Pillow)** - Python 图片处理
- **[baoyu-markdown-to-html](https://github.com/baoyu-pro/baoyu-skills)** - Markdown 转 HTML

感谢以上项目的作者和贡献者！

## 常见问题

### Q: Chrome 无法连接
A: 确保使用 `--remote-debugging-port=9222` 参数启动 Chrome

### Q: 转存失败
A:
1. 检查 Chrome 是否已登录夸克网盘
2. 检查 cookies 是否过期
3. 尝试重新启动 Chrome

### Q: 公众号发布失败
A:
1. 检查 AppID 和 AppSecret 是否正确
2. 检查 access_token 是否过期
3. 查看公众号后台是否有权限限制

### Q: 封面图片生成失败
A:
1. 检查是否安装了 Pillow: `pip install Pillow`
2. 检查字体文件是否存在（Windows: msyh.ttc, simhei.ttf）

## 安全性注意事项

1. **不要提交敏感信息** - `.gitignore` 已配置忽略以下文件：
   - `.env` - 环境变量文件
   - `cookies.txt` - 夸克网盘 cookies
   - `web_browser_data/` - Chrome 用户数据

2. **定期更换凭据** - 建议定期更换公众号 AppSecret

3. **最小权限原则** - 只授予公众号必要的接口权限

## 版本历史

### v1.0.0 (2026-03-05)
- 初始版本
- 夸克网盘转存功能
- PIL 封面图片生成
- 公众号 API 发布
- 单元测试和 CI 流程

## License

MIT License
