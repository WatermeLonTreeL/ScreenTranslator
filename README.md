# ScreenTranslator

Windows 本地屏幕翻译小工具：按下快捷键框选屏幕上的任意区域，本地 OCR 识别文字后调用在线翻译服务，结果以置顶悬浮窗展示，无需在窗口之间来回切换。

## 功能特性

- **全局快捷键框选**：在任何程序中按 `Ctrl+Shift+T` 即可开始框选。
- **本地 OCR**：使用 PaddleOCR（PP-OCRv4 中英文模型）在本地完成文字识别，截图和识别结果不经过第三方 OCR 服务。
- **多引擎翻译**：内置 Google 免费翻译接口与百度翻译开放平台，主引擎失败时自动回退到备用引擎。
- **悬浮结果窗**：置顶显示、可拖动、长文本滚动，并根据选区位置自动贴边显示，避免遮挡原文。
- **结果操作**：一键复制译文、重新截图重译、快速切换翻译引擎。
- **凭据安全**：百度 `app_id` / `secret_key` 保存在 Windows 凭据管理器（通过 `keyring`），不写入配置文件。
- **本地历史**：成功翻译的结果保存在本机，默认保留最近 50 条。
- **可配置快捷键**：可在设置窗口中修改或禁用三个全局快捷键，注册冲突时给出提示并支持恢复默认值。
- **可打包**：附带 PyInstaller 配置，可生成独立的免安装程序。

## 工作流程

```
全局快捷键
   │
   ▼
全屏遮罩框选 ──► 截取选区图像
                     │
                     ▼
             PaddleOCR 本地识别
                     │
                     ▼
        Google / 百度翻译（失败自动回退）
                     │
                     ▼
              置顶悬浮窗展示结果
```

OCR 与网络请求在后台线程中执行，主线程只负责界面；新任务会取消旧任务，并丢弃已过期任务的结果，避免快速连续框选时旧结果覆盖新结果。

## 环境要求

- Windows 10 / 11
- Python 3.10 及以上（开发环境为 3.12）
- 首次运行需要联网下载 PaddleOCR 模型（默认缓存到 `%USERPROFILE%\.paddleocr`）

## 安装与运行

```powershell
python -m pip install -r requirements.txt
python main.py
```

也可以直接运行 `start.bat`，脚本会安装依赖并启动程序。

启动后程序常驻后台，窗口不会显示，请使用全局快捷键触发翻译。

## 使用方式

1. 按 `Ctrl+Shift+T`，屏幕变暗进入框选模式。
2. 按住鼠标左键拖拽选择区域，按 `Enter` 确认，按 `Esc` 取消。
3. 悬浮窗先显示识别结果，随后显示译文。
4. 可对结果执行复制、重译或切换引擎。

### 默认快捷键

| 快捷键 | 功能 |
| --- | --- |
| `Ctrl+Shift+T` | 框选并翻译 |
| `Ctrl+Shift+R` | 重新截取上次选区并翻译 |
| `Ctrl+Shift+E` | 切换翻译引擎（有选区时立即重译） |

快捷键可在悬浮窗的「设置」中修改或留空禁用。

### 悬浮窗操作

- 拖动标题栏移动窗口
- 双击译文区域快速重译
- 「复制」复制译文
- 滚轮滚动长文本

## 翻译引擎配置

### Google 翻译

无需配置，使用公开的 `translate.googleapis.com` 接口。该接口在部分网络环境下不可达，若请求失败会自动尝试下一个引擎。

### 百度翻译

1. 在[百度翻译开放平台](https://fanyi-api.baidu.com/)申请通用翻译 API 的 `app_id` 与 `secret_key`。
2. 打开悬浮窗「设置」，填入 App ID 与 Secret Key 后保存。
3. 凭据写入 Windows 凭据管理器，配置文件中不会出现明文密钥。

## 配置与数据位置

| 内容 | 路径 |
| --- | --- |
| 用户配置 | `%APPDATA%\ScreenTranslator\config.json` |
| 翻译历史 | `%APPDATA%\ScreenTranslator\history.json` |
| 应用日志 | `%LOCALAPPDATA%\ScreenTranslator\logs\app.log` |
| 百度凭据 | Windows 凭据管理器，服务名 `ScreenTranslator:baidu:*` |
| OCR 模型 | `%USERPROFILE%\.paddleocr\whl` |

历史记录只保存在本机，不会上传；可在配置文件中将 `history_enabled` 设为 `false` 关闭。

## 打包

```powershell
pyinstaller ScreenTranslator.spec
```

生成的程序位于 `dist\ScreenTranslator`。打包前请确认 `paddleocr_models` 目录存在。

## 项目结构

| 路径 | 说明 |
| --- | --- |
| `main.py` | 应用入口：启动、快捷键回调、任务调度、UI 线程分发 |
| `screenshot.py` | 全屏框选遮罩与区域截图 |
| `ocr_engine.py` | PaddleOCR 初始化与文字识别 |
| `translator.py` | Google / 百度翻译引擎、缓存、回退与取消 |
| `overlay.py` | 置顶悬浮窗、加载动画、滚动与贴边定位 |
| `src/task_manager.py` | 后台任务、取消机制与过期结果丢弃 |
| `src/config_manager.py` | 配置读写与系统凭据存储 |
| `src/hotkey_manager.py` | 全局快捷键注册与冲突检测 |
| `src/settings_window.py` | 设置窗口 |
| `src/history_store.py` | 本地翻译历史 |
| `tests/` | 配置、历史、快捷键、任务、翻译服务的单元测试 |
| `paddleocr_models/` | PaddleOCR 模型文件（用于打包携带） |

## 测试

```powershell
python -m pytest -q
```

测试不依赖真实网络、API 密钥或 OCR 模型。

## 已知限制

- 框选窗口当前只覆盖主显示器，多显示器与高 DPI 缩放场景可能出现选区坐标偏移。
- Google 翻译为公开接口，不具备可用性保证；网络受限时请配置百度翻译。
- PaddleOCR 2.7.x 固定从 `~/.paddleocr` 读取模型，项目内 `paddleocr_models` 目录当前作为打包备份，运行时不会自动生效。
- 识别模型为中英文模型，其他语言的识别效果有限。
- 程序无托盘图标，热键全部被占用时缺少可视化的退出入口。
