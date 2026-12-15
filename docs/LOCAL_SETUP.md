# ScreenTranslator 本地使用说明

## Python 运行

在项目目录安装依赖：

```powershell
python -m pip install -r requirements.txt
python main.py
```

首次使用时，在翻译悬浮窗中打开“设置”，填写翻译服务凭据并测试。百度的 `app_id` 和 `secret_key` 会保存到 Windows Credential Manager；`api_config.json` 不保存密钥。

## 快捷键

默认快捷键：

- `Ctrl+Shift+T`：框选并翻译。
- `Ctrl+Shift+R`：重新截图并翻译。
- `Ctrl+Shift+E`：切换翻译引擎。

可在设置窗口修改或禁用快捷键。注册失败通常表示快捷键已被其他程序占用。

## 数据位置

- 配置：`%APPDATA%\\ScreenTranslator\\config.json`
- 历史：`%APPDATA%\\ScreenTranslator\\history.json`
- 日志：`%LOCALAPPDATA%\\ScreenTranslator\\logs\\app.log`

日志不记录原文、译文或 API 密钥。历史记录只保存在本机，可在配置中关闭。

## 打包

安装依赖后执行：

```powershell
pyinstaller ScreenTranslator.spec
```

打包前确认 `paddleocr_models` 目录存在；生成的程序位于 `dist\\ScreenTranslator`。
